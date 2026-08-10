"""Find It artwork for navigation and local-intelligence folders."""

from pathlib import Path


ALIASES = {
    "featured": "discover",
    "all catalogues": "lists",
    "favourite movies": "movies",
    "favourite tv shows": "tv-shows",
    "favourite anime": "anime",
    "manifest inspector": "diagnostics",
    "raw manifest": "diagnostics",
    "most recommended": "smart-picks",
    "catalogue intersections": "smart-picks",
    "seen everywhere": "smart-picks",
}


def navigation_artwork(label: str) -> dict:
    import xbmcaddon
    import xbmcvfs

    key = ALIASES.get(label.casefold(), label.casefold().replace(" ", "-"))
    addon_path = Path(xbmcvfs.translatePath(xbmcaddon.Addon().getAddonInfo("path")))
    artwork = addon_path / "resources" / "media" / "navigation" / "{}.jpg".format(key)
    if not artwork.is_file():
        artwork = addon_path / "resources" / "media" / "navigation" / "discover.jpg"
    value = str(artwork)
    return {"thumb": value, "poster": value, "icon": value}
