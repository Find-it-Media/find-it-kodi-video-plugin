"""Conservative search result deduplication with provenance."""

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from ..models.ids import normalise_title
from ..models.media import MediaPreview


@dataclass(frozen=True)
class SearchSource:
    catalog_id: str
    catalog_name: str
    source_id: str = "default"


def _identity_keys(item: MediaPreview) -> List[str]:
    keys = ["source:{}:{}".format(item.type, item.id)] if item.id else []
    for provider in ("imdb", "tmdb", "tvdb", "mal", "anilist"):
        value = item.ids.get(provider)
        if value:
            keys.append("{}:{}:{}".format(item.type, provider, value).lower())
    if item.name:
        keys.append(
            "fallback:{}|{}|{}".format(
                normalise_title(item.name), item.year if item.year is not None else "", item.type
            )
        )
    return keys


def _richness(item: MediaPreview) -> int:
    return sum(
        value not in (None, "", [], {})
        for value in (
            item.poster,
            item.background,
            item.logo,
            item.description,
            item.genres,
            item.imdb_rating,
            item.release_info,
            item.ids,
        )
    )


def deduplicate(
    result_groups: Iterable[Tuple[SearchSource, Iterable[MediaPreview]]]
) -> List[MediaPreview]:
    merged: List[MediaPreview] = []
    key_to_index: Dict[str, int] = {}
    for source, items in result_groups:
        for item in items:
            keys = _identity_keys(item)
            existing_indexes = {key_to_index[key] for key in keys if key in key_to_index}
            if existing_indexes:
                index = min(existing_indexes)
                existing = merged[index]
                sources = list(existing.sources)
                if source not in sources:
                    sources.append(source)
                if _richness(item) > _richness(existing):
                    item.sources = sources
                    merged[index] = item
                else:
                    existing.sources = sources
                for key in keys:
                    key_to_index[key] = index
            else:
                item.sources = [source]
                index = len(merged)
                merged.append(item)
                for key in keys:
                    key_to_index[key] = index
    return merged


def sort_results(items: Iterable[MediaPreview], query: str) -> List[MediaPreview]:
    normalised_query = normalise_title(query)
    return sorted(
        items,
        key=lambda item: (
            0 if normalise_title(item.name) == normalised_query else 1,
            merged_source_order(item),
        ),
    )


def merged_source_order(item: MediaPreview) -> int:
    if not item.sources:
        return 0
    # The engine presents source groups in manifest order before deduplication.
    # Stable sorting therefore preserves source order for non-exact matches.
    return 0
