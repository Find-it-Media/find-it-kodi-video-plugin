"""Normalised Stremio manifest models."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class ResourceCapability:
    name: str
    types: List[str] = field(default_factory=list)
    id_prefixes: List[str] = field(default_factory=list)
    raw: Any = None

    def supports_type(self, media_type: str) -> bool:
        return not self.types or media_type in self.types

    def supports_id(self, upstream_id: str) -> bool:
        return not self.id_prefixes or any(
            upstream_id.startswith(prefix) for prefix in self.id_prefixes
        )


@dataclass(frozen=True)
class CatalogExtra:
    name: str
    options: List[str] = field(default_factory=list)
    required: bool = False
    default: Optional[str] = None
    options_limit: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CatalogDefinition:
    id: str
    type: str
    name: str
    extra: List[CatalogExtra] = field(default_factory=list)
    page_size: Optional[int] = None
    show_in_home: Optional[bool] = None
    display_order: int = 0
    provider: str = "Other"
    category: str = "other"
    active: bool = True
    source_id: str = "default"
    source_name: str = ""
    raw: Dict[str, Any] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return "{}:{}".format(self.type, self.id)

    def get_extra(self, name: str) -> Optional[CatalogExtra]:
        return next((item for item in self.extra if item.name == name), None)

    def supports_extra(self, name: str) -> bool:
        return self.get_extra(name) is not None

    @property
    def required_extras(self) -> List[CatalogExtra]:
        return [item for item in self.extra if item.required]


@dataclass(frozen=True)
class Manifest:
    id: str
    name: str
    version: Optional[str]
    description: Optional[str]
    logo: Optional[str]
    background: Optional[str]
    types: List[str]
    resources: List[ResourceCapability]
    catalogs: List[CatalogDefinition]
    raw: Dict[str, Any] = field(default_factory=dict)

    def get_resource(self, name: str) -> Optional[ResourceCapability]:
        return next((item for item in self.resources if item.name == name), None)

    def supports_resource(
        self,
        name: str,
        media_type: Optional[str] = None,
        upstream_id: Optional[str] = None,
    ) -> bool:
        resource = self.get_resource(name)
        if resource is None:
            return False
        if media_type and not resource.supports_type(media_type):
            return False
        if upstream_id and not resource.supports_id(upstream_id):
            return False
        return True

    def has_type(self, media_type: str) -> bool:
        return media_type in self.types or any(
            catalog.type == media_type for catalog in self.catalogs
        )

    def catalogs_for_type(self, media_type: str) -> List[CatalogDefinition]:
        return [
            catalog
            for catalog in self.catalogs
            if catalog.active and catalog.type == media_type
        ]
