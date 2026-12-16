"""
Tests that verification emails and confirmation pages say what is being
approved: which account, and which login or address will be attached to it.

These check that the facts are there, not how they are worded.
"""

from django.contrib.auth.models import User
from django.core import mail
from django.test import RequestFactory
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.tests.test_base import CILogonTestBase
from knowledge_commons_profiles.cilogon.views import (
    associate_with_existing_profile,
)
from knowledge_commons_profiles.cilogon.views import describe_login
from knowledge_commons_profiles.cilogon.views import send_new_email_verify
from knowledge_commons_profiles.cilogon.views import (
    send_registration_verification_email,
)
from knowledge_commons_profiles.newprofile.models import Profile

Flow = EmailVerification.Flow
SUB = "http://cilogon.org/serverA/users/1"
# what the login provider says about whoever is signed in
USERINFO = {
    "sub": SUB,
    "idp_name": "Test University",
    "name": "Rowan Requester",
    "email": "rowan@university.example",
}
ACCOUNT = "accountname"
NEW_ADDRESS = "second@example.com"


class SaysWhatItDoesTestBase(CILogonTestBase):
    def setUp(self):
        super().setUp()
        self.profile = Profile.objects.create(
            username=ACCOUNT,
            email="owner@example.com",
            name="The Owner",
            emails=[],
        )
        self.user = User.objects.create(
            username=ACCOUNT, email="owner@example.com"
        )
        self.request = RequestFactory().get("/")

    def pending(self, **kwargs):
        defaults = {
            "profile": self.profile,
            "sub": SUB,
            "secret_uuid": f"uuid-{EmailVerification.objects.count()}",
            "idp_name": "Test University",
            "flow": Flow.LOGIN_LINK,
        }
        defaults.update(kwargs)
        return EmailVerification.objects.create(**defaults)


class EmailTests(SaysWhatItDoesTestBase):
    def link_request(self):
        associate_with_existing_profile(
            self.profile.email, self.profile, self.request, USERINFO
        )
        return mail.outbox[-1]

    def registration(self):
        send_registration_verification_email(
            email=self.profile.email,
            profile=self.profile,
            cilogon_sub=SUB,
            request=self.request,
            idp_name="Test University",
            userinfo=USERINFO,
        )
        return mail.outbox[-1]

    def new_email(self):
        send_new_email_verify(NEW_ADDRESS, self.profile, self.request)
        return mail.outbox[-1]

    def html(self, message):
        return message.alternatives[0][0]

    def test_link_request_names_the_account(self):
        self.assertIn(ACCOUNT, self.html(self.link_request()))

    def test_link_request_names_the_login_provider(self):
        self.assertIn("Test University", self.html(self.link_request()))

    def test_link_request_names_who_the_provider_says_asked(self):
        html = self.html(self.link_request())

        self.assertIn("Rowan Requester", html)
        self.assertIn("rowan@university.example", html)

    def test_link_request_plain_text_carries_the_same_facts(self):
        body = self.link_request().body

        self.assertIn(ACCOUNT, body)
        self.assertIn("Test University", body)
        self.assertIn("rowan@university.example", body)

    def test_registration_names_the_account(self):
        self.assertIn(ACCOUNT, self.html(self.registration()))

    def test_registration_names_the_login_it_was_made_with(self):
        html = self.html(self.registration())

        self.assertIn("Test University", html)
        self.assertIn("rowan@university.example", html)

    def test_new_email_names_the_account_and_the_address(self):
        html = self.html(self.new_email())

        self.assertIn(ACCOUNT, html)
        self.assertIn(NEW_ADDRESS, html)

    def test_each_kind_of_email_has_its_own_subject(self):
        subjects = {
            self.link_request().subject,
            self.registration().subject,
            self.new_email().subject,
        }

        self.assertEqual(len(subjects), 3)

    def test_a_name_from_the_provider_cannot_inject_markup(self):
        associate_with_existing_profile(
            self.profile.email,
            self.profile,
            self.request,
            {**USERINFO, "name": "<a href='https://evil.example'>click</a>"},
        )

        self.assertNotIn(
            "<a href='https://evil.example'", self.html(mail.outbox[-1])
        )


class WhatTheProviderSaysIsNotTrustedTests(SaysWhatItDoesTestBase):
    """
    The name and address come from the login provider, where people can
    often set them to anything. They are shown to somebody deciding whether
    to approve a login, so they must not be able to carry a message.
    """

    def test_an_ordinary_name_is_kept(self):
        self.assertEqual(describe_login(USERINFO)["name"], "Rowan Requester")

    def test_an_ordinary_address_is_kept(self):
        self.assertEqual(
            describe_login(USERINFO)["email"], "rowan@university.example"
        )

    def test_a_name_carrying_a_web_address_is_left_out(self):
        for name in (
            "Support: visit https://evil.example now",
            "go to www.evil.example",
            "evil.example/reset",
        ):
            with self.subTest(name=name):
                self.assertEqual(
                    describe_login({**USERINFO, "name": name})["name"], ""
                )

    def test_a_long_name_is_cut_short(self):
        name = describe_login({**USERINFO, "name": "A" * 5000})["name"]

        self.assertLessEqual(len(name), 100)

    def test_line_breaks_cannot_be_used_to_lay_out_a_message(self):
        name = describe_login(
            {**USERINFO, "name": "Rowan\n\n\tURGENT\r\nact now\x00"}
        )["name"]

        self.assertEqual(name, "Rowan URGENT act now")

    def test_something_that_is_not_an_address_is_left_out(self):
        for email in ("click here to secure your account", "a@b", "<x>@y.z"):
            with self.subTest(email=email):
                self.assertEqual(
                    describe_login({**USERINFO, "email": email})["email"], ""
                )

    def test_a_provider_name_is_cleaned_too(self):
        idp_name = describe_login(
            {**USERINFO, "idp_name": "Test\nUniversity " + "x" * 5000}
        )["idp_name"]

        self.assertTrue(idp_name.startswith("Test University"))
        self.assertLessEqual(len(idp_name), 100)

    def test_values_that_are_not_text_are_left_out(self):
        described = describe_login(
            {"name": ["a"], "email": {"x": 1}, "idp_name": 5}
        )

        self.assertEqual(
            described, {"idp_name": "", "name": "", "email": ""}
        )


class ActivationConfirmPageTests(SaysWhatItDoesTestBase):
    """Shown to the browser that asked, before anything is confirmed."""

    def setUp(self):
        super().setUp()
        session = self.client.session
        session["oidc_userinfo"] = USERINFO
        session.save()

    def page(self, flow):
        verification = self.pending(flow=flow)
        return self.client.get(
            reverse("activate", args=[verification.secret_uuid])
        )

    def test_login_link_names_the_account(self):
        self.assertContains(self.page(Flow.LOGIN_LINK), ACCOUNT)

    def test_login_link_names_the_login(self):
        response = self.page(Flow.LOGIN_LINK)

        self.assertContains(response, "Test University")
        self.assertContains(response, "rowan@university.example")

    def test_registration_names_the_account(self):
        self.assertContains(self.page(Flow.REGISTRATION), ACCOUNT)

    def test_registration_names_the_login(self):
        response = self.page(Flow.REGISTRATION)

        self.assertContains(response, "Test University")
        self.assertContains(response, "rowan@university.example")

    def test_the_two_kinds_are_told_apart(self):
        self.assertNotEqual(
            self.page(Flow.LOGIN_LINK).context["flow"],
            self.page(Flow.REGISTRATION).context["flow"],
        )


class NewEmailConfirmPageTests(SaysWhatItDoesTestBase):
    def test_names_the_account_and_the_address(self):
        self.client.force_login(self.user)
        verification = self.pending(
            flow=Flow.NEW_EMAIL, sub=NEW_ADDRESS, idp_name=None
        )

        response = self.client.get(
            reverse("new_email", args=[verification.secret_uuid])
        )

        self.assertContains(response, ACCOUNT)
        self.assertContains(response, NEW_ADDRESS)
