"""Manifest profile configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    manifest_url: str
    enabled: bool = True
