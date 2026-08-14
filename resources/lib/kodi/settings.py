"""Typed access to Kodi add-on settings and profile storage."""

import os
from pathlib import Path

from ..cache.policy import CachePolicy


class Settings:
    def __init__(self):
        import xbmcaddon
        import xbmcvfs

        self.addon = xbmcaddon.Addon()
        self.profile_path = Path(xbmcvfs.translatePath(self.addon.getAddonInfo("profile")))
        try:
            settings_file = self.profile_path / "settings.xml"
            if settings_file.is_file():
                os.chmod(settings_file, 0o600)
        except OSError:
            pass

    def text(self, setting_id: str, default: str = "") -> str:
        try:
            value = self.addon.getSettingString(setting_id)
        except (AttributeError, RuntimeError, TypeError, ValueError):
            try:
                value = self.addon.getSetting(setting_id)
            except (RuntimeError, TypeError, ValueError):
                value = ""
        return value or default

    def boolean(self, setting_id: str, default: bool = False) -> bool:
        value = self.addon.getSetting(setting_id)
        if value == "":
            return default
        return self.addon.getSettingBool(setting_id)

    def integer(self, setting_id: str, default: int) -> int:
        value = self.addon.getSetting(setting_id)
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    @property
    def manifest_url(self) -> str:
        return self.text("manifest_url").strip()

    @property
    def manifest_urls(self):
        """Return up to three configured URLs, preserving their slot identity."""
        values = (
            ("default", self.manifest_url),
            ("manifest_2", self.text("manifest_url_2").strip()),
            ("manifest_3", self.text("manifest_url_3").strip()),
        )
        return [(source_id, url) for source_id, url in values if url]

    def playback_allowed(self, source_id: str) -> bool:
        setting_id = {
            "default": "playback_ack_1",
            "manifest_2": "playback_ack_2",
            "manifest_3": "playback_ack_3",
        }.get(source_id)
        return bool(setting_id and self.boolean(setting_id, False))

    @property
    def playback_mode(self) -> str:
        return self.text("playback_mode", "choose")

    @property
    def stream_sort_order(self) -> str:
        return self.text("stream_sort_order", "manifest")

    @property
    def timeout(self) -> int:
        return max(1, self.integer("request_timeout", 10))

    @property
    def advanced(self) -> bool:
        return self.boolean("show_advanced_diagnostics", False)

    @property
    def group_lists_by_provider(self) -> bool:
        return self.boolean("group_lists_by_provider", False)

    @property
    def show_provider_prefixes(self) -> bool:
        return self.boolean("show_provider_prefixes", False)

    @property
    def default_home_mode(self) -> str:
        return self.text("default_home_mode", "root")

    @property
    def default_item_behavior(self) -> str:
        return self.text("default_item_behavior", "explorer")

    @property
    def wall_view_id(self) -> int:
        return max(1, self.integer("wall_view_id", 500))

    @property
    def remember_searches(self) -> bool:
        return self.boolean("remember_searches", True)

    @property
    def remember_recent(self) -> bool:
        return self.boolean("remember_browsing_history", True)

    @property
    def trakt_client_id(self) -> str:
        return self.text("trakt_client_id").strip()

    @property
    def trakt_client_secret(self) -> str:
        return self.text("trakt_client_secret").strip()

    @property
    def trakt_scrobble(self) -> bool:
        return self.boolean("trakt_scrobble", False)

    @property
    def library_path(self) -> Path:
        import xbmcvfs

        value = self.text("library_path").strip()
        return Path(xbmcvfs.translatePath(value)) if value else self.profile_path / "library"

    @property
    def library_cache_artwork(self) -> bool:
        return self.boolean("library_cache_artwork", True)

    @property
    def library_scan_after_export(self) -> bool:
        return self.boolean("library_scan_after_export", False)

    @property
    def library_auto_movies(self) -> bool:
        return self.boolean("library_auto_movies", True)

    @property
    def library_auto_shows(self) -> bool:
        return self.boolean("library_auto_shows", True)

    @property
    def library_movie_limit(self) -> int:
        legacy = self.integer("library_export_limit", 100)
        return min(500, max(1, self.integer("library_movie_limit", legacy)))

    @property
    def library_show_limit(self) -> int:
        return min(500, max(1, self.integer("library_show_limit", 25)))

    def library_limit(self, media_type: str) -> int:
        return self.library_movie_limit if media_type == "movie" else self.library_show_limit

    @property
    def library_episode_limit(self) -> int:
        return min(2000, max(0, self.integer("library_episode_limit", 100)))

    @property
    def library_max_storage_gb(self) -> int:
        return min(1000, max(0, self.integer("library_max_storage_gb", 10)))

    @property
    def library_auto_interval_hours(self) -> int:
        return min(168, max(1, self.integer("library_auto_interval_hours", 24)))

    @property
    def metadata_enrichment(self) -> bool:
        return self.boolean("metadata_enrichment", False)

    @property
    def enrichment_limit(self) -> int:
        return min(100, max(1, self.integer("enrichment_limit", 20)))

    @property
    def enrichment_recent_days(self) -> int:
        return min(90, max(1, self.integer("enrichment_recent_days", 14)))

    @property
    def enrichment_interval_hours(self) -> int:
        return min(168, max(1, self.integer("enrichment_interval_hours", 24)))

    @property
    def policy(self) -> CachePolicy:
        return CachePolicy(
            enabled=self.boolean("cache_enabled", True),
            manifest_ttl=self.integer("manifest_cache_ttl", 300),
            catalog_ttl=self.integer("catalog_cache_ttl", 1800),
            metadata_ttl=self.integer("metadata_cache_ttl", 86400),
            search_ttl=self.integer("search_cache_ttl", 1800),
            offline_fallback=self.boolean("offline_cache_fallback", True),
        )

    def open(self) -> None:
        self.addon.openSettings()
