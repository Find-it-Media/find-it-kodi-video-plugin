"""Manifest parser behavior."""

import json
import unittest
from pathlib import Path

from resources.lib.exceptions import ManifestValidationError
from resources.lib.manifest.capabilities import CapabilityAnalyzer
from resources.lib.manifest.parser import parse_manifest


FIXTURES = Path(__file__).parent / "fixtures"


class ManifestParserTests(unittest.TestCase):
    def test_aiometadata_like_manifest(self) -> None:
        payload = json.loads((FIXTURES / "manifest_aiometadata.json").read_text())
        manifest = parse_manifest(payload)

        self.assertEqual(manifest.id, "org.example.aiometadata")
        self.assertTrue(manifest.has_type("anime"))
        self.assertEqual([item.display_order for item in manifest.catalogs], [0, 1, 2])
        self.assertEqual(manifest.catalogs[0].page_size, 20)
        self.assertTrue(manifest.catalogs[0].show_in_home)
        self.assertTrue(manifest.catalogs[1].get_extra("search").required)
        self.assertTrue(manifest.supports_resource("meta", "series", "tt123"))
        self.assertFalse(manifest.supports_resource("meta", "series", "mal:123"))

        summary = CapabilityAnalyzer(manifest).summary()
        self.assertEqual(summary.catalog_count, 3)
        self.assertEqual(summary.searchable_count, 1)
        self.assertEqual(summary.paginated_count, 1)

    def test_unknown_fields_and_types_are_preserved(self) -> None:
        manifest = parse_manifest(
            {
                "id": "example",
                "name": "Example",
                "types": ["podcast"],
                "resources": ["catalog", "unknown-resource"],
                "catalogs": [
                    {
                        "type": "podcast",
                        "id": "custom",
                        "name": "Custom",
                        "extra": [{"name": "mood", "options": ["Calm"], "new": 1}],
                        "newField": {"retained": True},
                    }
                ],
            }
        )
        self.assertTrue(manifest.has_type("podcast"))
        self.assertEqual(manifest.catalogs[0].raw["newField"], {"retained": True})
        self.assertEqual(manifest.catalogs[0].extra[0].raw["new"], 1)

    def test_missing_identity_fails_cleanly(self) -> None:
        with self.assertRaises(ManifestValidationError):
            parse_manifest({"types": [], "resources": [], "catalogs": []})

    def test_malformed_optional_catalog_does_not_break_manifest(self) -> None:
        manifest = parse_manifest(
            {
                "id": "example",
                "name": "Example",
                "types": ["movie"],
                "resources": ["catalog"],
                "catalogs": [None, {"id": "ok", "type": "movie", "name": "Okay"}],
            }
        )
        self.assertEqual([item.id for item in manifest.catalogs], ["ok"])
