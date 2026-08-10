"""Full metadata normalisation."""

import json
import unittest
from pathlib import Path

from resources.lib.stremio.metadata import parse_metadata


FIXTURES = Path(__file__).parent / "fixtures"


class MetadataParserTests(unittest.TestCase):
    def test_movie(self) -> None:
        payload = json.loads((FIXTURES / "meta_movie.json").read_text())
        item = parse_metadata(payload)
        self.assertEqual(item.title, "Alien")
        self.assertEqual(item.runtime_seconds, 7020)
        self.assertEqual(item.ids, {"imdb": "tt0078748", "tmdb": "348"})
        self.assertEqual(item.ratings["imdb"], 8.5)
        self.assertEqual(item.cast[1].role, "Officer")
        self.assertIn("youtube.com", item.trailers[0].url)

    def test_series_episodes_sort_numerically(self) -> None:
        payload = json.loads((FIXTURES / "meta_series.json").read_text())
        item = parse_metadata(payload)
        self.assertEqual(
            [(episode.season, episode.episode) for episode in item.episodes],
            [(0, 1), (1, 1), (2, 2)],
        )
