"""Full metadata parser and cached client."""

import re
from typing import Any, List, Mapping, Optional

from ..cache.policy import CachePolicy
from ..cache.repository import CacheRepository, MediaRepository, stable_hash
from ..exceptions import MetadataError, TransportError
from ..models.ids import canonical_item_key, infer_external_ids
from ..models.media import Artwork, CastMember, Episode, MediaItem, Trailer, VideoItem
from ..util.text import infer_year, integer, number, optional_text, text_list
from .transport import Transport
from .urls import metadata_url


_MINUTES_RE = re.compile(r"(\d+)\s*(?:m|min|mins|minute|minutes)\b", re.IGNORECASE)


def _runtime_seconds(value: Any) -> Optional[int]:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        numeric = int(value)
        return numeric * 60 if numeric < 1000 else numeric
    match = _MINUTES_RE.search(str(value))
    return int(match.group(1)) * 60 if match else None


def _cast(value: Any) -> List[CastMember]:
    result = []
    for item in value or []:
        if isinstance(item, str) and item.strip():
            result.append(CastMember(item.strip()))
        elif isinstance(item, Mapping):
            name = optional_text(item.get("name"))
            if name:
                result.append(
                    CastMember(
                        name,
                        optional_text(item.get("character", item.get("role"))),
                        optional_text(item.get("photo", item.get("thumbnail"))),
                    )
                )
    return result


def _trailers(meta: Mapping[str, Any]) -> List[Trailer]:
    result = []
    values = list(meta.get("trailers") or []) + list(meta.get("trailerStreams") or [])
    for index, value in enumerate(values):
        if isinstance(value, str):
            url = value
            title = "Trailer {}".format(index + 1)
        elif isinstance(value, Mapping):
            url = optional_text(value.get("url", value.get("ytId", value.get("source"))))
            title = optional_text(value.get("title", value.get("name"))) or "Trailer {}".format(index + 1)
            if url and not url.startswith(("http://", "https://")):
                url = "https://www.youtube.com/watch?v={}".format(url)
        else:
            continue
        if url:
            result.append(Trailer(title, url))
    return result


def _videos(values: Any) -> List[VideoItem]:
    result = []
    for index, value in enumerate(values or []):
        if not isinstance(value, Mapping):
            continue
        video_id = optional_text(value.get("id"))
        if not video_id:
            continue
        result.append(
            VideoItem(
                id=video_id,
                title=optional_text(value.get("title", value.get("name"))) or "Episode {}".format(index + 1),
                season=integer(value.get("season")),
                episode=integer(value.get("episode")),
                released=optional_text(value.get("released")),
                thumbnail=optional_text(value.get("thumbnail", value.get("thumb"))),
                overview=optional_text(value.get("overview", value.get("description"))),
                runtime_seconds=_runtime_seconds(value.get("runtime")),
                raw=dict(value),
            )
        )
    return result


def parse_metadata(payload: Any, expected_type: str = "", expected_id: str = "") -> MediaItem:
    if not isinstance(payload, Mapping):
        raise MetadataError("Metadata response must be a JSON object")
    value = payload.get("meta", payload)
    if not isinstance(value, Mapping):
        raise MetadataError("Metadata response does not contain a meta object")
    upstream_id = optional_text(value.get("id")) or expected_id
    media_type = optional_text(value.get("type")) or expected_type
    title = optional_text(value.get("name", value.get("title")))
    if not upstream_id or not media_type or not title:
        raise MetadataError("Metadata is missing id, type, or title")
    ids = infer_external_ids(upstream_id, value)
    videos = _videos(value.get("videos"))
    episodes = [
        Episode(
            id=video.id,
            title=video.title,
            season=video.season,
            episode=video.episode,
            plot=video.overview,
            thumbnail=video.thumbnail,
            released=video.released,
            runtime_seconds=video.runtime_seconds,
            raw=video.raw,
        )
        for video in videos
        if video.season is not None and video.episode is not None
    ]
    episodes.sort(key=lambda item: (item.season, item.episode))
    ratings = {}
    imdb_rating = number(value.get("imdbRating"))
    if imdb_rating is not None:
        ratings["imdb"] = imdb_rating
    raw_ratings = value.get("ratings")
    if isinstance(raw_ratings, Mapping):
        for key, raw_rating in raw_ratings.items():
            parsed = number(raw_rating)
            if parsed is not None:
                ratings[str(key).lower()] = parsed
    artwork = Artwork(
        poster=optional_text(value.get("poster")),
        background=optional_text(value.get("background", value.get("fanart"))),
        landscape=optional_text(value.get("landscape", value.get("background"))),
        logo=optional_text(value.get("logo")),
        banner=optional_text(value.get("banner")),
        clearart=optional_text(value.get("clearart")),
        thumbnail=optional_text(value.get("thumbnail")),
    )
    item_key = canonical_item_key(media_type, upstream_id, ids, title, infer_year(value.get("year")))
    return MediaItem(
        canonical_id=item_key,
        upstream_id=upstream_id,
        type=media_type,
        title=title,
        original_title=optional_text(value.get("originalTitle", value.get("original_name"))),
        year=infer_year(value.get("year"), value.get("releaseInfo"), value.get("released")),
        plot=optional_text(value.get("description", value.get("overview"))),
        runtime_seconds=_runtime_seconds(value.get("runtime")),
        genres=text_list(value.get("genres")),
        directors=text_list(value.get("director", value.get("directors"))),
        writers=text_list(value.get("writer", value.get("writers"))),
        cast=_cast(value.get("cast")),
        ids=ids,
        ratings=ratings,
        artwork=artwork,
        trailers=_trailers(value),
        videos=videos,
        episodes=episodes,
        release_info=optional_text(value.get("releaseInfo")),
        country=optional_text(value.get("country")),
        language=optional_text(value.get("language")),
        raw=dict(value),
    )


class MetadataClient:
    def __init__(
        self,
        base_url: str,
        transport: Transport,
        cache: CacheRepository,
        media_repository: MediaRepository,
        policy: CachePolicy,
        profile_id: str = "default",
    ):
        self.base_url = base_url
        self.transport = transport
        self.cache = cache
        self.media_repository = media_repository
        self.policy = policy
        self.profile_id = profile_id

    def fetch(self, media_type: str, upstream_id: str, force: bool = False) -> MediaItem:
        cache_key = stable_hash(self.profile_id, "metadata", media_type, upstream_id)
        fresh = self.cache.get_metadata(cache_key)
        if self.policy.enabled and fresh and not force:
            item = parse_metadata(fresh.payload, media_type, upstream_id)
            item.source_id = self.profile_id
            self.media_repository.index_item(item)
            return item
        cached = self.cache.get_metadata(cache_key, allow_stale=True)
        try:
            response = self.transport.get_json(
                metadata_url(self.base_url, media_type, upstream_id),
                etag=cached.etag if cached else None,
            )
            if response.not_modified and cached:
                self.cache.touch("metadata_cache", cache_key, self.policy.ttl_for("metadata"))
                payload = cached.payload
            else:
                payload = response.payload
            item = parse_metadata(payload, media_type, upstream_id)
            item.source_id = self.profile_id
            if self.policy.enabled and not response.not_modified:
                self.cache.put_metadata(
                    cache_key,
                    self.profile_id,
                    item.canonical_id,
                    media_type,
                    upstream_id,
                    payload,
                    self.policy.ttl_for("metadata"),
                    response.etag,
                )
            self.media_repository.index_item(item)
            return item
        except (TransportError, MetadataError):
            if cached and self.policy.offline_fallback:
                item = parse_metadata(cached.payload, media_type, upstream_id)
                item.source_id = self.profile_id
                self.media_repository.index_item(item)
                return item
            raise
