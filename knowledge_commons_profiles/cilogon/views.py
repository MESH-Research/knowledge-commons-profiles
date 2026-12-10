"""
Views for CILogon

"""

import csv
import html
import io
import json
import logging
import re
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from enum import IntEnum
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote as urlquote
from uuid import uuid4

import requests
import sentry_sdk
from authlib.integrations.base_client import OAuthError
from authlib.jose.errors import InvalidClaimError
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError
from django.db import transaction
from django.http import Http404
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from knowledge_commons_profiles.cilogon import broker_client
from knowledge_commons_profiles.cilogon.forms import UploadCSVForm
from knowledge_commons_profiles.cilogon.models import EmailVerification
from knowledge_commons_profiles.cilogon.models import MaintenanceMode
from knowledge_commons_profiles.cilogon.models import SubAssociation
from knowledge_commons_profiles.cilogon.models import TokenUserAgentAssociations
from knowledge_commons_profiles.cilogon.oauth import ORCIDHandledToken
from knowledge_commons_profiles.cilogon.oauth import build_broker_redirect
from knowledge_commons_profiles.cilogon.oauth import delete_associations
from knowledge_commons_profiles.cilogon.oauth import find_user_and_login
from knowledge_commons_profiles.cilogon.oauth import forward_url
from knowledge_commons_profiles.cilogon.oauth import (
    get_forwarding_state_for_proxy,
)
from knowledge_commons_profiles.cilogon.oauth import get_oauth_redirect_uri
from knowledge_commons_profiles.cilogon.oauth import get_secure_userinfo
from knowledge_commons_profiles.cilogon.oauth import (
    is_request_from_actual_domain,
)
from knowledge_commons_profiles.cilogon.oauth import oauth
from knowledge_commons_profiles.cilogon.oauth import revoke_single_token
from knowledge_commons_profiles.cilogon.oauth import send_association_message
from knowledge_commons_profiles.cilogon.oauth import should_prompt_login
from knowledge_commons_profiles.cilogon.oauth import store_session_variables
from knowledge_commons_profiles.cilogon.oauth import sync_email_to_wordpress
from knowledge_commons_profiles.cilogon.oauth import validate_return_to
from knowledge_commons_profiles.cilogon.requesters import forget_requesters
from knowledge_commons_profiles.cilogon.requesters import record_requester
from knowledge_commons_profiles.cilogon.reserved_usernames import (
    get_reserved_patterns,
)
from knowledge_commons_profiles.cilogon.reserved_usernames import (
    username_is_reserved,
)
from knowledge_commons_profiles.cilogon.timing import TimingCollector
from knowledge_commons_profiles.cilogon.timing import apply_header
from knowledge_commons_profiles.cilogon.user_sessions import (
    delete_sessions_for_user,
)
from knowledge_commons_profiles.common.middleware import maintenance_block
from knowledge_commons_profiles.common.profiles_email import normalize_email
from knowledge_commons_profiles.common.profiles_email import (
    sanitize_email_for_dev,
)
from knowledge_commons_profiles.common.profiles_email import (
    send_knowledge_commons_email,
)
from knowledge_commons_profiles.newprofile.mailchimp import (
    hcommons_add_new_user_to_mailchimp,
)
from knowledge_commons_profiles.newprofile.mailchimp import (
    hcommons_update_user_email_in_mailchimp,
)
from knowledge_commons_profiles.newprofile.models import Profile
from knowledge_commons_profiles.newprofile.models import Role
from knowledge_commons_profiles.newprofile.views.members import (
    resolve_network_display_name,
)
from knowledge_commons_profiles.pages.models import SitePage
from knowledge_commons_profiles.rest_api.sync import ExternalSync
from knowledge_commons_profiles.rest_api.utils import logout_all_endpoints_sync

if TYPE_CHECKING:
    from django.core.handlers.wsgi import WSGIRequest

logger = logging.getLogger(__name__)

# Maximum length for full name field
MAX_FULL_NAME_LENGTH = 100


# Session key under which an activation link waits while its holder signs in.
PENDING_ACTIVATION_KEY = "pending_activation"


class RedirectBehaviour(IntEnum):
    """
    Enum for whether to flush logout to other sources
    """

    REDIRECT = 1
    NO_REDIRECT = 2


class FlushLogoutBehaviour(IntEnum):
    """
    Enum for redirect behaviour
    """

    FLUSH_LOGOUT = 1
    NO_FLUSH_LOGOUT = 2


def cilogon_login(request):
    """
    The login redirect for OAuth.

    Supports identity broker flow: if a valid return_to parameter is provided,
    the user will be redirected back to that URL with an encrypted broker token
    after authentication.

    If the user is already authenticated and return_to is valid, the broker
    redirect happens immediately without a CILogon round-trip.

    :param request: the request
    """
    # In maintenance mode, block new logins with the customisable page
    # (staff bypass so they can still sign in and fix things).
    maintenance = maintenance_block(request)
    if maintenance is not None:
        return maintenance

    # A satellite host has no CILogon registration of its own: delegate to
    # the hub, which authenticates (creating the authoritative hub session
    # that propagates SSO to every domain) and returns a broker token to
    # this host's consumer. The ``next`` page is carried through so the
    # user lands back where they started.
    if broker_client.is_broker_client_host(request.get_host()):
        next_url = request.GET.get("next", "")
        final_redirect = ""
        if next_url:
            candidate = request.build_absolute_uri(next_url).replace(
                "http://", "https://", 1
            )
            if url_has_allowed_host_and_scheme(
                candidate,
                allowed_hosts={request.get_host()},
                require_https=True,
            ):
                final_redirect = candidate
        return redirect(
            broker_client.hub_login_url(request, final_redirect=final_redirect)
        )

    return_to = request.GET.get("return_to", "")

    # If user is already authenticated and has a valid return_to,
    # build broker redirect immediately (no CILogon round-trip)
    final_redirect = request.GET.get("final_redirect", "")

    if (
        request.user.is_authenticated
        and return_to
        and validate_return_to(return_to)
    ):
        userinfo = request.session.get("oidc_userinfo", {})
        if userinfo and userinfo.get("sub"):
            sub_association = (
                SubAssociation.objects.select_related("profile")
                .filter(sub=userinfo["sub"])
                .first()
            )
            if sub_association:
                broker_url = build_broker_redirect(
                    userinfo,
                    return_to,
                    sub_association.profile,
                    final_redirect=final_redirect,
                )
                if broker_url:
                    return redirect(broker_url)

    # flush the session
    app_logout(request, redirect_behaviour=RedirectBehaviour.NO_REDIRECT)
    request.session.flush()

    # An activation link was opened in a browser that had not signed in
    # with the login it is for. Remember it, to return there afterwards.
    activation = request.GET.get("activation", "")
    if (
        activation
        and EmailVerification.objects.filter(secret_uuid=activation).exists()
    ):
        request.session[PENDING_ACTIVATION_KEY] = activation

    # Store broker return_to in session before CILogon redirect
    if return_to and validate_return_to(return_to):
        request.session["broker_return_to"] = return_to
        request.session["broker_final_redirect"] = final_redirect

    # Build redirect URI, substituting registered domain if using domain proxy
    redirect_uri = get_oauth_redirect_uri(request)

    # Get state with the forwarding URL (network subdomain or domain proxy)
    state = get_forwarding_state_for_proxy(request)

    # Optionally force re-authentication at the social IdP by passing
    # prompt=login through CILogon (#367). Gated by CILOGON_PROMPT_LOGIN.
    extra_params = {}
    if should_prompt_login():
        extra_params["prompt"] = "login"

    return oauth.cilogon.authorize_redirect(
        request, redirect_uri, state=state, **extra_params
    )


def callback(request):
    """
    The callback view for OAuth
    :param request: request
    """
    # In maintenance mode, don't let an in-flight login complete.
    maintenance = maintenance_block(request)
    if maintenance is not None:
        return maintenance

    # Forward the code to the next URL if:
    # 1. There's a valid forwarding URL in the state
    # 2. We're NOT on the actual domain (i.e., we're on the proxy/registered
    # domain)
    # When using domain proxy, the registered domain forwards to the actual
    # domain
    forwarding_url = forward_url(request)
    if forwarding_url and not is_request_from_actual_domain(request):
        return forwarding_url

    # no "next" was found or was valid, so we will decode the result here
    try:
        token = oauth.cilogon.authorize_access_token(
            request, claims_cls=ORCIDHandledToken
        )
    except (OAuthError, InvalidClaimError) as e:
        # send to Sentry if there are errors that are not just the user
        # not being found etc.
        if "Client has not been approved. Unapproved client" in e.description:
            sentry_sdk.capture_exception(e)

        return render(
            request=request,
            template_name="newprofile/auth_error.html",
            context={"exception": e},
        )

    userinfo = store_session_variables(request, token)

    # an activation link that was waiting for this sign-in (see activate)
    pending_activation = request.session.pop(PENDING_ACTIVATION_KEY, None)

    # our linking logic:
    # see whether we have a sub object
    sub_association: SubAssociation = (
        SubAssociation.objects.select_related("profile")
        .filter(sub=userinfo.get("sub", ""))
        .first()
    )

    # do we have a sub->profile?
    if sub_association:
        # Wrap database operations in a transaction to ensure consistency
        with transaction.atomic():
            # update the sub with an idp_name
            sub_association.idp_name = userinfo.get("idp_name", "")
            sub_association.save()

            # yes, found a sub->profile, log them in
            # (find_user_and_login has its own nested transaction for user
            # creation)
            find_user_and_login(request, sub_association)

            logger.info("Received userinfo: %s", userinfo)

            # test whether the userinfo has an email that we don't know about
            userinfo_email = normalize_email(userinfo.get("email"))
            if (
                userinfo_email
                and userinfo_email != sub_association.profile.email
                and userinfo_email not in sub_association.profile.emails
            ):
                sub_association.profile.emails.append(userinfo_email)
                sub_association.profile.save()

        # update user network affiliations (outside transaction - external call)
        ExternalSync.sync(profile=sub_association.profile)

        # Check for broker return_to in session (identity broker flow)
        return_to = request.session.pop("broker_return_to", None)
        final_redirect = request.session.pop("broker_final_redirect", "")
        if return_to:
            broker_url = build_broker_redirect(
                userinfo,
                return_to,
                sub_association.profile,
                final_redirect=final_redirect,
            )
            if broker_url:
                return redirect(broker_url)

        # return to the profile page
        return redirect(reverse("my_profile"))

    if pending_activation:
        # back to the link, which decides for itself whether this login is
        # the one it was issued for
        return redirect(reverse("activate", args=[pending_activation]))

    # no, no user. Redirect to the profile association page
    return redirect(reverse("associate"))


def _safe_local_target(request, final_redirect: str) -> str:
    """Return ``final_redirect`` when it is a safe URL on this host, else the
    user's own profile page (guards against open redirects)."""
    if final_redirect and url_has_allowed_host_and_scheme(
        final_redirect,
        allowed_hosts={request.get_host()},
        require_https=True,
    ):
        return final_redirect
    return reverse("my_profile")


def broker_client_login(request):
    """
    Broker-token consumer for satellite Profiles hosts.

    Completes a login delegated to the hub: verifies and one-time-consumes
    the returned broker token, starts a host-only local session, and
    redirects to the originally requested page. When the hub reports no
    session (no token) the user simply proceeds anonymously. In every case
    a short-lived marker cookie is set so anonymous page views do not
    silently re-check the hub on every request.

    Inert (404) on non broker-client hosts.
    """
    if not broker_client.is_broker_client_host(request.get_host()):
        raise Http404

    token = request.GET.get("broker_token", "")
    payload = broker_client.consume_broker_token(token) if token else None

    if payload:
        # On a successful token the hub carries the onward page inside the
        # encrypted payload; the no-session case carries it as a query param.
        final_redirect = payload.get("final_redirect", "")
        userinfo = payload.get("userinfo", {})
        sub_association = (
            SubAssociation.objects.select_related("profile")
            .filter(sub=userinfo.get("sub", ""))
            .first()
        )
        if sub_association:
            store_session_variables(
                request, token=None, userinfo_input=userinfo
            )
            find_user_and_login(request, sub_association)
    else:
        final_redirect = request.GET.get("final_redirect", "")

    response = redirect(_safe_local_target(request, final_redirect))
    response.set_cookie(
        settings.BROKER_CLIENT_SSO_COOKIE,
        "1",
        max_age=settings.BROKER_CLIENT_SILENT_LOGIN_TTL,
        secure=True,
        httponly=True,
        samesite="Lax",
    )
    return response


@csrf_exempt
@require_http_methods(["POST"])
def verify_broker_nonce(request):
    """
    Back-channel endpoint for third-party apps to verify and consume a
    one-time broker nonce.

    Requires Authorization: Bearer <STATIC_API_BEARER> header.
    Accepts JSON body: {"nonce": "<nonce>"}
    Returns 200 with {"valid": True, "sub": "..."} on success.
    Returns 401 for bad auth, 410 for expired/used/missing nonce.
    """
    timings = TimingCollector()

    # Validate bearer token
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return JsonResponse({"error": "Missing authorization"}, status=401)

    bearer_token = auth_header[7:]
    if bearer_token != settings.STATIC_API_BEARER:
        return JsonResponse({"error": "Invalid authorization"}, status=401)

    # Parse nonce from body
    try:
        body = json.loads(request.body)
        nonce = body.get("nonce", "")
    except (json.JSONDecodeError, AttributeError):
        return JsonResponse({"error": "Invalid request body"}, status=400)

    if not nonce:
        return JsonResponse({"error": "Missing nonce"}, status=400)

    # Look up and consume nonce
    cache_key = f"broker_nonce:{nonce}"
    with timings.span("cache_lookup"):
        nonce_data = cache.get(cache_key)

    if not nonce_data:
        return JsonResponse(
            {"error": "Nonce expired or not found"}, status=410
        )

    # Delete nonce immediately to prevent replay
    with timings.span("cache_delete"):
        cache.delete(cache_key)

    response = JsonResponse({"valid": True, "sub": nonce_data.get("sub", "")})
    apply_header(response, timings)
    return response


def _no_session_url(return_to: str, final_redirect: str) -> str:
    """Build the return_to URL carrying ``no_session=1`` (the "not logged in"
    broker contract). Kept as a helper so the normal not-logged-in path and the
    maintenance-mode short-circuit emit exactly the same URL."""
    separator = "&" if "?" in return_to else "?"
    no_session_url = f"{return_to}{separator}no_session=1"
    if final_redirect:
        no_session_url += f"&final_redirect={urlquote(final_redirect, safe='')}"
    return no_session_url


@require_http_methods(["GET"])
def silent_login(request):
    """
    Silent SSO check for broker apps.

    If the user has an active authenticated session, generates a broker
    token and redirects to return_to with it. Otherwise redirects to
    return_to with no_session=1.

    Does not create or modify session state.
    """
    timings = TimingCollector()
    return_to = request.GET.get("return_to", "")
    final_redirect = request.GET.get("final_redirect", "")

    with timings.span("validate"):
        return_to_ok = bool(return_to) and validate_return_to(return_to)
    if not return_to_ok:
        # No safe URL to bounce back to: log and send the browser to the
        # configured fallback (e.g. a public homepage) instead of leaving
        # the user staring at a JSON error.
        logger.warning(
            "silent_login: missing or invalid return_to=%r, "
            "redirecting to fallback",
            return_to,
        )
        response = redirect(settings.BROKER_FALLBACK_REDIRECT_URL)
        response["Cache-Control"] = "no-store"
        return response

    if MaintenanceMode.is_active():
        # Read-only maintenance: report "not logged in" so dependent apps
        # bounce back to themselves cleanly rather than crashing. No token is
        # minted and no session state is touched.
        response = redirect(_no_session_url(return_to, final_redirect))
        response["Cache-Control"] = "no-store"
        return response

    if request.user.is_authenticated:
        userinfo = request.session.get("oidc_userinfo", {})
        if userinfo and userinfo.get("sub"):
            with timings.span("sub_lookup"):
                sub_association = (
                    SubAssociation.objects.select_related("profile")
                    .filter(sub=userinfo["sub"])
                    .first()
                )
            if sub_association:
                with timings.span("redirect_build"):
                    broker_url = build_broker_redirect(
                        userinfo,
                        return_to,
                        sub_association.profile,
                        final_redirect=final_redirect,
                    )
                if broker_url:
                    response = redirect(broker_url)
                    response["Cache-Control"] = "no-store"
                    apply_header(response, timings)
                    return response

    response = redirect(_no_session_url(return_to, final_redirect))
    response["Cache-Control"] = "no-store"
    apply_header(response, timings)
    return response


# ruff: noqa: PLR0913
# ruff: noqa: C901
def app_logout(
    request,
    redirect_behaviour: RedirectBehaviour = RedirectBehaviour.REDIRECT,
    user_name=None,
    user_agent=None,
    apps=None,
    flush_behaviour: FlushLogoutBehaviour = FlushLogoutBehaviour.FLUSH_LOGOUT,
):
    """
    Log the user out of all sessions sharing this user agent.

    NB: user_agent is not currently used.
    """

    if not apps:
        apps = settings.CILOGON_APP_LIST

    # An important note: CILogon does not support the end_session_endpoint
    # hence we have to revoke keys manually to do full federated logout

    # 1. Pull off the ID Token so we can hint it to CILogon
    token = request.session.get("oidc_token", {})

    # 2. Find the OP's end_session_endpoint in the metadata
    client = oauth.create_client("cilogon")
    client.load_server_metadata()
    revocation_endpoint = client.server_metadata.get("revocation_endpoint")

    # get current username
    user_name = user_name if user_name else request.user.username

    user_agent = (
        user_agent if user_agent else request.headers.get("user-agent", "")
    )

    # Bail if we have no user to log out. Without this, anonymous /logout/
    # traffic (browser prefetch, drive-by GETs, etc.) would otherwise run
    # the token-revocation and session-enumeration loop with user_name=""
    # and could match/delete TokenUserAgentAssociations rows.
    if not user_name:
        logger.warning(
            "app_logout called without a resolvable user_name; skipping"
        )
        if redirect_behaviour == RedirectBehaviour.REDIRECT:
            return redirect("/")
        return None

    logger.debug(
        "Logging out user %s with user agent %s on %s. NB: user_agent "
        "is ignored. User will be logged out on all user agents.",
        user_name,
        user_agent,
        apps,
    )

    # send api requests to logout
    if flush_behaviour == FlushLogoutBehaviour.FLUSH_LOGOUT:
        msg = f"Flushing logout behaviour to all endpoints for {user_name}"
        logger.info(msg)
        logout_all_endpoints_sync(username=user_name, request=request)
    else:
        msg = f"Not flushing as behaviour is set to { flush_behaviour }"
        logger.info(msg)

    # get all token associations for this user
    token_associations = TokenUserAgentAssociations.objects.filter(
        app__in=apps,
        user_name=user_name,
    )

    if token_associations.exists():
        # Build a flat list of (token_value, token_type_hint) work items
        # spanning every association plus the current session's token, then
        # fan out the HTTP POSTs across a ThreadPoolExecutor. Each
        # revoke_single_token call has its own bounded timeout
        # (CILOGON_REVOCATION_TIMEOUT) so a stalled IDP cannot extend the
        # overall response.
        work_items: list[tuple[str, str]] = []
        for assoc in token_associations:
            work_items.append((assoc.refresh_token, "refresh_token"))
            work_items.append((assoc.access_token, "access_token"))
        work_items.append((token.get("refresh_token", ""), "refresh_token"))
        work_items.append((token.get("access_token", ""), "access_token"))

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [
                executor.submit(
                    revoke_single_token,
                    client=client,
                    revocation_url=revocation_endpoint,
                    token_with_privilege=token,
                    token_value=value,
                    token_type_hint=hint,
                )
                for value, hint in work_items
            ]
            for future in as_completed(futures):
                try:
                    future.result()
                except (
                    TypeError,
                    KeyError,
                    ValueError,
                    OAuthError,
                    requests.RequestException,
                ):
                    logger.warning("Unable to revoke a token during logout")

        # delete these token associations that have now been revoked
        delete_associations(token_associations)

    # Kill the local Django session immediately
    try:
        user = User.objects.get(username=user_name)
    except User.DoesNotExist:
        msg = f"Unable to find correlating user for logout request {user_name}"
        logger.warning(msg)
        user = None

    if user:
        msg = (
            f"Logging out {user_name} (ID: {user.id}) locally "
            f"and deleting all sessions"
        )
        logger.info(msg)

        # ends the sessions in the cache as well as the session table
        ended = delete_sessions_for_user(user)
        logger.info("Killed %s session(s) for %s", ended, user_name)

    logout(request)

    if redirect_behaviour == RedirectBehaviour.REDIRECT:
        # redirect the user to the home page
        # TODO: proper redirect
        return redirect("/")

    return None


@login_required
@require_http_methods(["POST"])
def logout_view(request):
    """
    Public /logout/ URL view.

    Restricts logout to authenticated POST requests so that browser
    prefetch, link-preview crawlers and drive-by GETs cannot trigger the
    full logout pipeline. Delegates the actual work to app_logout(), which
    revokes tokens, notifies the logout endpoints and deletes every session
    the user holds in the shared store (so a logout on any host, including a
    broker-client satellite, propagates to all the others).

    Also clears the broker-client silent-login marker so a satellite host
    re-checks the hub on the next page view instead of waiting for the
    marker to expire — reflecting this logout, and any later login made
    elsewhere, promptly.
    """
    response = app_logout(request)
    if response is not None:
        response.delete_cookie(settings.BROKER_CLIENT_SSO_COOKIE)
    return response


@staff_member_required
def manage_roles(request, user_name):

    # first, get a profile object
    profile = get_object_or_404(Profile, username=user_name)

    if request.method == "POST":
        # remove an override
        if role_to_delete := request.POST.get("role_to_delete"):
            if role_to_delete in profile.role_overrides:
                msg = f"Removed role {role_to_delete} from {profile.username}"
                logger.info(msg)
                profile.role_overrides.remove(role_to_delete)
                profile.save()
        if role_to_add := request.POST.get("role_to_add"):
            if role_to_add not in profile.role_overrides:
                msg = f"Added role {role_to_add} to {profile.username}"
                logger.info(msg)
                profile.role_overrides.append(role_to_add)
                profile.role_overrides = sorted(profile.role_overrides)
                profile.save()

        # remove a legacy Comanage role
        if comanage_to_delete := request.POST.get("comanage_role_to_delete"):
            msg = (
                f"Removed Comanage role {comanage_to_delete}"
                f" from {profile.username}"
            )
            logger.info(msg)
            _remove_comanage_role(profile, comanage_to_delete)

    # build the organizations, after syncing the profile
    final_orgs_api = _build_organizations_list(profile=profile, api_only=True)
    final_orgs = _build_organizations_list(profile=profile, api_only=False)
    final_orgs_manual = [
        final_org
        for final_org in final_orgs
        if final_org not in final_orgs_api
    ]

    co_manage_roles = Role.objects.filter(person__user=profile)

    # build a context
    context = {
        "memberships_api": final_orgs_api,  # memberships from APIs
        "memberships_manual": final_orgs_manual,  # memberships added manually
        "memberships_applied": final_orgs,  # all memberships as applied
        "profile": profile,
        "co_manage_roles": co_manage_roles,
    }

    return render(request, "cilogon/roles.html", context)


@login_required
def manage_login(request, username):

    # first, get a profile object
    try:
        # for regular users, always fetch their own profile
        if not request.user.is_staff:
            username = request.user.username

        profile = Profile.objects.get(username=username)
    except Profile.DoesNotExist:
        profile = None

    # handle POST options
    if request.method == "POST":
        # remove a secondary email
        if request.POST.get("email_remove"):
            _remove_secondary_email(profile, request)
            return redirect(reverse("manage_login", args=[username]))

        # add a new secondary email
        if request.POST.get("new_email"):
            if _add_secondary_email(profile, request):
                return redirect(
                    reverse("manage_login", args=[username])
                    + "?new_email=true"
                )
            return redirect(
                reverse("manage_login", args=[username]) + "?error=true"
            )

        # make an email primary
        if request.POST.get("email_primary"):
            _make_email_primary(profile, request)
            return redirect(reverse("manage_login", args=[username]))

        # remove an IDP owned by the user (default action on POST if not
        # handled above)
        idp_id = request.POST.get("idp_id")
        sas = SubAssociation.objects.filter(
            id=idp_id, profile__username=request.user.username
        )
        sas.delete()

    # get the subs from the db
    subs = SubAssociation.objects.filter(profile__username=username)

    # build the organizations, after syncing the profile
    final_orgs = _build_organizations_list(profile)

    # determine the self-service networks that the user is not a member of
    open_networks = settings.OPEN_REGISTRATION_NETWORKS
    open_networks_user_not_enrolled = [
        network for network in open_networks if network[0] not in final_orgs
    ]

    # build an alert message if needed
    msg = ""
    new_email_msg = request.GET.get("new_email", "")
    error_msg = request.GET.get("error", "")

    if new_email_msg:
        msg = (
            "We have sent an email to your new email address. "
            "Please check your inbox and click the link to verify it."
        )

    if error_msg:
        msg = "This email address is already in use"

    # pair each membership code with its human display name; the code is
    # still needed for the leave action and the open-network check
    memberships = [
        (org, resolve_network_display_name(org)) for org in final_orgs
    ]

    # build a context
    context = {
        "login_methods": subs,
        "memberships": memberships,
        "profile": profile,
        "msg": msg,
        "networks": open_networks_user_not_enrolled,
        "open_networks": [open_network[0] for open_network in open_networks],
    }

    return render(request, "cilogon/manage.html", context)


@login_required
@require_http_methods(["POST"])
def self_join_network(request, username, network):
    # check the network allows users to subscribe
    profile, username = (
        get_profile_and_username_and_check_open_network_security(
            network, request, username
        )
    )

    # add the network to the profile (only if not already a member)
    if network not in profile.role_overrides:
        profile.role_overrides.append(network)
        profile.save()

    return redirect(reverse("manage_login", args=[username]))


def get_profile_and_username_and_check_open_network_security(
    network, request: WSGIRequest | Any, username: str | Any
) -> tuple[Profile, str]:
    if not any(
        open_network[0] == network
        for open_network in settings.OPEN_REGISTRATION_NETWORKS
    ):
        raise Http404

    # get a profile object
    if not request.user.is_staff:
        username = request.user.username

    try:
        profile = Profile.objects.get(username=username)
    except Profile.DoesNotExist:
        profile = None

    if not profile:
        raise Http404
    return profile, username


@login_required
@require_http_methods(["POST"])
def self_leave_network(request, username, network):
    profile, username = (
        get_profile_and_username_and_check_open_network_security(
            network, request, username
        )
    )

    if request.POST.get("membership_to_leave"):
        # Only remove if user is actually a member
        if network in profile.role_overrides:
            profile.role_overrides.remove(network)
            profile.save()

    return redirect(reverse("manage_login", args=[username]))


def _remove_comanage_role(profile: Profile, comanage_role_id):
    role = Role.objects.filter(id=comanage_role_id).first()
    if role:
        role.delete()


def _build_organizations_list(
    profile: Profile | None, api_only=False
) -> list[Any]:
    orgs = {}
    if profile:
        # initiate an external sync
        orgs = ExternalSync.sync(profile=profile, cache=False)
    else:
        return []

    final_orgs = []
    for org, is_member in orgs.items():
        # if the user is a member of the org, add it to the list
        if is_member:
            final_orgs.append(org)

    if api_only:
        return final_orgs

    # add any manual memberships
    for org in profile.role_overrides:
        if org not in final_orgs:
            final_orgs.append(org)

    return final_orgs


def _remove_secondary_email(profile: Profile | None, request):
    email = normalize_email(request.POST.get("email_remove", ""))
    if email and email in profile.emails:
        profile.emails.remove(email)
        profile.save()


def _add_secondary_email(profile: Profile | None, request):
    email = normalize_email(request.POST.get("new_email", ""))

    # check the email doesn't exist somewhere else
    profiles = Profile.objects.filter(email=email)
    if profiles.exists():
        messages.error(request, "Email already in use")
        return False

    profiles = Profile.objects.filter(emails__contains=[email])

    if profiles.exists():
        messages.error(request, "Email already in use")
        return False

    # send a verification email
    send_new_email_verify(email, profile, request)
    return True


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def new_email_verified(request, secret_key):
    """
    Add a secondary email after the user clicks the verification link.

    GET / HEAD render an interstitial confirmation page that does NOT
    consume the token; POST consumes the token and appends the email.
    This split defends against email link-safety scanners (Mimecast,
    ProofPoint URL Defender, MS Defender SafeLinks, etc.) that pre-fetch
    URLs with GET before the human ever clicks.
    """

    try:
        verify: EmailVerification = EmailVerification.objects.get(
            secret_uuid=secret_key
        )
    except EmailVerification.DoesNotExist:
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "new_email"},
            status=410,
        )

    if verify.flow != EmailVerification.Flow.NEW_EMAIL:
        # an activation link: it does something else entirely, and is left
        # untouched for its proper use
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "new_email"},
            status=410,
        )

    if (
        verify.profile is None
        or verify.profile.username != request.user.username
    ):
        # Whoever receives the email must also be signed in to the account
        # that asked for the address. Without this, anybody sent the link
        # by mistake could attach their address to somebody else's account.
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "new_email", "wrong_account": True},
            status=403,
        )

    if verify.is_expired():
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "new_email", "expired": True},
            status=410,
        )

    if request.method in ("GET", "HEAD"):
        return render(
            request,
            "cilogon/verification_confirm.html",
            {
                "flow": verify.flow,
                "action_url": reverse("new_email", args=[secret_key]),
                "account": verify.profile.username,
                "new_address": verify.sub,
            },
        )

    # POST: consume token and append email
    complete_new_email(verify)

    return redirect(reverse("manage_login", args=[request.user.username]))


def _make_email_primary(profile: Profile | None, request):
    email = normalize_email(request.POST.get("email_primary", ""))

    # Only proceed if email is valid and in the secondaries list
    if not email or email not in profile.emails:
        return

    old_email = profile.email

    # first, add the existing primary to the secondaries
    if profile.email and profile.email not in profile.emails:
        profile.emails.append(profile.email)
        profile.emails = sorted(profile.emails)

    # now add the old secondary as the primary email
    profile.email = email

    # remove the new primary from the secondaries
    profile.emails.remove(email)

    # sort the emails
    profile.emails = sorted(profile.emails)

    # save the object
    profile.save()

    # Update the subscriber's email in Mailchimp before syncing to WordPress,
    # so the WP cron script doesn't treat the new email as a new subscriber
    hcommons_update_user_email_in_mailchimp(old_email, email)

    sync_email_to_wordpress(username=profile.username, email=profile.email)


@transaction.atomic
def register(request):
    # first, see whether we have an unassociated user
    userinfo_is_valid: bool
    userinfo: dict | None
    userinfo_is_valid, userinfo = get_secure_userinfo(request)

    # if the userinfo is not valid, redirect to login
    if not userinfo_is_valid:
        return redirect(reverse("login"))

    # check the user is not properly logged in and redirect if so
    user = request.user
    if user and user.is_authenticated:
        return redirect(reverse("my_profile"))

    context = {"cilogon_sub": userinfo.get("sub", "")}

    # Check that we have a valid cilogon_sub before proceeding
    if not context["cilogon_sub"]:
        logger.error("The sub was not passed to the register view")
        return render(request, "cilogon/registration_error.html")

    # Load terms of service content for the registration form
    terms_page = SitePage.objects.filter(slug="terms-of-service").first()
    if terms_page:
        context["terms_content"] = terms_page.body
        context["terms_title"] = terms_page.title

    # Load open registration networks for optional membership
    context["open_networks"] = settings.OPEN_REGISTRATION_NETWORKS

    if request.method == "POST":
        email, full_name, username = extract_form_data(
            context, request, userinfo
        )

        errored = False
        errored = validate_form(email, full_name, request, username)

        if not request.POST.get("accept_terms"):
            errored = True
            messages.error(request, "You must accept the terms and conditions")

        if errored:
            # As well as the pop-up notification, flag a reserved username
            # inline above the field so the rejection is unmissable.
            context["username_reserved"] = bool(
                username
            ) and username_is_reserved(username, get_reserved_patterns())
            return render(request, "cilogon/new_user.html", context)

        # Sanitize the full name before storage (defense in depth)
        sanitized_name = sanitize_full_name(full_name)

        # Explicit pre-creation checks to catch race conditions early
        # (validate_form already checks, but a double-click can slip through)
        if Profile.objects.filter(username=username).exists():
            messages.error(request, "This username already exists")
            return render(request, "cilogon/new_user.html", context)

        if Profile.objects.filter(email__iexact=email).exists():
            messages.error(request, "This email already exists")
            return render(request, "cilogon/new_user.html", context)

        if Profile.objects.filter(emails__contains=[email]).exists():
            messages.error(request, "This email already exists")
            return render(request, "cilogon/new_user.html", context)

        if User.objects.filter(username=username).exists():
            messages.error(request, "This username already exists")
            return render(request, "cilogon/new_user.html", context)

        # Collect selected networks from the form
        selected_networks = [
            network_code
            for network_code, *_ in settings.OPEN_REGISTRATION_NETWORKS
            if request.POST.get(f"network_{network_code}")
        ]

        try:
            # Create the Profile object with any selected network memberships
            profile = Profile.objects.create(
                name=sanitized_name,
                username=username,
                email=email,
                role_overrides=sorted(selected_networks),
            )

            # Create the corresponding Django User
            User.objects.create(username=username, email=email)

            # Do NOT create SubAssociation yet - wait for email verification
            # Do NOT log in yet - wait for email verification
        except IntegrityError:
            # Race condition: another request created the user between our
            # check and creation. Do NOT log in - just show error and return.
            msg = (
                "IntegrityError during registration for username=%s email=%s "
                "(likely double-submit race condition)"
            )
            logger.warning(
                msg,
                username,
                email,
            )
            err_message = (
                "This account was just created. Please try logging "
                "in instead."
            )
            messages.error(
                request,
                err_message,
            )
            return render(request, "cilogon/new_user.html", context)

        # Send email verification - user must confirm before they can log in
        send_registration_verification_email(
            email=email,
            profile=profile,
            cilogon_sub=context["cilogon_sub"],
            request=request,
            idp_name=userinfo.get("idp_name", ""),
            userinfo=userinfo,
        )

        # Redirect to confirmation page (tell user to check their email)
        return redirect(reverse("confirm"))

    return render(request, "cilogon/new_user.html", context)


def extract_form_data(context, request, userinfo):
    # get the form data; normalise the email so every downstream lookup
    # and the eventual stored value is canonical (lowercase, stripped)
    email = normalize_email(request.POST.get("email", None))
    username = request.POST.get("username", None)
    full_name = request.POST.get("full_name", None)

    first_name = None
    last_name = full_name

    if full_name:
        try:
            parts = full_name.split(" ")
            first_name = parts[0]
            last_name = " ".join(parts[1:]) if len(parts) > 1 else ""
        except (IndexError, AttributeError):
            first_name = None
            last_name = full_name

    context.update(
        {
            "email": request.POST.get("email", userinfo.get("email", "")),
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
            "userinfo": userinfo,
        }
    )
    return email, full_name, username


def validate_form(email, full_name, request, username):
    """
    Validate registration form inputs.

    This function uses constant-time patterns to prevent user enumeration
    attacks via timing analysis. All database checks are performed regardless
    of earlier validation failures to ensure consistent response times.
    """
    errored = False
    start_time = time.monotonic()

    # Always work with the canonical (lowercase) form. Callers may forget,
    # so we normalise here defensively.
    email = normalize_email(email)

    # check none of these are blank
    if not email or not username or not full_name:
        errored = True
        messages.error(request, "Please fill in all fields")
        # Early return since we can't validate empty values
        # Add timing normalization even on early return
        _normalize_validation_timing(start_time)
        return errored

    # Validate email format using Django's EmailValidator
    try:
        validate_email(email)
    except DjangoValidationError:
        errored = True
        messages.error(request, "Please enter a valid email address")

    # Validate username: alphanumeric, underscores, hyphens only
    # Length between 3 and 30 characters
    username_pattern = r"^[a-zA-Z0-9_-]{3,30}$"
    if not re.match(username_pattern, username):
        errored = True
        messages.error(
            request,
            "Username must be 3-30 characters and contain only letters, "
            "numbers, underscores, and hyphens",
        )

    # Reject usernames reserved for the platform or its staff. The list is
    # static configuration (not per-user data), so there is no enumeration
    # concern in checking it inline.
    if username and username_is_reserved(username, get_reserved_patterns()):
        errored = True
        messages.error(
            request,
            "That username isn't available - it's reserved for the platform "
            "or its staff. Please choose a different one.",
        )

    # Validate full name: reasonable length and no HTML/script tags
    # Strip any HTML tags for XSS prevention
    if len(full_name) > MAX_FULL_NAME_LENGTH:
        errored = True
        messages.error(
            request,
            f"Full name must be {MAX_FULL_NAME_LENGTH} characters or less",
        )

    # Check for HTML/script injection attempts
    if _contains_html_or_script(full_name):
        errored = True
        messages.error(
            request, "Full name contains invalid characters or formatting"
        )

    # Check email/username existence using exists() for more consistent timing.
    # Always run all three queries regardless of earlier validation failures
    # to prevent enumeration via timing differences.
    email_exists_primary = Profile.objects.filter(email__iexact=email).exists()
    email_exists_secondary = Profile.objects.filter(
        emails__contains=[email]
    ).exists()
    username_exists = Profile.objects.filter(username=username).exists()

    if email_exists_primary or email_exists_secondary:
        errored = True
        messages.error(request, "This email already exists")

    if username_exists:
        errored = True
        messages.error(request, "This username already exists")

    # Add timing normalization to make response times consistent
    _normalize_validation_timing(start_time)

    return errored


def _normalize_validation_timing(start_time: float, target_ms: float = 100.0):
    """
    Normalize validation timing to prevent timing-based enumeration attacks.

    Ensures the validation function takes a minimum consistent time by adding
    a small sleep if needed, plus a random jitter to obscure timing patterns.

    Args:
        start_time: The monotonic time when validation started.
        target_ms: Target minimum time in milliseconds (default 100ms).
    """
    elapsed = (time.monotonic() - start_time) * 1000  # Convert to ms
    remaining = target_ms - elapsed

    if remaining > 0:
        # Sleep for the remaining time to reach target
        time.sleep(remaining / 1000)

    # Add small random jitter (0-10ms) to further obscure timing
    jitter_ms = secrets.randbelow(11)
    time.sleep(jitter_ms / 1000)


def _contains_html_or_script(text: str) -> bool:
    """
    Check if text contains HTML tags or script injection attempts.
    Returns True if potentially dangerous content is found.
    """
    if not text:
        return False

    # Check for HTML tags (including self-closing)
    html_pattern = r"<[^>]+>"
    if re.search(html_pattern, text):
        return True

    # Check for common XSS patterns
    xss_patterns = [
        r"javascript:",
        r"on\w+\s*=",  # onclick, onerror, etc.
        r"data:",
        r"vbscript:",
    ]
    text_lower = text.lower()
    return any(re.search(pattern, text_lower) for pattern in xss_patterns)


def sanitize_full_name(full_name: str) -> str:
    """
    Sanitize a full name by escaping HTML entities and trimming.
    Use this when displaying user-provided names.
    """
    if not full_name:
        return ""

    # Escape HTML entities
    sanitized = html.escape(full_name.strip())

    # Limit length
    return sanitized[:MAX_FULL_NAME_LENGTH]


# ruff: noqa: PLR0911
def association(request):
    """
    The association view
    :param request: the request
    """

    # first, see whether we have an unassociated user
    userinfo_is_valid: bool
    userinfo: dict | None
    userinfo_is_valid, userinfo = get_secure_userinfo(request)

    # if the userinfo is not valid, redirect to login
    if not userinfo_is_valid:
        return redirect(reverse("login"))

    # check the user is not properly logged in and redirect if so
    user = request.user
    if user and user.is_authenticated:
        return redirect(reverse("my_profile"))

    context = {
        "cilogon_sub": userinfo.get("sub", ""),
        "open_networks": settings.OPEN_REGISTRATION_NETWORKS,
    }

    # Check that we have a valid cilogon_sub before proceeding
    if not context["cilogon_sub"]:
        logger.error("The sub was not passed to the association view")
        return render(request, "cilogon/registration_error.html")

    # Load terms of service content for the registration form
    terms_page = SitePage.objects.filter(slug="terms-of-service").first()
    if terms_page:
        context["terms_content"] = terms_page.body
        context["terms_title"] = terms_page.title

    # check if we have an email POSTed
    if request.method == "POST":
        email = normalize_email(request.POST.get("email"))
        if email:
            # search for a Profile with this email
            profile = Profile.objects.filter(email__iexact=email).first()

            # if we have a profile, generate a UUID4
            if profile:
                # Send to the address the account holds, never to what was
                # typed. The lookup above ignores case, and the database's
                # idea of that can match look-alike letters, which would
                # otherwise put the link in a stranger's inbox.
                associate_with_existing_profile(
                    profile.email, profile, request, userinfo
                )
                # render to the confirm page
                return redirect(reverse("confirm"))
            # check for other emails
            profile = Profile.objects.filter(emails__contains=[email]).first()

            # if we have a profile, generate a UUID4
            if profile:
                # an exact match, so the typed address is the stored one
                associate_with_existing_profile(
                    email, profile, request, userinfo
                )
                # render to the confirm page
                return redirect(reverse("confirm"))

            # if we get here, this is a new user
            msg = f"Could not find a profile with that email {email}"
            logger.info(msg)

            context.update({"error": "No profile found with that email"})
            context.update(
                {
                    "email": userinfo.get("email", ""),
                    "first_name": userinfo.get("given_name", ""),
                    "last_name": userinfo.get("family_name", ""),
                    "userinfo": userinfo,
                }
            )

        return render(request, "cilogon/new_user.html", context)

    return render(request, "cilogon/association.html", context)


# The longest name, or name of a provider, shown to somebody who is deciding
# whether to approve a login.
CLAIM_LIMIT = 100

# Anything in a name that an email program or a reader would take for a link.
_LOOKS_LIKE_A_LINK = re.compile(
    r"://|www\.|[a-z0-9-]\.[a-z]{2,}", re.IGNORECASE
)


def _clean_claim(value, limit: int = CLAIM_LIMIT) -> str:
    """
    One line of plain text, of limited length, from something a login
    provider said. Anything that is not text becomes nothing.
    """
    if not isinstance(value, str):
        return ""

    printable = "".join(ch if ch.isprintable() else " " for ch in value)
    return " ".join(printable.split())[:limit].strip()


def describe_login(userinfo: dict | None) -> dict:
    """
    What the login provider says about whoever is signed in, for showing to
    the person asked to approve that login: where it is from, and the name
    and email address the provider gives for it.

    None of it can be trusted. Many providers let people set their name to
    anything, and it is shown to somebody making a security decision, so it
    is cut down to something that cannot carry a message: one short line,
    no links, and an address only if it is one.
    """
    userinfo = userinfo or {}

    name = _clean_claim(userinfo.get("name")) or _clean_claim(
        " ".join(
            part
            for part in (
                _clean_claim(userinfo.get("given_name")),
                _clean_claim(userinfo.get("family_name")),
            )
            if part
        )
    )
    if _LOOKS_LIKE_A_LINK.search(name):
        name = ""

    email = _clean_claim(userinfo.get("email"), limit=254)
    try:
        validate_email(email)
    except DjangoValidationError:
        email = ""

    return {
        "idp_name": _clean_claim(userinfo.get("idp_name")),
        "name": name,
        "email": email,
    }


def send_new_email_verify(email, profile, request):
    uuid = uuid4().hex

    # create a new EmailVerification entry
    _ = EmailVerification.objects.create(
        secret_uuid=uuid,
        profile=profile,
        sub=email,
        flow=EmailVerification.Flow.NEW_EMAIL,
    )

    # replace the email for testing purposes
    email = sanitize_email_for_dev(email)

    # send an email
    send_knowledge_commons_email(
        recipient_email=email,
        context_data={
            "uuid": uuid,
            "request": request,
            "username": profile.username if profile else "",
        },
        template_file="mail/add_new_email.html",
        subject="Confirm a new email address for your Knowledge Commons "
        "account",
    )

    # delete any expired existing EmailVerification entries
    EmailVerification.garbage_collect()


def send_registration_verification_email(
    email, profile, cilogon_sub, request, idp_name="", userinfo=None
):
    """
    Send a verification email for new user registration.

    The user must click the link to verify their email before they can log in.
    This creates an EmailVerification with the cilogon sub, which will be used
    to create the SubAssociation when they click the link.
    """

    uuid = uuid4().hex

    login = describe_login({"idp_name": idp_name, **(userinfo or {})})

    # create a new EmailVerification entry
    verification = EmailVerification.objects.create(
        secret_uuid=uuid,
        profile=profile,
        sub=cilogon_sub,
        idp_name=idp_name,
        flow=EmailVerification.Flow.REGISTRATION,
    )

    # for an admin who is later asked to verify this by hand
    record_requester(verification, login)

    # replace the email for testing purposes
    email = sanitize_email_for_dev(email)

    # send an email
    send_knowledge_commons_email(
        recipient_email=email,
        context_data={
            "uuid": uuid,
            "request": request,
            "username": profile.username,
            "login": login,
        },
        template_file="mail/verify_registration.html",
        subject="Activate your Knowledge Commons account",
    )

    # delete any expired existing EmailVerification entries
    EmailVerification.garbage_collect()


def associate_with_existing_profile(email, profile, request, userinfo):
    uuid = uuid4().hex

    login = describe_login(userinfo)

    # create a new EmailVerification entry
    verification = EmailVerification.objects.create(
        secret_uuid=uuid,
        profile=profile,
        sub=userinfo.get("sub", ""),
        idp_name=userinfo.get("idp_name", ""),
        flow=EmailVerification.Flow.LOGIN_LINK,
    )

    # for an admin who is later asked to verify this by hand
    record_requester(verification, login)

    # replace the email for testing purposes
    email = sanitize_email_for_dev(email)

    # send an email
    send_knowledge_commons_email(
        recipient_email=email,
        context_data={
            "uuid": uuid,
            "request": request,
            "username": profile.username,
            "login": login,
        },
        template_file="mail/associate.html",
        subject="Confirm a new login for your Knowledge Commons account",
    )

    # delete any expired existing EmailVerification entries
    EmailVerification.garbage_collect()


def _asked_from_this_browser(request, verify: EmailVerification) -> bool:
    """
    Whether this browser is signed in at CILogon with the very login that a
    pending verification would link.

    Anybody can ask to link their login to an account by typing in its
    email address, and the link then goes to the account's owner. Holding
    the link is therefore not enough to confirm it: the owner could be
    talked into approving a stranger's login, and whoever else reads the
    mailbox could use it to get in. Only the browser that proved, at
    CILogon, that it controls the login may confirm.
    """
    userinfo = request.session.get("oidc_userinfo") or {}
    sub = userinfo.get("sub")
    return isinstance(sub, str) and bool(sub.strip()) and sub == verify.sub


class LoginLinkedElsewhereError(Exception):
    """
    The login a pending verification would link is already linked to a
    different account.
    """


def _is_linked_to(sub: str, profile: Profile | None) -> bool:
    """
    Whether this login is linked to exactly this account.

    Accounts are compared by primary key and nothing else: two accounts
    with the same name or email address are still different accounts.
    """
    if profile is None or profile.pk is None:
        return False

    return SubAssociation.objects.filter(
        sub=sub, profile__isnull=False, profile_id=profile.pk
    ).exists()


def _spend(verify: EmailVerification) -> None:
    """
    Remove a completed verification, along with any other pending requests
    to link the same login to the same account: they have nothing left to
    do.
    """
    spares = EmailVerification.objects.filter(
        sub=verify.sub,
        profile=verify.profile,
        flow__in=[
            EmailVerification.Flow.REGISTRATION,
            EmailVerification.Flow.LOGIN_LINK,
        ],
    )
    finished = {verify.pk, *spares.values_list("pk", flat=True)}

    verify.delete()
    spares.delete()

    # and the notes of who asked for them
    forget_requesters(finished)


def complete_activation(verify: EmailVerification) -> Profile:
    """
    Do what clicking an activation link does, short of logging anybody in.

    Handles two flows:
    1. New user registration verification (first SubAssociation for profile)
    2. Existing user adding a new login method (additional SubAssociation)

    Shared by the emailed link and by the admin, which verifies people by
    hand when the email never reaches them.
    """
    profile = verify.profile
    sub = verify.sub
    idp_name = verify.idp_name

    # Check if this is a new registration (no existing SubAssociations)
    is_new_registration = not SubAssociation.objects.filter(
        profile=profile
    ).exists()

    # create a sub association
    try:
        # in its own savepoint, so that a refusal by the database does not
        # also undo the rest of the request
        with transaction.atomic():
            SubAssociation.objects.create(
                sub=sub,
                profile=profile,
                idp_name=idp_name,
            )
    except IntegrityError:
        # The login is already linked: a second emailed link, or the same
        # one confirmed twice. That is only "already done" if it is linked
        # to this very account.
        if not _is_linked_to(sub, profile):
            if SubAssociation.objects.filter(sub=sub).exists():
                logger.warning(
                    "Refused verification %s: its login is already linked "
                    "to a different account",
                    verify.pk,
                )
                raise LoginLinkedElsewhereError from None
            # not about who the login belongs to after all
            raise

        _spend(verify)
        return profile

    # delete the verification as it's no longer needed, along with any
    # spare ones asking for the same thing
    _spend(verify)

    # send a message to the webhooks
    send_association_message(sub=sub, kc_id=profile.username)

    # For new registrations, run the post-registration tasks
    if is_new_registration:
        # Note that we do NOT send an API call to update the email in WordPress
        # because the account in WordPress is only created when the user logs
        # in there
        """
        sync_email_to_wordpress(
            username=profile.username, email=profile.email
        )
        """

        # Add the user to Mailchimp
        hcommons_add_new_user_to_mailchimp(profile.username)

        # Send webhooks to other services
        ExternalSync.sync(profile=profile, send_webhook=True)

    return profile


def complete_new_email(verify: EmailVerification) -> Profile:
    """
    Do what clicking an "add this email" link does: consume the token and
    add the address to the profile's secondary emails.
    """
    profile = verify.profile

    new_secondary = normalize_email(verify.sub) or ""
    if new_secondary and new_secondary not in profile.emails:
        profile.emails.append(new_secondary)
        profile.emails = sorted(profile.emails)
        profile.save()

    verify.delete()

    return profile


def complete_verification(verify: EmailVerification) -> Profile:
    """
    Complete a pending verification, whichever kind it is.
    """
    if verify.flow == EmailVerification.Flow.NEW_EMAIL:
        return complete_new_email(verify)

    return complete_activation(verify)


def user_updated(request):
    """
    A view that simulates the remote webhook for local testing purposes
    :param request: the request
    """
    return JsonResponse({"status": "OK"}, status=200)


def confirm(request):
    """
    The confirmation of email view
    :param request: the request
    """
    return render(request, "cilogon/confirm.html", {})


@require_http_methods(["GET", "HEAD", "POST"])
def activate(request, secret_key: str):
    """
    The activation view clicked by a user from email.

    Handles two flows:
    1. New user registration verification (first SubAssociation for profile)
    2. Existing user adding a new login method (additional SubAssociation)

    GET / HEAD render an interstitial confirmation page that does NOT
    consume the token; POST consumes the token and runs side effects.
    The split defends against email link-safety scanners (Mimecast,
    ProofPoint URL Defender, MS Defender SafeLinks, etc.) that pre-fetch
    URLs with GET before the human ever clicks. Missing or expired
    tokens render a friendly invalid-link page (HTTP 410 Gone).
    """

    try:
        verify: EmailVerification = EmailVerification.objects.get(
            secret_uuid=secret_key
        )
    except EmailVerification.DoesNotExist:
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "activate"},
            status=410,
        )

    if verify.flow == EmailVerification.Flow.NEW_EMAIL:
        # An "add this email" link proves only that somebody can read mail
        # at an address. It must never link a login or sign anybody in.
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "new_email"},
            status=410,
        )

    if verify.is_expired():
        return render(
            request,
            "cilogon/verification_invalid.html",
            {"flow": "activate", "expired": True},
            status=410,
        )

    if not _asked_from_this_browser(request, verify):
        # Nothing is confirmed, consumed or revealed. Offer the way through
        # for the person who did ask but opened the link somewhere else.
        return render(
            request,
            "cilogon/verification_sign_in.html",
            {
                "idp_name": verify.idp_name,
                "login_url": f"{reverse('login')}?activation={secret_key}",
            },
            status=403,
        )

    if request.method in ("GET", "HEAD"):
        return render(
            request,
            "cilogon/verification_confirm.html",
            {
                # says exactly what confirming will do, and to which account
                "flow": verify.flow,
                "action_url": reverse("activate", args=[secret_key]),
                "account": verify.profile.username if verify.profile else "",
                "login": describe_login(
                    {
                        "idp_name": verify.idp_name,
                        **request.session.get("oidc_userinfo", {}),
                    }
                ),
            },
        )

    # POST: consume the token and run side effects
    try:
        profile = complete_activation(verify)
    except LoginLinkedElsewhereError:
        # nobody is logged in: the login belongs to a different account
        return render(
            request, "cilogon/verification_conflict.html", status=409
        )

    # Log the user in so they don't have to go through OAuth again
    try:
        user = User.objects.get(username=profile.username)
        login(request, user)
    except User.DoesNotExist:
        # User doesn't exist yet (shouldn't happen for new registrations
        # since we create it, but could happen for legacy associations)
        logger.warning(
            "User %s does not exist during activation",
            profile.username,
        )

    # redirect the user to their Profile page
    return redirect(reverse("my_profile"))


@require_http_methods(["GET", "POST"])
@transaction.atomic
@staff_member_required
def upload_csv_view(request):
    """
    Handles CSV upload, processes it in-memory with csv.DictReader,
    and renders a summary page.
    """
    society = "SAH"

    if request.method == "POST":
        form = UploadCSVForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = form.cleaned_data["csv_file"]

            # Read and decode the file into text
            # utf-8-sig handles BOM if present
            decoded = csv_file.read().decode("utf-8-sig")
            io_string = io.StringIO(decoded)

            reader = csv.DictReader(io_string)

            # first, iterate over all users with SAH in role_overrides
            users = Profile.objects.filter(role_overrides__contains=[society])

            output = []

            # temporarily remove flag from all users
            for user in users:
                user.role_overrides.remove(society)
                user.save()

                msg = f"Removed {society} from {user.username}"
                output.append(msg)
                logger.info(msg)

            processed_rows: list[dict[str, Any]] = []
            errors: list[dict[str, Any]] = []

            # now re-add the flag if in the spreadsheet
            for _, row in enumerate(reader, start=2):  # line 1 is header

                email = normalize_email(row.get("Email", None))

                if email:
                    try:
                        user = Profile.objects.get(email__iexact=email)
                    except Profile.DoesNotExist:
                        user = Profile.objects.filter(
                            emails__contains=[email]
                        ).first()

                        if not user:
                            msg = f"Profile for {email} does not exist"
                            output.append(msg)
                            logger.info(msg)
                            errors.append({"error": msg})
                            continue

                    # if here, user should be set
                    # Only add if not already present (avoid duplicates)
                    if society not in user.role_overrides:
                        user.role_overrides.append(society)
                        user.save()

                    msg = f"Added {society} to {user.username}"
                    output.append(msg)
                    logger.info(msg)

                processed_rows.append(row)

            headers = reader.fieldnames or []

            context = {
                "headers": headers,
                "preview_rows": processed_rows[:20],  # show first 20
                "total_rows": len(processed_rows),
                "error_count": len(errors),
                "errors": errors[:20],  # preview first 20 errors
                "output": output,
            }
            return render(request, "csv_import/result.html", context)
    else:
        form = UploadCSVForm()

    return render(request, "csv_import/upload.html", {"form": form})
