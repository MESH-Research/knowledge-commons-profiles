"""
Tests that personal data is kept out of what the app sends to Sentry.
"""

import json
from unittest.mock import patch

import sentry_sdk
from django.test import SimpleTestCase
from sentry_sdk.transport import Transport

from knowledge_commons_profiles import sentry_scrubbing
from knowledge_commons_profiles.newprofile.models import Profile
from knowledge_commons_profiles.sentry_scrubbing import before_send
from knowledge_commons_profiles.sentry_scrubbing import before_send_log
from knowledge_commons_profiles.sentry_scrubbing import before_send_transaction
from knowledge_commons_profiles.sentry_scrubbing import custom_repr
from knowledge_commons_profiles.sentry_scrubbing import privacy_options
from knowledge_commons_profiles.sentry_scrubbing import scrub_text

EMAIL = "jane.doe@example.ac.uk"
NAME = "Jane Doe"
SUB = "http://cilogon.org/serverE/users/627843"


class ScrubTextTests(SimpleTestCase):
    """Personal data that can be recognised inside text is removed."""

    def test_removes_an_email_address(self):
        text = scrub_text(f"Could not find a profile with that email {EMAIL}")

        self.assertNotIn(EMAIL, text)
        self.assertIn("Could not find a profile with that email", text)

    def test_leaves_a_release_name_alone(self):
        self.assertEqual(
            scrub_text("kc-profiles@4.73.1+ccdc4a0"),
            "kc-profiles@4.73.1+ccdc4a0",
        )

    def test_leaves_ordinary_text_alone(self):
        text = 'null value in column "flow" violates not-null constraint'

        self.assertEqual(scrub_text(text), text)

    def test_removes_names_from_a_dictionary_written_out_as_text(self):
        text = scrub_text(
            f"Received userinfo: {{'sub': '{SUB}', 'email': '{EMAIL}', "
            "'name': 'Jane Doe', 'given_name': 'Jane', "
            "'family_name': 'Doe', 'idp_name': 'ORCID'}"
        )

        self.assertNotIn("Jane", text)
        self.assertNotIn("Doe", text)
        self.assertNotIn(EMAIL, text)

    def test_keeps_what_identifies_the_account_in_such_text(self):
        text = scrub_text(
            f"Received userinfo: {{'sub': '{SUB}', 'name': 'Jane Doe', "
            "'idp_name': 'ORCID'}"
        )

        self.assertIn(SUB, text)
        self.assertIn("ORCID", text)

    def test_removes_names_from_json_written_out_as_text(self):
        text = scrub_text('{"name": "Jane Doe", "idp_name": "ORCID"}')

        self.assertNotIn(NAME, text)
        self.assertIn("ORCID", text)

    def test_removes_names_from_an_object_written_out_as_text(self):
        text = scrub_text("Member(full_name='Jane Doe', username='jdoe')")

        self.assertNotIn(NAME, text)
        self.assertIn("jdoe", text)

    def test_removes_the_contents_of_a_rejected_database_row(self):
        text = scrub_text(
            'null value in column "flow" violates not-null constraint\n'
            "DETAIL:  Failing row contains (8164, Jane Doe, ORCID, null)."
        )

        self.assertNotIn(NAME, text)
        self.assertIn('column "flow"', text)

    def test_removes_the_value_of_a_clashing_database_key(self):
        text = scrub_text("DETAIL:  Key (name)=(Jane Doe) already exists.")

        self.assertNotIn(NAME, text)
        self.assertIn("Key (name)", text)

    def test_removes_a_visitors_ip_address(self):
        text = scrub_text("Privileged API call from 81.2.69.142")

        self.assertNotIn("81.2.69.142", text)

    def test_keeps_an_internal_ip_address(self):
        text = "could not connect to server at 192.168.1.25:5432"

        self.assertEqual(scrub_text(text), text)


def error_event():
    """An error event as the SDK hands it over: already turned into text."""
    return {
        "event_id": "56c626fe01f643cc9a25a36b0b9a1fdb",
        "release": "kc-profiles@4.73.1+ccdc4a0",
        "exception": {
            "values": [
                {
                    "type": "IntegrityError",
                    "value": f"Key (email)=({EMAIL}) already exists.",
                    "stacktrace": {
                        "frames": [
                            {
                                "function": "register",
                                "lineno": 1157,
                                "in_app": True,
                                "vars": {
                                    "email": f"'{EMAIL}'",
                                    "full_name": "'Jane Doe'",
                                    "username": "'jdoe'",
                                    "cilogon_sub": f"'{SUB}'",
                                    "idp_name": "'ORCID'",
                                    "profile": "<Profile: pk=67805>",
                                    "attempt": "3",
                                    "recipients": f"['{EMAIL}']",
                                    "userinfo": {
                                        "sub": f"'{SUB}'",
                                        "name": "'Jane Doe'",
                                        "given_name": "'Jane'",
                                        "email": f"'{EMAIL}'",
                                    },
                                },
                            },
                            {
                                "function": "execute",
                                "lineno": 117,
                                "in_app": False,
                                "vars": {"params": "('Jane Doe', 'jdoe')"},
                            },
                        ]
                    },
                }
            ]
        },
        "request": {
            "url": "https://profile.hcommons.org/register/",
            "method": "POST",
            "query_string": f"email={EMAIL}&next=/",
            "data": {"full_name": NAME, "bio": "I am Jane Doe"},
            "cookies": {"sessionid": "abc"},
        },
        "breadcrumbs": {
            "values": [{"message": f"Sent verification email to {EMAIL}"}]
        },
        "user": {"id": "67805", "email": EMAIL, "ip_address": "81.2.69.142"},
    }


class BeforeSendTests(SimpleTestCase):
    """An error report keeps what is needed to debug and nothing personal."""

    def setUp(self):
        self.event = before_send(error_event(), {})
        self.app_vars, self.library_frame = (
            self.event["exception"]["values"][0]["stacktrace"]["frames"][0][
                "vars"
            ],
            self.event["exception"]["values"][0]["stacktrace"]["frames"][1],
        )

    def test_nothing_personal_is_left_anywhere_in_the_event(self):
        payload = json.dumps(self.event)

        self.assertNotIn(EMAIL, payload)
        self.assertNotIn("Jane", payload)
        self.assertNotIn("81.2.69.142", payload)

    def test_local_variables_of_the_apps_own_code_are_kept(self):
        self.assertEqual(self.app_vars["attempt"], "3")
        self.assertEqual(self.app_vars["idp_name"], "'ORCID'")

    def test_what_identifies_the_account_is_kept(self):
        self.assertEqual(self.app_vars["profile"], "<Profile: pk=67805>")
        self.assertEqual(self.app_vars["cilogon_sub"], f"'{SUB}'")
        self.assertEqual(self.app_vars["username"], "'jdoe'")
        self.assertEqual(self.app_vars["userinfo"]["sub"], f"'{SUB}'")

    def test_personal_variables_are_still_listed_but_emptied(self):
        self.assertIn("email", self.app_vars)
        self.assertIn("full_name", self.app_vars)

    def test_library_frames_keep_their_place_but_lose_their_variables(self):
        self.assertEqual(self.library_frame["function"], "execute")
        self.assertNotIn("vars", self.library_frame)

    def test_the_submitted_form_is_not_sent(self):
        self.assertNotIn("data", self.event["request"])
        self.assertNotIn("cookies", self.event["request"])

    def test_the_request_is_still_identifiable(self):
        self.assertEqual(
            self.event["request"]["url"],
            "https://profile.hcommons.org/register/",
        )
        self.assertEqual(self.event["request"]["method"], "POST")

    def test_the_account_id_of_the_user_is_kept(self):
        self.assertEqual(self.event["user"]["id"], "67805")

    def test_release_and_event_id_are_untouched(self):
        self.assertEqual(self.event["release"], "kc-profiles@4.73.1+ccdc4a0")
        self.assertEqual(
            self.event["event_id"], "56c626fe01f643cc9a25a36b0b9a1fdb"
        )

    def test_the_error_is_still_recognisable(self):
        error = self.event["exception"]["values"][0]

        self.assertEqual(error["type"], "IntegrityError")
        self.assertIn("already exists", error["value"])


class BeforeSendFailureTests(SimpleTestCase):
    """If scrubbing itself breaks, the error is still reported, bare."""

    def setUp(self):
        with patch.object(
            sentry_scrubbing, "scrub_text", side_effect=RuntimeError("boom")
        ):
            self.event = before_send(error_event(), {})

    def test_the_error_is_still_reported(self):
        self.assertEqual(
            self.event["exception"]["values"][0]["type"], "IntegrityError"
        )

    def test_nothing_personal_is_sent(self):
        payload = json.dumps(self.event)

        self.assertNotIn(EMAIL, payload)
        self.assertNotIn("Jane", payload)
        self.assertNotIn("81.2.69.142", payload)


class BeforeSendTransactionTests(SimpleTestCase):
    """Performance traces are scrubbed too."""

    def test_spans_carry_nothing_personal(self):
        event = before_send_transaction(
            {
                "type": "transaction",
                "transaction": "/members/{username}/settings/",
                "spans": [
                    {
                        "op": "http.client",
                        "description": f"GET https://api.example.org/?q={EMAIL}",
                        "data": {"email": EMAIL, "http.status_code": 200},
                    }
                ],
            },
            {},
        )

        self.assertNotIn(EMAIL, json.dumps(event))
        self.assertEqual(event["spans"][0]["data"]["http.status_code"], 200)
        self.assertEqual(event["transaction"], "/members/{username}/settings/")


class BeforeSendLogTests(SimpleTestCase):
    """Forwarded log records are scrubbed too."""

    def setUp(self):
        self.log = before_send_log(
            {
                "severity_text": "info",
                "severity_number": 9,
                "body": f"Sent verification email to {EMAIL} for Jane Doe",
                "attributes": {
                    "sentry.message.template": "Sent verification email "
                    "to %s for %s",
                    "sentry.message.parameter.0": EMAIL,
                    "logger.name": "knowledge_commons_profiles.cilogon.views",
                    "email": EMAIL,
                },
                "time_unix_nano": 1,
                "trace_id": None,
                "span_id": None,
            },
            {},
        )

    def test_email_addresses_are_removed(self):
        self.assertNotIn(EMAIL, json.dumps(self.log))

    def test_the_record_is_otherwise_intact(self):
        self.assertEqual(self.log["severity_text"], "info")
        self.assertEqual(
            self.log["attributes"]["logger.name"],
            "knowledge_commons_profiles.cilogon.views",
        )
        self.assertEqual(
            self.log["attributes"]["sentry.message.template"],
            "Sent verification email to %s for %s",
        )


class CustomReprTests(SimpleTestCase):
    """Database records are described by what they are, not who."""

    def test_a_record_is_described_by_type_and_id(self):
        profile = Profile(pk=7, name=NAME, username="jdoe", email=EMAIL)

        self.assertEqual(custom_repr(profile), "<Profile: pk=7>")

    def test_a_set_of_records_is_described_without_listing_them(self):
        description = custom_repr(Profile.objects.filter(name=NAME))

        self.assertIn("Profile", description)
        self.assertNotIn(NAME, description)

    def test_everything_else_is_left_to_sentry(self):
        for value in ("text", 3, {"a": 1}, None, object()):
            with self.subTest(value=value):
                self.assertIsNone(custom_repr(value))


class CapturingTransport(Transport):
    """Collects what would have been sent, instead of sending it."""

    def __init__(self):
        super().__init__()
        self.events = []

    def capture_envelope(self, envelope):
        event = envelope.get_event()
        if event is not None:
            self.events.append(event)


class RealSdkTests(SimpleTestCase):
    """
    The whole thing, through the real Sentry SDK: an error is raised with
    somebody's details in scope and what would be sent is inspected.
    """

    def report(self, failing):
        transport = CapturingTransport()
        client = sentry_sdk.Client(
            dsn="https://public@sentry.invalid/1",
            transport=transport,
            default_integrations=False,
            **privacy_options(),
        )
        with sentry_sdk.isolation_scope() as scope:
            scope.set_client(client)
            try:
                failing()
            except Exception:  # noqa: BLE001
                sentry_sdk.capture_exception()
        client.flush()
        return transport.events[0]

    def in_app_failure(self):
        profile = Profile(pk=7, name=NAME, username="jdoe", email=EMAIL)
        email = EMAIL
        full_name = NAME
        attempt = 3
        message = f"could not register {email} ({profile.pk}), try {attempt}"
        raise ValueError(message, len(full_name))

    def library_failure(self):
        # Built from the constant: Sentry quotes the source around a failing
        # line, so a name written out here would be in the report as code.
        json.loads('{"who": "' + NAME)

    def test_an_error_in_the_app_carries_nothing_personal(self):
        payload = json.dumps(self.report(self.in_app_failure))

        self.assertNotIn(EMAIL, payload)
        self.assertNotIn("Jane", payload)

    def test_an_error_in_the_app_keeps_its_local_variables(self):
        event = self.report(self.in_app_failure)
        frame = event["exception"]["values"][0]["stacktrace"]["frames"][-1]

        self.assertEqual(frame["vars"]["attempt"], "3")
        self.assertEqual(frame["vars"]["profile"], "<Profile: pk=7>")

    def test_an_error_inside_a_library_carries_nothing_personal(self):
        payload = json.dumps(self.report(self.library_failure))

        self.assertNotIn("Jane", payload)
