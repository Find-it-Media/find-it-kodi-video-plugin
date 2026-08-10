"""Stremio stream resource parsing and retrieval."""

from typing import Any, List, Mapping
from urllib.parse import urlsplit

from ..exceptions import StreamError, TransportError
from ..models.stream import Stream, Subtitle
from ..util.text import optional_text
from .urls import stream_url


PLAYABLE_SCHEMES = {"http", "https", "ftp", "ftps", "rtmp", "rtmps"}


def _safe_media_url(value: Any):
    url = optional_text(value)
    if not url:
        return None
    try:
        scheme = urlsplit(url).scheme.lower()
    except ValueError:
        return None
    return url if scheme in PLAYABLE_SCHEMES else None


def parse_streams(payload: Any) -> List[Stream]:
    if not isinstance(payload, Mapping):
        raise StreamError("Stream response must be a JSON object.")
    values = payload.get("streams", [])
    if not isinstance(values, list):
        raise StreamError("Stream response does not contain a stream list.")
    result = []
    for index, value in enumerate(values):
        if not isinstance(value, Mapping):
            continue
        subtitles = []
        for subtitle in value.get("subtitles") or []:
            if not isinstance(subtitle, Mapping):
                continue
            url = _safe_media_url(subtitle.get("url"))
            if url:
                subtitles.append(Subtitle(url, optional_text(subtitle.get("lang"))))
        hints = value.get("behaviorHints")
        hints = dict(hints) if isinstance(hints, Mapping) else {}
        stream = Stream(
            name=optional_text(value.get("name")) or "Stream {}".format(index + 1),
            description=optional_text(value.get("description", value.get("title"))) or "",
            url=_safe_media_url(value.get("url")),
            youtube_id=optional_text(value.get("ytId")),
            info_hash=optional_text(value.get("infoHash")),
            external_url=optional_text(value.get("externalUrl")),
            subtitles=subtitles,
            behavior_hints=hints,
            raw=dict(value),
        )
        if stream.url or stream.youtube_id or stream.info_hash or stream.external_url:
            result.append(stream)
    return result


class StreamClient:
    """Fetch uncached, potentially short-lived playback sources."""

    def __init__(self, base_url: str, transport):
        self.base_url = base_url
        self.transport = transport

    def fetch(self, media_type: str, video_id: str) -> List[Stream]:
        try:
            response = self.transport.get_json(
                stream_url(self.base_url, media_type, video_id)
            )
            return parse_streams(response.payload)
        except TransportError as exc:
            raise StreamError("Could not load streams from this manifest.") from exc
