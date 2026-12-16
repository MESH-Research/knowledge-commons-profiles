"""
Tests for activation links whose login is already linked to an account.

That happens when somebody asks for the email twice and uses both links,
or confirms the same link twice in quick succession. It is only harmless
when the login is linked to the very account the link was issued for.
"""

from django.contrib.auth.models import User
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.tests.test_admin_verification import (
    VerificationTestBase,
)
from knowledge_commons_profiles.cilogon.views import LoginLinkedElsewhereError
from knowledge_commons_profiles.cilogon.views import complete_activation
from knowledge_commons_profiles.newprofile.models import Profile

Flow = EmailVerification.Flow
SUB = "http://cilogon.org/serverA/users/1"
USER_ID_KEY = "_auth_user_id"


class AlreadyLinkedTestBase(VerificationTestBase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.get(username="newperson")
        self.other = Profile.objects.create(
            username="otherperson",
            email="other@example.com",
            name="Other Person",
            emails=[],
        )
        self.other_user = User.objects.create(
            username="otherperson", email="other@example.com"
        )

    def link(self, profile, sub=SUB):
        return SubAssociation.objects.create(sub=sub, profile=profile)

    def is_pending(self, verification):
        return EmailVerification.objects.filter(pk=verification.pk).exists()

    def owner_of(self, sub=SUB):
        return SubAssociation.objects.get(sub=sub).profile


class LinkedToTheSameAccountTests(AlreadyLinkedTestBase):
    """The link has, in effect, already been used: nothing is left to do."""

    def test_completes_without_error(self):
        self.link(self.profile)
        verification = self.pending()

        self.assertEqual(complete_activation(verification), self.profile)

    def test_is_no_longer_pending(self):
        self.link(self.profile)
        verification = self.pending()

        complete_activation(verification)

        self.assertFalse(self.is_pending(verification))

    def test_login_stays_linked_to_the_account_once(self):
        self.link(self.profile)

        complete_activation(self.pending())

        self.assertEqual(self.owner_of(), self.profile)
        self.assertEqual(SubAssociation.objects.filter(sub=SUB).count(), 1)


class LinkedToADifferentAccountTests(AlreadyLinkedTestBase):
    """Never treated as done: the login belongs to somebody else."""

    def test_is_refused(self):
        self.link(self.other)

        with self.assertRaises(LoginLinkedElsewhereError):
            complete_activation(self.pending())

    def test_login_stays_with_the_account_it_was_linked_to(self):
        self.link(self.other)

        with self.assertRaises(LoginLinkedElsewhereError):
            complete_activation(self.pending())

        self.assertEqual(self.owner_of(), self.other)
        self.assertFalse(
            SubAssociation.objects.filter(profile=self.profile).exists()
        )

    def test_is_left_pending(self):
        self.link(self.other)
        verification = self.pending()

        with self.assertRaises(LoginLinkedElsewhereError):
            complete_activation(verification)

        self.assertTrue(self.is_pending(verification))

    def test_a_login_linked_to_no_account_is_refused(self):
        self.link(None)

        with self.assertRaises(LoginLinkedElsewhereError):
            complete_activation(self.pending())

    def test_same_name_and_email_is_not_the_same_account(self):
        # only the account itself counts, not details that look alike
        lookalike = Profile.objects.create(
            username="newperson2",
            email=self.profile.email,
            name=self.profile.name,
            emails=[],
        )
        self.link(lookalike)

        with self.assertRaises(LoginLinkedElsewhereError):
            complete_activation(self.pending())


class OtherPendingLinksTests(AlreadyLinkedTestBase):
    """Once a login is linked, spare links for the same thing are spent."""

    def test_a_second_link_for_the_same_login_is_spent(self):
        first = self.pending()
        second = self.pending()

        complete_activation(first)

        self.assertFalse(self.is_pending(second))

    def test_a_second_link_is_spent_when_already_linked(self):
        self.link(self.profile)
        first = self.pending()
        second = self.pending()

        complete_activation(first)

        self.assertFalse(self.is_pending(second))

    def test_a_link_for_a_different_login_is_kept(self):
        first = self.pending()
        different = self.pending(sub="http://cilogon.org/serverA/users/2")

        complete_activation(first)

        self.assertTrue(self.is_pending(different))

    def test_a_link_to_a_different_account_is_kept(self):
        first = self.pending()
        elsewhere = self.pending(profile=self.other)

        complete_activation(first)

        self.assertTrue(self.is_pending(elsewhere))

    def test_a_pending_email_address_is_kept(self):
        first = self.pending()
        new_email = self.pending(flow=Flow.NEW_EMAIL, idp_name=None)

        complete_activation(first)

        self.assertTrue(self.is_pending(new_email))


class ActivationLinkTests(AlreadyLinkedTestBase):
    """What the person sees when they confirm the emailed link."""

    def setUp(self):
        super().setUp()
        # the browser that asked: signed in at CILogon with this login
        session = self.client.session
        session["oidc_userinfo"] = {"sub": SUB}
        session.save()

    def confirm(self, verification):
        return self.client.post(
            reverse("activate", args=[verification.secret_uuid])
        )

    def signed_in_as(self):
        return self.client.session.get(USER_ID_KEY)

    def test_same_account_is_taken_to_their_profile(self):
        self.link(self.profile)

        response = self.confirm(self.pending())

        self.assertRedirects(
            response, reverse("my_profile"), fetch_redirect_response=False
        )

    def test_same_account_is_signed_in(self):
        self.link(self.profile)

        self.confirm(self.pending())

        self.assertEqual(self.signed_in_as(), str(self.user.pk))

    def test_different_account_is_told_so(self):
        self.link(self.other)

        response = self.confirm(self.pending())

        self.assertEqual(response.status_code, 409)
        self.assertTemplateUsed(response, "cilogon/verification_conflict.html")

    def test_different_account_is_not_signed_in(self):
        self.link(self.other)

        self.confirm(self.pending())

        self.assertIsNone(self.signed_in_as())

    def test_second_emailed_link_no_longer_works(self):
        first = self.pending()
        second = self.pending()
        self.confirm(first)
        self.client.logout()

        response = self.confirm(second)

        self.assertEqual(response.status_code, 410)
        self.assertIsNone(self.signed_in_as())


class VerifyAlreadyLinkedFromAdminTests(AlreadyLinkedTestBase):
    """An admin verifies a row whose login is already linked."""

    def setUp(self):
        super().setUp()
        self.url = reverse("admin:cilogon_emailverification_changelist")
        self.client.force_login(
            User.objects.create_superuser(
                username="zzadmin", email="zzadmin@example.com", password="pw"
            )
        )

    def verify(self, verification):
        return self.client.post(
            self.url,
            {
                "action": "verify_selected",
                "_selected_action": [str(verification.pk)],
                "confirm": "yes",
            },
        )

    def test_same_account_is_cleared_from_the_list(self):
        self.link(self.profile)
        verification = self.pending()

        self.verify(verification)

        self.assertFalse(self.is_pending(verification))

    def test_different_account_is_left_pending(self):
        self.link(self.other)
        verification = self.pending()

        response = self.verify(verification)

        self.assertRedirects(response, self.url)
        self.assertTrue(self.is_pending(verification))
        self.assertEqual(self.owner_of(), self.other)
