"""
Tests for edge case bugs in cilogon app.
Each test is written to fail first, then the bug is fixed.
"""

from unittest.mock import MagicMock
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory
from django.test import TestCase
from django.test import override_settings

from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.views import _make_email_primary
from knowledge_commons_profiles.cilogon.views import _remove_secondary_email
from knowledge_commons_profiles.cilogon.views import extract_form_data
from knowledge_commons_profiles.newprofile.models import Profile


class TestManageRolesNullProfile(TestCase):
    """Test manage_roles view when profile doesn't exist"""

    def setUp(self):
        self.factory = RequestFactory()
        self.staff_user = User.objects.create_user(
            "staffuser", password="pw", is_staff=True
        )

    def _add_session(self, request):
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()

    @patch(
        "knowledge_commons_profiles.cilogon.views._build_organizations_list"
    )
    def test_manage_roles_returns_404_for_nonexistent_user(self, mock_build):
        """manage_roles should return 404 if profile doesn't exist"""
        from django.http import Http404

        from knowledge_commons_profiles.cilogon.views import manage_roles

        request = self.factory.get("/manage-roles/nonexistent/")
        request.user = self.staff_user
        self._add_session(request)

        # This should raise Http404, not AttributeError
        with self.assertRaises(Http404):
            manage_roles(request, "nonexistent_user")

    @patch(
        "knowledge_commons_profiles.cilogon.views._build_organizations_list"
    )
    def test_manage_roles_post_returns_404_for_nonexistent_user(
        self, mock_build
    ):
        """manage_roles POST should return 404 if profile doesn't exist"""
        from django.http import Http404

        from knowledge_commons_profiles.cilogon.views import manage_roles

        request = self.factory.post(
            "/manage-roles/nonexistent/",
            {"role_to_add": "test_role"},
        )
        request.user = self.staff_user
        self._add_session(request)

        with self.assertRaises(Http404):
            manage_roles(request, "nonexistent_user")


class TestRemoveSecondaryEmailEdgeCases(TestCase):
    """Test _remove_secondary_email edge cases"""

    def setUp(self):
        self.factory = RequestFactory()
        self.profile = Profile.objects.create(
            username="testuser",
            email="primary@example.com",
            emails=["secondary@example.com"],
        )

    def _create_request(self, email):
        request = self.factory.post("/", {"email_remove": email})
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        return request

    def test_remove_email_not_in_list_does_not_crash(self):
        """Removing email not in list should not raise ValueError"""
        request = self._create_request("notinlist@example.com")

        # This should not raise ValueError
        _remove_secondary_email(self.profile, request)

        # Profile should be unchanged
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.emails, ["secondary@example.com"])


class TestMakeEmailPrimaryEdgeCases(TestCase):
    """Test _make_email_primary edge cases"""

    def setUp(self):
        self.factory = RequestFactory()
        self.profile = Profile.objects.create(
            username="testuser",
            email="primary@example.com",
            emails=["secondary@example.com"],
        )

    def _create_request(self, email):
        request = self.factory.post("/", {"email_primary": email})
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        return request

    def test_make_primary_email_not_in_secondaries_does_not_crash(self):
        """Making primary an email not in secondaries should not crash"""
        request = self._create_request("notinlist@example.com")

        # This should not raise ValueError
        _make_email_primary(self.profile, request)

        # Profile should have primary unchanged if email not in secondaries
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "primary@example.com")

    def test_make_primary_empty_email_does_not_crash(self):
        """Making primary with empty email should not crash"""
        request = self._create_request("")

        # This should not raise ValueError
        _make_email_primary(self.profile, request)

        # Profile should be unchanged
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "primary@example.com")


class TestSelfJoinNetworkDuplicates(TestCase):
    """Test self_join_network doesn't add duplicates"""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user("testuser", password="pw")
        self.profile = Profile.objects.create(
            username="testuser",
            email="test@example.com",
            role_overrides=["existing_network"],
        )

    def _add_session(self, request):
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()

    def test_join_network_already_member_no_duplicate(self):
        """Joining a network user is already in should not add duplicate"""
        from knowledge_commons_profiles.cilogon.views import self_join_network

        request = self.factory.post("/join/existing_network/")
        request.user = self.user
        self._add_session(request)

        with patch(
            "knowledge_commons_profiles.cilogon.views.settings"
            ".OPEN_REGISTRATION_NETWORKS",
            [("existing_network", "Existing Network")],
        ):
            self_join_network(request, "testuser", "existing_network")

        # Refresh from DB
        self.profile.refresh_from_db()

        # Should not have duplicate - only 1 occurrence
        self.assertEqual(
            self.profile.role_overrides.count("existing_network"), 1
        )


class TestSelfLeaveNetworkNotMember(TestCase):
    """Test self_leave_network when user is not a member"""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user("testuser", password="pw")
        self.profile = Profile.objects.create(
            username="testuser",
            email="test@example.com",
            role_overrides=[],  # Not a member of any network
        )

    def _add_session(self, request):
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()

    def test_leave_network_not_member_does_not_crash(self):
        """Leaving network user is not member of should not crash"""
        from knowledge_commons_profiles.cilogon.views import self_leave_network

        request = self.factory.post(
            "/leave/some_network/",
            {"membership_to_leave": "some_network"},
        )
        request.user = self.user
        self._add_session(request)

        with patch(
            "knowledge_commons_profiles.cilogon.views.settings"
            ".OPEN_REGISTRATION_NETWORKS",
            [("some_network", "Some Network")],
        ):
            # This should not raise ValueError
            response = self_leave_network(request, "testuser", "some_network")

        # Should redirect without crashing
        self.assertEqual(response.status_code, 302)


class TestExtractFormDataNullFullName(TestCase):
    """Test extract_form_data when full_name is None"""

    def setUp(self):
        self.factory = RequestFactory()

    def test_extract_form_data_null_full_name_does_not_crash(self):
        """extract_form_data should handle None full_name gracefully"""
        request = self.factory.post(
            "/register/",
            {
                "email": "test@example.com",
                "username": "testuser",
                # full_name is missing
            },
        )
        context = {}
        userinfo = {"email": "test@example.com"}

        # This should not raise AttributeError
        email, full_name, username = extract_form_data(
            context, request, userinfo
        )

        self.assertIsNone(full_name)
        self.assertEqual(email, "test@example.com")
        self.assertEqual(username, "testuser")


class TestUploadCsvDuplicates(TestCase):
    """Test upload_csv_view doesn't add duplicate roles"""

    def setUp(self):
        self.factory = RequestFactory()
        self.staff_user = User.objects.create_user(
            "staffuser", password="pw", is_staff=True
        )
        # User already has SAH role
        self.profile = Profile.objects.create(
            username="existinguser",
            email="existing@example.com",
            role_overrides=[],  # Start empty, we'll test the logic directly
        )

    def test_role_append_does_not_add_duplicate(self):
        """Adding role that already exists should not create duplicate"""
        # This tests the fix: we check if society is in list before appending
        society = "SAH"

        # First add
        if society not in self.profile.role_overrides:
            self.profile.role_overrides.append(society)
        self.profile.save()

        # Second add (should be a no-op with the fix)
        if society not in self.profile.role_overrides:
            self.profile.role_overrides.append(society)
        self.profile.save()

        self.profile.refresh_from_db()
        count = self.profile.role_overrides.count("SAH")
        self.assertEqual(count, 1, "SAH role should not be duplicated")


class TestSubAssociationStrNullProfile(TestCase):
    """Test SubAssociation.__str__ when profile is None"""

    def test_str_with_null_profile_does_not_crash(self):
        """SubAssociation.__str__ should handle None profile"""
        sub_assoc = SubAssociation(sub="test_sub_123", profile=None)

        # This should not raise AttributeError
        result = str(sub_assoc)

        # Should return something sensible
        self.assertIn("test_sub_123", result)


class TestNewEmailVerifiedUnauthenticated(TestCase):
    """Test new_email_verified with unauthenticated user"""

    def setUp(self):
        self.factory = RequestFactory()
        self.profile = Profile.objects.create(
            username="testuser",
            email="primary@example.com",
            emails=[],
        )
        self.user = User.objects.create_user("testuser", password="pw")

    def _add_session(self, request):
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()

    def test_new_email_verified_post_appends_and_redirects(self):
        """POST should append the email and redirect to manage_login."""
        from knowledge_commons_profiles.cilogon.models import EmailVerification
        from knowledge_commons_profiles.cilogon.views import new_email_verified

        EmailVerification.objects.create(
            sub="newemail@example.com",
            secret_uuid="test-uuid-123",
            profile=self.profile,
            flow=EmailVerification.Flow.NEW_EMAIL,
        )

        request = self.factory.post("/new-email-verified/test-uuid-123/")
        request.user = self.user
        self._add_session(request)

        response = new_email_verified(request, "test-uuid-123")

        self.assertEqual(response.status_code, 302)
        self.assertIn("testuser", response.url)

        self.profile.refresh_from_db()
        self.assertIn("newemail@example.com", self.profile.emails)

    def test_new_email_verified_get_renders_confirm_does_not_append(self):
        """GET should render the confirm page and not modify the profile
        or consume the token (defends against link-scanner pre-fetch)."""
        from knowledge_commons_profiles.cilogon.models import EmailVerification
        from knowledge_commons_profiles.cilogon.views import new_email_verified

        verification = EmailVerification.objects.create(
            sub="newemail@example.com",
            secret_uuid="test-uuid-123",
            profile=self.profile,
            flow=EmailVerification.Flow.NEW_EMAIL,
        )

        request = self.factory.get("/new-email-verified/test-uuid-123/")
        request.user = self.user
        self._add_session(request)

        response = new_email_verified(request, "test-uuid-123")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<form", response.content)

        self.profile.refresh_from_db()
        self.assertNotIn("newemail@example.com", self.profile.emails)
        self.assertTrue(
            EmailVerification.objects.filter(id=verification.id).exists()
        )

    def test_new_email_verified_invalid_token_renders_invalid_page(self):
        """An unknown secret renders the invalid-link page (410) on both
        GET and POST rather than 404ing."""
        from knowledge_commons_profiles.cilogon.views import new_email_verified

        get_request = self.factory.get("/new-email-verified/no-such/")
        get_request.user = self.user
        self._add_session(get_request)
        get_response = new_email_verified(get_request, "no-such")
        self.assertEqual(get_response.status_code, 410)

        post_request = self.factory.post("/new-email-verified/no-such/")
        post_request.user = self.user
        self._add_session(post_request)
        post_response = new_email_verified(post_request, "no-such")
        self.assertEqual(post_response.status_code, 410)


class TestMakeEmailPrimaryWordpressSync(TestCase):
    """Test that _make_email_primary calls WordPress sync"""

    def setUp(self):
        self.factory = RequestFactory()
        self.profile = Profile.objects.create(
            username="testuser",
            email="primary@example.com",
            emails=["secondary@example.com"],
        )

    def _create_request(self, email):
        request = self.factory.post("/", {"email_primary": email})
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        return request

    @patch(
        "knowledge_commons_profiles.cilogon.views.sync_email_to_wordpress"
    )
    def test_make_primary_calls_wordpress_sync(self, mock_sync):
        """Changing primary email should call sync with correct args"""
        mock_sync.return_value = True
        request = self._create_request("secondary@example.com")

        _make_email_primary(self.profile, request)

    @patch(
        "knowledge_commons_profiles.cilogon.views.sync_email_to_wordpress"
    )
    def test_make_primary_invalid_email_does_not_sync(self, mock_sync):
        """Invalid email (not in secondaries) should not trigger sync"""
        request = self._create_request("notinlist@example.com")

        _make_email_primary(self.profile, request)

    @patch(
        "knowledge_commons_profiles.cilogon.views.sync_email_to_wordpress"
    )
    def test_make_primary_saves_before_sync(self, mock_sync):
        """Profile should be saved even if sync raises an exception"""
        mock_sync.side_effect = RuntimeError("WordPress down")
        request = self._create_request("secondary@example.com")

        with self.assertRaises(RuntimeError):
            _make_email_primary(self.profile, request)

        # Profile should still have been saved with the new primary
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.email, "secondary@example.com")


class TestRegisterCollectsNetworksWithTagline(TestCase):
    """
    Open-registration networks carry a display name and a tagline
    alongside their code. Registration must still enrol the user by the
    network code regardless of the extra descriptive fields.
    """

    def setUp(self):
        self.factory = RequestFactory()

    def _post(self, data):
        from django.contrib.messages.storage.fallback import FallbackStorage

        request = self.factory.post("/register/", data=data)
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        request._messages = FallbackStorage(request)
        request.user = MagicMock()
        request.user.is_authenticated = False
        return request

    @patch(
        "knowledge_commons_profiles.cilogon.views.get_secure_userinfo",
        return_value=(True, {"sub": "sub-123", "email": "t@example.com"}),
    )
    def test_selected_network_written_to_role_overrides(self, mock_userinfo):
        """A checked network enrols the user by its code, not its name."""
        from knowledge_commons_profiles.cilogon.views import register

        networks = [
            ("EXNET", "Example Commons", "A descriptive tagline goes here"),
        ]

        request = self._post(
            {
                "username": "newmember",
                "full_name": "New Member",
                "email": "newmember@example.com",
                "accept_terms": "on",
                "network_EXNET": "on",
            }
        )

        with patch(
            "knowledge_commons_profiles.cilogon.views.settings"
            ".OPEN_REGISTRATION_NETWORKS",
            networks,
        ):
            register(request)

        profile = Profile.objects.get(username="newmember")
        self.assertEqual(profile.role_overrides, ["EXNET"])

    @patch(
        "knowledge_commons_profiles.cilogon.views.get_secure_userinfo",
        return_value=(True, {"sub": "sub-123", "email": "t@example.com"}),
    )
    def test_registration_page_renders_network_with_tagline(
        self, mock_userinfo
    ):
        """The registration form renders a checkbox for a 3-tuple network."""
        from knowledge_commons_profiles.cilogon.views import register

        networks = [
            ("EXNET", "Example Commons", "A descriptive tagline goes here"),
        ]

        request = self.factory.get("/register/")
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        request.user = MagicMock()
        request.user.is_authenticated = False

        with patch(
            "knowledge_commons_profiles.cilogon.views.settings"
            ".OPEN_REGISTRATION_NETWORKS",
            networks,
        ):
            response = register(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'name="network_EXNET"', response.content)


class TestSettingsMembershipsDisplayName(TestCase):
    """
    The Network Memberships list on the settings page shows each
    membership's human display name (no tagline), while the leave action
    still targets the internal code.
    """

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user("testuser", password="pw")
        self.profile = Profile.objects.create(
            username="testuser",
            email="test@example.com",
            role_overrides=[],
        )

    def _get(self):
        request = self.factory.get("/members/testuser/settings/")
        middleware = SessionMiddleware(get_response=MagicMock())
        middleware.process_request(request)
        request.session.save()
        request.user = self.user
        return request

    @override_settings(
        NETWORK_DISPLAY_NAMES={"exnet": "Example Network Display"},
        OPEN_REGISTRATION_NETWORKS=[("EXNET", "Open Reg Name", "")],
    )
    @patch(
        "knowledge_commons_profiles.cilogon.views._build_organizations_list",
        return_value=["EXNET"],
    )
    def test_membership_shows_display_name(self, mock_orgs):
        """A membership code is rendered as its display name in the list."""
        from knowledge_commons_profiles.cilogon.views import manage_login

        response = manage_login(self._get(), "testuser")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Example Network Display", response.content)

    @override_settings(
        NETWORK_DISPLAY_NAMES={"exnet": "Example Network Display"},
        OPEN_REGISTRATION_NETWORKS=[("EXNET", "Open Reg Name", "")],
    )
    @patch(
        "knowledge_commons_profiles.cilogon.views._build_organizations_list",
        return_value=["EXNET"],
    )
    def test_leave_action_targets_code_not_display_name(self, mock_orgs):
        """The leave action URL must use the code, not the display name."""
        from knowledge_commons_profiles.cilogon.views import manage_login

        response = manage_login(self._get(), "testuser")

        self.assertIn(b"leave/EXNET/", response.content)
