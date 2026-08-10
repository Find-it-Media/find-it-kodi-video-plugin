"""Favourites, recents, and search history persistence."""

import unittest

from resources.lib.cache.database import Database
from resources.lib.cache.repository import MediaRepository
from resources.lib.favourites.repository import FavouritesRepository
from resources.lib.models.media import Artwork, MediaItem
from resources.lib.search.history import SearchHistoryRepository


def item() -> MediaItem:
    return MediaItem(
        canonical_id="source:movie:tt1",
        upstream_id="tt1",
        type="movie",
        title="Example",
        artwork=Artwork(poster="poster"),
        raw={"id": "tt1", "name": "Example"},
    )


class LocalRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.database = Database(":memory:")

    def tearDown(self) -> None:
        self.database.close()

    def test_favourites_roundtrip(self) -> None:
        repository = FavouritesRepository(self.database, lambda: 10)
        repository.add(item())
        self.assertTrue(repository.contains("source:movie:tt1"))
        self.assertEqual(repository.list()[0].title, "Example")
        self.assertEqual(repository.list()[0].source_id, "default")
        repository.remove("source:movie:tt1")
        self.assertFalse(repository.contains("source:movie:tt1"))

    def test_favourites_export_and_safe_merge_import(self) -> None:
        repository = FavouritesRepository(self.database, lambda: 10)
        repository.add(item())
        payload = repository.export_data()
        self.assertEqual("findit-favourites", payload["format"])
        self.assertEqual(1, len(payload["favourites"]))
        repository.remove("source:movie:tt1")
        self.assertEqual(1, repository.import_data(payload))
        self.assertEqual("Example", repository.list()[0].title)
        self.assertEqual(0, repository.import_data({"format": "unknown"}))

    def test_recent_roundtrip(self) -> None:
        repository = MediaRepository(self.database, lambda: 10)
        repository.record_recent(item())
        self.assertEqual(repository.recent()[0]["upstream_id"], "tt1")
        self.assertEqual(repository.recent()[0]["source_id"], "default")
        repository.clear_recent()
        self.assertEqual(repository.recent(), [])

    def test_search_history_deduplicates_and_clears(self) -> None:
        repository = SearchHistoryRepository(self.database, lambda: 10, limit=2)
        repository.add(" Alien ", "movie")
        repository.add("alien", "movie")
        repository.add("Dune", "movie")
        self.assertEqual([entry.query for entry in repository.list()], ["Dune", "alien"])
        repository.remove(repository.list()[0].id)
        self.assertEqual(len(repository.list()), 1)
        repository.clear()
        self.assertEqual(repository.list(), [])
