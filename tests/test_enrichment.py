"""Bounded metadata enrichment and restart scheduling tests."""

import unittest

from resources.lib.cache.database import Database
from resources.lib.cache.repository import EnrichmentRepository
from resources.lib.enrichment import MetadataEnricher
from resources.lib.exceptions import MetadataError


class MutableClock:
    def __init__(self, value=1_000_000):
        self.value = value

    def __call__(self):
        return self.value


class Manifest:
    def supports_resource(self, resource, media_type, upstream_id):
        return upstream_id != "unsupported"


class Client:
    def __init__(self, failing=()):
        self.failing = set(failing)
        self.calls = []

    def fetch(self, media_type, upstream_id):
        self.calls.append((media_type, upstream_id))
        if upstream_id in self.failing:
            raise MetadataError("synthetic failure")


class EnrichmentTests(unittest.TestCase):
    def setUp(self):
        self.database = Database(":memory:")
        self.clock = MutableClock()
        self.repository = EnrichmentRepository(self.database, self.clock)

    def tearDown(self):
        self.database.close()

    def test_candidates_are_bounded_and_prioritise_recent_user_items(self):
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO recent_items VALUES (?,?,?,?,?,?,?)",
                ("movie:recent", "movie", "recent", "Recent", "", self.clock(), "one"),
            )
            connection.execute(
                "INSERT INTO favourites VALUES (?,?,?,?,?,?,?,?)",
                ("movie:favourite", "movie", "favourite", "Favourite", "", "{}", self.clock(), "two"),
            )
            connection.execute(
                "INSERT INTO media_index VALUES (?,?,?,?,?,?,?,?)",
                ("movie:cached", "movie", "cached", "Cached", 2026, "", "{}", self.clock()),
            )
            connection.execute(
                "INSERT INTO item_catalog_membership VALUES (?,?,?,?,?,?)",
                ("movie:cached", "movie:list", "three", 0, self.clock(), self.clock()),
            )
        values = self.repository.candidates(limit=2, recent_days=14)
        self.assertEqual(["recent", "favourite"], [item["upstream_id"] for item in values])

    def test_batch_isolated_failures_skips_unsupported_and_cancels_between_items(self):
        candidates = [
            {"source_id": "one", "media_type": "movie", "upstream_id": "good"},
            {"source_id": "one", "media_type": "movie", "upstream_id": "bad"},
            {"source_id": "one", "media_type": "movie", "upstream_id": "unsupported"},
        ]
        repository = type("Repository", (), {"candidates": lambda self, limit, days: candidates})()
        client = Client(failing={"bad"})
        result = MetadataEnricher(repository, {"one": client}, {"one": Manifest()}, 20, 14).run()
        self.assertEqual((2, 1, 1, 1, False), (
            result.attempted, result.succeeded, result.failed, result.skipped, result.cancelled
        ))

        checks = iter((False, True))
        cancelled = MetadataEnricher(repository, {"one": client}, {"one": Manifest()}, 20, 14).run(
            lambda: next(checks, True)
        )
        self.assertTrue(cancelled.cancelled)
        self.assertEqual(1, cancelled.attempted)

    def test_schedule_persists_and_recovers_a_stale_running_job(self):
        self.assertTrue(self.repository.due(24))
        self.repository.start()
        self.assertFalse(self.repository.due(24))
        self.clock.value += 3601
        self.assertTrue(self.repository.due(24))
        self.repository.finish("complete", 3, 2, 1)
        self.assertFalse(self.repository.due(24))
        self.clock.value += 24 * 3600
        self.assertTrue(self.repository.due(24))


if __name__ == "__main__":
    unittest.main()
