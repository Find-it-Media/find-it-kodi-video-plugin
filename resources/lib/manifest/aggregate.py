"""Combine several manifests while retaining their independent identities."""

from dataclasses import dataclass, replace
from typing import Iterable, List

from ..models.manifest import Manifest
from ..util.labels import source_display_name
from .client import ManifestResult


@dataclass(frozen=True)
class LoadedManifest:
    source_id: str
    result: ManifestResult

    @property
    def name(self) -> str:
        return source_display_name(self.result.manifest.name)


def aggregate_manifests(sources: Iterable[LoadedManifest]) -> ManifestResult:
    values: List[LoadedManifest] = list(sources)
    catalogs = []
    resources = []
    types = []
    order = 0
    for source in values:
        manifest = source.result.manifest
        for media_type in manifest.types:
            if media_type not in types:
                types.append(media_type)
        resources.extend(manifest.resources)
        for catalog in manifest.catalogs:
            catalogs.append(
                replace(
                    catalog,
                    display_order=order,
                    source_id=source.source_id,
                    source_name=source.name,
                )
            )
            order += 1
    names = [source.name for source in values]
    manifest = Manifest(
        id="findit.multi",
        name=" + ".join(names),
        version=None,
        description="Combined Find It manifest view",
        logo=None,
        background=None,
        types=types,
        resources=resources,
        catalogs=catalogs,
        raw={"manifests": [source.result.manifest.raw for source in values]},
    )
    return ManifestResult(
        manifest,
        "",
        all(source.result.from_cache for source in values),
        any(source.result.stale for source in values),
    )


class MultiCatalogClient:
    """Route a catalogue request back to the manifest that advertised it."""

    def __init__(self, clients):
        self.clients = dict(clients)

    def fetch(self, request, force: bool = False):
        client = self.clients.get(request.source_id)
        if client is None:
            raise KeyError("Unknown manifest source")
        return client.fetch(request, force=force)
