"""
Tests for the name a build reports itself to Sentry under.
"""

import io
import os
import subprocess
import sys
from contextlib import redirect_stderr
from contextlib import redirect_stdout

from django.test import SimpleTestCase

from knowledge_commons_profiles.__version__ import VERSION
from knowledge_commons_profiles.sentry_release import main
from knowledge_commons_profiles.sentry_release import sentry_release

SHA = "ccdc4a0ba70be36dea77fe90d5faa942b60e70d7"


class SentryReleaseNameTests(SimpleTestCase):
    """A build is named by its version and the commit it was built from."""

    def test_names_the_release_by_version_and_short_sha(self):
        self.assertEqual(
            sentry_release(SHA, version="4.73.1"),
            "kc-profiles@4.73.1+ccdc4a0",
        )

    def test_uses_the_current_version_of_the_project(self):
        self.assertEqual(sentry_release(SHA), f"kc-profiles@{VERSION}+ccdc4a0")

    def test_builds_of_one_version_from_different_commits_differ(self):
        self.assertNotEqual(
            sentry_release(SHA, version="4.73.1"),
            sentry_release(
                "8fcd89480176977044c90db43f37e221c3e0e8ff", version="4.73.1"
            ),
        )

    def test_a_build_of_unknown_origin_has_no_release(self):
        for unknown in ("unknown", "", None):
            with self.subTest(git_sha=unknown):
                self.assertIsNone(sentry_release(unknown))


class SentryReleaseCommandTests(SimpleTestCase):
    """CI asks for the name on the command line."""

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue()

    def test_prints_the_same_name_the_app_reports(self):
        code, out = self.run_main(SHA)

        self.assertEqual(code, 0)
        self.assertEqual(out, f"{sentry_release(SHA)}\n")

    def test_fails_without_a_commit(self):
        code, out = self.run_main()

        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")

    def test_fails_for_a_build_of_unknown_origin(self):
        code, out = self.run_main("unknown")

        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")


class SentryReleaseSettingTests(SimpleTestCase):
    """The settings hand the app the name for the commit baked into it."""

    def setting_for(self, git_sha):
        script = "import config.settings.base as b; print(b.SENTRY_RELEASE)"
        result = subprocess.run(  # noqa: S603
            [sys.executable, "-c", script],
            env={**os.environ, "GIT_SHA": git_sha},
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip().splitlines()[-1]

    def test_a_built_image_reports_its_release(self):
        self.assertEqual(self.setting_for(SHA), sentry_release(SHA))

    def test_a_build_of_unknown_origin_reports_none(self):
        self.assertEqual(self.setting_for("unknown"), "None")
