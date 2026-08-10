"""Capability-driven navigation descriptions independent of Kodi."""

from dataclasses import dataclass, field
from typing import Dict, List

from ..manifest.capabilities import CapabilityAnalyzer
from ..models.manifest import Manifest
from .catalogviews import list_catalogs
from .filters import genre_options, language_options, year_options


@dataclass(frozen=True)
class NavigationNode:
    label: str
    action: str
    params: Dict[str, str] = field(default_factory=dict)


def build_root(manifest: Manifest, advanced: bool = False) -> List[NavigationNode]:
    analyzer = CapabilityAnalyzer(manifest)
    nodes = []
    if manifest.catalogs:
        nodes.append(NavigationNode("Discover", "discover"))
    for media_type, label in (("movie", "Movies"), ("series", "TV Shows"), ("anime", "Anime")):
        if manifest.has_type(media_type):
            nodes.append(NavigationNode(label, "media_root", {"type": media_type}))
    if analyzer.supports_search():
        nodes.append(NavigationNode("Search", "search_menu"))
    if list_catalogs(manifest.catalogs):
        nodes.append(NavigationNode("Lists", "lists"))
    if genre_options(manifest.catalogs):
        nodes.append(NavigationNode("Genres", "genres"))
    if year_options(manifest.catalogs):
        nodes.append(NavigationNode("Years", "years"))
    if language_options(manifest.catalogs):
        nodes.append(NavigationNode("Languages", "languages"))
    if len({item.provider for item in manifest.catalogs if item.provider != "Other"}) > 0:
        nodes.append(NavigationNode("Providers", "providers"))
    nodes.extend(
        [
            NavigationNode("Favourites", "favourites"),
            NavigationNode("Recently Viewed", "recent"),
            NavigationNode("Search History", "search_history"),
            NavigationNode("Manifest Inspector", "manifest_inspector"),
        ]
    )
    if advanced:
        nodes.append(NavigationNode("Raw Manifest", "raw_manifest"))
    nodes.append(NavigationNode("Settings", "settings"))
    return nodes


def build_media_root(manifest: Manifest, media_type: str) -> List[NavigationNode]:
    catalogs = manifest.catalogs_for_type(media_type)
    analyzer = CapabilityAnalyzer(manifest)
    nodes = [
        NavigationNode("Featured", "discover", {"type": media_type}),
        NavigationNode("All Catalogues", "all_catalogs", {"type": media_type}),
    ]
    if genre_options(catalogs):
        nodes.append(NavigationNode("Genres", "genres", {"type": media_type}))
    if year_options(catalogs):
        nodes.append(NavigationNode("Years", "years", {"type": media_type}))
    if language_options(catalogs):
        nodes.append(NavigationNode("Languages", "languages", {"type": media_type}))
    if any(item.category == "list" for item in catalogs):
        nodes.append(NavigationNode("Lists", "lists", {"type": media_type}))
    if analyzer.supports_search(media_type):
        nodes.append(NavigationNode("Search", "search", {"type": media_type}))
    return nodes
