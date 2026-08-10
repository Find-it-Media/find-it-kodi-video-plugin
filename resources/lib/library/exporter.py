"""Persistent STRM, NFO, and artwork export for Kodi's video library."""

import json
import re
import shutil
import time
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from ..models.media import Episode, MediaItem


_UNSAFE_FILENAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]+')


def safe_name(value: str, fallback: str = "Untitled") -> str:
    cleaned = _UNSAFE_FILENAME.sub(" ", value or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return cleaned[:180] or fallback


def _text(parent, name: str, value) -> None:
    if value is not None and str(value).strip():
        ElementTree.SubElement(parent, name).text = str(value)


def _unique_ids(parent, ids: dict) -> None:
    preferred = "imdb" if ids.get("imdb") else next(iter(ids), "")
    for provider, value in sorted(ids.items()):
        if value:
            node = ElementTree.SubElement(parent, "uniqueid", type=str(provider))
            if provider == preferred:
                node.set("default", "true")
            node.text = str(value)


def movie_nfo(item: MediaItem) -> bytes:
    root = ElementTree.Element("movie")
    _text(root, "title", item.title)
    _text(root, "originaltitle", item.original_title)
    _text(root, "year", item.year)
    _text(root, "plot", item.plot)
    _text(root, "runtime", round(item.runtime_seconds / 60) if item.runtime_seconds else None)
    for genre in item.genres:
        _text(root, "genre", genre)
    for director in item.directors:
        _text(root, "director", director)
    _unique_ids(root, item.ids)
    return ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)


def tvshow_nfo(item: MediaItem) -> bytes:
    root = ElementTree.Element("tvshow")
    _text(root, "title", item.title)
    _text(root, "originaltitle", item.original_title)
    _text(root, "year", item.year)
    _text(root, "plot", item.plot)
    for genre in item.genres:
        _text(root, "genre", genre)
    _unique_ids(root, item.ids)
    return ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)


def episode_nfo(item: MediaItem, episode: Episode) -> bytes:
    root = ElementTree.Element("episodedetails")
    _text(root, "title", episode.title)
    _text(root, "showtitle", item.title)
    _text(root, "season", episode.season)
    _text(root, "episode", episode.episode)
    _text(root, "plot", episode.plot)
    _text(root, "aired", (episode.released or "")[:10])
    _text(root, "runtime", round(episode.runtime_seconds / 60) if episode.runtime_seconds else None)
    return ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)


class LibraryExporter:
    def __init__(
        self,
        root: Path,
        *,
        cache_artwork: bool = True,
        downloader: Optional[Callable[[str, Path], bool]] = None,
        max_episodes_per_show: int = 0,
        run_id: str = "",
        automatic: bool = False,
    ):
        self.root = Path(root)
        self.cache_artwork = bool(cache_artwork)
        self.downloader = downloader or self._download
        self.max_episodes_per_show = max(0, int(max_episodes_per_show))
        self.run_id = str(run_id or "")
        self.automatic = bool(automatic)

    @staticmethod
    def _write(path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".part")
        temporary.write_bytes(content)
        temporary.replace(path)

    @staticmethod
    def _plugin_url(**params) -> str:
        return "plugin://plugin.video.findit/?" + urlencode(params)

    @staticmethod
    def _download(url: str, destination: Path) -> bool:
        if urlparse(url).scheme not in {"http", "https"}:
            return False
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(destination.suffix + ".part")
        request = Request(url, headers={"User-Agent": "Find-It/1.2.0"})
        try:
            with urlopen(request, timeout=20) as response, temporary.open("wb") as output:
                remaining = 20 * 1024 * 1024
                while remaining > 0:
                    chunk = response.read(min(65536, remaining))
                    if not chunk:
                        break
                    output.write(chunk)
                    remaining -= len(chunk)
                if response.read(1):
                    raise ValueError("artwork exceeds size limit")
            temporary.replace(destination)
            return True
        except (OSError, ValueError):
            try:
                temporary.unlink()
            except OSError:
                pass
            return False

    def _artwork(self, directory: Path, poster: str = "", fanart: str = "") -> list:
        written = []
        if not self.cache_artwork:
            return written
        for url, filename in ((poster, "poster.jpg"), (fanart, "fanart.jpg")):
            destination = directory / filename
            if url and (destination.is_file() or self.downloader(url, destination)):
                written.append(destination)
        return written

    def _marker(self, directory: Path, item: MediaItem) -> Path:
        marker = directory / ".findit.json"
        value = {
            "format": "findit-library-item",
            "version": 1,
            "kind": "movie" if item.type == "movie" else "show",
            "canonical_id": item.canonical_id,
            "upstream_id": item.upstream_id,
            "source_id": item.source_id,
            "title": item.title,
            "automatic": self.automatic,
            "run_id": self.run_id,
            "updated_at": int(time.time()),
        }
        self._write(marker, json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8"))
        return marker

    def export(self, item: MediaItem) -> list:
        if item.type == "movie":
            return self.export_movie(item)
        if item.type in {"series", "anime"}:
            return self.export_show(item)
        raise ValueError("unsupported library media type")

    def export_movie(self, item: MediaItem) -> list:
        suffix = " ({})".format(item.year) if item.year else ""
        directory = self.root / "Movies" / safe_name(item.title + suffix)
        stem = safe_name(item.title + suffix)
        stream = directory / (stem + ".strm")
        nfo = directory / "movie.nfo"
        self._write(
            stream,
            (self._plugin_url(action="play", type="movie", id=item.upstream_id, source=item.source_id) + "\n").encode("utf-8"),
        )
        self._write(nfo, movie_nfo(item))
        marker = self._marker(directory, item)
        return [stream, nfo, marker] + self._artwork(
            directory, item.artwork.poster or "", item.artwork.background or ""
        )

    def export_show(self, item: MediaItem) -> list:
        suffix = " ({})".format(item.year) if item.year else ""
        directory = self.root / "TV Shows" / safe_name(item.title + suffix)
        nfo = directory / "tvshow.nfo"
        self._write(nfo, tvshow_nfo(item))
        written = [nfo, self._marker(directory, item)]
        written.extend(
            self._artwork(directory, item.artwork.poster or "", item.artwork.background or "")
        )
        show_imdb = item.ids.get("imdb", "")
        episodes = sorted(item.episodes, key=lambda value: (value.season, value.episode))
        if self.max_episodes_per_show:
            episodes = episodes[: self.max_episodes_per_show]
        for episode in episodes:
            stem = "S{:02d}E{:02d}".format(episode.season, episode.episode)
            stream = directory / (stem + ".strm")
            episode_file = directory / (stem + ".nfo")
            params = {
                "action": "play",
                "type": item.type,
                "id": episode.id,
                "source": item.source_id,
                "show_id": item.upstream_id,
                "season": episode.season,
                "episode": episode.episode,
            }
            if show_imdb:
                params["show_imdb"] = show_imdb
            self._write(stream, (self._plugin_url(**params) + "\n").encode("utf-8"))
            self._write(episode_file, episode_nfo(item, episode))
            written.extend((stream, episode_file))
            if self.cache_artwork and episode.thumbnail:
                thumbnail = directory / (stem + "-thumb.jpg")
                if thumbnail.is_file() or self.downloader(episode.thumbnail, thumbnail):
                    written.append(thumbnail)
        return written


def library_size(root: Path) -> int:
    total = 0
    for path in Path(root).rglob("*"):
        try:
            if path.is_file() and not path.is_symlink():
                total += path.stat().st_size
        except OSError:
            continue
    return total


def managed_items(root: Path) -> list:
    values = []
    for marker in Path(root).glob("*/*/.findit.json"):
        try:
            value = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            continue
        if isinstance(value, dict) and value.get("format") == "findit-library-item":
            value["directory"] = str(marker.parent)
            values.append(value)
    return values


def prune_managed(root: Path, current_run_id: str) -> list:
    """Remove only stale automatic directories carrying a valid Find It marker."""
    root = Path(root).resolve()
    removed = []
    if not current_run_id:
        return removed
    for value in managed_items(root):
        if not value.get("automatic") or value.get("run_id") == current_run_id:
            continue
        directory = Path(value["directory"])
        try:
            resolved = directory.resolve()
            resolved.relative_to(root)
        except (OSError, ValueError):
            continue
        if resolved == root or directory.is_symlink() or not (directory / ".findit.json").is_file():
            continue
        shutil.rmtree(directory)
        removed.append(str(resolved))
    return removed
