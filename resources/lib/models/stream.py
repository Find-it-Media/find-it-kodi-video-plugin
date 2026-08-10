"""Normalised Stremio stream models."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class Subtitle:
    url: str
    language: Optional[str] = None


@dataclass(frozen=True)
class Stream:
    name: str
    description: str = ""
    url: Optional[str] = None
    youtube_id: Optional[str] = None
    info_hash: Optional[str] = None
    external_url: Optional[str] = None
    subtitles: List[Subtitle] = field(default_factory=list)
    behavior_hints: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)
    source_id: str = "default"
    source_name: str = ""
    show_source_name: bool = False

    @property
    def playable(self) -> bool:
        return bool(self.url or self.youtube_id)
