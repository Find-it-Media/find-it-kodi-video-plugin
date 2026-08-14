"""Curated, provenance-aware Kodi integrations for Find It."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


CATALOG_PATH = Path(__file__).resolve().parents[1] / "integrations.json"


@dataclass(frozen=True)
class Integration:
    addon_id: str
    name: str
    kind: str
    summary: str
    install_source: str
    verified_kodi: str
    verified_version: str
    source_url: str
    upstream_repository: str = ""


def load_integrations(path: Path = CATALOG_PATH) -> tuple[Integration, ...]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema") != 1:
        raise ValueError("Unsupported Find It integration catalogue schema")
    integrations = tuple(Integration(**item) for item in payload.get("integrations", ()))
    ids = [item.addon_id for item in integrations]
    if not integrations or len(ids) != len(set(ids)):
        raise ValueError("Integration catalogue must contain unique add-on IDs")
    return integrations


def find_integration(addon_id: str, integrations: Iterable[Integration] | None = None) -> Integration:
    for integration in integrations or load_integrations():
        if integration.addon_id == addon_id:
            return integration
    raise KeyError(addon_id)


def installed_version(addon_id: str) -> str:
    """Return the installed Kodi add-on version, or an empty string."""
    import xbmcaddon

    try:
        return str(xbmcaddon.Addon(addon_id).getAddonInfo("version") or "")
    except (RuntimeError, SystemError):
        return ""


def is_enabled(addon_id: str) -> bool:
    import xbmc

    return bool(xbmc.getCondVisibility("System.AddonIsEnabled({})".format(addon_id)))


def install_or_configure(addon_id: str) -> str:
    """Ask Kodi to install a known add-on, or open its settings when present."""
    import xbmc

    integration = find_integration(addon_id)
    if installed_version(integration.addon_id) and is_enabled(integration.addon_id):
        xbmc.executebuiltin("Addon.OpenSettings({})".format(integration.addon_id))
        return "settings"
    xbmc.executebuiltin("InstallAddon({})".format(integration.addon_id), True)
    return "install"
