"""
Record which user each live signed-in session belongs to.

Sessions are recorded as people sign in, but those that began before that
was introduced have no record, and logout can only find them by reading the
whole session table. Run this once, after every server is running a release
that records sessions, then set ``SESSION_SCAN_ON_LOGOUT=False``.

Idempotent and safe to re-run.

Usage::

    uv run ./manage.py backfill_user_sessions
"""

from django.core.management.base import BaseCommand

from knowledge_commons_profiles.cilogon.user_sessions import (
    backfill_user_sessions,
)


class Command(BaseCommand):
    help = "Record which user each live signed-in session belongs to."

    def handle(self, *args, **options):
        recorded = backfill_user_sessions()
        self.stdout.write(
            self.style.SUCCESS(f"{recorded} signed-in session(s) on record.")
        )
