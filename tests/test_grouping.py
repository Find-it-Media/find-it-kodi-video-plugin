"""Dynamic discovery and grouping."""

import json
import unittest
from pathlib import Path

from resources.lib.discovery.catalogviews import discover_catalogs
from resources.lib.discovery.filters import genre_options, language_options
from resources.lib.discovery.grouping import infer_category, infer_provider
from resources.lib.discovery.roots import build_root
from resources.lib.manifest.parser import parse_manifest


FIXTURES = Path(__file__).parent / "fixtures"


class GroupingTests(unittest.TestCase):
    def setUp(self) -> None:
        payload = json.loads((FIXTURES / "manifest_aiometadata.json").read_text())
        self.manifest = parse_manifest(payload)

    def test_provider_and_category_inference(self) -> None:
        self.assertEqual(infer_provider("mdblist.123", "Anything"), "MDBList")
        self.assertEqual(infer_provider("unfamiliar", "Anything"), "Other")
        self.assertEqual(infer_category("x", "Trending Now"), "trending")

    def test_dynamic_options_retain_compatible_catalogs(self) -> None:
        genres = genre_options(self.manifest.catalogs)
        self.assertEqual([item.value for item in genres], ["Action", "Science Fiction"])
        self.assertEqual(genres[0].catalogs[0].id, "tmdb.popular")
        self.assertEqual([item.value for item in language_options(self.manifest.catalogs)], ["Japanese", "English"])

    def test_root_and_discover_use_capabilities(self) -> None:
        labels = [item.label for item in build_root(self.manifest)]
        self.assertIn("Anime", labels)
        self.assertIn("Search", labels)
        self.assertIn("Genres", labels)
        self.assertEqual([item.id for item in discover_catalogs(self.manifest.catalogs)], ["tmdb.popular"])
