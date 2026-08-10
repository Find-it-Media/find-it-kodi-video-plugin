"""Queries over manifest capabilities used to build navigation."""

from dataclasses import dataclass
from typing import Dict, List, Set

from ..models.manifest import CatalogDefinition, Manifest


@dataclass(frozen=True)
class CapabilitySummary:
    media_types: List[str]
    resources: List[str]
    catalog_count: int
    searchable_count: int
    paginated_count: int
    filter_enabled_count: int


class CapabilityAnalyzer:
    def __init__(self, manifest: Manifest):
        self.manifest = manifest

    def summary(self) -> CapabilitySummary:
        return CapabilitySummary(
            media_types=list(self.manifest.types),
            resources=[item.name for item in self.manifest.resources],
            catalog_count=len(self.manifest.catalogs),
            searchable_count=len(self.catalogs_supporting("search")),
            paginated_count=len(self.catalogs_supporting("skip")),
            filter_enabled_count=len(
                [
                    item
                    for item in self.manifest.catalogs
                    if any(extra.name not in {"search", "skip"} for extra in item.extra)
                ]
            ),
        )

    def catalogs_for_type(self, media_type: str) -> List[CatalogDefinition]:
        return self.manifest.catalogs_for_type(media_type)

    def catalogs_supporting(self, extra_name: str) -> List[CatalogDefinition]:
        return [item for item in self.manifest.catalogs if item.supports_extra(extra_name)]

    def options_for(self, extra_name: str, media_type: str = "") -> List[str]:
        values: Set[str] = set()
        ordered = []
        for catalog in self.manifest.catalogs:
            if media_type and catalog.type != media_type:
                continue
            extra = catalog.get_extra(extra_name)
            if not extra:
                continue
            for option in extra.options:
                if option not in values:
                    values.add(option)
                    ordered.append(option)
        return ordered

    def supports_search(self, media_type: str = "") -> bool:
        return any(
            item.supports_extra("search") and (not media_type or item.type == media_type)
            for item in self.manifest.catalogs
        )

    def type_map(self) -> Dict[str, List[CatalogDefinition]]:
        return {media_type: self.catalogs_for_type(media_type) for media_type in self.manifest.types}
