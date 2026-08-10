"""Client cache and partial-failure integration behavior."""

import unittest

from resources.lib.cache.database import Database
from resources.lib.cache.policy import CachePolicy
from resources.lib.cache.repository import CacheRepository, CatalogRegistry, MediaRepository
from resources.lib.exceptions import TransportError
from resources.lib.manifest.client import ManifestClient
from resources.lib.models.catalog import CatalogRequest, CatalogResponse
from resources.lib.models.manifest import CatalogDefinition, CatalogExtra
from resources.lib.models.media import MediaPreview
from resources.lib.search.engine import SearchEngine
from resources.lib.stremio.catalog import CatalogClient
from resources.lib.stremio.metadata import MetadataClient
from resources.lib.stremio.transport import HttpJsonResponse


MANIFEST = {
    "id": "example",
    "name": "Example",
    "types": ["movie"],
    "resources": ["catalog", "meta"],
    "catalogs": [{"id": "popular", "type": "movie", "name": "Popular"}],
}
CATALOG = {"metas": [{"id": "tt1", "type": "movie", "name": "Example"}]}
META = {"meta": {"id": "tt1", "type": "movie", "name": "Example"}}


class Clock:
    def __init__(self):
        self.value = 100

    def __call__(self):
        return self.value


class StubTransport:
    def __init__(self, responses):
        self.responses = list(responses)

    def get_json(self, *args, **kwargs):
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return HttpJsonResponse(value, 200)


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.database = Database(":memory:")
        self.clock = Clock()
        self.cache = CacheRepository(self.database, self.clock)
        self.media = MediaRepository(self.database, self.clock)
        self.policy = CachePolicy(manifest_ttl=5, catalog_ttl=5, metadata_ttl=5, offline_fallback=True)

    def tearDown(self):
        self.database.close()

    def test_manifest_uses_stale_cache_after_network_failure(self):
        registry = CatalogRegistry(self.database)
        client = ManifestClient(StubTransport([MANIFEST]), self.cache, registry, self.policy)
        client.load("default", "https://example.invalid/manifest.json")
        self.clock.value = 106
        fallback = ManifestClient(
            StubTransport([TransportError("offline")]), self.cache, registry, self.policy
        ).load("default", "https://example.invalid/manifest.json")
        self.assertTrue(fallback.from_cache)
        self.assertTrue(fallback.stale)

    def test_catalog_and_metadata_use_stale_cache(self):
        catalog = CatalogClient(
            "https://example.invalid", StubTransport([CATALOG]), self.cache, self.media, self.policy
        )
        request = CatalogRequest("movie", "popular")
        catalog.fetch(request)
        metadata = MetadataClient(
            "https://example.invalid", StubTransport([META]), self.cache, self.media, self.policy
        )
        metadata.fetch("movie", "tt1")
        self.clock.value = 106

        stale_catalog = CatalogClient(
            "https://example.invalid",
            StubTransport([TransportError("offline")]),
            self.cache,
            self.media,
            self.policy,
        ).fetch(request)
        stale_item = MetadataClient(
            "https://example.invalid",
            StubTransport([TransportError("offline")]),
            self.cache,
            self.media,
            self.policy,
        ).fetch("movie", "tt1")
        self.assertTrue(stale_catalog.stale)
        self.assertEqual(stale_item.title, "Example")

    def test_search_keeps_successes_when_one_catalog_fails(self):
        class PartialClient:
            def fetch(inner_self, request):
                if request.catalog_id == "bad":
                    raise TransportError("offline")
                return CatalogResponse([MediaPreview("tt1", "movie", "Example")])

        catalogs = [
            CatalogDefinition("good", "movie", "Good", [CatalogExtra("search")], display_order=0),
            CatalogDefinition("bad", "movie", "Bad", [CatalogExtra("search")], display_order=1),
        ]
        outcome = SearchEngine(PartialClient()).search(catalogs, "Example")
        self.assertEqual([item.name for item in outcome.items], ["Example"])
        self.assertEqual(outcome.failed_catalogs, ["Bad"])
