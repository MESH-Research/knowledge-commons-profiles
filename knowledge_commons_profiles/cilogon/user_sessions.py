"""
Knowing which sessions belong to which user, so that all of a user's
sessions can be ended at once.

Django keeps that fact only inside each session's signed data. Rather than
read and decode every session to find one user's, a ``UserSession`` row is
written each time somebody signs in, and logout looks there.

Sessions that began before those rows were kept are found the old way, by
reading the session table, until ``backfill_user_sessions`` has recorded
them and ``SESSION_SCAN_ON_LOGOUT`` is turned off.

The session table holds a row for every visitor, signed in or not, and
grows until expired rows are purged. Reading it must therefore never need
memory in proportion to its size: several logouts at once, each holding the
whole table, is enough to exhaust a container.
"""

import logging
from importlib import import_module
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in
from django.contrib.sessions.backends.db import SessionStore as DbSessionStore
from django.contrib.sessions.models import Session
from django.core.exceptions import ImproperlyConfigured
from django.core.exceptions import ValidationError
from django.db import ProgrammingError
from django.db import transaction
from django.dispatch import receiver
from django.utils import timezone

from knowledge_commons_profiles.cilogon.models import UserSession

if TYPE_CHECKING:
    from django.contrib.auth.models import User

logger = logging.getLogger(__name__)

# Session rows held in memory at any one time.
BATCH_SIZE = 500

# Where Django keeps the signed-in user's id inside a session.
USER_ID_KEY = "_auth_user_id"


def _session_store():
    return import_module(settings.SESSION_ENGINE).SessionStore


def live_sessions():
    """
    Yield every unexpired session row, holding at most one batch in memory.

    Pages by primary key rather than using a database cursor, so that memory
    stays bounded whether or not server-side cursors are available (they are
    not behind a transaction-pooling proxy).
    """
    now = timezone.now()
    last_key = ""
    while True:
        batch = list(
            Session.objects.filter(
                expire_date__gt=now, session_key__gt=last_key
            ).order_by("session_key")[:BATCH_SIZE]
        )
        if not batch:
            return
        last_key = batch[-1].session_key
        # hand rows out by removing them, so the batch is empty, and its
        # memory released, before the next one is fetched
        while batch:
            yield batch.pop()


def record_session(request, user: User) -> None:
    """
    Note that the session on this request now belongs to this user.
    """
    session = request.session
    if session.session_key is None:
        # signing in as a different user discards the old session, and the
        # new one is not given a key until it is first saved
        session.save()

    try:
        # in its own savepoint, so that a failure here does not also undo
        # the rest of the request
        with transaction.atomic():
            UserSession.objects.update_or_create(
                session_key=session.session_key, defaults={"user": user}
            )
    except ProgrammingError:
        # The table is not there: this code is running before its migration
        # has been applied. Signing in matters more than the record, and
        # logout falls back to reading the session table (see below).
        logger.exception(
            "Could not record a session for user %s: has the UserSession "
            "migration been applied?",
            user.pk,
        )


@receiver(user_logged_in)
def _record_session_at_sign_in(sender, request, user, **kwargs):
    record_session(request, user)


def _scanned_keys(user_id: str) -> set[str]:
    """Keys of live sessions for this user, found by reading every one."""
    return {
        session.session_key
        for session in live_sessions()
        if session.get_decoded().get(USER_ID_KEY) == user_id
    }


def delete_sessions_for_user(user: User) -> int:
    """
    End every live session that authenticates this user, in every layer of
    the configured session store.

    Returns the number of sessions ended.
    """
    records = UserSession.objects.filter(user=user)
    try:
        with transaction.atomic():
            keys = set(records.values_list("session_key", flat=True))
        have_records = True
    except ProgrammingError:
        # running before the migration has been applied: see record_session
        logger.exception(
            "Could not read session records: has the UserSession migration "
            "been applied? Reading the session table instead."
        )
        keys = set()
        have_records = False

    if settings.SESSION_SCAN_ON_LOGOUT or not have_records:
        keys |= _scanned_keys(str(user.pk))

    # a record can outlive its session, so count only those still there
    ended = Session.objects.filter(
        session_key__in=keys, expire_date__gt=timezone.now()
    ).count()

    session_store = _session_store()
    for key in keys:
        # ends the session wherever the store keeps it: with cached_db that
        # is the cache copy as well as the database row
        session_store(key).delete()

    # and the row itself, for stores that keep sessions only in the cache
    # and leave the table alone
    Session.objects.filter(session_key__in=keys).delete()
    if have_records:
        records.delete()

    return ended


def _record_batch(found: dict[str, str]) -> int:
    """
    Record a batch of {session key: user id as stored in the session},
    leaving out any whose user does not exist. Returns the number recorded.
    """
    user_pk = get_user_model()._meta.pk
    wanted: dict[str, object] = {}
    for key, raw_id in found.items():
        try:
            wanted[key] = user_pk.to_python(raw_id)
        except ValidationError:
            continue

    existing_users = set(
        get_user_model()
        .objects.filter(pk__in=set(wanted.values()))
        .values_list("pk", flat=True)
    )
    rows = [
        UserSession(session_key=key, user_id=user_id)
        for key, user_id in wanted.items()
        if user_id in existing_users
    ]
    UserSession.objects.bulk_create(
        rows,
        update_conflicts=True,
        unique_fields=["session_key"],
        update_fields=["user"],
    )
    return len(rows)


def backfill_user_sessions() -> int:
    """
    Record every live signed-in session that has no record yet: those that
    began before sessions were recorded at sign-in.

    Safe to run more than once. Returns the number of signed-in sessions
    now on record as a result of the run.
    """
    recorded = 0
    found: dict[str, str] = {}
    for session in live_sessions():
        user_id = session.get_decoded().get(USER_ID_KEY)
        if user_id:
            found[session.session_key] = user_id
        if len(found) >= BATCH_SIZE:
            recorded += _record_batch(found)
            found = {}
    return recorded + _record_batch(found)


def prune_user_sessions() -> int:
    """
    Remove records of sessions that no longer exist or have expired.

    Returns the number of records removed.
    """
    if not issubclass(_session_store(), DbSessionStore):
        # with no session rows to compare against, every record would look
        # stale and be removed
        msg = (
            "Session records can only be pruned when sessions are kept in "
            f"the database; SESSION_ENGINE is {settings.SESSION_ENGINE}"
        )
        raise ImproperlyConfigured(msg)

    live = Session.objects.filter(expire_date__gt=timezone.now())
    removed, _ = UserSession.objects.exclude(
        session_key__in=live.values("session_key")
    ).delete()
    return removed
