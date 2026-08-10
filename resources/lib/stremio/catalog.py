"""Catalogue payload parser and cached client."""

from typing import Any, List, Mapping, Optional

from ..cache.policy import CachePolicy
from ..cache.repository import CacheRepository, MediaRepository, stable_hash
from ..exceptions import CatalogError, TransportError
from ..models.catalog import CatalogRequest, CatalogResponse
from ..models.ids import infer_external_ids
from ..models.media import MediaPreview
from ..util.jsonutil import compact_json
from ..util.text import infer_year, number, optional_text, text_list
from .transport import Transport
from .urls import catalog_url


def parse_catalog(payload: Any, expected_type: str = "") -> CatalogResponse:
    if not isinstance(payload, Mapping):
        raise CatalogError("Catalogue response must be a JSON object")
    values = payload.get("metas", payload.get("items", []))
    if not isinstance(values, list):
        raise CatalogError("Catalogue response does not contain an item list")
    items: List[MediaPreview] = []
    for value in values:
        if not isinstance(value, Mapping):
            continue
        item_id = optional_text(value.get("id"))
        name = optional_text(value.get("name", value.get("title")))
        media_type = optional_text(value.get("type")) or expected_type
        if not item_id or not name or not media_type:
            continue
        rating = number(value.get("imdbRating", value.get("rating")))
        items.append(
            MediaPreview(
                id=item_id,
                type=media_type,
                name=name,
                year=infer_year(value.get("year"), value.get("releaseInfo"), value.get("released")),
                poster=optional_text(value.get("poster")),
                background=optional_text(value.get("background", value.get("fanart"))),
                logo=optional_text(value.get("logo")),
                description=optional_text(value.get("description", value.get("overview"))),
                genres=text_list(value.get("genres")),
                imdb_rating=rating,
                release_info=optional_text(value.get("releaseInfo")),
                ids=infer_external_ids(item_id, value),
                raw=dict(value),
            )
        )
    return CatalogResponse(items=items, raw=dict(payload))


class CatalogClient:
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

    def fetch(self, request: CatalogRequest, force: bool = False) -> CatalogResponse:
        request_data = {"type": request.type, "id": request.catalog_id, "extras": request.extras}
        cache_key = stable_hash(self.profile_id, "catalog", compact_json(request_data))
        fresh = self.cache.get_catalog(cache_key)
        if self.policy.enabled and fresh and not force:
            result = parse_catalog(fresh.payload, request.type)
            result.from_cache = True
            self._record(request, result)
            return result
        cached = self.cache.get_catalog(cache_key, allow_stale=True)
        try:
            response = self.transport.get_json(
                catalog_url(self.base_url, request.type, request.catalog_id, request.extras),
                etag=cached.etag if cached else None,
            )
            if response.not_modified and cached:
                cache_kind = "search" if "search" in request.extras else "catalog"
                self.cache.touch("catalog_cache", cache_key, self.policy.ttl_for(cache_kind))
                result = parse_catalog(cached.payload, request.type)
                result.from_cache = True
            else:
                result = parse_catalog(response.payload, request.type)
                if self.policy.enabled:
                    cache_kind = "search" if "search" in request.extras else "catalog"
                    self.cache.put_catalog(
                        cache_key,
                        "{}:{}".format(request.type, request.catalog_id),
                        self.profile_id,
                        request_data,
                        response.payload,
                        self.policy.ttl_for(cache_kind),
                        response.etag,
                    )
            self._record(request, result)
            return result
        except (TransportError, CatalogError):
            if cached and self.policy.offline_fallback:
                result = parse_catalog(cached.payload, request.type)
                result.from_cache = True
                result.stale = cached.stale
                self._record(request, result)
                return result
            raise

    def _record(self, request: CatalogRequest, result: CatalogResponse) -> None:
        for item in result.items:
            item.source_id = self.profile_id
        self.media_repository.record_membership(
            self.profile_id,
            "{}:{}".format(request.type, request.catalog_id),
            result.items,
        )
