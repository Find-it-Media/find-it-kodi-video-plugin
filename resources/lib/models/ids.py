"""Canonical and external media identity helpers."""

import re
import unicodedata
from typing import Mapping, Optional


_IMDB_RE = re.compile(r"^tt\d+$", re.IGNORECASE)


def normalise_title(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    return " ".join("".join(ch for ch in value if ch.isalnum() or ch.isspace()).lower().split())


def canonical_item_key(
    media_type: str,
    upstream_id: str,
    ids: Optional[Mapping[str, str]] = None,
    title: str = "",
    year: Optional[int] = None,
) -> str:
    """Build a stable, conservative identity key."""
    identifiers = {str(key).lower(): str(value) for key, value in (ids or {}).items() if value}
    if upstream_id:
        return "source:{}:{}".format(media_type, upstream_id)
    if identifiers.get("imdb"):
        return "imdb:{}".format(identifiers["imdb"].lower())
    for provider in ("tmdb", "tvdb", "mal", "anilist"):
        if identifiers.get(provider):
            return "{}:{}".format(provider, identifiers[provider])
    if title:
        return "fallback:{}|{}|{}".format(
            normalise_title(title), year if year is not None else "", media_type
        )
    raise ValueError("Cannot construct an item key without an ID or title")


def infer_external_ids(upstream_id: str, raw: Mapping[str, object]) -> dict:
    """Collect common identifiers without assuming IMDb is present."""
    result = {}
    if upstream_id and _IMDB_RE.match(upstream_id):
        result["imdb"] = upstream_id.lower()
    candidates = raw.get("ids") or raw.get("externalIds") or {}
    if isinstance(candidates, Mapping):
        for key, value in candidates.items():
            if value is not None and str(value):
                result[str(key).lower().replace("_id", "")] = str(value)
    for source, target in (
        ("imdb_id", "imdb"),
        ("imdbId", "imdb"),
        ("tmdb_id", "tmdb"),
        ("tmdbId", "tmdb"),
        ("tvdb_id", "tvdb"),
        ("tvdbId", "tvdb"),
        ("mal_id", "mal"),
        ("anilist_id", "anilist"),
    ):
        value = raw.get(source)
        if value is not None and str(value):
            result[target] = str(value)
    return result
