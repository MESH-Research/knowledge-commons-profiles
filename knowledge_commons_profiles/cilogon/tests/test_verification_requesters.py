"""
Tests for the note of who the login provider says asked for a pending
verification, and for what an admin is shown before verifying by hand.

Anybody can ask to link their login to an account, so an admin approving
one by hand needs to see whose login it is and whether it plausibly
belongs to the account's owner.
"""

import datetime

from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.auth.models import User
from django.db import connection
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.models import VerificationRequester
from knowledge_commons_profiles.cilogon.requesters import (
    forget_requesters_before,
)
from knowledge_commons_profiles.cilogon.requesters import (
    provider_email_is_on_account,
)
from knowledge_commons_profiles.cilogon.requesters import record_requester
from knowledge_commons_profiles.cilogon.requesters import requester_of
from knowledge_commons_profiles.cilogon.tests.test_admin_verification import (
    VerificationTestBase,
)
from knowledge_commons_profiles.cilogon.views import (
    associate_with_existing_profile,
)
from knowledge_commons_profiles.cilogon.views import complete_verification
from knowledge_commons_profiles.cilogon.views import send_new_email_verify
from knowledge_commons_profiles.cilogon.views import (
    send_registration_verification_email,
)
from knowledge_commons_profiles.newprofile.models import Profile

Flow = EmailVerification.Flow
SUB = "http://cilogon.org/serverA/users/1"
# the two definite answers; the third is None, "nothing to compare"
MATCHES = True
DOES_NOT_MATCH = False
STRANGER = {
    "sub": SUB,
    "idp_name": "Test University",
    "name": "Sam Stranger",
    "email": "sam@elsewhere.example",
}


class RequesterTestBase(VerificationTestBase):
    def setUp(self):
        super().setUp()
        self.request = RequestFactory().get("/")

    def ask_to_link(self, userinfo=None):
        associate_with_existing_profile(
            self.profile.email, self.profile, self.request, userinfo or STRANGER
        )
        return EmailVerification.objects.latest("pk")

    def owner_userinfo(self):
        return {**STRANGER, "name": "New Person", "email": "New@Example.com"}


class RecordingTests(RequesterTestBase):
    def test_link_request_notes_the_providers_email(self):
        self.assertEqual(
            requester_of(self.ask_to_link()).email, "sam@elsewhere.example"
        )

    def test_link_request_notes_the_providers_name(self):
        self.assertEqual(requester_of(self.ask_to_link()).name, "Sam Stranger")

    def test_name_is_built_from_its_parts_when_that_is_all_there_is(self):
        verification = self.ask_to_link(
            {"sub": SUB, "given_name": "Sam", "family_name": "Stranger"}
        )

        self.assertEqual(requester_of(verification).name, "Sam Stranger")

    def test_registration_notes_who_registered(self):
        send_registration_verification_email(
            email=self.profile.email,
            profile=self.profile,
            cilogon_sub=SUB,
            request=self.request,
            idp_name="Test University",
            userinfo=STRANGER,
        )

        self.assertEqual(
            requester_of(EmailVerification.objects.get()).email,
            "sam@elsewhere.example",
        )

    def test_adding_an_email_has_no_login_to_note(self):
        send_new_email_verify("second@example.com", self.profile, self.request)

        self.assertIsNone(requester_of(EmailVerification.objects.get()))

    def test_a_request_with_nothing_from_the_provider_notes_nothing(self):
        verification = self.ask_to_link({"sub": SUB})

        self.assertIsNone(requester_of(verification))

    def test_recording_twice_keeps_the_latest(self):
        verification = self.ask_to_link()

        record_requester(verification, {**STRANGER, "email": "new@x.example"})

        self.assertEqual(requester_of(verification).email, "new@x.example")

    def test_very_long_values_do_not_stop_the_request(self):
        verification = self.ask_to_link({**STRANGER, "name": "N" * 2000})

        self.assertTrue(
            EmailVerification.objects.filter(pk=verification.pk).exists()
        )


class ForgettingTests(RequesterTestBase):
    def test_forgotten_once_the_request_is_completed(self):
        verification = self.ask_to_link()

        complete_verification(verification)

        self.assertFalse(VerificationRequester.objects.exists())

    def test_forgotten_along_with_spare_requests_for_the_same_thing(self):
        first = self.ask_to_link()
        self.ask_to_link()

        complete_verification(first)

        self.assertFalse(VerificationRequester.objects.exists())

    def test_old_notes_are_cleared_out(self):
        self.ask_to_link()

        forget_requesters_before(timezone.now() + datetime.timedelta(hours=1))

        self.assertFalse(VerificationRequester.objects.exists())

    def test_recent_notes_are_kept(self):
        verification = self.ask_to_link()

        forget_requesters_before(timezone.now() - datetime.timedelta(hours=1))

        self.assertIsNotNone(requester_of(verification))

    def test_expired_requests_take_their_notes_with_them(self):
        self.ask_to_link()
        long_ago = timezone.now() - datetime.timedelta(days=30)
        EmailVerification.objects.update(created_at=long_ago)
        VerificationRequester.objects.update(created_at=long_ago)

        EmailVerification.garbage_collect()

        self.assertFalse(VerificationRequester.objects.exists())


class MatchingTests(RequesterTestBase):
    """Is the provider's address one the account already holds?"""

    def matches(self, userinfo):
        return provider_email_is_on_account(
            requester_of(self.ask_to_link(userinfo)), self.profile
        )

    def test_the_accounts_own_address_matches_whatever_its_case(self):
        self.assertEqual(self.matches(self.owner_userinfo()), MATCHES)

    def test_a_secondary_address_matches(self):
        self.profile.emails = ["second@example.com"]
        self.profile.save()

        self.assertEqual(
            self.matches({**STRANGER, "email": "Second@Example.com"}), MATCHES
        )

    def test_an_address_the_account_does_not_hold_does_not_match(self):
        self.assertEqual(self.matches(STRANGER), DOES_NOT_MATCH)

    def test_no_note_means_nothing_to_compare(self):
        self.assertIsNone(provider_email_is_on_account(None, self.profile))

    def test_a_note_without_an_address_means_nothing_to_compare(self):
        self.assertIsNone(self.matches({"sub": SUB, "name": "Sam Stranger"}))

    def test_no_account_means_nothing_to_compare(self):
        requester = requester_of(self.ask_to_link())

        self.assertIsNone(provider_email_is_on_account(requester, None))


class AdminTestBase(RequesterTestBase):
    def setUp(self):
        super().setUp()
        self.url = reverse("admin:cilogon_emailverification_changelist")
        self.client.force_login(
            User.objects.create_superuser(
                username="zzadmin", email="zzadmin@example.com", password="pw"
            )
        )

    def confirmation_for(self, verification):
        return self.client.post(
            self.url,
            {
                "action": "verify_selected",
                ACTION_CHECKBOX_NAME: [str(verification.pk)],
            },
        )

    def shown(self, verification):
        """What the confirmation page works out for the one selected row."""
        return self.confirmation_for(verification).context["verifications"][0]


class AdminListTests(AdminTestBase):
    def test_shows_who_the_provider_says_asked(self):
        self.ask_to_link()

        response = self.client.get(self.url)

        self.assertContains(response, "sam@elsewhere.example")
        self.assertContains(response, "Sam Stranger")

    def test_a_matching_address_is_not_shown_as_a_pass(self):
        # A login can be set up to claim any address, so a match must never
        # look like a green light. Only a mismatch tells the admin anything.
        self.ask_to_link(self.owner_userinfo())

        response = self.client.get(self.url)

        self.assertNotContains(response, 'alt="True"')

    def test_lists_rows_that_have_no_note(self):
        self.pending()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "newperson")


class AdminConfirmationTests(AdminTestBase):
    def test_shows_who_the_provider_says_asked(self):
        response = self.confirmation_for(self.ask_to_link())

        self.assertContains(response, "sam@elsewhere.example")
        self.assertContains(response, "Sam Stranger")

    def test_flags_a_login_whose_address_is_not_on_the_account(self):
        self.assertEqual(
            self.shown(self.ask_to_link()).requester_matches, DOES_NOT_MATCH
        )

    def test_does_not_flag_a_login_whose_address_is_on_the_account(self):
        verification = self.ask_to_link(self.owner_userinfo())

        self.assertEqual(self.shown(verification).requester_matches, MATCHES)

    def test_says_when_there_is_nothing_to_compare(self):
        self.assertIsNone(self.shown(self.pending()).requester_matches)

    def test_warns_when_any_selected_login_does_not_match(self):
        response = self.confirmation_for(self.ask_to_link())

        self.assertTrue(response.context["has_mismatch"])

    def test_does_not_warn_when_the_login_matches(self):
        response = self.confirmation_for(
            self.ask_to_link(self.owner_userinfo())
        )

        self.assertFalse(response.context["has_mismatch"])

    def test_shows_every_address_the_account_holds(self):
        self.profile.emails = ["second@example.com"]
        self.profile.save()

        response = self.confirmation_for(self.ask_to_link())

        self.assertContains(response, "new@example.com")
        self.assertContains(response, "second@example.com")

    def test_shows_the_logins_the_account_already_has(self):
        SubAssociation.objects.create(
            sub="http://cilogon.org/serverA/users/existing",
            profile=self.profile,
            idp_name="Existing Provider",
        )

        response = self.confirmation_for(self.ask_to_link())

        self.assertContains(response, "Existing Provider")

    def test_flags_a_login_already_linked_to_a_different_account(self):
        other = Profile.objects.create(
            username="otherperson", email="other@example.com", name="Other"
        )
        SubAssociation.objects.create(sub=SUB, profile=other)

        self.assertTrue(self.shown(self.ask_to_link()).linked_elsewhere)

    def test_does_not_flag_a_login_that_is_not_linked_anywhere(self):
        self.assertFalse(self.shown(self.ask_to_link()).linked_elsewhere)


class BeforeTheMigrationTests(AdminTestBase):
    """
    Production applies migrations separately from deploying code, so this
    code can find itself running before its table exists. Nothing that
    people or admins do may fail because of that.
    """

    def setUp(self):
        super().setUp()
        with connection.schema_editor() as editor:
            editor.delete_model(VerificationRequester)

    def test_asking_to_link_a_login_still_works(self):
        verification = self.ask_to_link()

        self.assertEqual(verification.profile, self.profile)

    def test_there_is_simply_no_note(self):
        self.assertIsNone(requester_of(self.ask_to_link()))

    def test_completing_a_request_still_works(self):
        complete_verification(self.ask_to_link())

        self.assertTrue(SubAssociation.objects.filter(sub=SUB).exists())

    def test_clearing_out_expired_requests_still_works(self):
        self.ask_to_link()
        EmailVerification.objects.update(
            created_at=timezone.now() - datetime.timedelta(days=30)
        )

        EmailVerification.garbage_collect()

        self.assertFalse(EmailVerification.objects.exists())

    def test_the_admin_list_still_opens(self):
        self.ask_to_link()

        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_the_admin_confirmation_still_opens(self):
        response = self.confirmation_for(self.ask_to_link())

        self.assertEqual(response.status_code, 200)
