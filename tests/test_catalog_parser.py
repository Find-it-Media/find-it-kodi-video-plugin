"""Catalogue response normalisation."""

import json
import unittest
from pathlib import Path

from resources.lib.exceptions import CatalogError
from resources.lib.stremio.catalog import parse_catalog


FIXTURES = Path(__file__).parent / "fixtures"


class CatalogParserTests(unittest.TestCase):
    def test_movie_preview_and_malformed_item(self) -> None:
        payload = json.loads((FIXTURES / "catalog_movie_page1.json").read_text())
        response = parse_catalog(payload)
        self.assertEqual(len(response.items), 1)
        item = response.items[0]
        self.assertEqual(item.name, "Alien")
        self.assertEqual(item.year, 1979)
        self.assertEqual(item.imdb_rating, 8.5)
        self.assertEqual(item.ids["imdb"], "tt0078748")

    def test_empty_response(self) -> None:
        payload = json.loads((FIXTURES / "catalog_empty.json").read_text())
        self.assertEqual(parse_catalog(payload).items, [])

    def test_bad_shape_fails(self) -> None:
        with self.assertRaises(CatalogError):
            parse_catalog({"metas": {}})
