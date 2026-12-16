"""
Tests for completing a pending verification by hand from the admin, for the
cases where the verification email never reaches the person.

Everything external (webhooks, Mailchimp, the membership sync and outgoing
mail) is mocked, so these only exercise what ends up in the database and
what the admin shows.
"""

import datetime
from importlib import import_module
from unittest.mock import patch

from django.apps import apps as django_apps
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.auth.models import Permission
from django.contrib.auth.models import User
from django.db import connection
from django.test import RequestFactory
from django.test import override_settings
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.tests.test_base import CILogonTestBase
from knowledge_commons_profiles.cilogon.views import (
    associate_with_existing_profile,
)
from knowledge_commons_profiles.cilogon.views import complete_verification
from knowledge_commons_profiles.cilogon.views import send_new_email_verify
from knowledge_commons_profiles.cilogon.views import (
    send_registration_verification_email,
)
from knowledge_commons_profiles.newprofile.models import Profile

VIEWS = "knowledge_commons_profiles.cilogon.views"
Flow = EmailVerification.Flow


class VerificationTestBase(CILogonTestBase):
    """A pending person, with every outward-facing side effect mocked."""

    def setUp(self):
        super().setUp()
        for target in (
            f"{VIEWS}.send_association_message",
            f"{VIEWS}.hcommons_add_new_user_to_mailchimp",
            f"{VIEWS}.ExternalSync.sync",
            f"{VIEWS}.send_knowledge_commons_email",
        ):
            patcher = patch(target)
            patcher.start()
            self.addCleanup(patcher.stop)

        self.profile = Profile.objects.create(
            username="newperson",
            email="new@example.com",
            name="New Person",
            emails=[],
        )
        User.objects.create(username="newperson", email="new@example.com")

    def pending(self, **kwargs):
        defaults = {
            "profile": self.profile,
            "sub": "http://cilogon.org/serverA/users/1",
            "secret_uuid": f"uuid-{EmailVerification.objects.count()}",
            "idp_name": "Test University",
            "flow": Flow.REGISTRATION,
        }
        defaults.update(kwargs)
        return EmailVerification.objects.create(**defaults)


class PendingRowFlowTests(VerificationTestBase):
    """Each kind of pending request records which kind it is."""

    def setUp(self):
        super().setUp()
        self.request = RequestFactory().get("/")

    def test_registration_is_recorded_as_a_registration(self):
        send_registration_verification_email(
            email="new@example.com",
            profile=self.profile,
            cilogon_sub="http://cilogon.org/serverA/users/1",
            request=self.request,
            idp_name="Test University",
        )

        self.assertEqual(
            EmailVerification.objects.get().flow, Flow.REGISTRATION
        )

    def test_linking_a_login_is_recorded_as_a_login_link(self):
        associate_with_existing_profile(
            "new@example.com",
            self.profile,
            self.request,
            {"sub": "http://cilogon.org/serverA/users/1", "idp_name": "Uni"},
        )

        self.assertEqual(EmailVerification.objects.get().flow, Flow.LOGIN_LINK)

    def test_adding_an_email_is_recorded_as_a_new_email(self):
        send_new_email_verify("second@example.com", self.profile, self.request)

        self.assertEqual(EmailVerification.objects.get().flow, Flow.NEW_EMAIL)


class CodeFromBeforeTheFlowColumnTests(VerificationTestBase):
    """
    While a release rolls out, processes still running the previous code
    share the database with the new schema. They know nothing of the flow
    column, so they leave it out of their inserts altogether.
    """

    def insert_without_flow(self):
        table = EmailVerification._meta.db_table
        with connection.cursor() as cursor:
            cursor.execute(
                f"INSERT INTO {table} "  # noqa: S608
                "(sub, secret_uuid, profile_id, idp_name, created_at) "
                "VALUES (%s, %s, %s, %s, now())",
                [
                    "http://cilogon.org/serverE/users/1",
                    "old-code-uuid",
                    self.profile.pk,
                    "ORCID",
                ],
            )
        return EmailVerification.objects.get(secret_uuid="old-code-uuid")

    def test_a_row_saved_without_a_flow_is_accepted(self):
        verification = self.insert_without_flow()

        self.assertEqual(verification.profile, self.profile)

    def test_a_row_saved_without_a_flow_is_treated_with_caution(self):
        verification = self.insert_without_flow()

        self.assertEqual(verification.flow, Flow.LOGIN_LINK)


class ExistingRowsMigrationTests(VerificationTestBase):
    """Rows created before the flow was recorded are sorted into kinds."""

    def migrate(self):
        migration = import_module(
            "knowledge_commons_profiles.cilogon.migrations."
            "0017_emailverification_flow"
        )
        migration.mark_pending_new_emails(django_apps, None)

    def test_a_pending_email_address_becomes_a_new_email(self):
        verification = self.pending(
            flow=Flow.LOGIN_LINK, sub="second@example.com", idp_name=None
        )

        self.migrate()

        verification.refresh_from_db()
        self.assertEqual(verification.flow, Flow.NEW_EMAIL)

    def test_a_pending_login_is_left_as_a_login_link(self):
        verification = self.pending(flow=Flow.LOGIN_LINK)

        self.migrate()

        verification.refresh_from_db()
        self.assertEqual(verification.flow, Flow.LOGIN_LINK)


class CompleteVerificationTests(VerificationTestBase):
    """Completing a pending request leaves things as the link would have."""

    def test_registration_gains_a_working_login(self):
        verification = self.pending()

        complete_verification(verification)

        association = SubAssociation.objects.get(profile=self.profile)
        self.assertEqual(association.sub, "http://cilogon.org/serverA/users/1")
        self.assertEqual(association.idp_name, "Test University")

    def test_registration_is_no_longer_pending(self):
        verification = self.pending()

        complete_verification(verification)

        self.assertFalse(EmailVerification.objects.exists())

    def test_returns_the_profile_that_was_verified(self):
        verification = self.pending()

        self.assertEqual(complete_verification(verification), self.profile)

    def test_login_link_adds_a_second_login_to_the_account(self):
        SubAssociation.objects.create(
            sub="http://cilogon.org/serverA/users/existing",
            profile=self.profile,
        )
        verification = self.pending(
            flow=Flow.LOGIN_LINK, sub="http://cilogon.org/serverA/users/2"
        )

        complete_verification(verification)

        self.assertEqual(
            set(
                SubAssociation.objects.filter(
                    profile=self.profile
                ).values_list("sub", flat=True)
            ),
            {
                "http://cilogon.org/serverA/users/existing",
                "http://cilogon.org/serverA/users/2",
            },
        )

    def test_new_email_is_added_to_the_profile(self):
        verification = self.pending(
            flow=Flow.NEW_EMAIL, sub="Second@Example.com", idp_name=None
        )

        complete_verification(verification)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.emails, ["second@example.com"])

    def test_new_email_does_not_become_a_login(self):
        verification = self.pending(
            flow=Flow.NEW_EMAIL, sub="second@example.com", idp_name=None
        )

        complete_verification(verification)

        self.assertFalse(SubAssociation.objects.exists())
        self.assertFalse(EmailVerification.objects.exists())

    def test_new_email_already_on_the_profile_is_not_duplicated(self):
        self.profile.emails = ["second@example.com"]
        self.profile.save()
        verification = self.pending(
            flow=Flow.NEW_EMAIL, sub="second@example.com", idp_name=None
        )

        complete_verification(verification)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.emails, ["second@example.com"])


class VerifyFromAdminTests(VerificationTestBase):
    """An admin ticks pending rows, confirms, and they are verified."""

    def setUp(self):
        super().setUp()
        self.url = reverse("admin:cilogon_emailverification_changelist")
        self.admin = User.objects.create_superuser(
            username="zzadmin", email="zzadmin@example.com", password="pw"
        )
        self.client.force_login(self.admin)

    def choose(self, *verifications, confirm=False):
        data = {
            "action": "verify_selected",
            ACTION_CHECKBOX_NAME: [str(v.pk) for v in verifications],
        }
        if confirm:
            data["confirm"] = "yes"
        return self.client.post(self.url, data)

    def test_pending_rows_are_listed(self):
        self.pending()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "newperson")

    def test_choosing_the_action_asks_for_confirmation_first(self):
        verification = self.pending()

        response = self.choose(verification)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            EmailVerification.objects.filter(pk=verification.pk).exists()
        )
        self.assertFalse(SubAssociation.objects.exists())

    def test_confirmation_lists_what_was_selected(self):
        verification = self.pending()

        response = self.choose(verification)

        self.assertEqual(
            list(response.context["verifications"]), [verification]
        )

    def test_confirming_verifies_a_registration(self):
        verification = self.pending()

        response = self.choose(verification, confirm=True)

        self.assertRedirects(response, self.url)
        self.assertTrue(
            SubAssociation.objects.filter(
                profile=self.profile,
                sub="http://cilogon.org/serverA/users/1",
            ).exists()
        )
        self.assertFalse(EmailVerification.objects.exists())

    def test_confirming_adds_a_secondary_email(self):
        verification = self.pending(
            flow=Flow.NEW_EMAIL, sub="second@example.com", idp_name=None
        )

        self.choose(verification, confirm=True)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.emails, ["second@example.com"])

    def test_several_people_can_be_verified_at_once(self):
        other = Profile.objects.create(
            username="otherperson", email="other@example.com", name="Other"
        )
        first = self.pending()
        second = self.pending(
            profile=other, sub="http://cilogon.org/serverA/users/2"
        )

        self.choose(first, second, confirm=True)

        self.assertEqual(SubAssociation.objects.count(), 2)
        self.assertFalse(EmailVerification.objects.exists())

    @override_settings(VERIFICATION_LIMIT_HOURS=48)
    def test_an_expired_row_can_still_be_verified(self):
        verification = self.pending()
        EmailVerification.objects.filter(pk=verification.pk).update(
            created_at=datetime.datetime.now(tz=datetime.UTC)
            - datetime.timedelta(hours=72)
        )

        self.choose(verification, confirm=True)

        self.assertTrue(
            SubAssociation.objects.filter(profile=self.profile).exists()
        )

    def test_login_links_are_flagged_as_needing_care(self):
        verification = self.pending(flow=Flow.LOGIN_LINK)

        response = self.choose(verification)

        self.assertTrue(response.context["has_login_link"])

    def test_registrations_are_not_flagged_as_needing_care(self):
        verification = self.pending()

        response = self.choose(verification)

        self.assertFalse(response.context["has_login_link"])

    def test_a_login_already_in_use_is_left_pending(self):
        other = Profile.objects.create(
            username="otherperson", email="other@example.com", name="Other"
        )
        SubAssociation.objects.create(
            sub="http://cilogon.org/serverA/users/1", profile=other
        )
        verification = self.pending()

        response = self.choose(verification, confirm=True)

        self.assertRedirects(response, self.url)
        self.assertTrue(
            EmailVerification.objects.filter(pk=verification.pk).exists()
        )
        self.assertFalse(
            SubAssociation.objects.filter(profile=self.profile).exists()
        )

    def test_a_failure_does_not_stop_the_others(self):
        other = Profile.objects.create(
            username="otherperson", email="other@example.com", name="Other"
        )
        SubAssociation.objects.create(
            sub="http://cilogon.org/serverA/users/1", profile=other
        )
        blocked = self.pending()
        fine = self.pending(
            flow=Flow.NEW_EMAIL, sub="second@example.com", idp_name=None
        )

        self.choose(blocked, fine, confirm=True)

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.emails, ["second@example.com"])

    def test_staff_who_can_only_view_cannot_verify(self):
        viewer = User.objects.create_user(
            username="zzviewer", password="pw", is_staff=True
        )
        viewer.user_permissions.add(
            Permission.objects.get(codename="view_emailverification")
        )
        self.client.force_login(viewer)
        verification = self.pending()

        self.choose(verification, confirm=True)

        self.assertTrue(
            EmailVerification.objects.filter(pk=verification.pk).exists()
        )
        self.assertFalse(SubAssociation.objects.exists())

    def test_people_who_are_not_staff_cannot_verify(self):
        self.client.force_login(User.objects.get(username="newperson"))
        verification = self.pending()

        self.choose(verification, confirm=True)

        self.assertTrue(
            EmailVerification.objects.filter(pk=verification.pk).exists()
        )
        self.assertFalse(SubAssociation.objects.exists())
