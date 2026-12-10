"""
Tests that an activation link only works for whoever asked for it.

Anybody can ask to link their login to an account by typing in its email
address, and the link then goes to the account's owner. Being able to open
that link is therefore not enough: it must be confirmed from a browser that
is signed in at CILogon with the very login being linked. The owner cannot
then be talked into approving a stranger's login, and a link that falls
into the wrong hands is useless.
"""

from unittest.mock import MagicMock
from unittest.mock import patch

from django.contrib.auth.models import AnonymousUser
from django.contrib.auth.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.http import HttpResponseRedirect
from django.test import RequestFactory
from django.urls import reverse

from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.tests.test_admin_verification import (
    VerificationTestBase,
)
from knowledge_commons_profiles.cilogon.views import callback
from knowledge_commons_profiles.cilogon.views import cilogon_login

VIEWS = "knowledge_commons_profiles.cilogon.views"
Flow = EmailVerification.Flow
REQUESTERS_LOGIN = "http://cilogon.org/serverA/users/1"
ANOTHER_LOGIN = "http://cilogon.org/serverA/users/999"
USER_ID_KEY = "_auth_user_id"


class SessionBindingTestBase(VerificationTestBase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.get(username="newperson")

    def sign_in_at_cilogon(self, sub):
        """This browser has authenticated at CILogon with the given login."""
        session = self.client.session
        session["oidc_userinfo"] = {"sub": sub, "idp_name": "Test University"}
        session.save()

    def url(self, verification):
        return reverse("activate", args=[verification.secret_uuid])

    def is_pending(self, verification):
        return EmailVerification.objects.filter(pk=verification.pk).exists()

    def signed_in_as(self):
        return self.client.session.get(USER_ID_KEY)


class TheBrowserThatAskedTests(SessionBindingTestBase):
    """Signed in at CILogon with the login the link is for."""

    def setUp(self):
        super().setUp()
        self.sign_in_at_cilogon(REQUESTERS_LOGIN)

    def test_is_asked_to_confirm(self):
        response = self.client.get(self.url(self.pending()))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cilogon/verification_confirm.html")

    def test_confirming_links_the_login(self):
        self.client.post(self.url(self.pending()))

        self.assertEqual(
            SubAssociation.objects.get(sub=REQUESTERS_LOGIN).profile,
            self.profile,
        )

    def test_confirming_signs_them_in(self):
        self.client.post(self.url(self.pending()))

        self.assertEqual(self.signed_in_as(), str(self.user.pk))

    def test_login_link_can_be_confirmed_too(self):
        self.client.post(self.url(self.pending(flow=Flow.LOGIN_LINK)))

        self.assertTrue(
            SubAssociation.objects.filter(
                sub=REQUESTERS_LOGIN, profile=self.profile
            ).exists()
        )


class RefusedTestsMixin:
    """What must hold whenever the browser is not the one that asked."""

    flow = Flow.LOGIN_LINK

    def test_is_not_asked_to_confirm(self):
        response = self.client.get(self.url(self.pending(flow=self.flow)))

        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "cilogon/verification_sign_in.html")

    def test_confirming_is_refused(self):
        response = self.client.post(self.url(self.pending(flow=self.flow)))

        self.assertEqual(response.status_code, 403)

    def test_login_is_not_linked(self):
        self.client.post(self.url(self.pending(flow=self.flow)))

        self.assertFalse(
            SubAssociation.objects.filter(sub=REQUESTERS_LOGIN).exists()
        )

    def test_link_is_left_for_whoever_asked(self):
        verification = self.pending(flow=self.flow)

        self.client.post(self.url(verification))

        self.assertTrue(self.is_pending(verification))


class ABrowserThatHasNotSignedInTests(
    RefusedTestsMixin, SessionBindingTestBase
):
    """Somebody who only has the link, such as whoever reads the mailbox."""

    def test_nobody_is_signed_in(self):
        self.client.post(self.url(self.pending()))

        self.assertIsNone(self.signed_in_as())

    def test_is_offered_a_way_to_sign_in_and_come_back(self):
        verification = self.pending()

        response = self.client.get(self.url(verification))

        self.assertEqual(
            response.context["login_url"],
            reverse("login") + "?activation=" + verification.secret_uuid,
        )


class ABrowserSignedInWithADifferentLoginTests(
    RefusedTestsMixin, SessionBindingTestBase
):
    def setUp(self):
        super().setUp()
        self.sign_in_at_cilogon(ANOTHER_LOGIN)

    def test_nobody_is_signed_in(self):
        self.client.post(self.url(self.pending()))

        self.assertIsNone(self.signed_in_as())


class TheAccountOwnerTests(RefusedTestsMixin, SessionBindingTestBase):
    """
    The owner, signed in to their own account, opens a link that a stranger
    requested against it. They must not be able to approve it.
    """

    def setUp(self):
        super().setUp()
        SubAssociation.objects.create(sub=ANOTHER_LOGIN, profile=self.profile)
        self.client.force_login(self.user)
        self.sign_in_at_cilogon(ANOTHER_LOGIN)

    def test_account_keeps_only_its_own_login(self):
        self.client.post(self.url(self.pending()))

        self.assertEqual(
            list(
                SubAssociation.objects.filter(
                    profile=self.profile
                ).values_list("sub", flat=True)
            ),
            [ANOTHER_LOGIN],
        )


class RegistrationInSomebodyElsesNameTests(
    RefusedTestsMixin, SessionBindingTestBase
):
    """
    A stranger registers with somebody else's email address. Whoever opens
    the emailed link cannot activate the stranger's login for them.
    """

    flow = Flow.REGISTRATION


class SigningInFromTheLinkTests(SessionBindingTestBase):
    """Opened on another device: sign in there, and be brought back."""

    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()

    def start_signing_in(self, **params):
        request = self.factory.get(reverse("login"), params)
        request.user = AnonymousUser()
        SessionMiddleware(get_response=MagicMock()).process_request(request)
        request.session.save()
        with (
            patch(f"{VIEWS}.oauth") as oauth,
            patch(f"{VIEWS}.get_forwarding_state_for_proxy", return_value="s"),
            patch(
                f"{VIEWS}.get_oauth_redirect_uri",
                return_value="https://profile.example/cilogon/callback/",
            ),
        ):
            oauth.cilogon.authorize_redirect.return_value = (
                HttpResponseRedirect("https://cilogon.example/authorize")
            )
            cilogon_login(request)
        return request.session

    def come_back_from_cilogon(self, session, sub):
        request = self.factory.get("/cilogon/callback/", {"code": "c"})
        request.user = AnonymousUser()
        request.session = session
        with (
            patch(f"{VIEWS}.oauth") as oauth,
            patch(f"{VIEWS}.forward_url", return_value=None),
        ):
            oauth.cilogon.authorize_access_token.return_value = {
                "access_token": "a",
                "refresh_token": "r",
                "userinfo": {"sub": sub, "idp_name": "Test University"},
            }
            return callback(request)

    def test_is_brought_back_to_the_link(self):
        verification = self.pending()
        session = self.start_signing_in(activation=verification.secret_uuid)

        response = self.come_back_from_cilogon(session, REQUESTERS_LOGIN)

        self.assertEqual(response.url, self.url(verification))

    def test_goes_to_the_usual_page_when_no_link_was_opened(self):
        session = self.start_signing_in()

        response = self.come_back_from_cilogon(session, REQUESTERS_LOGIN)

        self.assertEqual(response.url, reverse("associate"))

    def test_cannot_be_sent_somewhere_else(self):
        session = self.start_signing_in(activation="//evil.example/")

        response = self.come_back_from_cilogon(session, REQUESTERS_LOGIN)

        self.assertEqual(response.url, reverse("associate"))
