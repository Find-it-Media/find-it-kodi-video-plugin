"""Helpers for handing trailer URLs to the appropriate Kodi player add-on."""

from urllib.parse import parse_qs, quote, urlparse


def youtube_video_id(url: str):
    """Return a YouTube video ID from common URL forms, or ``None``."""
    value = (url or "").strip()
    if not value:
        return None
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host == "youtu.be":
        return parsed.path.strip("/").split("/")[0] or None
    if host in {"youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            return (parse_qs(parsed.query).get("v") or [None])[0]
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) >= 2 and parts[0] in {"embed", "shorts", "live"}:
            return parts[1]
    return None


def youtube_plugin_url(video_id: str) -> str:
    return "plugin://plugin.video.youtube/play/?video_id={}".format(
        quote(video_id or "", safe="")
    )


def is_direct_video_url(url: str) -> bool:
    path = urlparse(url or "").path.lower()
    return path.endswith((".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".m3u8", ".mpd"))
