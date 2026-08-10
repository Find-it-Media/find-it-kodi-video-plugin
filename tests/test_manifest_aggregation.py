"""Multiple manifest aggregation and routing identity."""

import unittest

from resources.lib.manifest.aggregate import LoadedManifest, MultiCatalogClient, aggregate_manifests
from resources.lib.manifest.client import ManifestResult
from resources.lib.manifest.parser import parse_manifest
from resources.lib.models.catalog import CatalogRequest


class ManifestAggregationTests(unittest.TestCase):
    def source(self, source_id, name):
        manifest = parse_manifest(
            {
                "id": source_id,
                "name": name,
                "types": ["movie"],
                "resources": ["catalog", "meta"],
                "catalogs": [{"id": "popular", "type": "movie", "name": "Popular"}],
            }
        )
        return LoadedManifest(source_id, ManifestResult(manifest, "https://example.test/" + source_id))

    def test_duplicate_catalog_ids_keep_source_identity_and_order(self):
        result = aggregate_manifests(
            [self.source("default", "One"), self.source("manifest_2", "Two")]
        )
        self.assertEqual(2, len(result.manifest.catalogs))
        self.assertEqual(["default", "manifest_2"], [item.source_id for item in result.manifest.catalogs])
        self.assertEqual([0, 1], [item.display_order for item in result.manifest.catalogs])

    def test_account_suffix_is_removed_from_display_name(self):
        result = aggregate_manifests(
            [self.source("default", "AIOMetadata | account-name")]
        )
        self.assertEqual("AIOMetadata", result.manifest.name)
        self.assertEqual("AIOMetadata", result.manifest.catalogs[0].source_name)

    def test_multi_client_routes_to_selected_source(self):
        class Stub:
            def __init__(self, value):
                self.value = value

            def fetch(self, request, force=False):
                return self.value

        client = MultiCatalogClient({"default": Stub("one"), "manifest_2": Stub("two")})
        self.assertEqual("two", client.fetch(CatalogRequest("movie", "popular", {}, "manifest_2")))


if __name__ == "__main__":
    unittest.main()
