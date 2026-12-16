"""
A note of who the login provider says asked for each pending verification.

Anybody can ask to link their login to an account. When the email never
arrives and an admin is asked to verify the request by hand, the admin
needs something to judge it by: the name and address the provider gives
for that login, and whether the address is one the account already holds.

The note is optional. Everything here carries on quietly if its table is
not there yet, because code reaches production before its migration.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import TYPE_CHECKING

from django.db import ProgrammingError
from django.db import transaction

from knowledge_commons_profiles.cilogon.models import VerificationRequester

if TYPE_CHECKING:
    import datetime
    from collections.abc import Iterable

    from knowledge_commons_profiles.cilogon.models import EmailVerification
    from knowledge_commons_profiles.newprofile.models import Profile

logger = logging.getLogger(__name__)

# The widest value the table holds.
MAX_LENGTH = 255


@contextmanager
def _if_the_table_is_there(doing: str):
    """
    Run the enclosed queries in their own savepoint, and carry on without
    them if the table does not exist, leaving the rest of the request
    intact.
    """
    try:
        with transaction.atomic():
            yield
    except ProgrammingError:
        logger.warning(
            "Could not %s: has the VerificationRequester migration been "
            "applied?",
            doing,
        )


def record_requester(
    verification: EmailVerification, login: dict | None
) -> None:
    """
    Note what the login provider says about whoever asked for this.

    Takes the description of a login made by ``views.describe_login``,
    which has already been cut down to something safe to show.
    """
    login = login or {}
    email = str(login.get("email") or "")[:MAX_LENGTH]
    name = str(login.get("name") or "")[:MAX_LENGTH]
    if not email and not name:
        return

    with _if_the_table_is_there("note who asked for a verification"):
        VerificationRequester.objects.update_or_create(
            verification_id=verification.pk,
            defaults={"email": email, "name": name},
        )


def requester_of(
    verification: EmailVerification,
) -> VerificationRequester | None:
    """The note for a pending verification, if there is one."""
    with _if_the_table_is_there("read who asked for a verification"):
        return VerificationRequester.objects.filter(
            verification_id=verification.pk
        ).first()

    # the table is not there, so neither is any note
    return None


def forget_requesters(verification_ids: Iterable[int]) -> None:
    """Remove the notes for verifications that are finished with."""
    with _if_the_table_is_there("clear notes of who asked"):
        VerificationRequester.objects.filter(
            verification_id__in=list(verification_ids)
        ).delete()


def forget_requesters_before(cutoff: datetime.datetime) -> None:
    """Remove notes made before the given time."""
    with _if_the_table_is_there("clear old notes of who asked"):
        VerificationRequester.objects.filter(created_at__lt=cutoff).delete()


def provider_email_is_on_account(
    requester: VerificationRequester | None, profile: Profile | None
) -> bool | None:
    """
    Whether the address the login provider gives for the requester is one
    the account already holds. None when there is nothing to compare.

    Only "no" is informative: the login looks like somebody else's. A
    match must never be treated as grounds to approve, because the address
    is the provider's unverified word and some providers let people claim
    any address they like.
    """
    if requester is None or profile is None or not requester.email:
        return None

    held = {
        address.strip().lower()
        for address in (profile.email, *(profile.emails or []))
        if address
    }
    return requester.email.strip().lower() in held
