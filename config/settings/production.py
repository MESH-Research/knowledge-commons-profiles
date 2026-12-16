# ruff: noqa: E501
import logging
import logging.config
from pathlib import Path

import sentry_sdk
import yaml
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration

from knowledge_commons_profiles.sentry_scrubbing import privacy_options

from .base import *  # noqa: F403
from .base import DATABASES
from .base import INSTALLED_APPS
from .base import SENTRY_RELEASE
from .base import env

# GENERAL
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#secret-key
SECRET_KEY = env("DJANGO_SECRET_KEY")
# https://docs.djangoproject.com/en/dev/ref/settings/#allowed-hosts
ALLOWED_HOSTS = ["*"]

CSRF_TRUSTED_ORIGINS = [
    "https://profile.hcommons.org",
    "https://*.profile.hcommons.org",
    "https://profile.hcommons-test.org",
    "https://*.profile.hcommons-test.org",
    "https://profile.stemedplus.org",
]
CSRF_ALLOWED_ORIGINS = [
    "https://profile.hcommons.org",
    "https://*.profile.hcommons.org",
    "https://profile.hcommons-test.org",
    "https://*.profile.hcommons-test.org",
    "https://profile.stemedplus.org",
]
CORS_ORIGINS_WHITELIST = [
    "https://profile.hcommons.org",
    "https://*.profile.hcommons.org",
    "https://profile.hcommons-test.org",
    "https://*.profile.hcommons-test.org",
    "https://profile.stemedplus.org",
]

# Share the login session (and CSRF cookie) between the apex and the
# network subdomains. This settings module serves two FQDNs (prod and
# test), and a cookie domain can only name one of them, so the value
# MUST come from the deployment environment:
#   prod: DJANGO_SESSION_COOKIE_DOMAIN=.profile.hcommons.org
#   test: DJANGO_SESSION_COOKIE_DOMAIN=.profile.hcommons-test.org
# (and the matching DJANGO_CSRF_COOKIE_DOMAIN). Unset, cookies stay
# host-only and subdomains get separate sessions. The IDMS broker
# service inherits this module (config.settings.idms) and shares the
# environment, so both services agree automatically.
SESSION_COOKIE_DOMAIN = env("DJANGO_SESSION_COOKIE_DOMAIN", default=None)
CSRF_COOKIE_DOMAIN = env("DJANGO_CSRF_COOKIE_DOMAIN", default=None)

# DATABASES
# ------------------------------------------------------------------------------
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)

# CACHES
# ------------------------------------------------------------------------------
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env(
            "REDIS_SERVER",
            default="redis://opensearchlocal:6379",
        )
        + "/profile_default",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    },
    "select2": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env(
            "REDIS_SERVER",
            default="redis://opensearchlocal:6379",
        )
        + "/profile_select2",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
        "TIMEOUT": 600,  # 10 minutes
    },
}

# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_ACCESS_KEY_ID = env("DJANGO_AWS_ACCESS_KEY_ID")
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_SECRET_ACCESS_KEY = env("DJANGO_AWS_SECRET_ACCESS_KEY")
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_STORAGE_BUCKET_NAME = env("DJANGO_AWS_STORAGE_BUCKET_NAME")
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_QUERYSTRING_AUTH = False
# DO NOT change these unless you know what you're doing.
_AWS_EXPIRY = 60 * 60 * 24 * 7
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": f"max-age={_AWS_EXPIRY}, s-maxage={_AWS_EXPIRY}, must-revalidate",
}
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_S3_MAX_MEMORY_SIZE = env.int(
    "DJANGO_AWS_S3_MAX_MEMORY_SIZE",
    default=100_000_000,  # 100MB
)
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#settings
AWS_S3_REGION_NAME = env("DJANGO_AWS_S3_REGION_NAME", default=None)
# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html#cloudfront
AWS_S3_CUSTOM_DOMAIN = env("DJANGO_AWS_S3_CUSTOM_DOMAIN", default=None)
aws_s3_domain = AWS_S3_CUSTOM_DOMAIN or f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com"
# STATIC & MEDIA
# ------------------------
STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "location": "media",
            "default_acl": "public-read",
            "file_overwrite": False,
        },
    },
    "staticfiles": {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "location": "static",
            "default_acl": "public-read",
        },
    },
}
MEDIA_URL = f"https://{aws_s3_domain}/media/"
COLLECTFASTA_STRATEGY = "collectfasta.strategies.boto3.Boto3Strategy"
STATIC_URL = f"https://{aws_s3_domain}/static/"

# EMAIL
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#default-from-email
DEFAULT_FROM_EMAIL = env(
    "DJANGO_DEFAULT_FROM_EMAIL",
    default="knowledge-commons-profiles <noreply@hcommons.org>",
)
# https://docs.djangoproject.com/en/dev/ref/settings/#server-email
SERVER_EMAIL = env("DJANGO_SERVER_EMAIL", default=DEFAULT_FROM_EMAIL)
# https://docs.djangoproject.com/en/dev/ref/settings/#email-subject-prefix
EMAIL_SUBJECT_PREFIX = env(
    "DJANGO_EMAIL_SUBJECT_PREFIX",
    default="[knowledge-commons-profiles] ",
)
ACCOUNT_EMAIL_SUBJECT_PREFIX = EMAIL_SUBJECT_PREFIX

# ADMIN
# ------------------------------------------------------------------------------
# Django Admin URL regex.
ADMIN_URL = env("DJANGO_ADMIN_URL")

# Anymail
# ------------------------------------------------------------------------------
# https://anymail.readthedocs.io/en/stable/installation/#installing-anymail
INSTALLED_APPS += ["anymail"]
# https://docs.djangoproject.com/en/dev/ref/settings/#email-backend
# https://anymail.readthedocs.io/en/stable/installation/#anymail-settings-reference
# https://anymail.readthedocs.io/en/stable/esps/amazon_ses/
EMAIL_BACKEND = "anymail.backends.sparkpost.EmailBackend"
ANYMAIL = {
    "SPARKPOST_API_KEY": env("SPARKPOST_API_KEY", default=""),
    "SPARKPOST_API_URL": "https://api.sparkpost.com/api/v1",
}

# Collectfasta
# ------------------------------------------------------------------------------
# https://github.com/jasongi/collectfasta#installation
INSTALLED_APPS = ["collectfasta", *INSTALLED_APPS]

# LOGGING
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#logging
# See https://docs.djangoproject.com/en/dev/topics/logging for
# more details on how to customize your logging configuration.

with Path("log_config/prod.yaml").open("r", encoding="utf-8") as f:
    config = yaml.safe_load(f.read())
    logging.config.dictConfig(config)

# Sentry
# ------------------------------------------------------------------------------
SENTRY_DSN = env("SENTRY_DSN")
SENTRY_LOG_LEVEL = env.int("DJANGO_SENTRY_LOG_LEVEL", logging.INFO)

sentry_logging = LoggingIntegration(
    level=SENTRY_LOG_LEVEL,  # Capture info and above as breadcrumbs
    event_level=logging.ERROR,  # Send errors as events
)
integrations = [
    sentry_logging,
    DjangoIntegration(),
    RedisIntegration(),
    LoggingIntegration(sentry_logs_level=logging.DEBUG),
]
sentry_sdk.init(
    dsn=SENTRY_DSN,
    integrations=integrations,
    environment=env("SENTRY_ENVIRONMENT", default="production"),
    release=SENTRY_RELEASE,
    traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=1.0),
    _experiments={"enable_logs": True},
    # Keeps personal data out of everything sent: see sentry_scrubbing.py
    **privacy_options(),
)

# UP Salesforce: report missing External Client App credentials to Sentry at
# startup. The app still boots; UP lookups just report no contact.
UP_ECA_REQUIRE_CREDENTIALS = env.bool(
    "UP_ECA_REQUIRE_CREDENTIALS", default=True
)

# Application stuff...
# ------------------------------------------------------------------------------
# this is duplicated from base.py as STATIC_URL is overwritten above
TINYMCE_JS_URL = STATIC_URL + "tinymcelocal/js/tinymce/tinymce.min.js"

WORDPRESS_DOMAIN = env("WORDPRESS_DOMAIN", default="hcommons.org")
WORKS_DOMAIN = env("WORKS_DOMAIN", default="works.hcommons.org")
WORDPRESS_EMAIL_UPDATE_URL = env(
    "WORDPRESS_EMAIL_UPDATE_URL",
    default=f"https://{WORDPRESS_DOMAIN}/wp-json/idms/update-email",
)
WORDPRESS_AVATAR_UPDATE_URL = env(
    "WORDPRESS_AVATAR_UPDATE_URL",
    default=f"https://{WORDPRESS_DOMAIN}/wp-json/idms/update-avatar",
)
