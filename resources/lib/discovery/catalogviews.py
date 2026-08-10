"""Catalogue selection for virtual discovery views."""

from typing import Iterable, List

from ..models.manifest import CatalogDefinition


DISCOVERY_CATEGORIES = {"trending", "popular", "new", "upcoming", "airing", "recommended"}


def discover_catalogs(catalogs: Iterable[CatalogDefinition]) -> List[CatalogDefinition]:
    values = list(catalogs)
    explicit = [item for item in values if item.show_in_home is True]
    if explicit:
        return sorted(explicit, key=lambda item: item.display_order)
    inferred = [item for item in values if item.category in DISCOVERY_CATEGORIES]
    return sorted(inferred or values, key=lambda item: item.display_order)


def list_catalogs(catalogs: Iterable[CatalogDefinition]) -> List[CatalogDefinition]:
    return sorted(
        [item for item in catalogs if item.category == "list"],
        key=lambda item: item.display_order,
    )
