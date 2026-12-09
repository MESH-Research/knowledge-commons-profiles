"""
Ending every session that belongs to one user.

Django does not record which user a session belongs to anywhere except
inside the signed session data, so finding a user's sessions means reading
the session table.

That table holds a row for every visitor, signed in or not, and grows until
expired rows are purged. Reading it must therefore never need memory in
proportion to its size: several logouts at once, each holding the whole
table, is enough to exhaust a container.
"""

from importlib import import_module
from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.sessions.models import Session
from django.utils import timezone

if TYPE_CHECKING:
    from django.contrib.auth.models import User

# Rows held in memory at any one time.
BATCH_SIZE = 500


def _live_sessions():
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


def delete_sessions_for_user(user: User) -> int:
    """
    End every live session that authenticates this user, in every layer of
    the configured session store.

    Returns the number of sessions ended.
    """
    user_id = str(user.pk)
    session_store = import_module(settings.SESSION_ENGINE).SessionStore

    keys = [
        session.session_key
        for session in _live_sessions()
        if session.get_decoded().get("_auth_user_id") == user_id
    ]

    for key in keys:
        # ends the session wherever the store keeps it: with cached_db that
        # is the cache copy as well as the database row
        session_store(key).delete()

    # and the row itself, for stores that keep sessions only in the cache
    # and leave the table alone
    Session.objects.filter(session_key__in=keys).delete()

    return len(keys)
