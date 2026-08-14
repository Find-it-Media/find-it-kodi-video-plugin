"""End-to-end router smoke test with synthetic HTTP and Kodi adapters."""

import json
import sys
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

from resources.lib.router import Router


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in {"/manifest.json", "/two/manifest.json"}:
            second = self.path == "/two/manifest.json"
            payload = {
                "id": "org.example.smoke2" if second else "org.example.smoke",
                "name": "Smoke Two" if second else "Smoke",
                "version": "1.0.0",
                "types": ["movie", "series"],
                "resources": ["catalog", "stream"] if second else ["catalog", "meta"],
                "catalogs": [
                    {
                        "type": "movie",
                        "id": "popular",
                        "name": "Popular",
                        "extra": [
                            {"name": "genre", "options": ["Drama", "Comedy"]},
                            {"name": "skip"},
                        ],
                    },
                    {"type": "series", "id": "shows", "name": "Shows"},
                ],
            }
        elif (
            self.path in {"/catalog/movie/popular.json", "/two/catalog/movie/popular.json"}
            or self.path.startswith("/catalog/movie/popular/skip=")
            or self.path.startswith("/two/catalog/movie/popular/skip=")
        ):
            if "skip=2" in self.path:
                payload = {
                    "metas": [
                        {"id": "tt4", "type": "movie", "name": "Third Movie"},
                        {"id": "tt5", "type": "movie", "name": "Fourth Movie"},
                    ]
                }
            elif "skip=4" in self.path:
                payload = {"metas": []}
            else:
                payload = {
                    "metas": [
                        {"id": "tt1", "type": "movie", "name": "Smoke Movie"},
                        {"id": "tt3", "type": "movie", "name": "Second Movie", "genres": ["Drama"], "cast": ["Actor One"]},
                    ]
                }
        elif self.path in {"/meta/movie/tt1.json", "/two/meta/movie/tt1.json"}:
            payload = {"meta": {"id": "tt1", "type": "movie", "name": "Smoke Movie", "genres": ["Drama"], "cast": ["Actor One"]}}
        elif self.path in {"/meta/movie/tt3.json", "/two/meta/movie/tt3.json"}:
            payload = {"meta": {"id": "tt3", "type": "movie", "name": "Second Movie", "genres": ["Drama"], "cast": ["Actor One"]}}
        elif self.path in {"/meta/movie/tt4.json", "/two/meta/movie/tt4.json"}:
            payload = {"meta": {"id": "tt4", "type": "movie", "name": "Third Movie"}}
        elif self.path in {"/meta/movie/tt5.json", "/two/meta/movie/tt5.json"}:
            payload = {"meta": {"id": "tt5", "type": "movie", "name": "Fourth Movie"}}
        elif self.path in {"/catalog/series/shows.json", "/two/catalog/series/shows.json"}:
            payload = {"metas": [{"id": "tt2", "type": "series", "name": "Smoke Show"}]}
        elif self.path in {"/meta/series/tt2.json", "/two/meta/series/tt2.json"}:
            payload = {
                "meta": {
                    "id": "tt2",
                    "type": "series",
                    "name": "Smoke Show",
                    "videos": [
                        {"id": "tt2:1:1", "title": "Pilot", "season": 1, "episode": 1}
                    ],
                }
            }
        elif self.path == "/two/stream/movie/tt1.json":
            payload = {
                "streams": [
                    {"name": "720p", "url": "https://video.example/movie-720.mp4"},
                    {"name": "1080p", "url": "https://video.example/movie-1080.mp4"},
                ]
            }
        elif self.path in {"/two/stream/series/tt2%3A1%3A1.json", "/two/stream/series/tt2:1:1.json"}:
            payload = {"streams": [{"name": "Episode 1080p", "url": "https://video.example/episode.mp4"}]}
        else:
            self.send_error(404)
            return
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format, *args):
        return


class FakeListItem:
    def __init__(self, label="", path=""):
        self.label = label
        self.path = path
        self.info = {}
        self.art = {}
        self.properties = {}
        self.context = []
        self.subtitles = []

    def setInfo(self, kind, values):
        self.info[kind] = values

    def setArt(self, values):
        self.art.update(values)

    def setProperty(self, key, value):
        self.properties[key] = value

    def addContextMenuItems(self, values, replaceItems=False):
        self.context.extend(values)

    def setPath(self, value):
        self.path = value

    def setSubtitles(self, values):
        self.subtitles = list(values)

    def setContentLookup(self, value):
        return None


class RouterSmokeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.items = []
        self.information_items = []
        self.text_views = []
        self.builtins = []
        self.content_types = []
        self.resolved = []
        self.original_modules = {name: sys.modules.get(name) for name in ("xbmc", "xbmcaddon", "xbmcgui", "xbmcplugin", "xbmcvfs")}
        self.original_argv = list(sys.argv)

        settings = {
            "manifest_url": "http://127.0.0.1:{}/manifest.json".format(self.server.server_port),
            "manifest_url_2": "http://127.0.0.1:{}/two/manifest.json".format(self.server.server_port),
            "cache_enabled": "true",
            "offline_cache_fallback": "true",
            "remember_searches": "true",
            "remember_browsing_history": "true",
            "default_home_mode": "root",
            "default_item_behavior": "explorer",
            "playback_ack_1": "true",
            "playback_ack_2": "true",
            "playback_mode": "autoplay",
            "stream_sort_order": "quality_desc",
            "library_movie_limit": "3",
            "library_show_limit": "2",
            "library_episode_limit": "1",
            "library_max_storage_gb": "1",
            "library_auto_movies": "true",
            "library_auto_shows": "true",
            # Wall is deliberately unconditional; this obsolete stored value
            # must no longer be able to disable the project's layout.
            "force_wall_view": "false",
        }
        self.settings = settings

        class FakeAddon:
            def getAddonInfo(inner_self, key):
                return str(Path(self.temp.name) / "profile") if key == "profile" else ""

            def getSettingString(inner_self, key):
                return settings.get(key, "")

            def getSetting(inner_self, key):
                return settings.get(key, "")

            def getSettingBool(inner_self, key):
                return settings.get(key, "false").lower() == "true"

            def getLocalizedString(inner_self, key):
                return ""

            def openSettings(inner_self):
                return None

        class FakeDialog:
            def notification(inner_self, *args, **kwargs):
                return None

            def ok(inner_self, *args, **kwargs):
                return None

            def yesno(inner_self, *args, **kwargs):
                return True

            def input(inner_self, *args, **kwargs):
                return ""

            def select(inner_self, *args, **kwargs):
                return -1

            def textviewer(inner_self, *args, **kwargs):
                self.text_views.append(args)
                return None

            def info(inner_self, item):
                self.information_items.append(item)
                return True

        class FakeDialogProgress:
            def create(inner_self, *args, **kwargs):
                return None

            def update(inner_self, *args, **kwargs):
                return None

            def iscanceled(inner_self):
                return False

            def close(inner_self):
                return None

        xbmc = types.ModuleType("xbmc")
        xbmc.LOGERROR = 4
        xbmc.log = lambda *args, **kwargs: None
        xbmc.executebuiltin = lambda command, *args, **kwargs: self.builtins.append(command)
        xbmc.sleep = lambda milliseconds: None
        xbmc.getCondVisibility = lambda *args, **kwargs: False
        xbmc.executeJSONRPC = lambda request: json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "result": {
                    "sources": [
                        {"file": str(Path(self.temp.name) / "profile" / "library" / "Movies")},
                        {"file": str(Path(self.temp.name) / "profile" / "library" / "TV Shows")},
                    ]
                },
            }
        )
        xbmc.Player = lambda: types.SimpleNamespace(play=lambda *args, **kwargs: None)
        xbmcaddon = types.ModuleType("xbmcaddon")
        xbmcaddon.Addon = FakeAddon
        xbmcgui = types.ModuleType("xbmcgui")
        xbmcgui.ListItem = FakeListItem
        xbmcgui.Dialog = FakeDialog
        xbmcgui.DialogProgress = FakeDialogProgress
        xbmcplugin = types.ModuleType("xbmcplugin")
        xbmcplugin.addDirectoryItem = lambda handle, url, item, isFolder: self.items.append((url, item, isFolder)) or True
        xbmcplugin.endOfDirectory = lambda *args, **kwargs: True
        xbmcplugin.setContent = lambda handle, value: self.content_types.append(value)
        xbmcplugin.setResolvedUrl = lambda handle, succeeded, item: self.resolved.append((succeeded, item)) or True
        xbmcvfs = types.ModuleType("xbmcvfs")
        xbmcvfs.translatePath = lambda value: value
        sys.modules.update({"xbmc": xbmc, "xbmcaddon": xbmcaddon, "xbmcgui": xbmcgui, "xbmcplugin": xbmcplugin, "xbmcvfs": xbmcvfs})

    def tearDown(self):
        sys.argv = self.original_argv
        for name, module in self.original_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def dispatch(self, params):
        self.items.clear()
        self.information_items.clear()
        self.text_views.clear()
        self.builtins.clear()
        self.content_types.clear()
        self.resolved.clear()
        sys.argv = ["plugin://plugin.video.findit/", "1", "?" + urlencode(params)]
        Router().dispatch()
        return list(self.items)

    def test_root_catalog_and_metadata_routes(self):
        root = self.dispatch({"action": "root"})
        self.assertIn("Movies", [item.label for _, item, _ in root])

        catalog = self.dispatch({"action": "catalog", "type": "movie", "id": "popular", "extras": "{}"})
        self.assertIn("Smoke Movie", [item.label for _, item, _ in catalog])

        self.dispatch({"action": "metadata", "type": "movie", "id": "tt1"})
        self.assertEqual(["Smoke Movie"], [item.label for item in self.information_items])
        self.assertIn("action=play", self.information_items[0].path)
        self.assertIn("id=tt1", self.information_items[0].path)

    def test_home_feeds_render_media_without_catalogue_navigation(self):
        popular = self.dispatch(
            {"action": "home_feed", "type": "movie", "feed": "popular", "limit": "1"}
        )
        self.assertEqual(["Smoke Movie"], [item.label for _, item, _ in popular])
        self.assertTrue(all("action=metadata" in url for url, _, _ in popular))
        self.assertNotIn("Next Page >", [item.label for _, item, _ in popular])

        missing = self.dispatch(
            {"action": "home_feed", "type": "movie", "feed": "trending"}
        )
        self.assertEqual([], missing)

    def test_unconfigured_skin_feeds_finish_without_failed_directories(self):
        self.settings["manifest_url"] = ""
        self.settings["manifest_url_2"] = ""
        self.settings["manifest_url_3"] = ""

        self.assertEqual([], self.dispatch(
            {"action": "home_feed", "type": "movie", "feed": "trending"}
        ))
        setup = self.dispatch({"action": "media_root", "type": "series"})
        self.assertEqual(
            ["Set at least one manifest URL to begin.", "Settings"],
            [item.label for _, item, _ in setup],
        )
        self.assertEqual([], self.dispatch({"action": "genres", "type": "movie"}))
        self.assertEqual([], self.dispatch({"action": "genres", "type": "series"}))
        self.assertEqual([], self.dispatch({"action": "providers"}))

    def test_home_recent_omits_clear_and_empty_state_items(self):
        self.dispatch({"action": "metadata", "type": "movie", "id": "tt1"})
        recent = self.dispatch({"action": "home_recent", "type": "movie"})
        self.assertEqual(["Smoke Movie"], [item.label for _, item, _ in recent])
        self.assertTrue(all("action=metadata" in url for url, _, _ in recent))

    def test_home_continue_uses_private_resume_progress(self):
        from resources.lib.trakt import PlaybackProgress

        progress = PlaybackProgress(
            Path(self.temp.name) / "profile" / "playback-progress.json"
        )
        progress.update(
            {
                "kind": "movie",
                "media_type": "movie",
                "upstream_id": "tt1",
                "source_id": "default",
                "title": "Smoke Movie",
            },
            40,
            100,
        )
        values = self.dispatch({"action": "home_continue", "type": "movie"})
        self.assertEqual(["Smoke Movie"], [item.label for _, item, _ in values])
        self.assertEqual("40.0", values[0][1].properties["ResumeTime"])
        self.assertEqual("100.0", values[0][1].properties["TotalTime"])

    def test_media_lists_use_wall_view_and_offer_more_options(self):
        catalog = self.dispatch({"action": "catalog", "type": "movie", "id": "popular", "extras": "{}"})
        movie = next(item for _, item, _ in catalog if item.label == "Smoke Movie")
        self.assertIn("Container.SetViewMode(500)", self.builtins)
        self.assertIn("More Options", [label for label, _ in movie.context])
        self.assertIn("Play", [label for label, _ in movie.context])
        self.assertIn("Export to Kodi Library", [label for label, _ in movie.context])
        self.assertNotIn("Trailer", [label for label, _ in movie.context])
        self.assertFalse(any(label.startswith("Browse ") for label, _ in movie.context))

    def test_catalogue_pagination_has_previous_and_next_routes(self):
        page = self.dispatch(
            {"action": "catalog", "type": "movie", "id": "popular", "source": "default", "extras": '{"skip":"2"}', "page_size": "2"}
        )
        labels = [item.label for _, item, _ in page]
        self.assertIn("< Previous Page", labels)
        self.assertIn("Next Page >", labels)
        previous_url = next(url for url, item, _ in page if item.label == "< Previous Page")
        query = parse_qs(urlparse(previous_url).query)
        self.assertEqual("2", query["page_size"][0])
        self.assertEqual({"skip": "0"}, json.loads(query["extras"][0]))

    def test_every_directory_defaults_to_a_wall_compatible_view(self):
        root = self.dispatch({"action": "root"})
        self.assertTrue(root)
        self.assertIn("Smart Picks", [item.label for _, item, _ in root])
        smart = next(item for _, item, _ in root if item.label == "Smart Picks")
        self.assertTrue(smart.art["thumb"].endswith("resources/media/navigation/smart-picks.jpg"))
        self.assertIn("Container.SetViewMode(500)", self.builtins)

        genres = self.dispatch({"action": "genres", "type": "movie"})
        self.assertIn("Container.SetViewMode(500)", self.builtins)
        self.assertEqual("images", self.content_types[-1])
        drama = next(item for _, item, _ in genres if item.label == "Drama")
        self.assertTrue(drama.art["thumb"].endswith("resources/media/genres/drama.jpg"))

    def test_show_information_browse_button_targets_seasons(self):
        self.dispatch({"action": "metadata", "type": "series", "id": "tt2"})
        self.assertEqual(["Smoke Show"], [item.label for item in self.information_items])
        show = self.information_items[0]
        query = parse_qs(urlparse(show.path).query)
        self.assertEqual("season", query["action"][0])
        self.assertEqual("series", query["type"][0])
        self.assertEqual("tt2", query["id"][0])
        self.assertEqual("false", show.properties["IsPlayable"])

        seasons = self.dispatch({"action": "season", "type": "series", "id": "tt2"})
        self.assertEqual(["Season 1"], [item.label for _, item, _ in seasons])

        episodes = self.dispatch({"action": "season", "type": "series", "id": "tt2", "season": "1"})
        self.assertEqual(["01 - Pilot"], [item.label for _, item, _ in episodes])
        self.dispatch({"action": "episode", "type": "series", "id": "tt2", "season": "1", "value": "1"})
        self.assertIn("action=play", self.information_items[0].path)
        self.assertIn("tt2%3A1%3A1", self.information_items[0].path)

    def test_smart_picks_use_local_catalogue_membership(self):
        self.dispatch({"action": "catalog", "type": "movie", "id": "popular", "source": "default", "extras": "{}"})
        self.dispatch({"action": "catalog", "type": "movie", "id": "popular", "source": "manifest_2", "extras": "{}"})

        smart = self.dispatch({"action": "smart"})
        self.assertEqual(
            ["Most Recommended", "Seen Everywhere", "Catalogue Intersections"],
            [item.label for _, item, _ in smart],
        )
        recommended = self.dispatch({"action": "smart", "mode": "most", "minimum": "2"})
        self.assertEqual({"Smoke Movie", "Second Movie"}, {item.label for _, item, _ in recommended})
        intersections = self.dispatch({"action": "smart", "mode": "intersections"})
        self.assertEqual(1, len(intersections))
        self.assertIn("2 titles", intersections[0][1].label)

        similar = self.dispatch({"action": "similar", "type": "movie", "id": "tt1", "source": "default"})
        self.assertEqual(["Second Movie"], [item.label for _, item, _ in similar])

        cast = self.dispatch({"action": "cast", "type": "movie", "id": "tt1", "source": "default"})
        self.assertEqual(["Actor One"], [item.label for _, item, _ in cast])
        known_for = self.dispatch({"action": "cast", "type": "movie", "person": "Actor One"})
        self.assertEqual({"Smoke Movie", "Second Movie"}, {item.label for _, item, _ in known_for})

    def test_same_catalog_identity_is_kept_separate_per_manifest(self):
        catalogs = self.dispatch({"action": "all_catalogs", "type": "movie"})
        labels = [item.label for _, item, _ in catalogs]
        self.assertEqual(["Smoke: Popular", "Smoke Two: Popular"], labels)
        urls = [url for url, _, _ in catalogs]
        self.assertIn("source=default", urls[0])
        self.assertIn("source=manifest_2", urls[1])
        self.assertEqual("catalog", parse_qs(urlparse(urls[0]).query)["action"][0])
        self.assertIn("Filter Catalogue", [label for label, _ in catalogs[0][1].context])
        self.assertIn("Rename Catalogue", [label for label, _ in catalogs[0][1].context])
        self.assertIn("Pin Catalogue", [label for label, _ in catalogs[0][1].context])
        self.assertIn("Export First X to Kodi Library", [label for label, _ in catalogs[0][1].context])

    def test_catalog_only_source_falls_back_to_compatible_metadata_source(self):
        self.dispatch({"action": "metadata", "type": "movie", "id": "tt1", "source": "manifest_2"})
        self.assertEqual(["Smoke Movie"], [item.label for item in self.information_items])
        self.assertIn("source=default", self.information_items[0].path)

    def test_more_options_omits_genre_and_duplicate_information_entries(self):
        options = self.dispatch({"action": "options", "type": "movie", "id": "tt1", "source": "default"})
        labels = [item.label for _, item, _ in options]
        self.assertNotIn("Drama", labels)
        self.assertNotIn("Information", labels)
        self.assertIn("IDs & Sources", labels)

    def test_play_fetches_sorts_and_resolves_stream(self):
        self.dispatch({"action": "play", "type": "movie", "id": "tt1", "source": "default"})
        self.assertEqual(1, len(self.resolved))
        succeeded, item = self.resolved[0]
        self.assertTrue(succeeded)
        self.assertEqual("https://video.example/movie-1080.mp4", item.path)

    def test_movie_and_show_library_export_routes(self):
        self.dispatch({"action": "library_export", "type": "movie", "id": "tt1", "source": "default"})
        profile = Path(self.temp.name) / "profile" / "library"
        movie = profile / "Movies" / "Smoke Movie"
        self.assertTrue((movie / "Smoke Movie.strm").is_file())
        self.assertTrue((movie / "movie.nfo").is_file())

        self.dispatch({"action": "library_export", "type": "series", "id": "tt2", "source": "default"})
        show = profile / "TV Shows" / "Smoke Show"
        self.assertTrue((show / "tvshow.nfo").is_file())
        self.assertTrue((show / "S01E01.strm").is_file())

    def test_catalogue_export_follows_short_pages_to_first_x_limit(self):
        self.dispatch(
            {
                "action": "library_catalog_export",
                "type": "movie",
                "id": "popular",
                "source": "default",
                "extras": "{}",
            }
        )
        movies = Path(self.temp.name) / "profile" / "library" / "Movies"
        self.assertEqual(
            {"Smoke Movie", "Second Movie", "Third Movie"},
            {path.name for path in movies.iterdir() if path.is_dir()},
        )

    def test_library_manager_status_and_cancel_action(self):
        profile = Path(self.temp.name) / "profile"
        profile.mkdir(parents=True, exist_ok=True)
        (profile / "library-export.lock").touch()
        self.dispatch({"action": "library_cancel"})
        self.assertTrue((profile / "library-export.cancel").is_file())

        self.dispatch({"action": "library_status"})
        self.assertTrue(self.text_views)
        text = self.text_views[-1][1]
        self.assertIn("Movies source configured: yes", text)
        self.assertIn("Movie/show/episode limits: 3 / 2 / 1", text)
