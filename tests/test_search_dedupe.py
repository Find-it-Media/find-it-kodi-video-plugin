"""Conservative search deduplication."""

import unittest

from resources.lib.models.media import MediaPreview
from resources.lib.search.dedupe import SearchSource, deduplicate


class SearchDedupeTests(unittest.TestCase):
    def test_same_imdb_id_merges_and_retains_sources(self) -> None:
        first = MediaPreview("source-a", "movie", "Alien", 1979, ids={"imdb": "tt0078748"})
        second = MediaPreview(
            "source-b", "movie", "Alien", 1979, poster="poster", ids={"imdb": "tt0078748"}
        )
        result = deduplicate(
            [
                (SearchSource("a", "A"), [first]),
                (SearchSource("b", "B"), [second]),
            ]
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].poster, "poster")
        self.assertEqual([item.catalog_id for item in result[0].sources], ["a", "b"])

    def test_title_year_fallback_is_conservative(self) -> None:
        first = MediaPreview("", "movie", "The Example", 2020)
        same = MediaPreview("", "movie", "The Example!", 2020)
        conflict = MediaPreview("", "movie", "The Example", 2021)
        result = deduplicate(
            [
                (SearchSource("a", "A"), [first]),
                (SearchSource("b", "B"), [same, conflict]),
            ]
        )
        self.assertEqual(len(result), 2)

    def test_same_external_id_different_media_type_does_not_merge(self) -> None:
        movie = MediaPreview("a", "movie", "Example", ids={"tmdb": "1"})
        series = MediaPreview("b", "series", "Example", ids={"tmdb": "1"})
        result = deduplicate(
            [
                (SearchSource("a", "A"), [movie]),
                (SearchSource("b", "B"), [series]),
            ]
        )
        self.assertEqual(len(result), 2)
