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
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import Client
from django.test import TestCase
from django.test import override_settings
from django.utils import timezone

from knowledge_commons_profiles.cilogon.models import UserSession
from knowledge_commons_profiles.cilogon.user_sessions import (
    backfill_user_sessions,
)
from knowledge_commons_profiles.cilogon.user_sessions import (
    delete_sessions_for_user,
)
from knowledge_commons_profiles.cilogon.user_sessions import prune_user_sessions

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


def sign_in(user: User) -> str:
    """Sign in on a new device, as the site does; return the session key."""
    client = Client()
    client.force_login(user)
    return client.session.session_key


def recorded_keys(user: User) -> set[str]:
    return set(
        UserSession.objects.filter(user=user).values_list(
            "session_key", flat=True
        )
    )


def is_recorded(session_key: str) -> bool:
    return UserSession.objects.filter(session_key=session_key).exists()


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


@CACHED_DB
class RecordingAtSignInTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        self.other = User.objects.create_user(username="stayer")

    def test_signing_in_records_the_session_against_the_user(self):
        key = sign_in(self.user)

        self.assertEqual(recorded_keys(self.user), {key})

    def test_each_device_is_recorded(self):
        keys = {sign_in(self.user), sign_in(self.user)}

        self.assertEqual(len(keys), 2)
        self.assertEqual(recorded_keys(self.user), keys)

    def test_the_session_is_not_recorded_against_anyone_else(self):
        sign_in(self.user)

        self.assertEqual(recorded_keys(self.other), set())

    def test_switching_user_in_one_browser_records_the_new_session(self):
        client = Client()
        client.force_login(self.user)
        client.force_login(self.other)
        key = client.session.session_key

        self.assertIn(key, recorded_keys(self.other))
        self.assertNotIn(key, recorded_keys(self.user))

    def test_signing_in_twice_on_one_session_keeps_a_single_record(self):
        client = Client()
        client.force_login(self.user)
        client.force_login(self.user)

        self.assertEqual(
            recorded_keys(self.user), {client.session.session_key}
        )

    def test_a_recorded_session_really_is_the_one_that_signs_them_in(self):
        key = sign_in(self.user)

        self.assertEqual(signed_in_as(key), str(self.user.pk))


@CACHED_DB
@override_settings(SESSION_SCAN_ON_LOGOUT=False)
class LogoutFromTheRecordTests(TestCase):
    """Ending a user's sessions using only the record made at sign-in."""

    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        self.other = User.objects.create_user(username="stayer")

    def test_recorded_sessions_stop_signing_the_user_in(self):
        keys = [sign_in(self.user) for _ in range(3)]

        delete_sessions_for_user(self.user)

        self.assertEqual([signed_in_as(key) for key in keys], [None] * 3)

    def test_recorded_session_rows_are_removed(self):
        keys = [sign_in(self.user) for _ in range(3)]

        delete_sessions_for_user(self.user)

        self.assertFalse(Session.objects.filter(session_key__in=keys).exists())

    def test_reports_how_many_sessions_were_ended(self):
        for _ in range(3):
            sign_in(self.user)
        sign_in(self.other)

        self.assertEqual(delete_sessions_for_user(self.user), 3)

    def test_the_users_records_are_cleared(self):
        sign_in(self.user)
        sign_in(self.user)

        delete_sessions_for_user(self.user)

        self.assertEqual(recorded_keys(self.user), set())

    def test_other_users_stay_signed_in_and_on_record(self):
        sign_in(self.user)
        other_key = sign_in(self.other)

        delete_sessions_for_user(self.user)

        self.assertEqual(signed_in_as(other_key), str(self.other.pk))
        self.assertEqual(recorded_keys(self.other), {other_key})

    def test_a_record_of_a_session_that_has_gone_is_not_counted(self):
        UserSession.objects.create(user=self.user, session_key="g" * 32)
        sign_in(self.user)

        self.assertEqual(delete_sessions_for_user(self.user), 1)
        self.assertEqual(recorded_keys(self.user), set())

    def test_the_user_can_sign_in_again_afterwards(self):
        sign_in(self.user)
        delete_sessions_for_user(self.user)

        key = sign_in(self.user)

        self.assertEqual(signed_in_as(key), str(self.user.pk))
        self.assertEqual(recorded_keys(self.user), {key})

    def test_sessions_never_recorded_are_not_looked_for(self):
        # with the table scan switched off, only the record is consulted
        unrecorded = open_session(self.user)

        delete_sessions_for_user(self.user)

        self.assertEqual(signed_in_as(unrecorded), str(self.user.pk))


@CACHED_DB
class LogoutDuringTheTransitionTests(TestCase):
    """
    Until older sessions have been backfilled, the session table is still
    read as well, so none are missed.
    """

    def setUp(self):
        self.user = User.objects.create_user(username="leaver")

    def test_table_scan_is_on_unless_switched_off(self):
        self.assertTrue(settings.SESSION_SCAN_ON_LOGOUT)

    def test_recorded_and_unrecorded_sessions_are_both_ended(self):
        recorded = sign_in(self.user)
        unrecorded = open_session(self.user)

        ended = delete_sessions_for_user(self.user)

        self.assertEqual(ended, 2)
        self.assertIsNone(signed_in_as(recorded))
        self.assertIsNone(signed_in_as(unrecorded))
        self.assertEqual(recorded_keys(self.user), set())


@CACHED_DB
class BackfillTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        self.other = User.objects.create_user(username="stayer")

    def test_live_signed_in_sessions_are_recorded(self):
        mine = {open_session(self.user), open_session(self.user)}
        theirs = {open_session(self.other)}

        backfill_user_sessions()

        self.assertEqual(recorded_keys(self.user), mine)
        self.assertEqual(recorded_keys(self.other), theirs)

    def test_reports_how_many_sessions_are_now_on_record(self):
        already = backfill_user_sessions()
        open_session(self.user)
        open_session(self.other)
        open_session(None, basket="anonymous")

        self.assertEqual(backfill_user_sessions(), already + 2)

    def test_anonymous_sessions_are_not_recorded(self):
        key = open_session(None, basket="anonymous")

        backfill_user_sessions()

        self.assertFalse(is_recorded(key))

    def test_expired_sessions_are_not_recorded(self):
        Session.objects.create(
            session_key="e" * 32,
            session_data=store_class()().encode(
                {"_auth_user_id": str(self.user.pk)}
            ),
            expire_date=timezone.now() - datetime.timedelta(days=1),
        )

        backfill_user_sessions()

        self.assertFalse(is_recorded("e" * 32))

    def test_unreadable_sessions_are_skipped(self):
        Session.objects.create(
            session_key="0" * 32,
            session_data="not a signed session",
            expire_date=timezone.now() + datetime.timedelta(days=1),
        )
        key = open_session(self.user)

        backfill_user_sessions()

        self.assertEqual(recorded_keys(self.user), {key})

    def test_sessions_of_users_who_no_longer_exist_are_skipped(self):
        gone = User.objects.create_user(username="gone")
        orphaned = open_session(gone)
        gone.delete()
        nonsense = open_session(None, _auth_user_id="not-a-number")
        key = open_session(self.user)

        backfill_user_sessions()

        self.assertFalse(is_recorded(orphaned))
        self.assertFalse(is_recorded(nonsense))
        self.assertTrue(is_recorded(key))

    def test_running_it_again_changes_nothing(self):
        open_session(self.user)
        sign_in(self.other)
        first = backfill_user_sessions()
        before = set(UserSession.objects.values_list("user", "session_key"))

        again = backfill_user_sessions()

        self.assertEqual(
            set(UserSession.objects.values_list("user", "session_key")),
            before,
        )
        self.assertEqual(again, first)

    def test_many_sessions_are_all_recorded(self):
        keys = {open_session(self.user) for _ in range(1200)}

        backfill_user_sessions()

        self.assertEqual(recorded_keys(self.user), keys)

    @override_settings(SESSION_SCAN_ON_LOGOUT=False)
    def test_backfilled_sessions_are_ended_without_scanning_the_table(self):
        key = open_session(self.user)
        backfill_user_sessions()

        delete_sessions_for_user(self.user)

        self.assertIsNone(signed_in_as(key))

    def test_the_management_command_records_sessions(self):
        key = open_session(self.user)

        call_command("backfill_user_sessions", verbosity=0)

        self.assertEqual(recorded_keys(self.user), {key})


@CACHED_DB
class PruneTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="leaver")

    def test_records_of_sessions_that_have_gone_are_removed(self):
        live = sign_in(self.user)
        gone = sign_in(self.user)
        store_class()(gone).delete()

        prune_user_sessions()

        self.assertEqual(recorded_keys(self.user), {live})

    def test_records_of_expired_sessions_are_removed(self):
        live = sign_in(self.user)
        expired = sign_in(self.user)
        Session.objects.filter(session_key=expired).update(
            expire_date=timezone.now() - datetime.timedelta(days=1)
        )

        prune_user_sessions()

        self.assertEqual(recorded_keys(self.user), {live})

    def test_reports_how_many_records_were_removed(self):
        prune_user_sessions()
        sign_in(self.user)
        UserSession.objects.create(user=self.user, session_key="g" * 32)
        UserSession.objects.create(user=self.user, session_key="h" * 32)

        self.assertEqual(prune_user_sessions(), 2)

    def test_live_sessions_stay_signed_in(self):
        key = sign_in(self.user)

        prune_user_sessions()

        self.assertEqual(signed_in_as(key), str(self.user.pk))

    @override_settings(SESSION_ENGINE="django.contrib.sessions.backends.cache")
    def test_refuses_when_sessions_are_not_kept_in_the_database(self):
        # with no session rows to compare against, every record would look
        # stale and be wiped
        UserSession.objects.create(user=self.user, session_key="g" * 32)

        with self.assertRaises(ImproperlyConfigured):
            prune_user_sessions()

        self.assertTrue(is_recorded("g" * 32))

    def test_the_management_command_prunes(self):
        UserSession.objects.create(user=self.user, session_key="g" * 32)

        call_command("prune_user_sessions", verbosity=0)

        self.assertFalse(is_recorded("g" * 32))

    @override_settings(SESSION_ENGINE="django.contrib.sessions.backends.cache")
    def test_the_management_command_reports_the_refusal_cleanly(self):
        with self.assertRaises(CommandError):
            call_command("prune_user_sessions", verbosity=0)


@CACHED_DB
class BeforeTheMigrationTests(TestCase):
    """
    Production applies migrations separately from deploying code, so this
    code can find itself running before its table exists. People must still
    be able to sign in and be logged out.
    """

    def setUp(self):
        self.user = User.objects.create_user(username="leaver")
        with connection.schema_editor() as editor:
            editor.delete_model(UserSession)

    def test_signing_in_still_works(self):
        key = sign_in(self.user)

        self.assertEqual(signed_in_as(key), str(self.user.pk))

    def test_logout_still_ends_the_users_sessions(self):
        key = sign_in(self.user)

        ended = delete_sessions_for_user(self.user)

        self.assertEqual(ended, 1)
        self.assertIsNone(signed_in_as(key))

    @override_settings(SESSION_SCAN_ON_LOGOUT=False)
    def test_logout_reads_the_session_table_when_it_has_no_record_to_use(self):
        key = sign_in(self.user)

        delete_sessions_for_user(self.user)

        self.assertIsNone(signed_in_as(key))
