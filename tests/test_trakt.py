"""Trakt token persistence and scrobble payload behavior."""

import tempfile
import unittest
from pathlib import Path

from resources.lib.trakt.client import scrobble_payload
from resources.lib.trakt.storage import PendingPlayback, TokenStore


class TraktTests(unittest.TestCase):
    def test_movie_and_episode_payloads_are_bounded_and_identified(self):
        movie = scrobble_payload(
            {"kind": "movie", "title": "Smoke", "year": 2026, "ids": {"imdb": "tt1"}},
            120,
        )
        self.assertEqual(100.0, movie["progress"])
        self.assertEqual("tt1", movie["movie"]["ids"]["imdb"])
        episode = scrobble_payload(
            {
                "kind": "episode",
                "show_title": "Show",
                "show_ids": {"imdb": "tt2"},
                "season": 1,
                "episode": 3,
            },
            42.5,
        )
        self.assertEqual({"season": 1, "number": 3}, episode["episode"])
        self.assertEqual("tt2", episode["show"]["ids"]["imdb"])

    def test_private_token_and_pending_session_storage(self):
        with tempfile.TemporaryDirectory() as temporary:
            token = TokenStore(Path(temporary) / "token.json")
            token.save({"access_token": "secret"})
            self.assertTrue(token.is_connected())
            self.assertEqual(0o600, token.path.stat().st_mode & 0o777)
            pending = PendingPlayback(Path(temporary) / "pending.json")
            pending.write({"kind": "movie"})
            self.assertEqual("movie", pending.consume()["kind"])
            self.assertEqual({}, pending.consume())


if __name__ == "__main__":
    unittest.main()
