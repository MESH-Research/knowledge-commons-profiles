# ruff: noqa: E501
"""Base settings to build other settings files upon."""

import threading
from pathlib import Path

import environ

from knowledge_commons_profiles.sentry_release import sentry_release

BASE_DIR = Path(__file__).resolve(strict=True).parent.parent.parent
# knowledge_commons_profiles/
APPS_DIR = BASE_DIR / "knowledge_commons_profiles"
env = environ.Env()

READ_DOT_ENV_FILE = env.bool("DJANGO_READ_DOT_ENV_FILE", default=False)
if READ_DOT_ENV_FILE:
    # OS environment variables take precedence over variables from .env
    env.read_env(str(BASE_DIR / ".env"))

# BUILD / DEPLOY METADATA
# ------------------------------------------------------------------------------
# Baked into the container image at build time (CI -> Dockerfile ARG/ENV) so a
# running instance can report exactly what is deployed. Defaults to "unknown"
# off-CI (local dev, tests). Surfaced by the health endpoints.
GIT_SHA = env("GIT_SHA", default="unknown")
BUILD_TAG = env("BUILD_TAG", default="unknown")
APP_BRANCH = env("APP_BRANCH", default="unknown")
# The release every Sentry event is tagged with. CI registers the release
# under the same name, taken from the same function. None off-CI.
SENTRY_RELEASE = sentry_release(GIT_SHA)

# GENERAL
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#debug
DEBUG = env.bool("DJANGO_DEBUG", False)
# Local time zone. Choices are
# http://en.wikipedia.org/wiki/List_of_tz_zones_by_name
# though not all of them may be available with every OS.
# In Windows, this must be set to your system time zone.
TIME_ZONE = "UTC"
# https://docs.djangoproject.com/en/dev/ref/settings/#language-code
LANGUAGE_CODE = "en-us"
# https://docs.djangoproject.com/en/dev/ref/settings/#languages
# from django.utils.translation import gettext_lazy as _
# LANGUAGES = [
#     ('en', _('English')),
#     ('fr-fr', _('French')),
#     ('pt-br', _('Portuguese')),
# ]
# https://docs.djangoproject.com/en/dev/ref/settings/#site-id
SITE_ID = 1
# https://docs.djangoproject.com/en/dev/ref/settings/#use-i18n
USE_I18N = True
# https://docs.djangoproject.com/en/dev/ref/settings/#use-tz
USE_TZ = True
# https://docs.djangoproject.com/en/dev/ref/settings/#locale-paths
LOCALE_PATHS = [str(BASE_DIR / "locale")]

# DATABASES
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#databases
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["ATOMIC_REQUESTS"] = True

DATABASES = {
    "default": env.db("DATABASE_URL", ""),
    "wordpress_dev": env.db("WORDPRESS_DATABASE_URL", ""),
}

DATABASE_ROUTERS = [
    "knowledge_commons_profiles.newprofile.wordpress_router.ReadWriteRouter"
]

# https://docs.djangoproject.com/en/stable/ref/settings/#std:setting-DEFAULT_AUTO_FIELD
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# URLS
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#root-urlconf
ROOT_URLCONF = "config.urls"
# https://docs.djangoproject.com/en/dev/ref/settings/#wsgi-application
WSGI_APPLICATION = "config.wsgi.application"

# APPS
# ------------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.sites",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # "django.contrib.admin",
    "knowledge_commons_profiles.newprofile.apps.CustomAdminConfig",
    "django.contrib.postgres",
    "django.forms",
]
THIRD_PARTY_APPS = [
    "crispy_forms",
    "crispy_bootstrap5",
    "rest_framework",
    "tinymce",
    "django_select2",
    "authlib.integrations.django_client",
    "drf_yasg",
]

LOCAL_APPS = [
    "knowledge_commons_profiles.cilogon.apps.CILogonConfig",
    "knowledge_commons_profiles.newprofile.apps.NewProfileConfig",
    "knowledge_commons_profiles.rest_api.apps.RestAPIConfig",
    "knowledge_commons_profiles.pages.apps.PagesConfig",
    "knowledge_commons_profiles.up_salesforce.apps.UPSalesforceConfig",
]
# https://docs.djangoproject.com/en/dev/ref/settings/#installed-apps
INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# MIGRATIONS
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#migration-modules
MIGRATION_MODULES = {
    "sites": "knowledge_commons_profiles.contrib.sites.migrations",
}

# AUTHENTICATION
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#authentication-backends
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

# PASSWORDS
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#password-hashers
PASSWORD_HASHERS = [
    # https://docs.djangoproject.com/en/dev/topics/auth/passwords/#using-argon2-with-django
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]
# https://docs.djangoproject.com/en/dev/ref/settings/#auth-password-validators
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# MIDDLEWARE
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#middleware
MIDDLEWARE = [
    # First so its response phase runs last, after SessionMiddleware and
    # CsrfViewMiddleware have set their cookies, letting it rewrite the
    # cookie Domain per host (multi-registrable-domain instance).
    "knowledge_commons_profiles.common.middleware.HostAwareCookieDomainMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "knowledge_commons_profiles.common.middleware.MaintenanceReadOnlyMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "knowledge_commons_profiles.cilogon.middleware.GarbageCollectionMiddleware",
    "knowledge_commons_profiles.cilogon.middleware.AutoRefreshTokenMiddleware",
    "knowledge_commons_profiles.common.middleware.NetworkSubdomainMiddleware",
    # After AuthenticationMiddleware so request.user is available; reflects a
    # login from another domain onto broker-client hosts. Inert elsewhere.
    "knowledge_commons_profiles.cilogon.middleware.BrokerClientSilentLoginMiddleware",
    "knowledge_commons_profiles.common.middleware.RequestMiddleware",
]

# STATIC
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#static-root
STATIC_ROOT = str(BASE_DIR / "staticfiles")
# https://docs.djangoproject.com/en/dev/ref/settings/#static-url
STATIC_URL = "/static/"
# https://docs.djangoproject.com/en/dev/ref/contrib/staticfiles/#std:setting-STATICFILES_DIRS
STATICFILES_DIRS = [str(APPS_DIR / "static")]
# https://docs.djangoproject.com/en/dev/ref/contrib/staticfiles/#staticfiles-finders
STATICFILES_FINDERS = [
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
]

# MEDIA
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#media-root
MEDIA_ROOT = str(APPS_DIR / "media")
# https://docs.djangoproject.com/en/dev/ref/settings/#media-url
MEDIA_URL = "/media/"

# TEMPLATES
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#templates
TEMPLATES = [
    {
        # https://docs.djangoproject.com/en/dev/ref/settings/#std:setting-TEMPLATES-BACKEND
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # https://docs.djangoproject.com/en/dev/ref/settings/#dirs
        "DIRS": [str(APPS_DIR / "templates")],
        # https://docs.djangoproject.com/en/dev/ref/settings/#app-dirs
        "APP_DIRS": True,
        "OPTIONS": {
            # https://docs.djangoproject.com/en/dev/ref/settings/#template-context-processors
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "django.template.context_processors.tz",
                "django.contrib.messages.context_processors.messages",
                "knowledge_commons_profiles.newprofile.context_processors.cc_search",
                "knowledge_commons_profiles.newprofile.context_processors.nav_links",
                "knowledge_commons_profiles.newprofile.context_processors.maintenance",
            ],
        },
    },
]

# https://docs.djangoproject.com/en/dev/ref/settings/#form-renderer
FORM_RENDERER = "django.forms.renderers.TemplatesSetting"

# http://django-crispy-forms.readthedocs.io/en/latest/install.html#template-packs
CRISPY_TEMPLATE_PACK = "bootstrap5"
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"

# FIXTURES
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#fixture-dirs
FIXTURE_DIRS = (str(APPS_DIR / "fixtures"),)

# SECURITY
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#session-cookie-httponly
SESSION_COOKIE_HTTPONLY = True
# https://docs.djangoproject.com/en/dev/ref/settings/#csrf-cookie-httponly
CSRF_COOKIE_HTTPONLY = True
# https://docs.djangoproject.com/en/dev/ref/settings/#x-frame-options
X_FRAME_OPTIONS = "DENY"

# SESSIONS
# ------------------------------------------------------------------------------
# Read through the configured Redis cache; persist through to the DB so a
# Redis flush does not log everyone out (#589).
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_CACHE_ALIAS = "default"
# Logging a user out everywhere finds their sessions from the record made at
# sign-in (cilogon.UserSession). Sessions that began before that record was
# kept are found only by reading the whole session table, which is slow.
# Leave this on until `manage.py backfill_user_sessions` has been run after
# the release that introduced the record, then turn it off.
SESSION_SCAN_ON_LOGOUT = env.bool("SESSION_SCAN_ON_LOGOUT", default=True)

# BROKER TIMING
# ------------------------------------------------------------------------------
# Emit Server-Timing headers on the broker views so we can chase
# silent-login latency from Chrome DevTools and curl. Off by default in
# production; on under DEBUG. Set BROKER_TIMING_ENABLED=true in a prod
# env to temporarily enable for diagnostics.
BROKER_TIMING_ENABLED = env.bool("BROKER_TIMING_ENABLED", default=DEBUG)

# EMAIL
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#email-backend
EMAIL_BACKEND = env(
    "DJANGO_EMAIL_BACKEND",
    default="django.core.mail.backends.smtp.EmailBackend",
)
# https://docs.djangoproject.com/en/dev/ref/settings/#email-timeout
EMAIL_TIMEOUT = 5

# ADMIN
# ------------------------------------------------------------------------------
# Django Admin URL.
ADMIN_URL = "admin/"
# https://docs.djangoproject.com/en/dev/ref/settings/#admins
ADMINS = [("""Martin Paul Eve""", "evemarti@msu.edu")]
# https://docs.djangoproject.com/en/dev/ref/settings/#managers
MANAGERS = ADMINS

# LOGGING
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#logging
# See https://docs.djangoproject.com/en/dev/topics/logging for
# more details on how to customize your logging configuration.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s %(process)d %(thread)d %(message)s",
        },
    },
    "handlers": {
        "console": {
            "level": "DEBUG" if DEBUG else "INFO",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        # Override Django's DEFAULT_LOGGING, which wires mail_admins to
        # django.request and floods the admin inbox during dependency
        # outages (issue #561). Sentry is the sole error channel.
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "inotify_buffer": {
            "level": "INFO",
            "handlers": ["console"],
            "propagate": False,
        },
        "watchdog": {
            "level": "WARNING",
            "propagate": False,
        },
        "watchdog.observers": {
            "level": "WARNING",
            "propagate": False,
        },
        "debug_toolbar": {
            "level": "WARNING",
            "handlers": ["console"],
            "propagate": False,
        },
    },
    "root": {"level": "DEBUG" if DEBUG else "INFO", "handlers": ["console"]},
}

# Your stuff...
# ------------------------------------------------------------------------------

# Editor controls intentionally limited to the formatting actions that
# survive sanitisation (issue #540): bold, italic, link, anchor, and
# bulleted/numbered lists. Any other toolbar button would let users add
# formatting that the server-side sanitiser then silently strips on save
# (the original #540 symptom). Plugins are pared back to just what those
# buttons need.
TINYMCE_DEFAULT_CONFIG = {
    "license_key": "gpl",
    "height": 360,
    "width": "100%",
    "custom_undo_redo_levels": 20,
    "selector": "textarea",
    "theme": "silver",
    "plugins": "link anchor autolink lists",
    "toolbar1": "bold italic | bullist numlist | link anchor",
    "contextmenu": "link",
    "menubar": False,
    "statusbar": True,
    "promotion": False,
    "forced_root_block": "p",
}

SELECT2_CACHE_BACKEND = "select2"

TINYMCE_JS_URL = STATIC_URL + "tinymcelocal/js/tinymce/tinymce.min.js"

REDIRECT_FIELD_NAME = "redirect_to"

PROFILE_FIELDS_LEFT = [
    "about_user",
    "education",
    "publications",
    "projects",
    "memberships",
    "works",
    "blog_posts",
    "mastodon_feed",
]

PROFILE_FIELDS_RIGHT = [
    "badges",
    "cv",
    "academic_interests",
    "commons_groups",
    "commons_activity",
    "commons_sites",
]

LOGIN_URL = "/login/"

CITATION_STYLES = {
    "ACM": "styles/association-for-computing-machinery.csl",
    "APA": "styles/apa.csl",
    "APS": "styles/american-physics-society.csl",
    "Chicago": "styles/chicago-author-date.csl",
    "Harvard": "harvard1",
    "IEEE": "styles/ieee.csl",
    "JACS": "styles/journal-of-the-american-college-of-surgeons.csl",
    "MHRA": "styles/modern-humanities-research-association.csl",
    "MLA": "styles/modern-language-association.csl",
    "Vancouver": "styles/vancouver.csl",
}

# colors to use for stacked bar charts
CHART_COLORS = [
    "#1C4036",
    "#669999",
    "#C9E3DB",
    "#F5F5EB",
    "#D9B01C",
    "#F0FAF5",
]

STATS_PASSWORD = env("STATS_PASSWORD", default="")

BASICAUTH_USERS = {"stats": STATS_PASSWORD}
BASICAUTH_REALM = "Knowledge Commons User Stats"

ROR_TIMEOUT = 10
ZENODO_TIMEOUT = 10

ROR_THRESHOLD = 0.6

EXCLUDE_STATS_EMAILS = ["gmail.com", "yahoo.com", "hotmail.com"]

# Map tiles for the stats dashboard. The OpenStreetMap tile usage policy
# (https://operations.osmfoundation.org/policies/tiles/) asks that the tile
# URL is not hardcoded so that the source can be switched without a deploy.
STATS_MAP_TILE_URL = env(
    "STATS_MAP_TILE_URL",
    default="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
)
STATS_MAP_TILE_ATTRIBUTION = env(
    "STATS_MAP_TILE_ATTRIBUTION",
    default=(
        '&copy; <a href="https://www.openstreetmap.org/copyright">'
        "OpenStreetMap</a> contributors"
    ),
)
STATS_MAP_TILE_MAX_ZOOM = env.int("STATS_MAP_TILE_MAX_ZOOM", default=19)

CILOGON_CLIENT_ID = env("CILOGON_CLIENT_ID", default="")
CILOGON_CLIENT_SECRET = env("CILOGON_CLIENT_SECRET", default="")


OIDC_CALLBACK = "cilogon/callback/"

STATIC_API_BEARER = env("STATIC_API_BEARER", default="")

# Encryption key for tokens at rest. Falls back to STATIC_API_BEARER if not set.
TOKEN_ENCRYPTION_KEY = env("TOKEN_ENCRYPTION_KEY", default="")

WP_MEDIA_ROOT = env("WP_MEDIA_ROOT", default="")
WP_MEDIA_URL = env("WP_MEDIA_URL", default="")

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.CursorPagination",
    "PAGE_SIZE": 50,
}

# OAuth forwarding domain whitelist for CILogon proxy redirects.
# SECURITY: Only include production domains in defaults. Development domains
# (localhost, lndo.site, etc.) should be explicitly configured via environment
# variable in non-production environments to prevent potential open redirect
# attacks if these defaults are accidentally used in production.

# NOTE: this includes, for now, development domains here, as we need to use
# the proxy on Production for testing the staging and dev environments
# as well as local lando dev
ALLOWED_CILOGON_FORWARDING_DOMAINS = env.list(
    "ALLOWED_CILOGON_FORWARDING_DOMAINS",
    default=[
        "hcommons.org",
        "msu.edu",
        "localhost",
        "lndo.site",
        "hcommons-staging.org",
        "hcommons-dev.org",
    ],
)

CILOGON_DISCOVERY_URL = env(
    "CILOGON_DISCOVERY_URL",
    default="https://cilogon.org/.well-known/openid-configuration",
)
CILOGON_SCOPE = "openid email profile org.cilogon.userinfo offline_access"
CILOGON_REFRESH_TOKEN_TIMEOUT = 300
CILOGON_LOGOUT_URL = "https://cilogon.org/logout"
CILOGON_TOKEN_CLEAROUT_DAYS = 4
CILOGON_APP_LIST = ["Profiles", "Works", "WordPress"]
# Per-request timeout (seconds) for CILogon /revoke calls. Logout fires one
# of these per token-type-hint per association; without a bound, a stalled
# IDP would block the response indefinitely.
CILOGON_REVOCATION_TIMEOUT = env.float(
    "CILOGON_REVOCATION_TIMEOUT", default=5.0
)
# Preload the OIDC discovery document at worker startup so the first
# user request doesn't pay the cold HTTP cost (#594). Disable in tests /
# local dev to keep boot hermetic.
CILOGON_PRELOAD_METADATA = env.bool("CILOGON_PRELOAD_METADATA", default=True)

# Whether to forward the OIDC ``prompt=login`` parameter through CILogon to the
# social IdPs (ORCID, Google, Microsoft, ...) so they force re-authentication
# instead of silently re-using an existing IdP session (#367). This pass-through
# requires CILogon service-lib >= 3.4.0, which is currently only deployed on
# test.cilogon.org. Accepted values:
#   NEVER  - never send prompt=login (default)
#   TEST   - only send it when the configured CILogon host is test.cilogon.org
#   ALWAYS - always send it, including against production CILogon
CILOGON_PROMPT_LOGIN = env("CILOGON_PROMPT_LOGIN", default="NEVER")

# Identity broker configuration for third-party app authentication
BROKER_REGISTERED_APPS = {
    "wordpress": {
        "name": "WordPress",
        "callback_url": env("BROKER_WORDPRESS_CALLBACK", default=""),
        "allowed_domains": env.list(
            "BROKER_WORDPRESS_ALLOWED_DOMAINS",
            default=[
                "hcommons.org",
                "hcommons-test.org",
                "hcommons-dev.org",
                "hcommons-staging.org",
                "localhost",
                "lndo.site",
                "msu.edu",
                "msucommons-dev.org",
            ],
        ),
    },
    "works": {
        "name": "Works",
        "callback_url": env("BROKER_WORKS_CALLBACK", default=""),
        "allowed_domains": env.list(
            "BROKER_WORKS_ALLOWED_DOMAINS",
            default=[
                "hcommons.org",
                "hcommons-test.org",
                "hcommons-dev.org",
                "hcommons-staging.org",
                "localhost",
                "lndo.site",
                "msu.edu",
            ],
        ),
    },
}


BROKER_NONCE_TTL = 60  # seconds before a broker nonce expires

# Where to send the browser when /broker/silent-login/ can't even build a
# graceful no_session response (e.g. missing or invalid return_to). The
# previous behaviour was a JSON 400, which left the user looking at a raw
# error page; redirecting to a public homepage is friendlier and lets us
# point at different commons sites per environment.
BROKER_FALLBACK_REDIRECT_URL = env(
    "BROKER_FALLBACK_REDIRECT_URL",
    default="https://hcommons.org",
)

# OAuth domain mapping for environments sharing CILogon credentials.
# CILOGON_REGISTERED_DOMAIN: The domain registered with CILogon (used in redirects)
# CILOGON_ACTUAL_DOMAIN: The actual domain this instance runs on (if different)
# When these differ, redirects go through REGISTERED_DOMAIN but forward back to
# ACTUAL_DOMAIN. Leave ACTUAL_DOMAIN empty in production where they match.
CILOGON_REGISTERED_DOMAIN = env(
    "CILOGON_REGISTERED_DOMAIN", default="profile.hcommons.org"
)
CILOGON_ACTUAL_DOMAIN = env("CILOGON_ACTUAL_DOMAIN", default="")

# Satellite Profiles hosts on their own registrable domain (e.g.
# profile.stemedplus.org) that delegate authentication to the hub
# (CILOGON_REGISTERED_DOMAIN) as a broker client, instead of running the
# CILogon flow themselves: /login/ bounces to the hub, and the hub returns
# a broker token that a local consumer turns into a host-only session. This
# keeps the hub session (the SSO source of truth) authoritative so a login
# on any Commons domain propagates. Empty by default: the hub and its
# network subdomains are not clients and behave exactly as before.
BROKER_CLIENT_HOSTS = env.list("BROKER_CLIENT_HOSTS", default=[])
# The profiles hub a broker-client host delegates authentication to: the
# environment's own apex profiles host that holds the authoritative session
# and the broker endpoints (prod: profile.hcommons.org; dev:
# profile.hcommons-dev.org). Defaults to CILOGON_REGISTERED_DOMAIN, which is
# correct wherever the registered domain IS the local hub, but must be set
# explicitly when the two differ (e.g. an environment that proxies CILogon
# through the production registered domain).
BROKER_CLIENT_HUB = env("BROKER_CLIENT_HUB", default=CILOGON_REGISTERED_DOMAIN)
# Marker cookie (host-only) recording that a silent-login check already ran,
# so anonymous page views on a broker-client host don't redirect-loop to the
# hub. Its TTL bounds how quickly a login made elsewhere is reflected here.
BROKER_CLIENT_SSO_COOKIE = "kc_sso_checked"
BROKER_CLIENT_SILENT_LOGIN_TTL = env.int(
    "BROKER_CLIENT_SILENT_LOGIN_TTL", default=300
)

MLA_API_KEY = env("MLA_API_KEY", default="")
MLA_API_SECRET = env("MLA_API_SECRET", default="")
MLA_CACHE_TIMEOUT = 24 * 60 * 60  # 24 hours
MLA_API_BASE_URL = env("MLA_API_BASE_URL", default="https://api.mla.org/2/")

ARLISNA_API_TOKEN = env("ARLISNA_API_TOKEN", default="")
ARLISNA_CACHE_TIMEOUT = 24 * 60 * 60  # 24 hours
ARLISNA_API_BASE_URL = env(
    "ARLISNA_API_BASE_URL", default="https://www.arlisna.org/api/"
)

UP_API_TOKEN = env("UP_API_TOKEN", default="")
UP_CACHE_TIMEOUT = 24 * 60 * 60  # 24 hours
UP_API_BASE_URL = env("UP_API_BASE_URL", default="https://www.up.org/api/")
UP_CLIENT_ID = env("UP_CLIENT_ID", default="")
UP_CLIENT_SECRET = env("UP_CLIENT_SECRET", default="")
UP_REFRESH_TOKEN = env("UP_REFRESH_TOKEN", default="")

# UP (Association of University Presses) Salesforce access via an External
# Client App using the OAuth 2.0 client-credentials flow. These are
# independent of the legacy UP_* refresh-token settings above so the two
# integrations can coexist while the new credentials are rolled out, and
# so the consumer secret can be rotated by changing the environment only.
UP_ECA_CONSUMER_KEY = env("UP_ECA_CONSUMER_KEY", default="")
UP_ECA_CONSUMER_SECRET = env("UP_ECA_CONSUMER_SECRET", default="")
UP_ECA_LOGIN_URL = env(
    "UP_ECA_LOGIN_URL", default="https://aupresses.my.salesforce.com"
)
UP_ECA_API_VERSION = env("UP_ECA_API_VERSION", default="v62.0")
# Client-credentials tokens carry no expires_in; the client transparently
# re-authenticates on a 401, so this only bounds how long one token is
# reused from the cache.
UP_ECA_TOKEN_CACHE_TIMEOUT = env.int(
    "UP_ECA_TOKEN_CACHE_TIMEOUT", default=15 * 60
)
UP_ECA_CACHE_TIMEOUT = 24 * 60 * 60  # 24 hours
# When True, a missing consumer key/secret is reported to Sentry at
# startup (the app still boots and runs). Off by default; production turns
# it on.
UP_ECA_REQUIRE_CREDENTIALS = env.bool(
    "UP_ECA_REQUIRE_CREDENTIALS", default=False
)

EXTERNAL_SYNC_CLASSES: list[tuple[str, list[str]]] = [
    ("MLA", ["Modern Language Association", "MLA"]),
    ("MSU", ["Michigan State University", "MSU"]),
    ("ARLISNA", ["Art Libraries Society of North America", "ARLISNA"]),
    ("UP", ["Association of American University Presses"]),
]

# Each entry is (code, display_name, tagline). The code is the
# load-bearing identifier written to Profile.role_overrides and synced
# to WordPress/COmanage; it must never change. display_name and tagline
# are shown only on the registration page and the /members/<user>/
# settings/ open-registration section. The tagline may be empty.
OPEN_REGISTRATION_NETWORKS = env(
    "OPEN_REGISTRATION_NETWORKS",
    default=[
        (
            "STEMEd+",
            "STEMEd+ Commons",
            ("An open platform for individual researchers and communities "
            "to organize projects, share knowledge, and expand access"),
        ),
    ],
)

KNOWN_SOCIETY_MAPPINGS = {"stemedplus": "STEMED+", "hastac": "HASTAC"}

# Human display names for network listing pages, keyed by the
# lower-cased canonical network name (the output of
# resolve_network_name). Networks not listed here display their
# canonical name unchanged.
NETWORK_DISPLAY_NAMES = env.json(
    "NETWORK_DISPLAY_NAMES",
    default={
        "up": "Association of University Presses",
        "mla": "Modern Language Association",
        "msu": "Michigan State University",
        "arlisna": "Art Libraries Society of North America",
        "sah": "Society of Architectural Historians",
        "hastac": (
            "Humanities, Arts, Science, and Technology "
            "Alliance and Collaboratory"
        ),
        "stemed+": "STEMEd+ Commons",
    },
)

LOGOUT_ENDPOINTS = env.list("LOGOUT_ENDPOINTS", default=[])

WORKS_UPDATE_ENDPOINTS = env.list(
    "WORKS_UPDATE_ENDPOINTS", default=["https://works.hcommons.org/"]
)

WEBHOOK_TOKEN = env("WEBHOOK_TOKEN")
WEBHOOK_URLS = env.list("WEBHOOK_URLS", default=[])
WORDPRESS_EMAIL_UPDATE_URL = env("WORDPRESS_EMAIL_UPDATE_URL", default="")
WORDPRESS_AVATAR_UPDATE_URL = env("WORDPRESS_AVATAR_UPDATE_URL", default="")

THREAD = threading.local()

FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024

VERIFICATION_LIMIT_HOURS = env.int(
    "VERIFICATION_LIMIT_HOURS", 48
)  # hours before email verifications expires
SYNC_HOURS = env.int(
    "SYNC_HOURS", 24
)  # hours before syncs are considered stale

# we use an http default because traffic is routed over the internal network
CC_SEARCH_URL = env("CC_SEARCH_URL", default="http://search.hcommons.org/v1/")

# for now, the ADMIN KEY is used in place of the API KEY
CC_SEARCH_API_KEY = env("CC_SEARCH_API_KEY", default="")
CC_SEARCH_ADMIN_KEY = CC_SEARCH_API_KEY
# CC_SEARCH_ADMIN_KEY = env("CC_SEARCH_ADMIN_KEY", default="")
CC_SEARCH_TIMEOUT = env.int("CC_SEARCH_TIMEOUT", default=10)

# The environment's main Commons domain (hcommons.org on prod,
# hcommons-dev.org on dev, hcommons-test.org on test). Defined before
# the nav URLs so environment-tracking defaults can derive from it.
NAV_DEFAULT_DOMAIN = env("NAV_DEFAULT_DOMAIN", default="hcommons.org")

# Which environment key NETWORK_DOMAIN_OVERRIDES is consulted with:
# "main" on production, "dev" on dev (overridden in dev.py), and any
# other key a deployment chooses (e.g. "test") via the env var.
NETWORK_DOMAIN_ENVIRONMENT = env("NETWORK_DOMAIN_ENVIRONMENT", default="main")

# Per-network domain overrides for the network-aware nav links, keyed
# by network slug then environment. Most networks live at
# {slug}.{NAV_DEFAULT_DOMAIN}; networks listed here use their own
# external domain instead (per environment, falling back to the
# subdomain form when the environment has no entry). The Works link
# never follows these — it stays on the hcommons domains.
NETWORK_DOMAIN_OVERRIDES = env.json(
    "NETWORK_DOMAIN_OVERRIDES",
    default={
        "msu": {
            "dev": "msucommons-dev.org",
            "main": "commons.msu.edu",
        },
        "stemedplus": {
            "main": "stemedplus.org",
        },
    },
)

NAV_NEWS_FEED_URL = env(
    "NAV_NEWS_FEED_URL", default="https://hcommons.org/activity/"
)
NAV_GROUPS_URL = env("NAV_GROUPS_URL", default="https://hcommons.org/groups/")
NAV_SITES_URL = env("NAV_SITES_URL", default="https://hcommons.org/sites/")
# Works tracks the environment's main domain (works.hcommons-dev.org on
# dev etc.) unless explicitly overridden
NAV_WORKS_URL = env(
    "NAV_WORKS_URL", default=f"https://works.{NAV_DEFAULT_DOMAIN}/"
)
NAV_SUPPORT_URL = env(
    "NAV_SUPPORT_URL", default="https://support.hcommons.org/"
)
NAV_ORGANIZATIONS_URL = env(
    "NAV_ORGANIZATIONS_URL", default="https://hcommons.org/societies/"
)
NAV_ABOUT_URL = env(
    "NAV_ABOUT_URL", default="https://sustaining.hcommons.org/"
)
NAV_BLOG_URL = env("NAV_BLOG_URL", default="https://team.hcommons.org/")

# Network subdomains: a request arriving on <network>.<base domain>
# (e.g. stemedplus.profile.hcommons.org) is annotated with that network
# by NetworkSubdomainMiddleware. Hosts that equal a base domain carry
# no network; subdomains in the ignored list (e.g. www) are not
# networks.
NETWORK_SUBDOMAIN_BASE_DOMAINS = env.list(
    "NETWORK_SUBDOMAIN_BASE_DOMAINS",
    default=[
        "profile.hcommons.org",
        "profile.hcommons-dev.org",
        "profile.hcommons-test.org",
        "localhost",
    ],
)
NETWORK_SUBDOMAIN_IGNORED = env.list(
    "NETWORK_SUBDOMAIN_IGNORED", default=["www"]
)

# Dedicated per-network profile hosts, mapping a full host to the
# network slug it serves. Unlike NETWORK_SUBDOMAIN_BASE_DOMAINS (which
# derives the network from a <slug>.<base> label), these are standalone
# hosts on their own registrable domain, e.g. profile.stemedplus.org ->
# "stemedplus". Consulted before the base-domain parsing so such hosts
# scope /members/ to their network exactly like a subdomain.
NETWORK_HOST_ALIASES = env.json("NETWORK_HOST_ALIASES", default={})

# Per-host session/CSRF cookie domain overrides, keyed by registrable
# domain (matched against the host and its subdomains). SESSION_COOKIE_DOMAIN
# is a single value, but this instance answers hosts on more than one
# registrable domain (e.g. profile.hcommons.org and profile.stemedplus.org);
# a cookie scoped to one is rejected by the browser on the other. An entry
# maps a domain to the cookie domain to use there; an empty string means a
# host-only cookie (no Domain attribute). Hosts matching no entry keep the
# global SESSION_COOKIE_DOMAIN. Default empty: a global no-op.
COOKIE_DOMAIN_OVERRIDES = env.json("COOKIE_DOMAIN_OVERRIDES", default={})

MAILCHIMP_LIST_ID = env("MAILCHIMP_LIST_ID")
MAILCHIMP_API_KEY = env("MAILCHIMP_API_KEY")
MAILCHIMP_DC = env("MAILCHIMP_DC")
MAILCHIMP_NEWSLETTER_GROUP_ID = env("MAILCHIMP_NEWSLETTER_GROUP_ID")
