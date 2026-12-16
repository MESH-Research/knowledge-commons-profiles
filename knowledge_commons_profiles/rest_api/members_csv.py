"""
The members list as a CSV file: every member in one download, rather than
a page at a time.

Like the JSON list it is scoped to the network of the requesting host,
and anybody may read it. What an anonymous caller receives is limited to
what a public profile page shows; a caller presenting the API bearer
token also receives each member's email addresses and networks.
"""

import csv
import logging
import re
from typing import TYPE_CHECKING

from django.http import StreamingHttpResponse
from django.utils.cache import patch_vary_headers
from rest_framework.permissions import AllowAny
from rest_framework.reverse import reverse
from rest_framework.views import APIView

from knowledge_commons_profiles.newprofile.models import Profile
from knowledge_commons_profiles.newprofile.views.members import (
    network_member_ids,
)
from knowledge_commons_profiles.rest_api import utils
from knowledge_commons_profiles.rest_api.authentication import (
    StaticBearerAuthentication,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

logger = logging.getLogger(__name__)

PUBLIC_COLUMNS = [
    "username",
    "name",
    "first_name",
    "last_name",
    "institutional_affiliation",
    "orcid",
    "academic_interests",
    "url",
]
# only for callers presenting the API bearer token
SENSITIVE_COLUMNS = ["email", "emails", "networks"]

# Members held in memory at any one time. The whole Commons can be asked
# for at once, so memory must not grow with the number of members.
BATCH_SIZE = 500

# between the entries of a cell that holds several values
SEPARATOR = "; "

# A cell starting with one of these is run as a formula by spreadsheet
# programs. Names and affiliations are typed in by members, and this file
# is made to be opened in one.
_RUN_BY_SPREADSHEETS = ("=", "+", "-", "@", "\t", "\r")

# only the columns a row is built from: profiles carry long free text
_NEEDED = (
    "username",
    "name",
    "email",
    "emails",
    "orcid",
    "institutional_or_other_affiliation",
    "show_academic_interests",
    "is_member_of",
    "role_overrides",
)


def _safe_cell(value) -> str:
    text = "" if value is None else str(value)
    if text.startswith(_RUN_BY_SPREADSHEETS):
        # the conventional guard: a leading apostrophe makes it plain text
        return "'" + text
    return text


def _networks(profile: Profile) -> list[str]:
    """Every network in the member's final roles, synced or set by hand."""
    memberships = utils.get_external_memberships(profile)
    return sorted(name for name, held in memberships.items() if held)


def _row(profile: Profile, request, *, full_access: bool) -> dict:
    interests = (
        [interest.text for interest in profile.academic_interests.all()]
        if full_access or profile.show_academic_interests
        else []
    )
    row = {
        "username": profile.username,
        "name": profile.name,
        "first_name": utils.get_first_name(profile, logger),
        "last_name": utils.get_last_name(profile, logger),
        "institutional_affiliation": profile.institutional_or_other_affiliation,
        "orcid": profile.orcid,
        "academic_interests": SEPARATOR.join(sorted(interests)),
        "url": reverse(
            "profiles_detail_view", args=[profile.username], request=request
        ),
    }
    if full_access:
        row["email"] = profile.email
        row["emails"] = SEPARATOR.join(profile.emails or [])
        row["networks"] = SEPARATOR.join(_networks(profile))
    return row


def _batches(profiles) -> Iterator[list[Profile]]:
    """
    The profiles in username order, a batch at a time.

    Pages by username rather than using a database cursor, so that memory
    stays bounded whether or not server-side cursors are available.
    """
    profiles = (
        profiles.only(*_NEEDED)
        .prefetch_related("academic_interests")
        .order_by("username")
    )
    last = None
    while True:
        page = profiles if last is None else profiles.filter(username__gt=last)
        batch = list(page[:BATCH_SIZE])
        if not batch:
            return
        last = batch[-1].username
        yield batch


class _Line:
    """A file that hands back each line written to it, to be sent on."""

    def write(self, line: str) -> str:
        return line


def csv_lines(profiles, request, *, full_access: bool) -> Iterator[str]:
    """The download, a line at a time: column names, then a row a member."""
    columns = PUBLIC_COLUMNS + (SENSITIVE_COLUMNS if full_access else [])
    # every cell quoted, column names and empty cells included, so that a
    # reader never has to work out where a value starts and ends
    writer = csv.DictWriter(
        _Line(), fieldnames=columns, quoting=csv.QUOTE_ALL
    )

    yield writer.writerow(dict(zip(columns, columns, strict=True)))
    for batch in _batches(profiles):
        for profile in batch:
            row = _row(profile, request, full_access=full_access)
            yield writer.writerow(
                {column: _safe_cell(row[column]) for column in columns}
            )


def _file_name(request) -> str:
    slug = re.sub(
        r"[^a-z0-9-]", "", (getattr(request, "network_slug", "") or "").lower()
    )
    return f"members-{slug}.csv" if slug else "members.csv"


class ProfileCsvView(APIView):
    """
    Download every member as CSV. On a network host (e.g.
    stemedplus.profile.hcommons.org) that is the members of that network;
    on the root domain it is everyone.

    Anonymous callers receive what a public profile shows. Callers
    presenting the API bearer token also receive each member's email
    addresses and the networks they belong to.
    """

    authentication_classes = [StaticBearerAuthentication]
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        full_access = bool(request.auth)
        profiles = Profile.objects.all()

        # set by NetworkSubdomainMiddleware; None on the root domain
        network = getattr(request, "network", None)
        if network:
            # worked out before anything is sent, so that a failure is an
            # error response rather than a file that stops part way
            profiles = profiles.filter(pk__in=network_member_ids(network))

        response = StreamingHttpResponse(
            csv_lines(profiles, request, full_access=full_access),
            content_type="text/csv; charset=utf-8",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="{_file_name(request)}"'
        )
        # One address serves both the public file and the one with email
        # addresses in it: nothing in between may keep a copy and hand it
        # to the next caller.
        response["Cache-Control"] = "private, no-store"
        patch_vary_headers(response, ["Authorization"])
        return response
