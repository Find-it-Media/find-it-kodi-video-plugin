"""Trailer URL routing tests."""

import unittest

from resources.lib.util.video import is_direct_video_url, youtube_plugin_url, youtube_video_id


class VideoUrlTests(unittest.TestCase):
    def test_extracts_common_youtube_urls(self):
        values = (
            "https://www.youtube.com/watch?v=abc_123-XY",
            "https://youtu.be/abc_123-XY?t=3",
            "https://youtube.com/embed/abc_123-XY",
            "https://m.youtube.com/shorts/abc_123-XY",
        )
        for value in values:
            with self.subTest(value=value):
                self.assertEqual("abc_123-XY", youtube_video_id(value))

    def test_builds_youtube_plugin_url(self):
        self.assertEqual(
            "plugin://plugin.video.youtube/play/?video_id=abc_123-XY",
            youtube_plugin_url("abc_123-XY"),
        )

    def test_distinguishes_direct_media_from_web_pages(self):
        self.assertTrue(is_direct_video_url("https://cdn.example/trailer.m3u8?token=secret"))
        self.assertFalse(is_direct_video_url("https://example.test/watch/123"))


if __name__ == "__main__":
    unittest.main()
