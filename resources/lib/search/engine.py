"""Bounded cross-catalogue search orchestration."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Iterable, List, Optional

from ..models.catalog import CatalogRequest
from ..models.manifest import CatalogDefinition
from ..models.media import MediaPreview
from .dedupe import SearchSource, deduplicate, sort_results


@dataclass
class SearchOutcome:
    items: List[MediaPreview] = field(default_factory=list)
    failed_catalogs: List[str] = field(default_factory=list)


class SearchEngine:
    def __init__(self, catalog_client, max_workers: int = 4):
        self.catalog_client = catalog_client
        self.max_workers = max(1, min(4, int(max_workers)))

    def search(
        self,
        catalogs: Iterable[CatalogDefinition],
        query: str,
        media_type: Optional[str] = None,
    ) -> SearchOutcome:
        candidates = [
            item
            for item in catalogs
            if item.supports_extra("search") and (not media_type or item.type == media_type)
        ]
        groups = []
        failed = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(
                    self.catalog_client.fetch,
                    CatalogRequest(item.type, item.id, {"search": query}, item.source_id),
                ): item
                for item in candidates
            }
            for future in as_completed(futures):
                catalog = futures[future]
                try:
                    response = future.result()
                    groups.append(
                        (
                            catalog.display_order,
                            SearchSource(catalog.id, catalog.name, catalog.source_id),
                            response.items,
                        )
                    )
                except Exception:
                    failed.append(catalog.name)
        groups.sort(key=lambda value: value[0])
        items = deduplicate((source, values) for _, source, values in groups)
        return SearchOutcome(sort_results(items, query), failed)
