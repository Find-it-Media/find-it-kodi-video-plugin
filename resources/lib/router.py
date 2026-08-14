"""Kodi route composition for the Find It metadata explorer."""

import json
import traceback
from typing import Dict, Iterable, Optional

from .constants import DEFAULT_PROFILE_ID
from .exceptions import ConfigurationError, FindItError


class Router:
    """Dispatch stable plugin actions to application use cases."""

    RESERVED_PARAMS = {
        "action", "type", "id", "force", "extras", "season", "q", "value",
        "provider", "person", "history_id", "page_size", "mode", "minimum", "left_source", "left_key",
        "right_source", "right_key", "show_id", "show_imdb", "episode", "limit", "auto", "addon_id",
    }

    def __init__(self):
        self.base_url = ""
        self.handle = -1
        self.params: Dict[str, str] = {}
        self.directory = None
        self.settings = None
        self.database = None
        self.cache = None
        self.registry = None
        self.media_repository = None
        self.favourites_repository = None
        self.search_history_repository = None
        self.manifest_result = None
        self.catalog_client = None
        self.metadata_client = None
        self.catalog_clients = {}
        self.metadata_clients = {}
        self.stream_clients = {}
        self.loaded_manifests = []
        self.manifest_failures = []

    def dispatch(self) -> None:
        from .kodi import dialogs
        from .kodi.directory import Directory
        from .kodi.navigation import runtime_arguments
        from .kodi.settings import Settings

        self.base_url, self.handle, self.params = runtime_arguments()
        self.settings = Settings()
        self.directory = Directory(
            self.handle,
            self.settings.wall_view_id,
        )
        action = self.params.get("action", "root") or "root"
        try:
            if action == "settings":
                self.settings.open()
                self.directory.finish()
                return
            self._open_services()
            routes = {
                "root": self.root,
                "discover": self.discover,
                "home_feed": self.home_feed,
                "home_continue": self.home_continue,
                "home_recent": self.home_recent,
                "media_root": self.media_root,
                "all_catalogs": self.all_catalogs,
                "catalog": self.catalog,
                "catalog_filter": self.catalog_filter,
                "catalog_rename": self.catalog_rename,
                "catalog_alias_reset": self.catalog_alias_reset,
                "catalog_pin": self.catalog_pin,
                "search_menu": self.search_menu,
                "search": self.search,
                "search_history": self.search_history,
                "search_history_run": self.search_history_run,
                "search_history_remove": self.search_history_remove,
                "search_history_clear": self.search_history_clear,
                "metadata": self.metadata,
                "options": self.options,
                "series": self.metadata,
                "season": self.season,
                "episode": self.episode,
                "lists": self.lists,
                "genres": self.genres,
                "years": self.years,
                "languages": self.languages,
                "providers": self.providers,
                "smart": self.smart,
                "similar": self.similar,
                "cast": self.cast,
                "favourites": self.favourites,
                "favourite_add": self.favourite_add,
                "favourite_remove": self.favourite_remove,
                "favourites_export": self.favourites_export,
                "favourites_import": self.favourites_import,
                "recent": self.recent,
                "recent_clear": self.recent_clear,
                "manifest_inspector": self.manifest_inspector,
                "catalog_inspector": self.catalog_inspector,
                "meta_inspector": self.meta_inspector,
                "membership": self.membership,
                "raw_manifest": self.raw_manifest,
                "raw_meta": self.raw_meta,
                "refresh_manifest": self.refresh_manifest,
                "refresh_catalog": self.catalog,
                "refresh_meta": self.metadata,
                "clear_cache": self.clear_cache,
                "library_export": self.library_export,
                "library_catalog_export": self.library_catalog_export,
                "library_auto_export": self.library_auto_export,
                "library_status": self.library_status,
                "library_cancel": self.library_cancel,
                "library_prune": self.library_prune,
                "trakt_authorize": self.trakt_authorize,
                "trakt_status": self.trakt_status,
                "trakt_disconnect": self.trakt_disconnect,
                "integrations": self.integrations,
                "integration_action": self.integration_action,
                "trailer": self.trailer,
                "play": self.play,
            }
            handler = routes.get(action)
            if handler is None:
                raise FindItError("Unknown action: {}".format(action))
            handler()
        except FindItError as exc:
            dialogs.error(str(exc))
            self._finish_failure()
        except Exception:
            import xbmc

            xbmc.log("[Find It] Unexpected error\n{}".format(traceback.format_exc()), xbmc.LOGERROR)
            dialogs.error("Find It encountered an unexpected error. Check the Kodi log for details.")
            self._finish_failure()
        finally:
            if self.database is not None:
                self.database.close()

    def _open_services(self) -> None:
        from .cache.database import Database
        from .cache.repository import CacheRepository, CatalogRegistry, MediaRepository
        from .favourites.repository import FavouritesRepository
        from .search.history import SearchHistoryRepository

        self.database = Database(self.settings.profile_path / "findit.db")
        self.cache = CacheRepository(self.database)
        self.registry = CatalogRegistry(self.database)
        self.media_repository = MediaRepository(self.database)
        self.favourites_repository = FavouritesRepository(self.database)
        self.search_history_repository = SearchHistoryRepository(self.database)

    def _finish_failure(self) -> None:
        if self.params.get("action") == "play":
            import xbmcgui
            import xbmcplugin

            xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
            return
        self.directory.finish(False)

    def _url(self, action: str, **params) -> str:
        from .kodi.navigation import plugin_url

        return plugin_url(self.base_url, action, params)

    def _label(self, value: str) -> str:
        from .kodi.localization import tr

        return tr(value)

    def _load_manifest(self, force: bool = False):
        from .diagnostics.logging import SafeLogger
        from .manifest.client import ManifestClient
        from .manifest.aggregate import LoadedManifest, MultiCatalogClient, aggregate_manifests
        from .stremio.catalog import CatalogClient
        from .stremio.metadata import MetadataClient
        from .stremio.streams import StreamClient
        from .stremio.transport import Transport

        if not self.settings.manifest_urls:
            raise ConfigurationError("Set at least one manifest URL in Find It settings first.")
        if self.manifest_result is None or force:
            transport = Transport(
                timeout=self.settings.timeout,
                logger=SafeLogger(debug=self.settings.boolean("debug_logging", False)),
            )
            client = ManifestClient(transport, self.cache, self.registry, self.settings.policy)
            self.loaded_manifests = []
            self.catalog_clients = {}
            self.metadata_clients = {}
            self.stream_clients = {}
            self.manifest_failures = []
            first_error = None
            for source_id, manifest_url in self.settings.manifest_urls:
                try:
                    result = client.load(source_id, manifest_url, force=force)
                except FindItError as exc:
                    first_error = first_error or exc
                    self.manifest_failures.append(source_id)
                    continue
                loaded = LoadedManifest(source_id, result)
                self.loaded_manifests.append(loaded)
                self.catalog_clients[source_id] = CatalogClient(
                    result.base_url,
                    transport,
                    self.cache,
                    self.media_repository,
                    self.settings.policy,
                    source_id,
                )
                self.metadata_clients[source_id] = MetadataClient(
                    result.base_url,
                    transport,
                    self.cache,
                    self.media_repository,
                    self.settings.policy,
                    source_id,
                )
                self.stream_clients[source_id] = StreamClient(result.base_url, transport)
            if not self.loaded_manifests:
                raise first_error or ConfigurationError("None of the configured manifests could be loaded.")
            self.manifest_result = aggregate_manifests(self.loaded_manifests)
            self.catalog_client = MultiCatalogClient(self.catalog_clients)
            self.metadata_client = self.metadata_clients[self.loaded_manifests[0].source_id]
        return self.manifest_result

    def _manifest_or_setup(self):
        if self.settings.manifest_urls:
            return self._load_manifest()
        self.directory.message("Set at least one manifest URL to begin.")
        self.directory.folder(self._label("Settings"), self._url("settings"))
        self.directory.finish()
        return None

    def _catalog_definition(self):
        result = self._load_manifest()
        catalog_id = self.params.get("id", "")
        media_type = self.params.get("type", "")
        source_id = self.params.get("source", DEFAULT_PROFILE_ID)
        catalog = next(
            (
                item
                for item in result.manifest.catalogs
                if item.id == catalog_id and item.type == media_type and item.source_id == source_id
            ),
            None,
        )
        if catalog is None:
            raise FindItError("This catalogue is no longer available.")
        return catalog

    def _extras(self) -> dict:
        value = self.params.get("extras", "")
        if not value:
            return {}
        try:
            parsed = json.loads(value)
        except (TypeError, json.JSONDecodeError):
            return {}
        return {str(key): str(item) for key, item in parsed.items()} if isinstance(parsed, dict) else {}

    def _catalog_url(self, catalog, extras=None, action="catalog", page_size=None):
        params = {
            "type": catalog.type,
            "id": catalog.id,
            "source": catalog.source_id,
            "extras": json.dumps(extras or {}, ensure_ascii=False, separators=(",", ":")),
        }
        if page_size:
            params["page_size"] = int(page_size)
        return self._url(action, **params)

    def _add_catalog(self, catalog, extras=None) -> None:
        from .kodi.contextmenus import container_update, run_plugin

        target_action = "catalog"
        supplied = dict(extras or {})
        missing = [
            extra
            for extra in catalog.required_extras
            if extra.name not in supplied and not extra.default
        ]
        available_filters = [
            extra
            for extra in catalog.extra
            if extra.options and extra.name not in supplied and extra.name not in {"skip", "search"}
        ]
        if missing and missing[0].options:
            target_action = "catalog_filter"
        context = []
        if available_filters:
            context.append(
                container_update(
                    self._label("Filter Catalogue"),
                    self._catalog_url(catalog, supplied, "catalog_filter"),
                )
            )
        context.append(
            run_plugin(
                self._label("Refresh Catalogue"),
                self._url(
                    "refresh_catalog",
                    type=catalog.type,
                    id=catalog.id,
                    source=catalog.source_id,
                    extras=json.dumps(supplied, ensure_ascii=False, separators=(",", ":")),
                    force=1,
                ),
            )
        )
        preference = self.registry.preference(catalog.source_id, catalog.key)
        context.extend(
            [
                run_plugin(
                    self._label("Rename Catalogue"),
                    self._url("catalog_rename", type=catalog.type, id=catalog.id, source=catalog.source_id),
                ),
                run_plugin(
                    self._label("Unpin Catalogue" if preference["pinned"] else "Pin Catalogue"),
                    self._url(
                        "catalog_pin",
                        type=catalog.type,
                        id=catalog.id,
                        source=catalog.source_id,
                        value="0" if preference["pinned"] else "1",
                    ),
                ),
            ]
        )
        if preference["alias"]:
            context.append(
                run_plugin(
                    self._label("Reset Catalogue Name"),
                    self._url("catalog_alias_reset", type=catalog.type, id=catalog.id, source=catalog.source_id),
                )
            )
        context.append(
            run_plugin(
                self._label("Export First X to Kodi Library"),
                self._url(
                    "library_catalog_export",
                    type=catalog.type,
                    id=catalog.id,
                    source=catalog.source_id,
                    extras=json.dumps(supplied, ensure_ascii=False, separators=(",", ":")),
                ),
            )
        )
        if self.settings.advanced:
            context.append(
                run_plugin(
                    "Catalogue Information",
                    self._url("catalog_inspector", type=catalog.type, id=catalog.id, source=catalog.source_id),
                )
            )
        label = self.registry.display_name(catalog)
        if self.settings.show_provider_prefixes and catalog.provider != "Other":
            label = "{}: {}".format(catalog.provider, label)
        if self._catalog_needs_source_prefix(catalog):
            label = "{}: {}".format(catalog.source_name, label)
        self.directory.folder(label, self._catalog_url(catalog, supplied, target_action), context)

    def _catalog_needs_source_prefix(self, catalog) -> bool:
        if len(self.loaded_manifests) < 2 or self.manifest_result is None:
            return False
        return sum(
            value.type == catalog.type
            and value.name.casefold() == catalog.name.casefold()
            for value in self.manifest_result.manifest.catalogs
        ) > 1

    def _media_context(self, media_type: str, upstream_id: str, genres=(), source_id=DEFAULT_PROFILE_ID):
        from .kodi.contextmenus import container_update, play_media, run_plugin

        item_key = "source:{}:{}".format(media_type, upstream_id)
        favourite_action = (
            "favourite_remove"
            if self.favourites_repository.contains(item_key)
            else "favourite_add"
        )
        favourite_label = (
            self._label("Remove from Find It Favourites")
            if favourite_action == "favourite_remove"
            else self._label("Add to Find It Favourites")
        )
        entries = []
        if media_type == "movie" and self._can_stream(source_id, media_type, upstream_id):
            entries.append(
                play_media(
                    self._label("Play"),
                    self._url("play", type=media_type, id=upstream_id, source=source_id),
                )
            )
        if media_type in {"series", "anime"}:
            entries.append(
                container_update(
                    self._label("Browse Seasons"),
                    self._url("season", type=media_type, id=upstream_id, source=source_id),
                )
            )
        if genres:
            entries.append(
                container_update(
                    self._label("More Like This"),
                    self._url(
                        "similar", type=media_type, id=upstream_id, source=source_id
                    ),
                )
            )
        entries.extend(
            [
                container_update(
                    self._label("More Options"),
                    self._url("options", type=media_type, id=upstream_id, source=source_id),
                ),
                run_plugin(
                    favourite_label,
                    self._url(favourite_action, type=media_type, id=upstream_id, source=source_id),
                ),
                run_plugin(
                    self._label("Export to Kodi Library"),
                    self._url("library_export", type=media_type, id=upstream_id, source=source_id),
                ),
            ]
        )
        return entries

    def _can_stream(self, source_id: str, media_type: str, video_id: str) -> bool:
        return bool(self._eligible_stream_sources(media_type, video_id))

    def _eligible_stream_sources(self, media_type: str, video_id: str):
        return [
            source
            for source in self.loaded_manifests
            if self.settings.playback_allowed(source.source_id)
            and source.result.manifest.supports_resource(
                "stream", media_type, video_id
            )
        ]

    def _episode_context(self, item, episode):
        from .kodi.contextmenus import play_media

        if not self._can_stream(item.source_id, item.type, episode.id):
            return []
        return [
            play_media(
                self._label("Play"),
                self._url(
                    "play",
                    type=item.type,
                    id=episode.id,
                    source=item.source_id,
                    show_id=item.upstream_id,
                    show_imdb=item.ids.get("imdb", ""),
                    season=episode.season,
                    episode=episode.episode,
                ),
            )
        ]

    def _source_id(self) -> str:
        return self.params.get("source", DEFAULT_PROFILE_ID) or DEFAULT_PROFILE_ID

    def _fetch_metadata(self, force: bool = False):
        self._load_manifest()
        requested_source = self._source_id()
        media_type = self.params.get("type", "")
        upstream_id = self.params.get("id", "")
        compatible = [
            source
            for source in self.loaded_manifests
            if source.result.manifest.supports_resource("meta", media_type, upstream_id)
        ]
        compatible.sort(key=lambda source: source.source_id != requested_source)
        if not compatible:
            raise FindItError("No configured manifest advertises compatible metadata for this item.")
        last_error = None
        for source in compatible:
            client = self.metadata_clients.get(source.source_id)
            if client is None:
                continue
            try:
                return client.fetch(media_type, upstream_id, force=force)
            except FindItError as exc:
                last_error = exc
        raise last_error or FindItError("The metadata source for this item is unavailable.")

    def root(self) -> None:
        from .kodi import dialogs
        from .discovery.roots import build_root
        from .kodi.navigationart import navigation_artwork

        result = self._manifest_or_setup()
        if result is None:
            return
        if self.manifest_failures:
            dialogs.notification(
                "{} configured manifest{} unavailable; showing the remaining sources.".format(
                    len(self.manifest_failures),
                    " was" if len(self.manifest_failures) == 1 else "s were",
                )
            )
        if self.settings.default_home_mode == "discover" and self.params.get("action", "root") == "root":
            self.discover()
            return
        for node in build_root(result.manifest, self.settings.advanced):
            self.directory.folder(
                self._label(node.label),
                self._url(node.action, **node.params),
                artwork=navigation_artwork(node.label),
            )
        self.directory.folder(
            self._label("Smart Picks"),
            self._url("smart"),
            artwork=navigation_artwork("Smart Picks"),
        )
        self.directory.folder(
            self._label("Integrations"),
            self._url("integrations"),
            artwork=navigation_artwork("Settings"),
        )
        self.directory.finish()

    def integrations(self) -> None:
        from .integrations import installed_version, is_enabled, load_integrations
        from .kodi.navigationart import navigation_artwork

        self.directory.message(
            "Optional add-ons stay under their original maintainers and update channels."
        )
        for integration in load_integrations():
            version = installed_version(integration.addon_id)
            if version and is_enabled(integration.addon_id):
                status = "Installed {} — Configure".format(version)
            elif version:
                status = "Installed {} — Enable".format(version)
            else:
                status = "Install"
            self.directory.folder(
                "{}  ·  {}".format(integration.name, status),
                self._url("integration_action", addon_id=integration.addon_id),
                artwork=navigation_artwork("Settings"),
            )
        self.directory.finish()

    def integration_action(self) -> None:
        from .integrations import find_integration, install_or_configure
        from .kodi import dialogs

        addon_id = self.params.get("addon_id", "")
        try:
            integration = find_integration(addon_id)
        except KeyError as exc:
            raise FindItError("Unknown integration add-on.") from exc
        result = install_or_configure(integration.addon_id)
        if result == "install":
            dialogs.notification(
                "Kodi is installing {}. Open it again here to configure it.".format(integration.name)
            )
        self.directory.finish()

    def media_root(self) -> None:
        from .discovery.roots import build_media_root
        from .kodi.navigationart import navigation_artwork

        result = self._manifest_or_setup()
        if result is None:
            return
        media_type = self.params.get("type", "")
        for node in build_media_root(result.manifest, media_type):
            self.directory.folder(
                self._label(node.label),
                self._url(node.action, **node.params),
                artwork=navigation_artwork(node.label),
            )
        self.directory.finish()

    def discover(self) -> None:
        from .discovery.catalogviews import discover_catalogs

        result = self._manifest_or_setup()
        if result is None:
            return
        media_type = self.params.get("type", "")
        catalogs = [item for item in result.manifest.catalogs if not media_type or item.type == media_type]
        for catalog in self.registry.order_catalogs(discover_catalogs(catalogs)):
            self._add_catalog(catalog)
        if not self.directory.count:
            self.directory.message("No featured catalogues are available.")
        self.directory.finish()

    def home_feed(self) -> None:
        """Render one semantic manifest catalogue as a clean home-screen feed."""
        from .kodi.listitems import preview_item
        from .models.catalog import CatalogRequest

        media_type = self.params.get("type", "movie")
        self.directory.content("tvshows" if media_type in {"series", "anime"} else "movies")
        # Home widgets run concurrently as soon as the skin loads. A fresh
        # profile has no manifest yet, so complete those directory requests
        # successfully and quietly instead of producing one Kodi error/dialog
        # per shelf. The add-on root remains the intentional setup entry point.
        if not self.settings.manifest_urls:
            self.directory.finish()
            return
        result = self._load_manifest()
        feed = self.params.get("feed", "trending").casefold()
        terms = {
            "trending": ("trending", "trend"),
            "popular": ("popular", "most watched"),
            "anticipated": ("anticipated", "upcoming"),
            "recommendations": ("recommendation", "recommended", "for you"),
            "new": ("new release", "newly", "latest"),
        }.get(feed, (feed,))
        category_aliases = {
            "anticipated": {"upcoming"},
            "recommendations": {"recommended"},
            "new": {"new"},
        }
        categories = {feed} | category_aliases.get(feed, set())
        candidates = self.registry.order_catalogs(
            item for item in result.manifest.catalogs if item.type == media_type
        )

        def usable(catalog):
            return all(extra.default for extra in catalog.required_extras)

        catalog = next(
            (item for item in candidates if usable(item) and item.category in categories),
            None,
        )
        if catalog is None:
            catalog = next(
                (
                    item
                    for item in candidates
                    if usable(item)
                    and any(
                        term in "{} {}".format(item.id, item.name).casefold()
                        for term in terms
                    )
                ),
                None,
            )
        if catalog is None:
            self.directory.finish()
            return

        extras = {
            extra.name: extra.default
            for extra in catalog.required_extras
            if extra.default
        }
        response = self.catalog_client.fetch(
            CatalogRequest(catalog.type, catalog.id, extras, catalog.source_id)
        )
        limit = max(1, min(50, int(self.params.get("limit", "30") or 30)))
        for preview in response.items[:limit]:
            self.directory.add(
                self._url(
                    "metadata",
                    type=preview.type,
                    id=preview.id,
                    source=catalog.source_id,
                    return_to_parent=1,
                ),
                preview_item(preview),
                True,
                self._media_context(
                    preview.type,
                    preview.id,
                    preview.genres,
                    catalog.source_id,
                ),
            )
        self.directory.finish()

    def home_recent(self) -> None:
        """Render recent media without management rows or empty-state cards."""
        from .kodi.listitems import apply_video_info, folder_item

        media_type = self.params.get("type", "")
        entries = self.media_repository.recent(media_type)
        self.directory.content(
            "tvshows" if media_type in {"series", "anime"} else "movies" if media_type == "movie" else "videos"
        )
        limit = max(1, min(50, int(self.params.get("limit", "30") or 30)))
        for entry in entries[:limit]:
            item = folder_item(entry["title"])
            apply_video_info(
                item,
                {
                    "title": entry["title"],
                    "mediatype": "tvshow" if entry["media_type"] in {"series", "anime"} else "movie",
                },
            )
            if entry["poster"]:
                item.setArt({"poster": entry["poster"], "thumb": entry["poster"]})
            self.directory.add(
                self._url(
                    "metadata",
                    type=entry["media_type"],
                    id=entry["upstream_id"],
                    source=entry["source_id"],
                    return_to_parent=1,
                ),
                item,
                True,
                self._media_context(
                    entry["media_type"],
                    entry["upstream_id"],
                    source_id=entry["source_id"],
                ),
            )
        self.directory.finish()

    def home_continue(self) -> None:
        """Render resumable Find It playback with Kodi-native progress values."""
        from .kodi.listitems import apply_video_info, folder_item
        from .trakt import PlaybackProgress

        media_type = self.params.get("type", "")
        limit = max(1, min(50, int(self.params.get("limit", "30") or 30)))
        entries = PlaybackProgress(
            self.settings.profile_path / "playback-progress.json"
        ).list(media_type, limit)
        self.directory.content(
            "tvshows" if media_type in {"series", "anime"} else "movies" if media_type == "movie" else "videos"
        )
        for entry in entries:
            if entry.get("kind") == "episode":
                label = "{} S{:02d}E{:02d}".format(
                    entry.get("title") or entry.get("show_title") or "Episode",
                    int(entry.get("season") or 0),
                    int(entry.get("episode") or 0),
                )
                target = self._url(
                    "episode",
                    type=entry.get("media_type") or "series",
                    id=entry.get("upstream_id") or "",
                    source=entry.get("source_id") or "default",
                    season=int(entry.get("season") or 0),
                    value=int(entry.get("episode") or 0),
                )
            else:
                label = entry.get("title") or "Movie"
                target = self._url(
                    "metadata",
                    type="movie",
                    id=entry.get("upstream_id") or "",
                    source=entry.get("source_id") or "default",
                    return_to_parent=1,
                )
            artwork = {
                key: value
                for key, value in {
                    "poster": entry.get("poster"),
                    "thumb": entry.get("poster"),
                    "fanart": entry.get("fanart"),
                }.items()
                if value
            }
            item = folder_item(label, artwork or None)
            apply_video_info(
                item,
                {
                    "title": label,
                    "mediatype": "tvshow" if entry.get("media_type") in {"series", "anime"} else "movie",
                },
            )
            item.setProperty("ResumeTime", str(float(entry.get("position") or 0.0)))
            item.setProperty("TotalTime", str(float(entry.get("total") or 0.0)))
            self.directory.add(target, item, True)
        self.directory.finish()

    def all_catalogs(self) -> None:
        result = self._load_manifest()
        media_type = self.params.get("type", "")
        for catalog in self.registry.order_catalogs(result.manifest.catalogs):
            if not media_type or catalog.type == media_type:
                self._add_catalog(catalog)
        if not self.directory.count:
            self.directory.message("No catalogues are available for this media type.")
        self.directory.finish()

    def catalog_filter(self) -> None:
        catalog = self._catalog_definition()
        extras = self._extras()
        candidates = [
            extra
            for extra in catalog.extra
            if extra.options and extra.name not in extras and extra.name not in {"skip", "search"}
        ]
        if not candidates:
            self.params["action"] = "catalog"
            self.catalog()
            return
        extra = candidates[0]
        if not extra.required:
            self.directory.folder("All", self._catalog_url(catalog, extras, "catalog"))
        for option in extra.options:
            selected = dict(extras)
            selected[extra.name] = option
            remaining = candidates[1:]
            action = "catalog_filter" if remaining else "catalog"
            self.directory.folder(option, self._catalog_url(catalog, selected, action))
        self.directory.finish()

    def catalog_rename(self) -> None:
        import xbmc

        from .kodi import dialogs

        catalog = self._catalog_definition()
        current = self.registry.display_name(catalog)
        alias = dialogs.prompt("Rename Catalogue", current)
        if alias and alias != current:
            self.registry.set_alias(catalog.source_id, catalog.key, alias)
            dialogs.notification("Catalogue renamed.")
        self.directory.finish()
        xbmc.executebuiltin("Container.Refresh")

    def catalog_alias_reset(self) -> None:
        import xbmc

        from .kodi import dialogs

        catalog = self._catalog_definition()
        self.registry.set_alias(catalog.source_id, catalog.key, None)
        dialogs.notification("Catalogue name restored.")
        self.directory.finish()
        xbmc.executebuiltin("Container.Refresh")

    def catalog_pin(self) -> None:
        import xbmc

        from .kodi import dialogs

        catalog = self._catalog_definition()
        pinned = self.params.get("value", "1") == "1"
        self.registry.set_pinned(catalog.source_id, catalog.key, pinned)
        dialogs.notification("Catalogue pinned." if pinned else "Catalogue unpinned.")
        self.directory.finish()
        xbmc.executebuiltin("Container.Refresh")

    def catalog(self) -> None:
        from .models.catalog import CatalogRequest
        from .kodi.listitems import preview_item

        catalog = self._catalog_definition()
        extras = self._extras()
        for required in catalog.required_extras:
            if required.name not in extras:
                if required.default:
                    extras[required.name] = required.default
                elif required.options:
                    self.params["action"] = "catalog_filter"
                    self.catalog_filter()
                    return
                else:
                    raise FindItError("{} requires {} before it can be opened.".format(catalog.name, required.name))
        response = self.catalog_client.fetch(
            CatalogRequest(catalog.type, catalog.id, extras, catalog.source_id),
            force=self.params.get("force") == "1",
        )
        self.directory.content("tvshows" if catalog.type in {"series", "anime"} else "movies")
        for preview in response.items:
            target = self._url("metadata", type=preview.type, id=preview.id, source=catalog.source_id, return_to_parent=1)
            self.directory.add(
                target,
                preview_item(preview),
                True,
                self._media_context(preview.type, preview.id, preview.genres, catalog.source_id),
            )
        page_size = int(self.params.get("page_size", "0") or 0) or catalog.page_size or len(response.items) or 20
        skip = int(extras.get("skip", "0") or 0)
        if catalog.supports_extra("skip") and skip > 0:
            previous_extras = dict(extras)
            previous_extras["skip"] = str(max(0, skip - page_size))
            self.directory.folder(
                self._label("< Previous Page"),
                self._catalog_url(catalog, previous_extras, page_size=page_size),
            )
        if catalog.supports_extra("skip") and response.items and len(response.items) >= page_size:
            next_extras = dict(extras)
            next_extras["skip"] = str(skip + page_size)
            self.directory.folder(
                self._label("Next Page >"),
                self._catalog_url(catalog, next_extras, page_size=page_size),
            )
        if not response.items:
            self.directory.message("No results found.")
        self.directory.finish(update_listing=self.params.get("force") == "1")

    def metadata(self) -> None:
        import xbmc

        from .kodi import dialogs

        item = self._fetch_metadata(force=self.params.get("force") == "1")
        if self.settings.remember_recent:
            self.media_repository.record_recent(item)
        play_url = ""
        browse_url = ""
        if item.type == "movie" and self._can_stream(item.source_id, item.type, item.upstream_id):
            play_url = self._url(
                "play",
                type=item.type,
                id=item.upstream_id,
                source=item.source_id,
            )
        elif item.type in {"series", "anime"} and item.episodes:
            browse_url = self._url(
                "season",
                type=item.type,
                id=item.upstream_id,
                source=item.source_id,
            )
        dialogs.media_information(item, play_url, browse_url)
        self.directory.finish(update_listing=self.params.get("force") == "1")
        if self.params.get("return_to_parent") == "1":
            xbmc.executebuiltin("Action(Back)")

    def options(self) -> None:
        item = self._fetch_metadata()
        source_id = item.source_id
        if item.type == "movie" and self._can_stream(source_id, item.type, item.upstream_id):
            self.directory.playable(
                self._label("Play"),
                self._url("play", type=item.type, id=item.upstream_id, source=source_id),
            )
        if item.type in {"series", "anime"} and item.episodes:
            self.directory.folder(self._label("Seasons"), self._url("season", type=item.type, id=item.upstream_id, source=source_id))
        if item.genres:
            self.directory.folder(
                self._label("More Like This"),
                self._url("similar", type=item.type, id=item.upstream_id, source=source_id),
            )
        if item.cast:
            self.directory.folder(
                self._label("Cast"),
                self._url("cast", type=item.type, id=item.upstream_id, source=source_id),
            )
        if item.trailers:
            self.directory.folder(self._label("Trailer"), self._url("trailer", type=item.type, id=item.upstream_id, source=source_id))
        self.directory.folder(
            self._label("Export to Kodi Library"),
            self._url("library_export", type=item.type, id=item.upstream_id, source=source_id),
        )
        self.directory.folder(self._label("Appears In Lists"), self._url("membership", type=item.type, id=item.upstream_id, source=source_id))
        self.directory.folder(self._label("IDs & Sources"), self._url("meta_inspector", type=item.type, id=item.upstream_id, source=source_id))
        self.directory.folder(self._label("Refresh Metadata"), self._url("refresh_meta", type=item.type, id=item.upstream_id, source=source_id, force=1))
        if self.settings.advanced:
            self.directory.folder(self._label("Raw Metadata"), self._url("raw_meta", type=item.type, id=item.upstream_id, source=source_id))
        remove = self.favourites_repository.contains(item.canonical_id)
        label = self._label("Remove from Find It Favourites") if remove else self._label("Add to Find It Favourites")
        action = "favourite_remove" if remove else "favourite_add"
        self.directory.folder(label, self._url(action, type=item.type, id=item.upstream_id, source=source_id))
        self.directory.finish(update_listing=self.params.get("force") == "1")

    def season(self) -> None:
        from .kodi.listitems import episode_item, season_item

        item = self._fetch_metadata()
        source_id = item.source_id
        if "season" not in self.params:
            seasons = sorted({episode.season for episode in item.episodes})
            for season_number in seasons:
                label = self._label("Specials") if season_number == 0 else "Season {}".format(season_number)
                self.directory.add(
                    self._url("season", type=item.type, id=item.upstream_id, source=source_id, season=season_number),
                    season_item(item, season_number, label),
                    True,
                )
            self.directory.content("seasons")
        else:
            season_number = int(self.params["season"])
            episodes = [episode for episode in item.episodes if episode.season == season_number]
            for episode in episodes:
                self.directory.add(
                    self._url("episode", type=item.type, id=item.upstream_id, source=source_id, season=episode.season, value=episode.episode, return_to_parent=1),
                    episode_item(episode, item.title, fallback_artwork=item.artwork),
                    True,
                    self._episode_context(item, episode),
                )
            self.directory.content("episodes")
        if not self.directory.count:
            self.directory.message("No episodes are available.")
        self.directory.finish()

    def episode(self) -> None:
        import xbmc

        from .kodi import dialogs

        item = self._fetch_metadata()
        season = int(self.params.get("season", "0"))
        episode_number = int(self.params.get("value", "0"))
        episode = next((value for value in item.episodes if value.season == season and value.episode == episode_number), None)
        if episode is None:
            raise FindItError("This episode is no longer available.")
        play_url = ""
        if self._can_stream(item.source_id, item.type, episode.id):
            play_url = self._url(
                "play",
                type=item.type,
                id=episode.id,
                source=item.source_id,
                show_id=item.upstream_id,
                show_imdb=item.ids.get("imdb", ""),
                season=episode.season,
                episode=episode.episode,
            )
        dialogs.episode_information(episode, item.title, play_url, item.artwork)
        self.directory.finish()
        if self.params.get("return_to_parent") == "1":
            xbmc.executebuiltin("Action(Back)")

    def search_menu(self) -> None:
        from .kodi.navigationart import navigation_artwork

        result = self._load_manifest()
        self.directory.folder(
            self._label("Search Everything"),
            self._url("search"),
            artwork=navigation_artwork("Search"),
        )
        for media_type, label in (("movie", "Search Movies"), ("series", "Search TV Shows"), ("anime", "Search Anime")):
            if any(item.type == media_type and item.supports_extra("search") for item in result.manifest.catalogs):
                self.directory.folder(
                    self._label(label),
                    self._url("search", type=media_type),
                    artwork=navigation_artwork("Search"),
                )
        if self.search_history_repository.list():
            self.directory.folder(
                self._label("Search History"),
                self._url("search_history"),
                artwork=navigation_artwork("Search History"),
            )
        self.directory.finish()

    def search(self) -> None:
        from .kodi import dialogs
        from .kodi.listitems import preview_item
        from .search.engine import SearchEngine

        result = self._load_manifest()
        query = self.params.get("q", "") or dialogs.prompt("Search Find It")
        if not query:
            self.directory.finish()
            return
        media_type = self.params.get("type") or None
        if self.settings.remember_searches:
            self.search_history_repository.add(query, media_type)
        outcome = SearchEngine(self.catalog_client).search(result.manifest.catalogs, query, media_type)
        self.directory.content(
            "movies" if media_type == "movie" else "tvshows" if media_type in {"series", "anime"} else "videos"
        )
        for item in outcome.items:
            self.directory.add(
                self._url("metadata", type=item.type, id=item.id, source=item.source_id, return_to_parent=1),
                preview_item(item),
                True,
                self._media_context(item.type, item.id, item.genres, item.source_id),
            )
        if outcome.failed_catalogs:
            dialogs.notification("Some search catalogues were unavailable.")
        if not outcome.items:
            self.directory.message("No results found.")
        self.directory.finish()

    def search_history(self) -> None:
        from .kodi.contextmenus import run_plugin

        entries = self.search_history_repository.list()
        for entry in entries:
            suffix = " ({})".format(entry.media_type) if entry.media_type else ""
            context = [run_plugin("Remove", self._url("search_history_remove", history_id=entry.id))]
            self.directory.folder(
                entry.query + suffix,
                self._url("search_history_run", q=entry.query, type=entry.media_type),
                context,
            )
        if entries:
            self.directory.folder("Clear Search History", self._url("search_history_clear"))
        else:
            self.directory.message("No search history yet.")
        self.directory.finish()

    def search_history_run(self) -> None:
        self.params["action"] = "search"
        self.search()

    def search_history_remove(self) -> None:
        from .kodi import dialogs

        self.search_history_repository.remove(int(self.params.get("history_id", "0")))
        dialogs.notification("Search removed.")
        self.directory.finish()

    def search_history_clear(self) -> None:
        from .kodi import dialogs

        if dialogs.confirm("Clear all Find It search history?"):
            self.search_history_repository.clear()
        self.directory.finish()

    def _virtual_filter(self, kind: str) -> None:
        from .discovery.filters import genre_options, language_options, matching_extra, year_options

        # These routes are also used as always-on skin widgets. Before setup,
        # return an intentional empty directory instead of surfacing a modal
        # configuration error for each shelf.
        if not self.settings.manifest_urls:
            self.directory.finish()
            return
        result = self._load_manifest()
        media_type = self.params.get("type", "")
        catalogs = [item for item in result.manifest.catalogs if not media_type or item.type == media_type]
        factory = {"genre": genre_options, "year": year_options, "language": language_options}[kind]
        options = factory(catalogs)
        value = self.params.get("value", "")
        if not value:
            for option in options:
                artwork = None
                if kind == "genre":
                    from .kodi.genreart import genre_artwork

                    artwork = genre_artwork(option.name)
                else:
                    from .kodi.navigationart import navigation_artwork

                    artwork = navigation_artwork("Years" if kind == "year" else "Languages")
                self.directory.folder(
                    option.name,
                    self._url(
                        {"genre": "genres", "year": "years", "language": "languages"}[kind],
                        type=media_type,
                        value=option.value,
                    ),
                    artwork=artwork,
                )
        else:
            selected = next((option for option in options if option.value.casefold() == value.casefold()), None)
            if selected:
                for catalog in selected.catalogs:
                    extra = matching_extra(catalog, kind, value)
                    if extra:
                        self._add_catalog(catalog, {extra.name: value})
        if not self.directory.count:
            self.directory.message("No compatible catalogues are available.")
        if kind == "genre" and not value:
            # Estuary's Wall has a dedicated square-art layout for images.
            self.directory.content("images")
        self.directory.finish()

    def genres(self) -> None:
        self._virtual_filter("genre")

    def years(self) -> None:
        self._virtual_filter("year")

    def languages(self) -> None:
        self._virtual_filter("language")

    def lists(self) -> None:
        from .discovery.catalogviews import list_catalogs
        from .discovery.grouping import group_by_provider
        from .kodi.navigationart import navigation_artwork

        result = self._load_manifest()
        media_type = self.params.get("type", "")
        catalogs = self.registry.order_catalogs(
            item for item in list_catalogs(result.manifest.catalogs) if not media_type or item.type == media_type
        )
        selected_provider = self.params.get("provider", "")
        if self.settings.group_lists_by_provider and not selected_provider:
            for provider, values in group_by_provider(catalogs):
                if values:
                    self.directory.folder(
                        provider,
                        self._url("lists", type=media_type, provider=provider),
                        artwork=navigation_artwork("Lists"),
                    )
        else:
            for catalog in catalogs:
                if not selected_provider or catalog.provider == selected_provider:
                    self._add_catalog(catalog)
        if not catalogs:
            self.directory.message("No list catalogues are available.")
        self.directory.finish()

    def providers(self) -> None:
        from .discovery.grouping import group_by_provider
        from .kodi.navigationart import navigation_artwork

        if not self.settings.manifest_urls:
            self.directory.finish()
            return
        result = self._load_manifest()
        selected = self.params.get("provider", "")
        groups = group_by_provider(self.registry.order_catalogs(result.manifest.catalogs))
        if not selected:
            for provider, catalogs in groups:
                if provider != "Other" or catalogs:
                    self.directory.folder(
                        provider,
                        self._url("providers", provider=provider),
                        artwork=navigation_artwork("Providers"),
                    )
        else:
            catalogs = next((items for provider, items in groups if provider == selected), [])
            for catalog in catalogs:
                self._add_catalog(catalog)
        self.directory.finish()

    def _render_local_titles(self, entries) -> None:
        from .kodi.listitems import apply_video_info, folder_item

        media_types = {entry["media_type"] for entry in entries}
        if media_types and media_types <= {"movie"}:
            self.directory.content("movies")
        elif media_types and media_types <= {"series", "anime"}:
            self.directory.content("tvshows")
        else:
            self.directory.content("videos")
        for entry in entries:
            count = int(entry.get("catalog_count", 0) or 0)
            shared_genres = entry.get("shared_genres") or []
            if shared_genres:
                plot = "Shared genres: {}.".format(
                    ", ".join(value.title() for value in shared_genres)
                )
            else:
                plot = "Found in {} locally indexed catalogues.".format(count) if count else ""
            item = folder_item(entry["title"])
            apply_video_info(
                item,
                {
                    "title": entry["title"],
                    "plot": plot,
                    "year": entry["year"],
                    "mediatype": "tvshow" if entry["media_type"] in {"series", "anime"} else "movie",
                },
            )
            if entry["poster"]:
                item.setArt({"poster": entry["poster"], "thumb": entry["poster"]})
            source_id = entry.get("source_id") or DEFAULT_PROFILE_ID
            self.directory.add(
                self._url(
                    "metadata",
                    type=entry["media_type"],
                    id=entry["upstream_id"],
                    source=source_id,
                    return_to_parent=1,
                ),
                item,
                True,
                self._media_context(
                    entry["media_type"], entry["upstream_id"], source_id=source_id
                ),
            )

    def smart(self) -> None:
        from .kodi.navigationart import navigation_artwork

        mode = self.params.get("mode", "")
        media_type = self.params.get("type", "")
        if not mode:
            for label, selected_mode, minimum in (
                ("Most Recommended", "most", 2),
                ("Seen Everywhere", "most", 3),
                ("Catalogue Intersections", "intersections", 0),
            ):
                self.directory.folder(
                    self._label(label),
                    self._url("smart", mode=selected_mode, minimum=minimum),
                    artwork=navigation_artwork(label),
                )
            self.directory.finish()
            return
        if mode == "most":
            entries = self.media_repository.most_recommended(
                media_type,
                minimum_catalogs=int(self.params.get("minimum", "2") or 2),
            )
            self._render_local_titles(entries)
            if not entries:
                self.directory.message(
                    "Browse more catalogues to build local recommendations."
                )
            self.directory.finish()
            return
        if mode == "intersections":
            intersections = self.media_repository.catalog_intersections(media_type)
            for intersection in intersections:
                label = "{} + {} ({} titles)".format(
                    intersection["left_name"],
                    intersection["right_name"],
                    intersection["item_count"],
                )
                self.directory.folder(
                    label,
                    self._url(
                        "smart",
                        mode="intersection",
                        left_source=intersection["left_source"],
                        left_key=intersection["left_key"],
                        right_source=intersection["right_source"],
                        right_key=intersection["right_key"],
                    ),
                    artwork=navigation_artwork("Catalogue Intersections"),
                )
            if not intersections:
                self.directory.message(
                    "No catalogue overlaps have been learned yet."
                )
            self.directory.finish()
            return
        if mode == "intersection":
            entries = self.media_repository.intersection_items(
                self.params.get("left_source", ""),
                self.params.get("left_key", ""),
                self.params.get("right_source", ""),
                self.params.get("right_key", ""),
            )
            self._render_local_titles(entries)
            if not entries:
                self.directory.message("No shared titles remain in this intersection.")
            self.directory.finish()
            return
        raise FindItError("Unknown Smart Picks view.")

    def similar(self) -> None:
        item = self._fetch_metadata()
        entries = self.media_repository.similar_titles(item)
        self._render_local_titles(entries)
        if not entries:
            self.directory.message(
                "Browse more titles with genre metadata to build similar picks."
            )
        self.directory.finish()

    def cast(self) -> None:
        from .kodi.listitems import apply_video_info, folder_item

        person = self.params.get("person", "")
        if person:
            entries = self.media_repository.titles_for_person(
                person, self.params.get("type", "")
            )
            self._render_local_titles(entries)
            if not entries:
                self.directory.message(
                    "Open more title information pages to build local cast connections."
                )
            self.directory.finish()
            return
        item = self._fetch_metadata()
        self.directory.content("images")
        for member in item.cast:
            artwork = None
            if member.thumbnail:
                artwork = {
                    "thumb": member.thumbnail,
                    "poster": member.thumbnail,
                    "icon": member.thumbnail,
                }
            value = folder_item(member.name, artwork)
            apply_video_info(
                value,
                {
                    "title": member.name,
                    "plot": member.role or "",
                    "mediatype": "video",
                },
            )
            self.directory.add(
                self._url("cast", type=item.type, person=member.name),
                value,
                True,
            )
        if not item.cast:
            self.directory.message("No cast information is available.")
        self.directory.finish()

    def favourites(self) -> None:
        from .kodi.listitems import apply_video_info, folder_item
        from .kodi.navigationart import navigation_artwork

        media_type = self.params.get("type", "")
        if not media_type:
            all_entries = self.favourites_repository.list()
            for value, label in (("movie", "Favourite Movies"), ("series", "Favourite TV Shows"), ("anime", "Favourite Anime")):
                if any(entry.media_type == value for entry in all_entries):
                    self.directory.folder(
                        label,
                        self._url("favourites", type=value),
                        artwork=navigation_artwork(label),
                    )
            if all_entries:
                self.directory.folder(
                    self._label("Export Favourites"),
                    self._url("favourites_export"),
                    artwork=navigation_artwork("Favourites"),
                )
            if (self.settings.profile_path / "findit-favourites.json").is_file():
                self.directory.folder(
                    self._label("Import Favourites"),
                    self._url("favourites_import"),
                    artwork=navigation_artwork("Favourites"),
                )
            if not self.directory.count:
                self.directory.message("No favourites yet.")
            self.directory.finish()
            return
        entries = self.favourites_repository.list(media_type)
        self.directory.content("tvshows" if media_type in {"series", "anime"} else "movies")
        for entry in entries:
            item = folder_item(entry.title)
            apply_video_info(item, {"title": entry.title, "mediatype": "tvshow" if entry.media_type in {"series", "anime"} else "movie"})
            if entry.poster:
                item.setArt({"poster": entry.poster, "thumb": entry.poster})
            self.directory.add(
                self._url("metadata", type=entry.media_type, id=entry.upstream_id, source=entry.source_id, return_to_parent=1),
                item,
                True,
                self._media_context(entry.media_type, entry.upstream_id, source_id=entry.source_id),
            )
        if not entries:
            self.directory.message("No favourites yet.")
        self.directory.finish()

    def favourite_add(self) -> None:
        from .kodi import dialogs

        item = self._fetch_metadata()
        self.favourites_repository.add(item)
        dialogs.notification("Added to Find It Favourites.")
        self.directory.finish()

    def favourite_remove(self) -> None:
        from .kodi import dialogs
        from .models.ids import canonical_item_key

        item_key = canonical_item_key(
            self.params.get("type", ""), self.params.get("id", "")
        )
        self.favourites_repository.remove(item_key)
        dialogs.notification("Removed from Find It Favourites.")
        self.directory.finish()

    def favourites_export(self) -> None:
        import json

        from .kodi import dialogs

        destination = self.settings.profile_path / "findit-favourites.json"
        temporary = destination.with_suffix(".json.tmp")
        payload = self.favourites_repository.export_data()
        try:
            temporary.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            temporary.replace(destination)
        except OSError as exc:
            raise FindItError("Could not write the favourites export.") from exc
        dialogs.notification(
            "Exported {} Find It favourites to the add-on profile.".format(
                len(payload["favourites"])
            )
        )
        self.directory.finish()

    def favourites_import(self) -> None:
        import json

        from .kodi import dialogs

        source = self.settings.profile_path / "findit-favourites.json"
        if not source.is_file():
            raise FindItError("No Find It favourites export was found in the add-on profile.")
        if source.stat().st_size > 5 * 1024 * 1024:
            raise FindItError("The favourites export is too large to import safely.")
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise FindItError("The favourites export is not valid JSON.") from exc
        imported = self.favourites_repository.import_data(payload)
        if not imported:
            raise FindItError("The file does not contain valid Find It favourites.")
        dialogs.notification("Merged {} Find It favourites.".format(imported))
        self.favourites()

    def recent(self) -> None:
        from .kodi.listitems import apply_video_info, folder_item

        entries = self.media_repository.recent(self.params.get("type", ""))
        self.directory.content("videos")
        for entry in entries:
            item = folder_item(entry["title"])
            apply_video_info(item, {"title": entry["title"], "mediatype": "tvshow" if entry["media_type"] in {"series", "anime"} else "movie"})
            if entry["poster"]:
                item.setArt({"poster": entry["poster"], "thumb": entry["poster"]})
            self.directory.add(
                self._url("metadata", type=entry["media_type"], id=entry["upstream_id"], source=entry["source_id"], return_to_parent=1),
                item,
                True,
                self._media_context(entry["media_type"], entry["upstream_id"], source_id=entry["source_id"]),
            )
        if entries:
            self.directory.folder("Clear Recently Viewed", self._url("recent_clear"))
        else:
            self.directory.message("No recently viewed items yet.")
        self.directory.finish()

    def recent_clear(self) -> None:
        from .kodi import dialogs

        if dialogs.confirm("Clear all recently viewed items?"):
            self.media_repository.clear_recent()
        self.directory.finish()

    def manifest_inspector(self) -> None:
        from .diagnostics.inspector import manifest_summary
        from .diagnostics.rawviewer import render_json
        from .kodi import dialogs

        result = self._load_manifest()
        dialogs.text_viewer("Manifest Inspector", render_json(manifest_summary(result)))
        self.directory.folder("Reload Manifest", self._url("refresh_manifest"))
        if self.settings.advanced:
            self.directory.folder(self._label("Raw Manifest"), self._url("raw_manifest"))
        self.directory.finish()

    def catalog_inspector(self) -> None:
        from .diagnostics.inspector import catalog_summary
        from .diagnostics.rawviewer import render_json
        from .kodi import dialogs

        catalog = self._catalog_definition()
        dialogs.text_viewer("Catalogue Inspector", render_json(catalog_summary(catalog)))
        self.directory.folder("Open Catalogue", self._catalog_url(catalog))
        self.directory.folder(self._label("Refresh Catalogue"), self._url("refresh_catalog", type=catalog.type, id=catalog.id, source=catalog.source_id, extras="{}", force=1))
        self.directory.finish()

    def meta_inspector(self) -> None:
        from .diagnostics.inspector import metadata_summary
        from .diagnostics.rawviewer import render_json
        from .kodi import dialogs

        item = self._fetch_metadata()
        memberships = self.registry.names_for_item(item.source_id, item.canonical_id)
        dialogs.text_viewer("Metadata Inspector", render_json(metadata_summary(item, memberships)))
        self.directory.folder(self._label("Refresh Metadata"), self._url("refresh_meta", type=item.type, id=item.upstream_id, source=item.source_id, force=1))
        if self.settings.advanced:
            self.directory.folder(self._label("Raw Metadata"), self._url("raw_meta", type=item.type, id=item.upstream_id, source=item.source_id))
        self.directory.finish()

    def membership(self) -> None:
        from .kodi import dialogs

        item = self._fetch_metadata()
        values = self.registry.names_for_item(item.source_id, item.canonical_id)
        dialogs.text_viewer("Appears In Lists", "\n".join(values) if values else "No locally learned memberships yet.")
        self.directory.finish()

    def raw_manifest(self) -> None:
        from .diagnostics.rawviewer import render_json
        from .kodi import dialogs

        result = self._load_manifest()
        dialogs.text_viewer("Raw Manifest", render_json(result.manifest.raw))
        self.directory.finish()

    def raw_meta(self) -> None:
        from .diagnostics.rawviewer import render_json
        from .kodi import dialogs

        item = self._fetch_metadata()
        dialogs.text_viewer("Raw Metadata", render_json(item.raw))
        self.directory.finish()

    def refresh_manifest(self) -> None:
        from .kodi import dialogs

        self._load_manifest(force=True)
        dialogs.notification("Manifest refreshed.")
        self.root()

    def clear_cache(self) -> None:
        from .kodi import dialogs

        if dialogs.confirm("Clear Find It remote response cache?"):
            for kind in ("manifest", "catalog", "metadata", "search"):
                self.cache.invalidate(kind)
            dialogs.notification("Cache cleared.")
        self.directory.finish()

    def library_export(self) -> None:
        import xbmc

        from .kodi import dialogs
        from .library import LibraryExporter, library_size

        item = self._fetch_metadata()
        maximum_bytes = self.settings.library_max_storage_gb * 1024 ** 3
        if maximum_bytes and library_size(self.settings.library_path) >= maximum_bytes:
            dialogs.error("The Find It library storage limit has been reached.")
            self.directory.finish()
            return
        episode_count = len(item.episodes)
        if self.settings.library_episode_limit:
            episode_count = min(episode_count, self.settings.library_episode_limit)
        if item.type in {"series", "anime"} and not dialogs.confirm(
            "Export {} episodes of {} to the Kodi library folder?".format(
                episode_count, item.title
            )
        ):
            self.directory.finish()
            return
        exporter = LibraryExporter(
            self.settings.library_path,
            cache_artwork=self.settings.library_cache_artwork,
            max_episodes_per_show=self.settings.library_episode_limit,
        )
        written = exporter.export(item)
        dialogs.notification(
            "Exported {} files to {}".format(len(written), self.settings.library_path)
        )
        if self.settings.library_scan_after_export:
            xbmc.executebuiltin("UpdateLibrary(video)")
        self.directory.finish()

    def _fetch_metadata_for(self, media_type: str, upstream_id: str, source_id: str):
        original = dict(self.params)
        try:
            self.params.update({"type": media_type, "id": upstream_id, "source": source_id})
            return self._fetch_metadata()
        finally:
            self.params = original

    def _export_catalog(
        self,
        catalog,
        exporter,
        limit: int,
        extras=None,
        global_seen=None,
        progress=None,
        should_cancel=None,
        status_callback=None,
        maximum_bytes: int = 0,
    ) -> dict:
        from .models.catalog import CatalogRequest
        from .library import library_size

        wanted = min(500, max(1, int(limit)))
        values = dict(extras or {})
        skip = int(values.get("skip", "0") or 0)
        selected = 0
        exported = 0
        failed = 0
        storage_limited = False
        seen_pages = set()
        shared_seen = global_seen if global_seen is not None else set()
        while selected < wanted:
            response = self.catalog_client.fetch(
                CatalogRequest(catalog.type, catalog.id, values, catalog.source_id)
            )
            page_signature = tuple((item.type, item.id) for item in response.items)
            if not response.items or page_signature in seen_pages:
                break
            seen_pages.add(page_signature)
            for preview in response.items:
                if selected >= wanted:
                    break
                if should_cancel is not None and should_cancel():
                    return {
                        "selected": selected, "exported": exported, "failed": failed,
                        "cancelled": True, "storage_limited": storage_limited,
                    }
                if maximum_bytes and selected % 10 == 0 and library_size(exporter.root) >= maximum_bytes:
                    storage_limited = True
                    return {
                        "selected": selected, "exported": exported, "failed": failed,
                        "cancelled": False, "storage_limited": True,
                    }
                selected += 1
                identity = (preview.type, preview.id)
                if progress is not None:
                    progress.update(
                        int(selected / wanted * 100),
                        "{}: {} of {}".format(catalog.name, selected, wanted),
                    )
                    if progress.iscanceled():
                        return {
                            "selected": selected, "exported": exported, "failed": failed,
                            "cancelled": True, "storage_limited": storage_limited,
                        }
                if identity in shared_seen:
                    if status_callback is not None:
                        status_callback(catalog.name, selected, exported, failed)
                    continue
                shared_seen.add(identity)
                try:
                    item = self._fetch_metadata_for(preview.type, preview.id, catalog.source_id)
                    exporter.export(item)
                    exported += 1
                except (FindItError, OSError, ValueError):
                    failed += 1
                if status_callback is not None:
                    status_callback(catalog.name, selected, exported, failed)
            if selected >= wanted or not catalog.supports_extra("skip"):
                break
            advance = int(catalog.page_size or len(response.items) or 0)
            if advance <= 0:
                break
            skip += advance
            values["skip"] = str(skip)
        return {
            "selected": selected,
            "exported": exported,
            "failed": failed,
            "cancelled": False,
            "storage_limited": storage_limited,
        }

    @staticmethod
    def _library_progress(title: str):
        try:
            import xbmcgui

            progress = xbmcgui.DialogProgress()
            progress.create(title, "Preparing catalogue export")
            return progress
        except (AttributeError, RuntimeError):
            return None

    def library_catalog_export(self) -> None:
        import xbmc

        from .kodi import dialogs
        from .library import LibraryExporter

        catalog = self._catalog_definition()
        limit = min(500, max(1, int(self.params.get("limit") or self.settings.library_limit(catalog.type))))
        if not dialogs.confirm(
            "Export the first {} titles from {}?".format(limit, self.registry.display_name(catalog))
        ):
            self.directory.finish()
            return
        progress = self._library_progress("Find It Library Export")
        try:
            result = self._export_catalog(
                catalog,
                LibraryExporter(
                    self.settings.library_path,
                    cache_artwork=self.settings.library_cache_artwork,
                    max_episodes_per_show=self.settings.library_episode_limit,
                ),
                limit,
                self._extras(),
                progress=progress,
                maximum_bytes=self.settings.library_max_storage_gb * 1024 ** 3,
            )
        finally:
            if progress is not None:
                progress.close()
        dialogs.notification(
            "Exported {} title{}; {} failed.{}".format(
                result["exported"], "" if result["exported"] == 1 else "s", result["failed"]
                , " Storage limit reached." if result["storage_limited"] else ""
            )
        )
        if self.settings.library_scan_after_export and result["exported"]:
            xbmc.executebuiltin("UpdateLibrary(video)")
        self.directory.finish()

    @staticmethod
    def _is_popular_or_trending(catalog) -> bool:
        label = "{} {}".format(catalog.id, catalog.name).casefold()
        return any(word in label for word in ("popular", "trending"))

    def library_auto_export(self) -> None:
        import os
        import time
        import uuid
        import xbmc

        from .kodi import dialogs
        from .library import LibraryExporter, LibraryJob, library_size

        result = self._load_manifest()
        catalogs = [
            catalog
            for catalog in self.registry.order_catalogs(result.manifest.catalogs)
            if self._is_popular_or_trending(catalog)
            and (
                (catalog.type == "movie" and self.settings.library_auto_movies)
                or (catalog.type in {"series", "anime"} and self.settings.library_auto_shows)
            )
        ]
        if not catalogs:
            dialogs.notification("No enabled Popular or Trending catalogues were found.")
            self.directory.finish()
            return
        xbmc.log(
            "[Find It] Automatic library export started for {} catalogues".format(
                len(catalogs)
            ),
            xbmc.LOGINFO,
        )
        job = LibraryJob(self.settings.profile_path)
        lock = self.settings.profile_path / "library-export.lock"
        lock.parent.mkdir(parents=True, exist_ok=True)
        if lock.is_file():
            try:
                if time.time() - lock.stat().st_mtime > 6 * 3600:
                    lock.unlink()
            except OSError:
                pass
        try:
            descriptor = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
        except FileExistsError:
            dialogs.notification("A Find It library export is already running.")
            self.directory.finish()
            return
        run_id = uuid.uuid4().hex
        job.clear_cancel()
        started_at = int(time.time())
        job.update(
            status="running",
            run_id=run_id,
            started_at=started_at,
            updated_at=started_at,
            catalog="",
            catalog_count=len(catalogs),
            selected=0,
            exported=0,
            failed=0,
            cancelled=False,
            storage_limited=False,
        )
        progress = None if self.params.get("auto") == "1" else self._library_progress("Find It Automatic Export")
        exported = failed = selected = 0
        cancelled = storage_limited = False
        global_seen = set()
        try:
            exporter = LibraryExporter(
                self.settings.library_path,
                cache_artwork=self.settings.library_cache_artwork,
                max_episodes_per_show=self.settings.library_episode_limit,
                run_id=run_id,
                automatic=True,
            )
            for catalog in catalogs:
                base_exported, base_failed, base_selected = exported, failed, selected

                def update_status(name, catalog_selected, catalog_exported, catalog_failed):
                    values = dict(
                        status="running",
                        catalog=name,
                        selected=base_selected + catalog_selected,
                        exported=base_exported + catalog_exported,
                        failed=base_failed + catalog_failed,
                        updated_at=int(time.time()),
                    )
                    if catalog_selected % 10 == 0:
                        values["bytes"] = library_size(self.settings.library_path)
                    job.update(**values)

                outcome = self._export_catalog(
                    catalog,
                    exporter,
                    self.settings.library_limit(catalog.type),
                    global_seen=global_seen,
                    progress=progress,
                    should_cancel=job.cancelled,
                    status_callback=update_status,
                    maximum_bytes=self.settings.library_max_storage_gb * 1024 ** 3,
                )
                selected += outcome["selected"]
                exported += outcome["exported"]
                failed += outcome["failed"]
                cancelled = cancelled or outcome["cancelled"]
                storage_limited = storage_limited or outcome["storage_limited"]
                if cancelled or storage_limited:
                    break
        except Exception:
            job.update(
                status="failed",
                selected=selected,
                exported=exported,
                failed=failed + 1,
                finished_at=int(time.time()),
                updated_at=int(time.time()),
            )
            raise
        finally:
            if progress is not None:
                progress.close()
            try:
                lock.unlink()
            except FileNotFoundError:
                pass
        status = "cancelled" if cancelled else "storage_limited" if storage_limited else "completed"
        job.update(
            status=status,
            selected=selected,
            exported=exported,
            failed=failed,
            cancelled=cancelled,
            storage_limited=storage_limited,
            finished_at=int(time.time()),
            updated_at=int(time.time()),
            bytes=library_size(self.settings.library_path),
        )
        job.clear_cancel()
        dialogs.notification(
            "Automatic export added {} titles; {} failed.{}".format(
                exported,
                failed,
                " Storage limit reached." if storage_limited else " Cancelled." if cancelled else "",
            )
        )
        xbmc.log(
            "[Find It] Automatic library export finished: {} exported, {} failed".format(
                exported, failed
            ),
            xbmc.LOGINFO,
        )
        if self.settings.library_scan_after_export and exported:
            xbmc.executebuiltin("UpdateLibrary(video)")
        self.directory.finish()

    def _configured_video_sources(self) -> list:
        import json
        import xbmc

        request = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "Files.GetSources", "params": {"media": "video"}}
        )
        try:
            response = json.loads(xbmc.executeJSONRPC(request))
            return list((response.get("result") or {}).get("sources") or [])
        except (AttributeError, TypeError, ValueError):
            return []

    def library_status(self) -> None:
        from .kodi import dialogs
        from .library import LibraryJob, format_size, library_size, managed_items

        root = self.settings.library_path
        state = LibraryJob(self.settings.profile_path).state()
        items = managed_items(root)
        movies = sum(1 for value in items if value.get("kind") == "movie")
        shows = sum(1 for value in items if value.get("kind") == "show")
        total_movies = sum(1 for path in (root / "Movies").iterdir() if path.is_dir()) if (root / "Movies").is_dir() else 0
        total_shows = sum(1 for path in (root / "TV Shows").iterdir() if path.is_dir()) if (root / "TV Shows").is_dir() else 0
        sources = self._configured_video_sources()
        source_paths = [str(value.get("file") or "") for value in sources]
        movies_path = str(root / "Movies")
        shows_path = str(root / "TV Shows")
        lines = [
            "Status: {}".format(state.get("status") or "idle"),
            "Current catalogue: {}".format(state.get("catalog") or "none"),
            "Selected / exported / failed: {} / {} / {}".format(
                state.get("selected", 0), state.get("exported", 0), state.get("failed", 0)
            ),
            "Storage: {} of {}".format(
                format_size(library_size(root)),
                "unlimited" if not self.settings.library_max_storage_gb else "{} GB".format(self.settings.library_max_storage_gb),
            ),
            "Managed movies / shows: {} / {}".format(movies, shows),
            "Total movie / show folders: {} / {}".format(total_movies, total_shows),
            "Movies source configured: {}".format("yes" if any(movies_path in value for value in source_paths) else "no"),
            "TV Shows source configured: {}".format("yes" if any(shows_path in value for value in source_paths) else "no"),
            "Movie/show/episode limits: {} / {} / {}".format(
                self.settings.library_movie_limit,
                self.settings.library_show_limit,
                self.settings.library_episode_limit or "all",
            ),
        ]
        dialogs.text_viewer("Find It Library Manager", "\n".join(lines))
        self.directory.finish()

    def library_cancel(self) -> None:
        from .kodi import dialogs
        from .library import LibraryJob

        lock = self.settings.profile_path / "library-export.lock"
        if not lock.is_file():
            dialogs.notification("No Find It library export is running.")
        elif dialogs.confirm("Cancel the active Find It library export?"):
            LibraryJob(self.settings.profile_path).request_cancel()
            dialogs.notification("Cancellation requested; the current title will finish first.")
        self.directory.finish()

    def library_prune(self) -> None:
        import xbmc

        from .kodi import dialogs
        from .library import LibraryJob, prune_managed

        state = LibraryJob(self.settings.profile_path).state()
        if state.get("status") != "completed" or int(state.get("failed") or 0):
            dialogs.error("Pruning requires a completed automatic export with no failed titles.")
            self.directory.finish()
            return
        if not dialogs.confirm(
            "Remove stale automatic exports not selected by the last successful run? Manual and legacy folders are protected."
        ):
            self.directory.finish()
            return
        removed = prune_managed(self.settings.library_path, str(state.get("run_id") or ""))
        dialogs.notification("Pruned {} managed title folders.".format(len(removed)))
        if removed and self.settings.library_scan_after_export:
            xbmc.executebuiltin("CleanLibrary(video)")
        self.directory.finish()

    def _trakt_client(self):
        from .trakt import TokenStore, TraktClient

        return TraktClient(
            self.settings.trakt_client_id,
            self.settings.trakt_client_secret,
            TokenStore(self.settings.profile_path / "trakt-token.json"),
            self.settings.timeout,
        )

    def trakt_authorize(self) -> None:
        import time
        import xbmc

        from .exceptions import TraktError
        from .kodi import dialogs

        client = self._trakt_client()
        device = client.begin_device_authorization()
        code = str(device.get("user_code") or "")
        url = str(device.get("verification_url") or "https://trakt.tv/activate")
        if not code:
            raise TraktError("Trakt did not return a device authorization code.")
        dialogs.text_viewer(
            "Connect Trakt",
            "1. Visit {}\n\n2. Enter code: {}\n\n"
            "3. Approve Find It, then close this message.".format(url, code),
        )
        expires_at = time.monotonic() + max(30, int(device.get("expires_in") or 600))
        interval = max(5, int(device.get("interval") or 5))
        while time.monotonic() < expires_at:
            if xbmc.Monitor().abortRequested():
                self.directory.finish()
                return
            try:
                client.poll_device_token(str(device.get("device_code") or ""))
                details = client.settings()
                username = str((details.get("user") or {}).get("username") or "")
                dialogs.notification("Trakt connected{}.".format(" as " + username if username else ""))
                self.directory.finish()
                return
            except TraktError as exc:
                if exc.code == "authorization_pending":
                    xbmc.sleep(interval * 1000)
                    continue
                if exc.code == "slow_down":
                    interval += 5
                    xbmc.sleep(interval * 1000)
                    continue
                raise
        raise TraktError("The Trakt device code expired before authorization completed.")

    def trakt_status(self) -> None:
        from .kodi import dialogs
        from .trakt import TokenStore

        store = TokenStore(self.settings.profile_path / "trakt-token.json")
        if not store.is_connected():
            dialogs.error("Trakt is not connected.")
        else:
            details = self._trakt_client().settings()
            username = str((details.get("user") or {}).get("username") or "your account")
            dialogs.notification("Trakt is connected as {}.".format(username))
        self.directory.finish()

    def trakt_disconnect(self) -> None:
        from .kodi import dialogs
        from .trakt import TokenStore

        if dialogs.confirm("Disconnect the Trakt account from Find It?"):
            TokenStore(self.settings.profile_path / "trakt-token.json").clear()
            dialogs.notification("Trakt disconnected.")
        self.directory.finish()

    def _prepare_trakt_playback(self, media_type: str, video_id: str) -> None:
        """Write a short-lived handoff for the background playback monitor."""
        import xbmc

        from .trakt import PendingPlayback

        pending = PendingPlayback(self.settings.profile_path / "pending-playback.json")
        pending.clear()
        original = dict(self.params)
        try:
            if media_type == "movie":
                item = self._fetch_metadata()
                session = {
                    "kind": "movie",
                    "media_type": "movie",
                    "upstream_id": item.upstream_id,
                    "source_id": item.source_id,
                    "title": item.title,
                    "year": item.year,
                    "ids": item.ids,
                    "poster": item.artwork.poster,
                    "fanart": item.artwork.background,
                }
            else:
                show_id = self.params.get("show_id") or video_id.split(":", 1)[0]
                self.params["id"] = show_id
                item = self._fetch_metadata()
                session = {
                    "kind": "episode",
                    "media_type": media_type,
                    "upstream_id": item.upstream_id,
                    "source_id": item.source_id,
                    "title": item.title,
                    "show_title": item.title,
                    "show_year": item.year,
                    "show_ids": item.ids,
                    "season": int(original.get("season") or 0),
                    "episode": int(original.get("episode") or original.get("value") or 0),
                    "poster": item.artwork.poster,
                    "fanart": item.artwork.background,
                }
            pending.write(session)
        except Exception as exc:
            xbmc.log("[Find It] Could not prepare Trakt playback: {}".format(exc), xbmc.LOGWARNING)
        finally:
            self.params = original

    def trailer(self) -> None:
        import xbmc

        from .kodi import dialogs
        from .util.video import is_direct_video_url, youtube_plugin_url, youtube_video_id

        item = self._fetch_metadata()
        if not item.trailers:
            raise FindItError("No trailer is available.")
        url = item.trailers[0].url
        video_id = youtube_video_id(url)
        if video_id:
            has_youtube = getattr(xbmc, "getCondVisibility", lambda _condition: False)(
                "System.HasAddon(plugin.video.youtube)"
            )
            if not has_youtube:
                dialogs.error("Install the Kodi YouTube add-on to play YouTube trailers.")
                self.directory.finish()
                return
            url = youtube_plugin_url(video_id)
        elif not is_direct_video_url(url) and not url.startswith("plugin://"):
            raise FindItError("This trailer link is a web page rather than a playable video.")
        xbmc.Player().play(url)
        self.directory.finish()

    def play(self) -> None:
        import xbmc
        import xbmcgui
        import xbmcplugin

        from .kodi import dialogs
        from .playback.stremio import kodi_path, sort_streams, stream_label

        self._load_manifest()
        media_type = self.params.get("type", "")
        video_id = self.params.get("id", "")
        eligible = self._eligible_stream_sources(media_type, video_id)
        if not eligible:
            capable = any(
                source.result.manifest.supports_resource("stream", media_type, video_id)
                for source in self.loaded_manifests
            )
            if capable:
                raise ConfigurationError(
                    "Compatible stream manifests are disabled. Review and enable their legal-content acknowledgement in Find It settings."
                )
            raise FindItError("No configured manifest advertises a compatible stream resource for this item.")
        from dataclasses import replace

        streams = []
        failed_sources = []
        show_source_names = len(eligible) > 1
        for source in eligible:
            client = self.stream_clients.get(source.source_id)
            if client is None:
                continue
            try:
                values = client.fetch(media_type, video_id)
            except FindItError:
                failed_sources.append(source.name)
                continue
            streams.extend(
                replace(
                    stream,
                    source_id=source.source_id,
                    source_name=source.name,
                    show_source_name=show_source_names,
                )
                for stream in values
            )
        if not streams and failed_sources:
            raise FindItError("Could not load streams from the enabled playback manifests.")
        has_youtube = getattr(xbmc, "getCondVisibility", lambda _value: False)(
            "System.HasAddon(plugin.video.youtube)"
        )
        playable = [
            stream
            for stream in streams
            if stream.url or (stream.youtube_id and has_youtube)
        ]
        playable = sort_streams(playable, self.settings.stream_sort_order)
        if not playable:
            if any(stream.youtube_id for stream in streams) and not has_youtube:
                raise FindItError("Install the Kodi YouTube add-on to play the available stream.")
            raise FindItError(
                "No Kodi-playable direct streams were returned. Torrent hashes and external webpages are not supported."
            )
        selected = 0
        if self.settings.playback_mode != "autoplay" and len(playable) > 1:
            selected = dialogs.select(
                self._label("Choose Stream"),
                [stream_label(stream) for stream in playable],
            )
            if selected < 0:
                xbmcplugin.setResolvedUrl(self.handle, False, xbmcgui.ListItem())
                return
        stream = playable[selected]
        path = kodi_path(stream)
        item = xbmcgui.ListItem(label=stream_label(stream), path=path)
        item.setPath(path)
        item.setProperty("IsPlayable", "true")
        if stream.subtitles:
            item.setSubtitles([subtitle.url for subtitle in stream.subtitles])
        if stream.url:
            item.setContentLookup(True)
        self._prepare_trakt_playback(media_type, video_id)
        xbmcplugin.setResolvedUrl(self.handle, True, item)
