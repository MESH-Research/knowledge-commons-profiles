"""
Tests for the members list as a CSV download (/api/v1/members.csv).

Like the JSON list, it is scoped to the network of the requesting host
and anybody may read it. Anonymous callers only ever receive what a
public profile shows; callers presenting the API bearer token also
receive each member's email addresses and networks.
"""

import csv
import io
import json
from unittest import mock

from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from knowledge_commons_profiles.newprofile.models import AcademicInterest
from knowledge_commons_profiles.newprofile.models import Profile
from knowledge_commons_profiles.rest_api.authentication import (
    StaticBearerAuthentication,
)

TEST_TOKEN = "test-static-bearer-token"
SENSITIVE_COLUMNS = {"email", "emails", "networks"}

# keep the request middleware off Redis
LOCMEM_CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}
}

SOCIETY_MAPPINGS = {"stemedplus": "STEMED+", "hastac": "HASTAC"}
DISPLAY_NAMES = {
    "stemed+": "STEMEd+ Commons",
    "hastac": "HASTAC",
    "mla": "Modern Language Association",
}
BASE_HOST = "profile.hcommons.org"
STEMED_HOST = f"stemedplus.{BASE_HOST}"
MLA_HOST = f"MLA.{BASE_HOST}"


@override_settings(
    STATIC_API_BEARER=TEST_TOKEN,
    CACHES=LOCMEM_CACHES,
    ALLOWED_HOSTS=["*"],
    KNOWN_SOCIETY_MAPPINGS=SOCIETY_MAPPINGS,
    NETWORK_DISPLAY_NAMES=DISPLAY_NAMES,
    NETWORK_SUBDOMAIN_BASE_DOMAINS=[BASE_HOST],
    NETWORK_SUBDOMAIN_IGNORED=["www"],
    NETWORK_HOST_ALIASES={"profile.stemedplus.org": "stemedplus"},
)
class MembersCsvTestBase(TestCase):
    def setUp(self):
        # the authenticator reads its token once, at import time
        patcher = mock.patch.object(
            StaticBearerAuthentication, "static_token", TEST_TOKEN
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        self.client = APIClient()
        self.url = reverse("profiles_csv_view")

    def make(self, username, is_member_of=None, role_overrides=None, **kw):
        kw.setdefault("name", username.title())
        kw.setdefault("email", f"{username}@example.org")
        kw.setdefault("emails", [kw["email"]])
        return Profile.objects.create(
            username=username,
            is_member_of=json.dumps(is_member_of) if is_member_of else None,
            role_overrides=role_overrides or [],
            **kw,
        )

    def get(self, host=BASE_HOST, token=None):
        headers = {"host": host}
        if token is not None:
            headers["authorization"] = f"Bearer {token}"
        return self.client.get(self.url, headers=headers)

    def body(self, response):
        if response.streaming:
            return b"".join(response.streaming_content).decode()
        return response.content.decode()

    def table(self, host=BASE_HOST, token=None):
        """The download as (column names, {username: row})."""
        response = self.get(host, token)
        self.assertEqual(response.status_code, 200)
        reader = csv.DictReader(io.StringIO(self.body(response), newline=""))
        rows = list(reader)
        return reader.fieldnames, {row["username"]: row for row in rows}

    def rows(self, host=BASE_HOST, token=None):
        return self.table(host, token)[1]

    def columns(self, host=BASE_HOST, token=None):
        return self.table(host, token)[0]


class WhoIsListedTests(MembersCsvTestBase):
    """The download holds the members of the network the host is for."""

    def setUp(self):
        super().setUp()
        self.make("alice", is_member_of={"STEMED+": True, "MLA": False})
        self.make("bob", is_member_of={"MLA": True})
        self.make("carol", role_overrides=["STEMED+"])
        self.make("dave")
        self.make("erin", is_member_of={"STEMED+": False})
        self.make("frank", role_overrides=["MLA"])

    def test_root_domain_lists_every_member(self):
        self.assertEqual(
            set(self.rows()),
            {"alice", "bob", "carol", "dave", "erin", "frank"},
        )

    def test_network_host_lists_only_that_networks_members(self):
        self.assertEqual(set(self.rows(STEMED_HOST)), {"alice", "carol"})

    def test_another_network_host_lists_only_its_members(self):
        self.assertEqual(set(self.rows(MLA_HOST)), {"bob", "frank"})

    def test_dedicated_network_host_is_scoped_like_a_subdomain(self):
        self.assertEqual(
            set(self.rows("profile.stemedplus.org")), {"alice", "carol"}
        )

    def test_the_token_does_not_widen_who_is_listed(self):
        self.assertEqual(
            set(self.rows(STEMED_HOST, TEST_TOKEN)), {"alice", "carol"}
        )

    def test_network_with_no_members_gives_only_the_column_names(self):
        columns, rows = self.table(f"hastac.{BASE_HOST}")

        self.assertTrue(columns)
        self.assertEqual(rows, {})

    def test_unknown_network_host_is_not_found(self):
        response = self.get(f"notanetwork.{BASE_HOST}")

        self.assertEqual(response.status_code, 404)

    def test_each_member_is_listed_once(self):
        response = self.get()

        lines = self.body(response).strip().splitlines()
        self.assertEqual(len(lines), 1 + 6)

    def test_members_are_in_username_order(self):
        self.assertEqual(
            list(self.rows()),
            ["alice", "bob", "carol", "dave", "erin", "frank"],
        )

    def test_every_member_is_listed_however_many_there_are(self):
        Profile.objects.bulk_create(
            Profile(
                username=f"user{i:04d}",
                name=f"User {i}",
                email=f"user{i:04d}@example.org",
                emails=[],
                is_member_of=json.dumps({"MLA": True}),
            )
            for i in range(1200)
        )

        self.assertEqual(len(self.rows(MLA_HOST)), 1202)

    def test_the_json_list_and_the_download_agree_on_who_is_a_member(self):
        usernames, url = set(), reverse("profiles_list_view")
        while url:
            page = self.client.get(url, headers={"host": STEMED_HOST}).json()
            usernames |= {row["username"] for row in page["results"]}
            url = page["next"]

        self.assertEqual(set(self.rows(STEMED_HOST)), usernames)

    def test_a_username_that_looks_like_the_download_is_still_reachable(self):
        # the download must not shadow anybody's entry in the JSON API
        self.assertNotEqual(
            self.url, reverse("profiles_detail_view", args=["members.csv"])
        )


class WhatIsShownTests(MembersCsvTestBase):
    """What each row says about a member."""

    def setUp(self):
        super().setUp()
        self.member = self.make(
            "martin_eve",
            name="Martin Paul Eve",
            email="martin@example.org",
            emails=["martin@example.org", "martin.alt@example.com"],
            orcid="0000-0002-5589-8511",
            institutional_or_other_affiliation="Birkbeck, University of London",
            is_member_of={"STEMED+": True, "MLA": True, "HASTAC": False},
            role_overrides=["UP"],
        )
        for text in ("Open access", "Digital humanities"):
            self.member.academic_interests.add(
                AcademicInterest.objects.create(text=text)
            )

    def row(self, token=None, host=BASE_HOST):
        return self.rows(host, token)["martin_eve"]

    def listed(self, cell):
        """The entries of a cell that holds several values."""
        return sorted(part.strip() for part in cell.split(";") if part.strip())

    def test_is_served_as_csv(self):
        self.assertTrue(self.get()["Content-Type"].startswith("text/csv"))

    def test_is_offered_as_a_file_to_save(self):
        disposition = self.get()["Content-Disposition"]

        self.assertTrue(disposition.startswith("attachment"))
        self.assertIn(".csv", disposition)

    def test_the_file_is_named_for_the_network(self):
        disposition = self.get(STEMED_HOST)["Content-Disposition"]

        self.assertIn("stemedplus", disposition)

    def test_must_not_be_kept_by_caches(self):
        # one address serves both the public and the full download
        for token in (None, TEST_TOKEN):
            with self.subTest(token=bool(token)):
                response = self.get(token=token)

                self.assertIn("no-store", response["Cache-Control"])

    def test_gives_the_members_name(self):
        row = self.row()

        self.assertEqual(row["name"], "Martin Paul Eve")
        self.assertEqual(row["first_name"], "Martin Paul")
        self.assertEqual(row["last_name"], "Eve")

    def test_gives_the_members_orcid_and_affiliation(self):
        row = self.row()

        self.assertEqual(row["orcid"], "0000-0002-5589-8511")
        self.assertEqual(
            row["institutional_affiliation"], "Birkbeck, University of London"
        )

    def test_gives_the_members_academic_interests(self):
        self.assertEqual(
            self.listed(self.row()["academic_interests"]),
            ["Digital humanities", "Open access"],
        )

    def test_links_to_the_members_api_entry(self):
        self.assertTrue(
            self.row()["url"].endswith(
                reverse("profiles_detail_view", args=["martin_eve"])
            )
        )

    def test_a_member_with_nothing_filled_in_is_still_listed(self):
        Profile.objects.create(username="blank", name="")

        self.assertEqual(self.rows(token=TEST_TOKEN)["blank"]["email"], "")

    def test_awkward_values_survive_intact(self):
        name = 'Dr "Quote", Comma\nand a second line'
        self.make("awkward", name=name)

        self.assertEqual(self.rows()["awkward"]["name"], name)

    def test_every_cell_is_wrapped_in_quotes(self):
        # including the column names, empty cells and plain words: a
        # reader never has to guess where a value starts and ends
        Profile.objects.create(username="blank", name="")
        self.make("awkward", name='Dr "Quote", Comma\nand a second line')

        for token in (None, TEST_TOKEN):
            with self.subTest(token=bool(token)):
                body = self.body(self.get(token=token))

                rows = list(csv.reader(io.StringIO(body, newline="")))
                quoted = io.StringIO(newline="")
                csv.writer(quoted, quoting=csv.QUOTE_ALL).writerows(rows)
                self.assertEqual(body, quoted.getvalue())

    def test_a_value_that_a_spreadsheet_would_run_is_disarmed(self):
        # names are typed in by members, and this file is opened in Excel
        for start in ("=", "+", "-", "@"):
            with self.subTest(start=start):
                self.make(f"formula{ord(start)}", name=f"{start}1+1")

                cell = self.rows()[f"formula{ord(start)}"]["name"]

                self.assertFalse(cell.startswith(start))
                self.assertIn(f"{start}1+1", cell)

    # -- anonymous callers ------------------------------------------------

    def test_anonymous_request_is_allowed(self):
        self.assertEqual(self.get().status_code, 200)

    def test_anonymous_download_has_no_sensitive_columns(self):
        self.assertFalse(SENSITIVE_COLUMNS & set(self.columns()))

    def test_anonymous_download_contains_no_email_addresses(self):
        self.assertNotIn("@example.", self.body(self.get()))

    def test_anonymous_download_does_not_name_the_members_networks(self):
        body = self.body(self.get())

        self.assertNotIn("STEMED+", body)
        self.assertNotIn("MLA", body)

    def test_a_wrong_token_gets_the_anonymous_download(self):
        columns, _ = self.table(token="not-the-right-token")

        self.assertFalse(SENSITIVE_COLUMNS & set(columns))
        self.assertNotIn(
            "@example.", self.body(self.get(token="not-the-right-token"))
        )

    def test_anonymous_download_respects_hidden_academic_interests(self):
        Profile.objects.filter(pk=self.member.pk).update(
            show_academic_interests=False
        )

        self.assertEqual(self.row()["academic_interests"], "")

    def test_anonymous_network_download_is_redacted_too(self):
        columns, rows = self.table(STEMED_HOST)

        self.assertIn("martin_eve", rows)
        self.assertFalse(SENSITIVE_COLUMNS & set(columns))

    # -- callers with the token --------------------------------------------

    def test_the_token_adds_only_the_sensitive_columns(self):
        self.assertEqual(
            set(self.columns(token=TEST_TOKEN)) - set(self.columns()),
            SENSITIVE_COLUMNS,
        )

    def test_the_token_shows_the_primary_email_address(self):
        self.assertEqual(self.row(TEST_TOKEN)["email"], "martin@example.org")

    def test_the_token_shows_every_email_address(self):
        self.assertEqual(
            self.listed(self.row(TEST_TOKEN)["emails"]),
            ["martin.alt@example.com", "martin@example.org"],
        )

    def test_the_token_shows_every_network_the_member_belongs_to(self):
        # synced roles that are true, plus roles granted by hand
        self.assertEqual(
            self.listed(self.row(TEST_TOKEN)["networks"]),
            ["MLA", "STEMED+", "UP"],
        )

    def test_networks_are_all_of_them_not_just_the_hosts(self):
        self.assertEqual(
            self.listed(self.row(TEST_TOKEN, STEMED_HOST)["networks"]),
            ["MLA", "STEMED+", "UP"],
        )

    def test_the_token_shows_hidden_academic_interests(self):
        Profile.objects.filter(pk=self.member.pk).update(
            show_academic_interests=False
        )

        self.assertEqual(
            self.listed(self.row(TEST_TOKEN)["academic_interests"]),
            ["Digital humanities", "Open access"],
        )
