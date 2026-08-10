"""Stremio stream parsing and playback policy."""

import unittest

from resources.lib.playback.stremio import kodi_path, quality, sort_streams, stream_label
from resources.lib.util.labels import source_display_name
from resources.lib.stremio.streams import parse_streams


class StreamTests(unittest.TestCase):
    def test_parses_direct_youtube_subtitle_and_unsupported_streams(self):
        streams = parse_streams(
            {
                "streams": [
                    {
                        "name": "Direct 1080p",
                        "description": "Legal sample",
                        "url": "https://video.example/sample.mp4",
                        "subtitles": [{"url": "https://video.example/en.vtt", "lang": "eng"}],
                    },
                    {"name": "YouTube", "ytId": "abc123"},
                    {"name": "Torrent", "infoHash": "deadbeef"},
                    {"name": "Unsafe", "url": "plugin://unexpected/run"},
                ]
            }
        )
        self.assertEqual(3, len(streams))
        self.assertTrue(streams[0].playable)
        self.assertEqual("eng", streams[0].subtitles[0].language)
        self.assertEqual("abc123", streams[1].youtube_id)
        self.assertFalse(streams[2].playable)

    def test_quality_sort_and_labels(self):
        streams = parse_streams(
            {
                "streams": [
                    {"name": "SD 480p", "url": "https://example/480.mp4"},
                    {"name": "UHD 4K", "description": "Best", "url": "https://example/4k.mp4"},
                    {"name": "HD 1080p", "url": "https://example/1080.mp4"},
                ]
            }
        )
        ordered = sort_streams(streams, "quality_desc")
        self.assertEqual([2160, 1080, 480], [quality(item) for item in ordered])
        self.assertEqual("UHD 4K — Best", stream_label(ordered[0]))

    def test_proxy_request_headers_are_encoded_for_kodi(self):
        stream = parse_streams(
            {
                "streams": [
                    {
                        "name": "Protected",
                        "url": "https://video.example/movie.m3u8",
                        "behaviorHints": {
                            "notWebReady": True,
                            "proxyHeaders": {
                                "request": {"User-Agent": "Find It Player", "Referer": "https://example.test/"}
                            },
                        },
                    }
                ]
            }
        )[0]
        path = kodi_path(stream)
        self.assertIn("|", path)
        self.assertIn("User-Agent=Find+It+Player", path)
        self.assertIn("Referer=https%3A%2F%2Fexample.test%2F", path)

    def test_account_and_repeated_provider_prefixes_are_hidden(self):
        self.assertEqual("AIOStreams", source_display_name("AIOStreams | private-user"))
        stream = parse_streams(
            {
                "streams": [
                    {
                        "name": "AIOStreams | private-user",
                        "description": "1080p | Direct",
                        "url": "https://example/movie.mp4",
                    }
                ]
            }
        )[0]
        from dataclasses import replace

        stream = replace(stream, source_name="AIOStreams | private-user")
        label = stream_label(stream)
        self.assertEqual("1080p | Direct", label)
        self.assertNotIn("private-user", label)
        self.assertEqual(
            "AIOStreams: 1080p | Direct",
            stream_label(replace(stream, show_source_name=True)),
        )


if __name__ == "__main__":
    unittest.main()
