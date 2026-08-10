"""Catalogue request and response models."""

from dataclasses import dataclass, field
from typing import Dict, List

from .media import MediaPreview


@dataclass(frozen=True)
class CatalogRequest:
    type: str
    catalog_id: str
    extras: Dict[str, str] = field(default_factory=dict)
    source_id: str = "default"


@dataclass
class CatalogResponse:
    items: List[MediaPreview] = field(default_factory=list)
    raw: dict = field(default_factory=dict)
    from_cache: bool = False
    stale: bool = False
