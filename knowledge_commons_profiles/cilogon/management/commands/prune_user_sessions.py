"""
Remove records of sessions that have ended or expired.

A record of who a session belongs to is written at sign-in and removed when
the user is logged out everywhere, but it is left behind when a session
simply expires. Leftover records are harmless; this keeps the table small.
Meant to be scheduled alongside Django's ``clearsessions``.

Usage::

    uv run ./manage.py prune_user_sessions
"""

from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand
from django.core.management.base import CommandError

from knowledge_commons_profiles.cilogon.user_sessions import prune_user_sessions


class Command(BaseCommand):
    help = "Remove records of sessions that have ended or expired."

    def handle(self, *args, **options):
        try:
            removed = prune_user_sessions()
        except ImproperlyConfigured as error:
            raise CommandError(str(error)) from error
        self.stdout.write(
            self.style.SUCCESS(f"{removed} stale session record(s) removed.")
        )
