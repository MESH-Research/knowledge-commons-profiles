"""
Keeps personal data out of what the app sends to Sentry.

Sentry is given stack traces with local variables, breadcrumbs, logs and
traces, all of which can carry the details of whoever was using the site
when something went wrong. Everything here runs inside the app, before
anything is sent.

What is removed:

* email addresses and visitors' IP addresses, wherever they appear in text;
* anything held under a name that marks it as personal (``email``,
  ``full_name``, ``given_name`` ...), whether as a local variable, a
  dictionary key, or a ``key='value'`` pair written out inside text;
* the row or key value that Postgres quotes in a constraint error;
* local variables of library code (Django, psycopg and so on), where values
  travel without names, for example as SQL parameters;
* submitted form data and cookies.

What is kept, because it is how the affected account is found again: the
profile id, the CILogon ID and the username.

What this cannot do: recognise a person's name in free text when nothing
marks it as one, for example ``logger.info("Updated %s", profile.name)``
or a local variable called ``x``. Keep names out of log and exception
messages; refer to people by id.
"""

import ipaddress
import re
import sys
from typing import Any

FILTERED = "[Filtered]"
EMAIL_PLACEHOLDER = "[email]"
IP_PLACEHOLDER = "[ip]"

# Names under which personal data is held. Matched against the whole name,
# ignoring case, so "idp_name", "username" and "logger.name" are untouched.
PERSONAL_KEYS = frozenset(
    {
        "name",
        "full_name",
        "fullname",
        "first_name",
        "last_name",
        "given_name",
        "family_name",
        "display_name",
        "sanitized_name",
        "real_name",
        "nickname",
        "user.name",
        "new_secondary",
        "phone",
        "telephone",
        "mobile",
        "address",
        "postal_address",
        "date_of_birth",
        "ip",
        "ip_address",
        "client_ip",
        "remote_addr",
        "x_forwarded_for",
        "x_real_ip",
    }
)

# Any name containing one of these is personal too: "email", "emails",
# "user_email", "email_primary", "recipient_email" ...
PERSONAL_KEY_FRAGMENTS = ("email",)

# The parts of an event that hold named application data. Only inside these
# are names checked; elsewhere "name" is Sentry's own (the SDK's name, the
# browser's name) and must be left alone.
KEYED_REGIONS = frozenset(
    {
        "vars",
        "extra",
        "user",
        "data",
        "attributes",
        "query_string",
        "headers",
        "env",
    }
)

_EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+-]+(?:@|%40)(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}"
)

# Not preceded by "/", which is where version numbers such as
# "Chrome/158.0.0.0" sit in a browser's user agent.
_IPV4_RE = re.compile(r"(?<![\d./])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")

_KEY_PATTERN = (
    r"(?:"
    + "|".join(sorted(re.escape(key) for key in PERSONAL_KEYS))
    + "|"
    + "|".join(rf"\w*{fragment}\w*" for fragment in PERSONAL_KEY_FRAGMENTS)
    + r")"
)

# 'name': 'Jane Doe'   "name": "Jane Doe"   full_name='Jane Doe'
_QUOTED_PAIR_RE = re.compile(
    r"(?P<lead>(?P<kq>['\"]?)(?<![\w.])"
    + _KEY_PATTERN
    + r"(?P=kq)\s*[:=]\s*)(?P<vq>['\"])(?:\\.|(?!(?P=vq)).)*(?P=vq)",
    re.IGNORECASE,
)

# full_name=Jane+Doe&next=/
_BARE_PAIR_RE = re.compile(
    r"(?P<lead>(?<![\w.])" + _KEY_PATTERN + r"=)(?!['\"\[])[^&\s,)]+",
    re.IGNORECASE,
)

# Cheap test for whether the two patterns above could match at all.
_PAIR_HINT_RE = re.compile(
    r"name|mail|phone|mobile|address|birth|new_secondary|\bip\b|"
    r"x_forwarded|x_real",
    re.IGNORECASE,
)

# Postgres quotes the offending data in its constraint errors.
_FAILING_ROW_RE = re.compile(r"(Failing row contains )\([^\n]*\)")
_KEY_VALUE_RE = re.compile(r"(Key \([^)\n]*\)=)\(.*\)")

_SAFE_TOP_LEVEL = (
    "event_id",
    "timestamp",
    "level",
    "platform",
    "release",
    "environment",
    "server_name",
    "transaction",
    "sdk",
)
_SAFE_FRAME_KEYS = (
    "filename",
    "abs_path",
    "module",
    "function",
    "lineno",
    "in_app",
)


def _replace_ip(match: re.Match) -> str:
    try:
        address = ipaddress.ip_address(match.group(0))
    except ValueError:
        return match.group(0)

    # Loopback and private ranges are our own infrastructure, not visitors.
    return IP_PLACEHOLDER if address.is_global else match.group(0)


def scrub_text(text: str) -> str:
    """
    Remove personal data that can be recognised inside a piece of text.
    """
    if "Failing row contains" in text:
        text = _FAILING_ROW_RE.sub(rf"\1({FILTERED})", text)

    if "Key (" in text:
        text = _KEY_VALUE_RE.sub(rf"\1({FILTERED})", text)

    if _PAIR_HINT_RE.search(text):
        text = _QUOTED_PAIR_RE.sub(
            lambda m: f"{m['lead']}{m['vq']}{FILTERED}{m['vq']}", text
        )
        text = _BARE_PAIR_RE.sub(lambda m: f"{m['lead']}{FILTERED}", text)

    if "@" in text or "%40" in text:
        text = _EMAIL_RE.sub(EMAIL_PLACEHOLDER, text)

    if "." in text:
        text = _IPV4_RE.sub(_replace_ip, text)

    return text


def _is_personal_key(key: Any) -> bool:
    if not isinstance(key, str):
        return False

    normalised = key.lower().replace("-", "_")
    return normalised in PERSONAL_KEYS or any(
        fragment in normalised for fragment in PERSONAL_KEY_FRAGMENTS
    )


def _scrub(value: Any, *, keyed: bool = False) -> Any:
    """
    Scrub text throughout a structure and, inside the regions that hold
    named application data, empty whatever is held under a personal name.
    """
    if isinstance(value, str):
        return scrub_text(value)

    if isinstance(value, dict):
        scrubbed = {}
        for key, item in value.items():
            if keyed and _is_personal_key(key):
                scrubbed[key] = FILTERED
            else:
                scrubbed[key] = _scrub(
                    item, keyed=keyed or key in KEYED_REGIONS
                )
        return scrubbed

    if isinstance(value, (list, tuple)):
        return [_scrub(item, keyed=keyed) for item in value]

    return value


def _stacktraces(event: dict):
    for section in ("exception", "threads"):
        for item in (event.get(section) or {}).get("values") or []:
            if item.get("stacktrace"):
                yield item["stacktrace"]

    if event.get("stacktrace"):
        yield event["stacktrace"]


def _strip(event: dict) -> None:
    """
    Drop the parts of an event that are not worth trying to scrub: values
    there carry no names to recognise them by.
    """
    for stacktrace in _stacktraces(event):
        for frame in stacktrace.get("frames") or []:
            if frame.get("in_app") is not True:
                frame.pop("vars", None)

    request = event.get("request")
    if isinstance(request, dict):
        request.pop("data", None)
        request.pop("cookies", None)


def _bare(event: dict, error: Exception) -> dict | None:
    """
    What is sent if scrubbing itself fails: enough to see that and where an
    error happened, and nothing that could hold anybody's details.
    """
    try:
        bare = {key: event[key] for key in _SAFE_TOP_LEVEL if key in event}
        errors = []
        for item in (event.get("exception") or {}).get("values") or []:
            frames = (item.get("stacktrace") or {}).get("frames") or []
            errors.append(
                {
                    "type": item.get("type"),
                    "module": item.get("module"),
                    "value": FILTERED,
                    "stacktrace": {
                        "frames": [
                            {
                                key: frame[key]
                                for key in _SAFE_FRAME_KEYS
                                if key in frame
                            }
                            for frame in frames
                        ]
                    },
                }
            )
        if errors:
            bare["exception"] = {"values": errors}
        bare["extra"] = {"scrubbing_failed": type(error).__name__}
    except Exception:  # noqa: BLE001
        return None

    return bare


def before_send(event: dict, hint: dict) -> dict | None:
    """
    Scrub an error event. Runs after the SDK has turned local variables
    into text, so what is seen here is exactly what would be sent.
    """
    try:
        _strip(event)
        return _scrub(event)
    except Exception as error:  # noqa: BLE001
        return _bare(event, error)


def before_send_transaction(event: dict, hint: dict) -> dict | None:
    """
    Scrub a performance trace. One that cannot be scrubbed is not sent.
    """
    try:
        _strip(event)
        return _scrub(event)
    except Exception:  # noqa: BLE001
        return None


def before_send_log(log: dict, hint: dict) -> dict | None:
    """
    Scrub a forwarded log record. One that cannot be scrubbed is not sent.
    """
    try:
        return _scrub(log)
    except Exception:  # noqa: BLE001
        return None


def custom_repr(value: Any) -> str | None:
    """
    Describe database records by what they are, not by who they are about.

    A model's own repr is built from its ``__str__``, which for a profile is
    the person's name. This gives ``<Profile: pk=67805>`` instead, under
    whatever variable name the record is held. A queryset is described
    without being run, which also spares the database a query mid-error.
    """
    # Looked up rather than imported: this module is loaded by the settings,
    # before Django's models can be.
    models = sys.modules.get("django.db.models")
    if models is None:
        return None

    # type() rather than isinstance(), which would force lazy objects such
    # as request.user to load.
    kind = type(value)
    try:
        if issubclass(kind, models.Model):
            return f"<{kind.__name__}: pk={value.pk}>"
        if issubclass(kind, models.QuerySet):
            return f"<QuerySet: {value.model.__name__}>"
    except Exception:  # noqa: BLE001
        return f"<{kind.__name__}>"

    return None


def privacy_options() -> dict[str, Any]:
    """
    The options to pass to sentry_sdk.init to apply all of the above.
    """
    return {
        "send_default_pii": False,
        "max_request_body_size": "never",
        "before_send": before_send,
        "before_send_transaction": before_send_transaction,
        "before_send_log": before_send_log,
        "custom_repr": custom_repr,
    }
