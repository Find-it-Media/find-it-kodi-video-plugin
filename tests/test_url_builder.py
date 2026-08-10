"""Stremio URL construction and encoding."""

import unittest

from resources.lib.exceptions import ConfigurationError
from resources.lib.stremio.urls import catalog_url, manifest_base_url, metadata_url


class UrlBuilderTests(unittest.TestCase):
    def test_manifest_base_preserves_configuration_path(self) -> None:
        self.assertEqual(
            manifest_base_url("https://example.invalid/private/config/manifest.json"),
            "https://example.invalid/private/config",
        )

    def test_manifest_must_end_correctly(self) -> None:
        with self.assertRaises(ConfigurationError):
            manifest_base_url("https://example.invalid/config")

    def test_plain_catalog(self) -> None:
        self.assertEqual(
            catalog_url("https://example.invalid/user", "movie", "tmdb.popular"),
            "https://example.invalid/user/catalog/movie/tmdb.popular.json",
        )

    def test_multiple_extras_are_path_encoded(self) -> None:
        self.assertEqual(
            catalog_url(
                "https://example.invalid/user",
                "movie",
                "custom list",
                {"genre": "Science Fiction", "search": "Amélie & friends", "skip": 20},
            ),
            "https://example.invalid/user/catalog/movie/custom%20list/genre=Science+Fiction&search=Am%C3%A9lie+%26+friends&skip=20.json",
        )

    def test_metadata_id_is_encoded_as_one_segment(self) -> None:
        self.assertEqual(
            metadata_url("https://example.invalid", "series", "show/1:2:3"),
            "https://example.invalid/meta/series/show%2F1%3A2%3A3.json",
        )
