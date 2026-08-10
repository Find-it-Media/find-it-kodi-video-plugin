"""Read-side use case for learned catalogue membership."""

from ..cache.repository import CatalogRegistry


def catalog_names_for_item(
    registry: CatalogRegistry, profile_id: str, item_key: str
) -> list:
    return registry.names_for_item(profile_id, item_key)
