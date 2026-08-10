"""Kodi artwork mapping without fabricated URLs."""

from ..models.media import Artwork, MediaItem, MediaPreview


def artwork_dict(value) -> dict:
    if isinstance(value, MediaPreview):
        poster = value.poster or value.background
        background = value.background or value.poster
        logo = value.logo
        thumbnail = value.poster or value.background
        banner = clearart = landscape = None
    elif isinstance(value, MediaItem):
        return artwork_dict(value.artwork)
    elif isinstance(value, Artwork):
        poster = value.poster or value.thumbnail or value.landscape or value.background
        background = value.background or value.landscape or value.poster or value.thumbnail
        logo = value.logo
        thumbnail = value.thumbnail or value.poster or value.landscape or value.background
        banner = value.banner
        clearart = value.clearart
        landscape = value.landscape or value.background
    else:
        return {}
    values = {
        "poster": poster,
        "fanart": background,
        "landscape": landscape or background,
        "clearlogo": logo,
        "thumb": thumbnail,
        "banner": banner,
        "clearart": clearart,
    }
    return {key: item for key, item in values.items() if item}
