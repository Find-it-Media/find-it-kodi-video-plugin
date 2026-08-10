"""Best-effort provider and semantic category inference."""

from collections import OrderedDict
from typing import Iterable, List, Tuple

from ..models.manifest import CatalogDefinition


PREFIX_MAP = {
    "tmdb.": "TMDB",
    "trakt.": "Trakt",
    "mdblist.": "MDBList",
    "imdb.": "IMDb",
    "tvdb.": "TVDB",
    "mal.": "MyAnimeList",
    "anilist.": "AniList",
}

CATEGORY_TERMS = (
    ("trending", ("trending", "trend")),
    ("popular", ("popular", "most watched")),
    ("new", ("new release", "newly", "latest")),
    ("upcoming", ("upcoming",)),
    ("airing", ("airing", "on the air")),
    ("recommended", ("recommended", "recommendation", "for you")),
    ("list", ("list", "watchlist", "top 250", "award", "collection")),
    ("genre", ("genre",)),
    ("year", ("year",)),
    ("language", ("language",)),
)


def infer_provider(catalog_id: str, name: str = "") -> str:
    lowered_id = (catalog_id or "").lower()
    lowered_name = (name or "").lower()
    for prefix, provider in PREFIX_MAP.items():
        if lowered_id.startswith(prefix) or provider.lower() in lowered_name:
            return provider
    return "Other"


def infer_category(catalog_id: str, name: str, extra_names=()) -> str:
    haystack = "{} {} {}".format(catalog_id or "", name or "", " ".join(extra_names)).lower()
    for category, terms in CATEGORY_TERMS:
        if any(term in haystack for term in terms):
            return category
    if infer_provider(catalog_id, name) != "Other" and not extra_names:
        return "list"
    return "other"


def group_by_provider(catalogs: Iterable[CatalogDefinition]) -> List[Tuple[str, list]]:
    groups = OrderedDict()
    for catalog in catalogs:
        groups.setdefault(catalog.provider or "Other", []).append(catalog)
    return list(groups.items())
