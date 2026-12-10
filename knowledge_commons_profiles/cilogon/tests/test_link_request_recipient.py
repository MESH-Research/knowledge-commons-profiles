"""
Tests for where the "link this login to my account" email is sent.

Somebody signed in with an unlinked login types an email address to find
their account. The link that follows lets a login into that account, so it
must only ever go to an address the account itself holds, never to whatever
was typed.
"""

from django.core import mail
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.tests.test_base import CILogonTestBase
from knowledge_commons_profiles.newprofile.models import Profile

SUB = "http://cilogon.org/serverA/users/77"


class LinkRequestRecipientTests(CILogonTestBase):
    def setUp(self):
        super().setUp()
        # stored as the owner typed it, capitals and all
        self.profile = Profile.objects.create(
            username="owner",
            email="Owner@Example.com",
            name="The Owner",
            emails=["second@example.com"],
        )
        session = self.client.session
        session["oidc_userinfo"] = {"sub": SUB, "idp_name": "Test University"}
        session.save()

    def ask_to_link(self, typed):
        return self.client.post(reverse("associate"), {"email": typed})

    def recipients(self):
        return [address for message in mail.outbox for address in message.to]

    def test_goes_to_the_address_on_the_account(self):
        self.ask_to_link("Owner@Example.com")

        self.assertEqual(self.recipients(), ["Owner@Example.com"])

    def test_goes_to_the_stored_address_not_the_typed_one(self):
        # matches the account, but is not character for character the same
        self.ask_to_link("owner@example.com")

        self.assertEqual(self.recipients(), ["Owner@Example.com"])

    def test_goes_to_a_secondary_address_when_that_was_typed(self):
        self.ask_to_link("second@example.com")

        self.assertEqual(self.recipients(), ["second@example.com"])

    def test_request_is_for_the_matched_account(self):
        self.ask_to_link("owner@example.com")

        self.assertEqual(EmailVerification.objects.get().profile, self.profile)

    def test_nothing_is_sent_when_no_account_matches(self):
        self.ask_to_link("stranger@example.com")

        self.assertEqual(self.recipients(), [])
