"""Normalised media models shared by parsers, storage, and Kodi."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class CastMember:
    name: str
    role: Optional[str] = None
    thumbnail: Optional[str] = None


@dataclass(frozen=True)
class Artwork:
    poster: Optional[str] = None
    background: Optional[str] = None
    landscape: Optional[str] = None
    logo: Optional[str] = None
    banner: Optional[str] = None
    clearart: Optional[str] = None
    thumbnail: Optional[str] = None


@dataclass(frozen=True)
class Trailer:
    title: str
    url: str


@dataclass(frozen=True)
class VideoItem:
    id: str
    title: str
    season: Optional[int] = None
    episode: Optional[int] = None
    released: Optional[str] = None
    thumbnail: Optional[str] = None
    overview: Optional[str] = None
    runtime_seconds: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Episode:
    id: str
    title: str
    season: int
    episode: int
    plot: Optional[str] = None
    thumbnail: Optional[str] = None
    released: Optional[str] = None
    runtime_seconds: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MediaPreview:
    id: str
    type: str
    name: str
    year: Optional[int] = None
    poster: Optional[str] = None
    background: Optional[str] = None
    logo: Optional[str] = None
    description: Optional[str] = None
    genres: List[str] = field(default_factory=list)
    imdb_rating: Optional[float] = None
    release_info: Optional[str] = None
    ids: Dict[str, str] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)
    sources: list = field(default_factory=list)
    source_id: str = "default"


@dataclass
class MediaItem:
    canonical_id: str
    upstream_id: str
    type: str
    title: str
    original_title: Optional[str] = None
    year: Optional[int] = None
    plot: Optional[str] = None
    runtime_seconds: Optional[int] = None
    genres: List[str] = field(default_factory=list)
    directors: List[str] = field(default_factory=list)
    writers: List[str] = field(default_factory=list)
    cast: List[CastMember] = field(default_factory=list)
    ids: Dict[str, str] = field(default_factory=dict)
    ratings: Dict[str, float] = field(default_factory=dict)
    artwork: Artwork = field(default_factory=Artwork)
    trailers: List[Trailer] = field(default_factory=list)
    videos: List[VideoItem] = field(default_factory=list)
    episodes: List[Episode] = field(default_factory=list)
    release_info: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)
    source_id: str = "default"
