"""STRM, NFO, and artwork library export behavior."""

import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from xml.etree import ElementTree

from resources.lib.library.exporter import LibraryExporter, managed_items, prune_managed, safe_name
from resources.lib.library.manager import LibraryJob, format_size
from resources.lib.models.media import Artwork, Episode, MediaItem


def media(media_type="movie"):
    return MediaItem(
        canonical_id="imdb:tt1",
        upstream_id="tt1",
        type=media_type,
        title='Smoke: A/B? "Movie"',
        year=2026,
        plot="Plot & details",
        genres=["Drama"],
        ids={"imdb": "tt1", "tmdb": "12"},
        artwork=Artwork(poster="https://img.test/poster.jpg"),
        episodes=[Episode("tt1:1:2", "Second", 1, 2, plot="Episode plot")],
        source_id="manifest_2",
    )


class LibraryExporterTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.downloads = []

        def downloader(url, path):
            self.downloads.append((url, path.name))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"image")
            return True

        self.exporter = LibraryExporter(Path(self.temporary.name), downloader=downloader)

    def tearDown(self):
        self.temporary.cleanup()

    def test_movie_export_writes_safe_strm_nfo_and_artwork(self):
        paths = self.exporter.export(media())
        stream = next(path for path in paths if path.suffix == ".strm")
        self.assertNotIn(":", stream.parent.name)
        query = parse_qs(urlparse(stream.read_text().strip()).query)
        self.assertEqual(["play"], query["action"])
        self.assertEqual(["manifest_2"], query["source"])
        root = ElementTree.parse(stream.parent / "movie.nfo").getroot()
        self.assertEqual("Smoke: A/B? \"Movie\"", root.findtext("title"))
        self.assertTrue((stream.parent / "poster.jpg").is_file())

    def test_show_export_writes_episode_routes_and_nfos(self):
        item = media("series")
        paths = self.exporter.export(item)
        directory = next(path.parent for path in paths if path.name == "tvshow.nfo")
        stream = directory / "S01E02.strm"
        query = parse_qs(urlparse(stream.read_text().strip()).query)
        self.assertEqual(["tt1"], query["show_id"])
        self.assertEqual(["1"], query["season"])
        self.assertEqual(["2"], query["episode"])
        episode = ElementTree.parse(directory / "S01E02.nfo").getroot()
        self.assertEqual("Second", episode.findtext("title"))

    def test_safe_name_rejects_only_filename_characters(self):
        self.assertEqual("A B C", safe_name(" A/B:C? "))

    def test_managed_markers_allow_only_stale_automatic_pruning(self):
        root = Path(self.temporary.name)
        automatic = LibraryExporter(root, downloader=lambda *_args: False, run_id="old", automatic=True)
        manual = LibraryExporter(root, downloader=lambda *_args: False, run_id="", automatic=False)
        automatic.export(media())
        other = media()
        other.title = "Manual Movie"
        other.upstream_id = "tt9"
        manual.export(other)
        self.assertEqual(2, len(managed_items(root)))
        removed = prune_managed(root, "new")
        self.assertEqual(1, len(removed))
        self.assertTrue((root / "Movies" / "Manual Movie (2026)").is_dir())

    def test_show_episode_limit_is_applied(self):
        item = media("series")
        item.episodes = [
            Episode("tt1:1:1", "First", 1, 1),
            Episode("tt1:1:2", "Second", 1, 2),
        ]
        exporter = LibraryExporter(Path(self.temporary.name), max_episodes_per_show=1)
        exporter.export(item)
        directory = Path(self.temporary.name) / "TV Shows" / "Smoke A B Movie (2026)"
        self.assertTrue((directory / "S01E01.strm").is_file())
        self.assertFalse((directory / "S01E02.strm").exists())

    def test_job_state_and_cancellation_are_private_and_persistent(self):
        job = LibraryJob(Path(self.temporary.name))
        job.update(status="running", exported=3)
        self.assertEqual(3, job.state()["exported"])
        self.assertEqual(0o600, job.state_path.stat().st_mode & 0o777)
        job.request_cancel()
        self.assertTrue(job.cancelled())
        job.clear_cancel()
        self.assertFalse(job.cancelled())
        self.assertEqual("1.0 GB", format_size(1024 ** 3))


if __name__ == "__main__":
    unittest.main()
