"""Opt-in, bounded background metadata enrichment."""

from __future__ import annotations

from dataclasses import dataclass

from .cache.database import Database
from .cache.repository import CacheRepository, CatalogRegistry, EnrichmentRepository, MediaRepository
from .diagnostics.logging import SafeLogger
from .exceptions import FindItError
from .manifest.client import ManifestClient
from .stremio.metadata import MetadataClient
from .stremio.transport import Transport


@dataclass(frozen=True)
class EnrichmentResult:
    attempted: int = 0
    succeeded: int = 0
    failed: int = 0
    skipped: int = 0
    cancelled: bool = False


class MetadataEnricher:
    def __init__(self, repository, clients, manifests, limit=20, recent_days=14):
        self.repository = repository
        self.clients = clients
        self.manifests = manifests
        self.limit = min(100, max(1, int(limit)))
        self.recent_days = min(90, max(1, int(recent_days)))

    def run(self, cancelled=lambda: False) -> EnrichmentResult:
        attempted = succeeded = failed = skipped = 0
        was_cancelled = False
        for candidate in self.repository.candidates(self.limit, self.recent_days):
            if cancelled():
                was_cancelled = True
                break
            source_id = candidate["source_id"]
            manifest = self.manifests.get(source_id)
            client = self.clients.get(source_id)
            if not manifest or not client or not manifest.supports_resource(
                "meta", candidate["media_type"], candidate["upstream_id"]
            ):
                skipped += 1
                continue
            attempted += 1
            try:
                client.fetch(candidate["media_type"], candidate["upstream_id"])
                succeeded += 1
            except FindItError:
                failed += 1
        return EnrichmentResult(attempted, succeeded, failed, skipped, was_cancelled)


def enrichment_due(settings) -> bool:
    database = Database(settings.profile_path / "findit.db")
    try:
        return EnrichmentRepository(database).due(settings.enrichment_interval_hours)
    finally:
        database.close()


def run_enrichment(settings, cancelled=lambda: False) -> EnrichmentResult:
    """Build clients through the normal transport/cache stack and run one batch."""
    if not settings.metadata_enrichment or not settings.manifest_urls:
        return EnrichmentResult()
    database = Database(settings.profile_path / "findit.db")
    repository = EnrichmentRepository(database)
    repository.start()
    result = EnrichmentResult()
    try:
        cache = CacheRepository(database)
        registry = CatalogRegistry(database)
        media = MediaRepository(database)
        transport = Transport(
            timeout=settings.timeout,
            logger=SafeLogger(debug=settings.boolean("debug_logging", False)),
        )
        manifest_client = ManifestClient(transport, cache, registry, settings.policy)
        clients = {}
        manifests = {}
        for source_id, manifest_url in settings.manifest_urls:
            if cancelled():
                result = EnrichmentResult(cancelled=True)
                break
            try:
                loaded = manifest_client.load(source_id, manifest_url)
            except FindItError:
                continue
            manifests[source_id] = loaded.manifest
            clients[source_id] = MetadataClient(
                loaded.base_url, transport, cache, media, settings.policy, source_id
            )
        else:
            result = MetadataEnricher(
                repository,
                clients,
                manifests,
                settings.enrichment_limit,
                settings.enrichment_recent_days,
            ).run(cancelled)
        status = "cancelled" if result.cancelled else "complete"
        repository.finish(status, result.attempted, result.succeeded, result.failed)
        return result
    except Exception:
        repository.finish("failed", result.attempted, result.succeeded, result.failed + 1)
        raise
    finally:
        database.close()
