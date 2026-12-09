"""
Tests for ending every session that belongs to one user.
"""

import datetime
import secrets
import tracemalloc
from importlib import import_module

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.test import TestCase
from django.test import override_settings
from django.utils import timezone

from knowledge_commons_profiles.cilogon.user_sessions import (
    delete_sessions_for_user,
)

CACHED_DB = override_settings(
    SESSION_ENGINE="django.contrib.sessions.backends.cached_db",
    SESSION_CACHE_ALIAS="default",
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        },
    },
)


def store_class():
    return import_module(settings.SESSION_ENGINE).SessionStore


def open_session(user: User | None = None, **extra) -> str:
    """Save a session, signed in as ``user`` if given; return its key."""
    session = store_class()()
    if user is not None:
        session["_auth_user_id"] = str(user.pk)
    for key, value in extra.items():
        session[key] = value
    session.save()
    return session.session_key


def signed_in_as(session_key: str) -> str | None:
    """Who a fresh load of this session (cache first, then DB) signs in."""
    return store_class()(session_key).get("_auth_user_id")


@CACHED_DB
class DeleteSessionsForUserTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        self.other = User.objects.create_user(username="stayer")

    def test_every_session_of_the_user_stops_signing_them_in(self):
        keys = [open_session(self.user) for _ in range(3)]

        delete_sessions_for_user(self.user)

        self.assertEqual([signed_in_as(key) for key in keys], [None] * 3)

    def test_the_users_session_rows_are_removed(self):
        keys = [open_session(self.user) for _ in range(3)]

        delete_sessions_for_user(self.user)

        self.assertFalse(Session.objects.filter(session_key__in=keys).exists())

    def test_reports_how_many_sessions_were_ended(self):
        for _ in range(3):
            open_session(self.user)
        open_session(self.other)

        self.assertEqual(delete_sessions_for_user(self.user), 3)

    def test_reports_zero_when_the_user_has_no_sessions(self):
        open_session(self.other)

        self.assertEqual(delete_sessions_for_user(self.user), 0)

    def test_other_users_stay_signed_in(self):
        open_session(self.user)
        other_key = open_session(self.other)

        delete_sessions_for_user(self.user)

        self.assertEqual(signed_in_as(other_key), str(self.other.pk))

    def test_anonymous_sessions_are_left_alone(self):
        open_session(self.user)
        anonymous_key = open_session(None, basket="kept")

        delete_sessions_for_user(self.user)

        self.assertEqual(store_class()(anonymous_key).get("basket"), "kept")

    def test_a_user_whose_id_is_a_prefix_of_anothers_is_not_confused(self):
        # ids are compared as whole values: user 1 is not user 11
        key = open_session(None, _auth_user_id=f"{self.user.pk}1")

        delete_sessions_for_user(self.user)

        self.assertEqual(signed_in_as(key), f"{self.user.pk}1")

    def test_unreadable_session_rows_do_not_stop_the_sweep(self):
        Session.objects.create(
            session_key="0" * 32,
            session_data="not a signed session",
            expire_date=timezone.now() + datetime.timedelta(days=1),
        )
        key = open_session(self.user)

        delete_sessions_for_user(self.user)

        self.assertIsNone(signed_in_as(key))

    def test_sessions_spread_across_many_rows_are_all_found(self):
        # far more rows than could sensibly be handled in one go, with the
        # user's own sessions scattered among them
        keys = []
        for index in range(1500):
            if index % 500 == 0:
                keys.append(open_session(self.user))
            else:
                open_session(self.other)

        rows_before = Session.objects.count()

        ended = delete_sessions_for_user(self.user)

        self.assertEqual(ended, 3)
        self.assertEqual([signed_in_as(key) for key in keys], [None] * 3)
        self.assertEqual(Session.objects.count(), rows_before - 3)


@CACHED_DB
class DeleteSessionsForUserMemoryTests(TestCase):
    """
    The session table holds every visitor's session and only ever grows
    until it is purged. Ending one user's sessions must not need memory in
    proportion to the whole table.
    """

    SESSIONS = 2000
    PAYLOAD_BYTES = 10_000

    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        store = store_class()()
        expires = timezone.now() + datetime.timedelta(days=1)
        rows = [
            Session(
                session_key=secrets.token_hex(16),
                # random text, so compression cannot shrink it
                session_data=store.encode(
                    {"padding": secrets.token_hex(self.PAYLOAD_BYTES // 2)}
                ),
                expire_date=expires,
            )
            for _ in range(self.SESSIONS)
        ]
        Session.objects.bulk_create(rows)
        self.table_bytes = sum(len(row.session_data) for row in rows)
        del rows
        self.key = open_session(self.user)

    def test_peak_memory_is_well_below_the_size_of_the_table(self):
        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            before, _ = tracemalloc.get_traced_memory()
            ended = delete_sessions_for_user(self.user)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        self.assertEqual(ended, 1)
        self.assertLess(peak - before, self.table_bytes / 2)


@CACHED_DB
class ExpiredSessionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver")

    def test_live_sessions_are_ended_when_expired_ones_exist_too(self):
        store = store_class()()
        Session.objects.create(
            session_key="e" * 32,
            session_data=store.encode({"_auth_user_id": str(self.user.pk)}),
            expire_date=timezone.now() - datetime.timedelta(days=30),
        )
        key = open_session(self.user)

        self.assertEqual(delete_sessions_for_user(self.user), 1)
        self.assertIsNone(signed_in_as(key))
