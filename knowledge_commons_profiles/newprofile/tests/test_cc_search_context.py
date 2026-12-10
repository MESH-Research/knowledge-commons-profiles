"""
Tests for the cc_search context processor that surfaces the search endpoint
URL to templates. The template value must always be HTTPS even when the
server-side setting is HTTP (the latter is used over a private network).
"""

from django.test import RequestFactory
from django.test import TestCase
from django.test import override_settings

from knowledge_commons_profiles.newprofile.context_processors import cc_search


class CCSearchContextProcessorTests(TestCase):
    def setUp(self):
        super().setUp()
        self.factory = RequestFactory()

    @override_settings(CC_SEARCH_URL="http://search.internal/v1/")
    def test_http_is_upgraded_to_https(self):
        context = cc_search(self.factory.get("/"))
        self.assertEqual(
            context["CC_SEARCH_URL"], "https://search.internal/v1/"
        )

    @override_settings(CC_SEARCH_URL="https://search.hcommons.org/v1/")
    def test_https_is_left_unchanged(self):
        context = cc_search(self.factory.get("/"))
        self.assertEqual(
            context["CC_SEARCH_URL"], "https://search.hcommons.org/v1/"
        )

    @override_settings(CC_SEARCH_URL="http://search.internal:8080/v1/")
    def test_port_is_preserved_when_upgrading(self):
        context = cc_search(self.factory.get("/"))
        self.assertEqual(
            context["CC_SEARCH_URL"], "https://search.internal:8080/v1/"
        )
