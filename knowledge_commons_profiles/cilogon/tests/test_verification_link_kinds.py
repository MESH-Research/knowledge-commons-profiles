"""
Tests that each emailed link only does the one thing it was issued for.

The three kinds of pending request share a table and look alike, but an
"add this email" link must never activate a login, an activation link must
never add an email, and an "add this email" link only works for the person
whose account asked for it.
"""

import datetime

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.tests.test_admin_verification import (
    VerificationTestBase,
)
from knowledge_commons_profiles.newprofile.models import Profile

Flow = EmailVerification.Flow
NEW_ADDRESS = "second@example.com"
USER_ID_KEY = "_auth_user_id"


class LinkKindTestBase(VerificationTestBase):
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

    def new_email_link(self, **kwargs):
        return self.pending(
            flow=Flow.NEW_EMAIL, sub=NEW_ADDRESS, idp_name=None, **kwargs
        )

    def expire(self, verification):
        EmailVerification.objects.filter(pk=verification.pk).update(
            created_at=timezone.now() - datetime.timedelta(days=30)
        )

    def is_pending(self, verification):
        return EmailVerification.objects.filter(pk=verification.pk).exists()

    def emails_of(self, profile):
        profile.refresh_from_db()
        return profile.emails

    def signed_in_as(self):
        return self.client.session.get(USER_ID_KEY)


class NewEmailLinkAtTheActivationAddressTests(LinkKindTestBase):
    """An "add this email" link is not an activation link."""

    def url(self, verification):
        return reverse("activate", args=[verification.secret_uuid])

    def test_is_not_offered_for_confirmation(self):
        response = self.client.get(self.url(self.new_email_link()))

        self.assertEqual(response.status_code, 410)

    def test_is_refused(self):
        response = self.client.post(self.url(self.new_email_link()))

        self.assertEqual(response.status_code, 410)

    def test_signs_nobody_in(self):
        self.client.post(self.url(self.new_email_link()))

        self.assertIsNone(self.signed_in_as())

    def test_does_not_become_a_login(self):
        self.client.post(self.url(self.new_email_link()))

        self.assertFalse(SubAssociation.objects.exists())

    def test_is_left_for_its_proper_use(self):
        verification = self.new_email_link()

        self.client.post(self.url(verification))

        self.assertTrue(self.is_pending(verification))


class NewEmailLinkTests(LinkKindTestBase):
    """The "add this email" address, used by the account's owner."""

    def url(self, verification):
        return reverse("new_email", args=[verification.secret_uuid])

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_owner_adds_the_address(self):
        self.client.post(self.url(self.new_email_link()))

        self.assertEqual(self.emails_of(self.profile), [NEW_ADDRESS])

    def test_expired_link_is_not_offered_for_confirmation(self):
        verification = self.new_email_link()
        self.expire(verification)

        response = self.client.get(self.url(verification))

        self.assertEqual(response.status_code, 410)

    def test_expired_link_adds_nothing(self):
        verification = self.new_email_link()
        self.expire(verification)

        response = self.client.post(self.url(verification))

        self.assertEqual(response.status_code, 410)
        self.assertEqual(self.emails_of(self.profile), [])

    def test_registration_link_is_refused(self):
        verification = self.pending(flow=Flow.REGISTRATION)

        response = self.client.post(self.url(verification))

        self.assertEqual(response.status_code, 410)

    def test_registration_link_adds_nothing(self):
        self.client.post(self.url(self.pending(flow=Flow.REGISTRATION)))

        self.assertEqual(self.emails_of(self.profile), [])

    def test_registration_link_is_left_for_its_proper_use(self):
        verification = self.pending(flow=Flow.REGISTRATION)

        self.client.post(self.url(verification))

        self.assertTrue(self.is_pending(verification))

    def test_login_link_is_refused(self):
        verification = self.pending(flow=Flow.LOGIN_LINK)

        response = self.client.post(self.url(verification))

        self.assertEqual(response.status_code, 410)
        self.assertEqual(self.emails_of(self.profile), [])
        self.assertTrue(self.is_pending(verification))


class SomebodyElsesNewEmailLinkTests(LinkKindTestBase):
    """Only the account that asked for an address can confirm it."""

    def url(self, verification):
        return reverse("new_email", args=[verification.secret_uuid])

    def setUp(self):
        super().setUp()
        # signed in, but not as the account the link belongs to
        self.client.force_login(self.other_user)

    def test_is_not_offered_for_confirmation(self):
        response = self.client.get(self.url(self.new_email_link()))

        self.assertEqual(response.status_code, 403)

    def test_is_refused(self):
        response = self.client.post(self.url(self.new_email_link()))

        self.assertEqual(response.status_code, 403)

    def test_adds_nothing_to_the_account_it_belongs_to(self):
        self.client.post(self.url(self.new_email_link()))

        self.assertEqual(self.emails_of(self.profile), [])

    def test_adds_nothing_to_the_account_that_tried(self):
        self.client.post(self.url(self.new_email_link()))

        self.assertEqual(self.emails_of(self.other), [])

    def test_is_left_for_its_owner(self):
        verification = self.new_email_link()

        self.client.post(self.url(verification))

        self.assertTrue(self.is_pending(verification))

    def test_staff_cannot_confirm_for_somebody_else_either(self):
        self.other_user.is_staff = True
        self.other_user.save()

        response = self.client.post(self.url(self.new_email_link()))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.emails_of(self.profile), [])

    def test_a_link_with_no_account_is_refused(self):
        verification = self.new_email_link(profile=None)

        response = self.client.post(self.url(verification))

        self.assertEqual(response.status_code, 403)
