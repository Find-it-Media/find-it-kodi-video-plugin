"""Cached manifest loading and transactional catalogue refresh."""

from dataclasses import dataclass
from typing import Optional

from ..cache.policy import CachePolicy
from ..cache.repository import CacheRepository, CatalogRegistry, stable_hash
from ..exceptions import ManifestError, TransportError
from ..models.manifest import Manifest
from ..stremio.transport import Transport
from ..stremio.urls import manifest_base_url
from .parser import parse_manifest


@dataclass(frozen=True)
class ManifestResult:
    manifest: Manifest
    base_url: str
    from_cache: bool = False
    stale: bool = False
    fetched_at: Optional[int] = None


class ManifestClient:
    def __init__(
        self,
        transport: Transport,
        cache: CacheRepository,
        registry: CatalogRegistry,
        policy: CachePolicy,
    ):
        self.transport = transport
        self.cache = cache
        self.registry = registry
        self.policy = policy

    def load(self, profile_id: str, manifest_url: str, force: bool = False) -> ManifestResult:
        base_url = manifest_base_url(manifest_url)
        url_hash = stable_hash(manifest_url)
        fresh = self.cache.get_manifest(profile_id, url_hash)
        if self.policy.enabled and fresh and not force:
            return ManifestResult(parse_manifest(fresh.payload), base_url, True, False, fresh.fetched_at)

        cached = self.cache.get_manifest(profile_id, url_hash, allow_stale=True)
        try:
            response = self.transport.get_json(
                manifest_url, etag=cached.etag if cached else None
            )
            if response.not_modified and cached:
                self.cache.put_manifest(
                    profile_id,
                    url_hash,
                    cached.payload,
                    self.policy.ttl_for("manifest"),
                    cached.etag,
                )
                manifest = parse_manifest(cached.payload)
                self.registry.replace(profile_id, manifest.catalogs)
                return ManifestResult(manifest, base_url, True, False)
            manifest = parse_manifest(response.payload)
            if self.policy.enabled:
                self.cache.put_manifest(
                    profile_id,
                    url_hash,
                    response.payload,
                    self.policy.ttl_for("manifest"),
                    response.etag,
                )
            self.registry.replace(profile_id, manifest.catalogs)
            return ManifestResult(manifest, base_url)
        except (TransportError, ManifestError):
            if cached and self.policy.offline_fallback:
                return ManifestResult(
                    parse_manifest(cached.payload), base_url, True, cached.stale, cached.fetched_at
                )
            raise
