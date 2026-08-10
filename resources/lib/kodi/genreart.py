"""Project-local genre artwork selection."""

import re
import unicodedata
from pathlib import Path


def _slug(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_value.casefold()).strip("-") or "other"


def genre_artwork(name: str) -> dict:
    import xbmcaddon
    import xbmcvfs

    addon_path = Path(xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo("path")))
    media = addon_path / "resources" / "media" / "genres"
    artwork = media / "{}.jpg".format(_slug(name))
    if not artwork.is_file():
        artwork = media / "other.jpg"
    value = str(artwork)
    return {"thumb": value, "poster": value, "icon": value}
