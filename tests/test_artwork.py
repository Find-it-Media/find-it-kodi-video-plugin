"""Kodi artwork fallback behavior without fabricated URLs."""

import unittest

from resources.lib.kodi.artwork import artwork_dict
from resources.lib.models.media import Artwork, MediaPreview


class ArtworkTests(unittest.TestCase):
    def test_preview_background_fills_missing_poster(self) -> None:
        values = artwork_dict(
            MediaPreview("tt1", "movie", "Example", background="https://image.example/fanart.jpg")
        )
        self.assertEqual("https://image.example/fanart.jpg", values["poster"])
        self.assertEqual("https://image.example/fanart.jpg", values["thumb"])

    def test_metadata_uses_available_artwork_fallback_chain(self) -> None:
        values = artwork_dict(Artwork(landscape="https://image.example/landscape.jpg"))
        self.assertEqual("https://image.example/landscape.jpg", values["poster"])
        self.assertEqual("https://image.example/landscape.jpg", values["fanart"])
        self.assertEqual("https://image.example/landscape.jpg", values["thumb"])


if __name__ == "__main__":
    unittest.main()
