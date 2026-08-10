"""SQLite cache expiry and local membership behavior."""

import unittest

from resources.lib.cache.database import Database
from resources.lib.cache.repository import CacheRepository, CatalogRegistry, MediaRepository
from resources.lib.models.manifest import CatalogDefinition
from resources.lib.models.media import MediaPreview


class MutableClock:
    def __init__(self, value: int):
        self.value = value

    def __call__(self) -> int:
        return self.value


class CacheRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.database = Database(":memory:")
        self.clock = MutableClock(100)
        self.cache = CacheRepository(self.database, self.clock)

    def tearDown(self) -> None:
        self.database.close()

    def test_hit_expiry_stale_fallback_and_invalidation(self) -> None:
        self.cache.put_manifest("default", "url", {"id": "x"}, 10, "etag")
        self.assertFalse(self.cache.get_manifest("default", "url").stale)
        self.clock.value = 111
        self.assertIsNone(self.cache.get_manifest("default", "url"))
        self.assertTrue(self.cache.get_manifest("default", "url", allow_stale=True).stale)
        self.cache.invalidate("manifest", "default")
        self.assertIsNone(self.cache.get_manifest("default", "url", allow_stale=True))

    def test_membership_updates_without_duplication(self) -> None:
        repository = MediaRepository(self.database, self.clock)
        item = MediaPreview("tt1", "movie", "Example", ids={"imdb": "tt1"})
        repository.record_membership("default", "movie:list", [item])
        self.clock.value = 200
        repository.record_membership("default", "movie:list", [item])
        row = self.database.connection.execute(
            "SELECT COUNT(*) AS total, MIN(first_seen) AS first_seen, MAX(last_seen) AS last_seen "
            "FROM item_catalog_membership"
        ).fetchone()
        self.assertEqual(row["total"], 1)
        self.assertEqual(row["first_seen"], 100)
        self.assertEqual(row["last_seen"], 200)

    def test_local_recommendations_and_catalog_intersections(self) -> None:
        repository = MediaRepository(self.database, self.clock)
        registry = CatalogRegistry(self.database)
        catalogs = [
            CatalogDefinition("a", "movie", "List A", display_order=0),
            CatalogDefinition("b", "movie", "List B", display_order=1),
            CatalogDefinition("c", "movie", "List C", display_order=2),
        ]
        registry.replace("default", catalogs)
        registry.set_alias("default", catalogs[1].key, "My Shared List")
        registry.set_pinned("default", catalogs[2].key, True)
        self.assertEqual("My Shared List", registry.display_name(catalogs[1]))
        self.assertEqual(["List C", "List A", "List B"], [item.name for item in registry.order_catalogs(catalogs)])
        registry.set_alias("default", catalogs[1].key, None)
        self.assertEqual("List B", registry.display_name(catalogs[1]))
        first = MediaPreview("tt1", "movie", "Everywhere", ids={"imdb": "tt1"}, raw={"genres": ["Drama", "Mystery"]})
        second = MediaPreview("tt2", "movie", "Shared", ids={"imdb": "tt2"}, raw={"genres": ["Drama"]})
        third = MediaPreview("tt3", "movie", "Solo", ids={"imdb": "tt3"}, raw={"genres": ["Comedy"]})
        repository.record_membership("default", catalogs[0].key, [first, second, third])
        repository.record_membership("default", catalogs[1].key, [first, second])
        repository.record_membership("default", catalogs[2].key, [first])

        recommended = repository.most_recommended("movie")
        self.assertEqual(["Everywhere", "Shared"], [item["title"] for item in recommended])
        self.assertEqual([3, 2], [item["catalog_count"] for item in recommended])

        intersections = repository.catalog_intersections("movie")
        self.assertEqual(1, len(intersections))
        self.assertEqual(("List A", "List B", 2), (
            intersections[0]["left_name"],
            intersections[0]["right_name"],
            intersections[0]["item_count"],
        ))
        shared = repository.intersection_items(
            "default", catalogs[0].key, "default", catalogs[1].key
        )
        self.assertEqual({"Everywhere", "Shared"}, {item["title"] for item in shared})

        from resources.lib.stremio.metadata import parse_metadata

        source = parse_metadata({"meta": {"id": "tt0", "type": "movie", "name": "Source", "genres": ["Drama", "Mystery"]}})
        source.source_id = "default"
        similar = repository.similar_titles(source)
        self.assertEqual(["Everywhere", "Shared"], [item["title"] for item in similar])
        self.assertGreater(similar[0]["similarity_score"], similar[1]["similarity_score"])

        cast_item = parse_metadata(
            {"meta": {"id": "tt4", "type": "movie", "name": "Cast Title", "cast": [{"name": "Actor One", "character": "Lead"}]}}
        )
        repository.index_item(cast_item)
        known_for = repository.titles_for_person("actor one", "movie")
        self.assertEqual(["Cast Title"], [value["title"] for value in known_for])
        self.assertEqual("Lead", known_for[0]["person_role"])
