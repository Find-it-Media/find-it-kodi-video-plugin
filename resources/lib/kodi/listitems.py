"""Kodi ListItem construction kept behind one import boundary."""

from .artwork import artwork_dict
from .infotags import episode_info, media_info, preview_info


def apply_video_info(item, values: dict) -> None:
    """Populate a video tag on modern Kodi, with a Matrix-compatible fallback."""
    try:
        tag = item.getVideoInfoTag()
    except (AttributeError, RuntimeError):
        item.setInfo("video", values)
        return
    setters = {
        "title": tag.setTitle,
        "originaltitle": tag.setOriginalTitle,
        "plot": tag.setPlot,
        "year": tag.setYear,
        "duration": tag.setDuration,
        "genre": tag.setGenres,
        "director": tag.setDirectors,
        "writer": tag.setWriters,
        "country": lambda value: tag.setCountries([value] if isinstance(value, str) else value),
        "mediatype": tag.setMediaType,
        "tvshowtitle": tag.setTvShowTitle,
        "season": tag.setSeason,
        "episode": tag.setEpisode,
        "aired": tag.setFirstAired,
    }
    for key, value in values.items():
        setter = setters.get(key)
        if setter is not None:
            setter(value)
    rating = values.get("rating")
    if rating is not None:
        tag.setRating(float(rating), 0, "imdb", True)


def folder_item(label: str, artwork=None):
    import xbmcgui

    value = xbmcgui.ListItem(label=label)
    value.setArt(
        artwork
        or {
            "thumb": "special://home/addons/plugin.video.findit/resources/media/icon.png",
            "poster": "special://home/addons/plugin.video.findit/resources/media/icon.png",
            "icon": "special://home/addons/plugin.video.findit/resources/media/icon.png",
        }
    )
    return value


def preview_item(item):
    import xbmcgui

    value = xbmcgui.ListItem(label=item.name)
    apply_video_info(value, preview_info(item))
    value.setArt(artwork_dict(item))
    value.setProperty("IsPlayable", "false")
    return value


def media_item(item, play_url: str = "", browse_url: str = ""):
    import xbmcgui

    value = xbmcgui.ListItem(label=item.title)
    apply_video_info(value, media_info(item))
    value.setArt(artwork_dict(item))
    try:
        tag = value.getVideoInfoTag()
        if item.ids:
            default_id = "imdb" if "imdb" in item.ids else next(iter(item.ids))
            tag.setUniqueIDs(item.ids, default_id)
        if item.cast:
            import xbmc

            tag.setCast(
                [
                    xbmc.Actor(
                        member.name,
                        member.role or "",
                        order,
                        member.thumbnail or "",
                    )
                    for order, member in enumerate(item.cast)
                ]
            )
        if item.ratings.get("imdb") is not None:
            tag.setRating(float(item.ratings["imdb"]), 0, "imdb", True)
    except (AttributeError, RuntimeError, TypeError, ValueError):
        pass
    value.setProperty("IsPlayable", "false")
    if play_url:
        value.setPath(play_url)
        value.setProperty("IsPlayable", "true")
    elif browse_url:
        # Kodi's native TV-show information dialog uses the ListItem path for
        # its Browse button. Keep the item non-playable so Kodi navigates to
        # the seasons directory instead of trying to play the plugin URL.
        value.setPath(browse_url)
    return value


def episode_item(episode, show_title: str = "", play_url: str = "", fallback_artwork=None):
    import xbmcgui

    label = "{:02d} - {}".format(episode.episode, episode.title)
    value = xbmcgui.ListItem(label=label)
    apply_video_info(value, episode_info(episode, show_title))
    art = {"thumb": episode.thumbnail} if episode.thumbnail else artwork_dict(fallback_artwork)
    value.setArt(art)
    value.setProperty("IsPlayable", "false")
    if play_url:
        value.setPath(play_url)
        value.setProperty("IsPlayable", "true")
    return value


def season_item(item, season_number: int, label: str):
    import xbmcgui

    value = xbmcgui.ListItem(label=label)
    apply_video_info(
        value,
        {
            "title": label,
            "tvshowtitle": item.title,
            "season": season_number,
            "mediatype": "season",
        },
    )
    value.setArt(artwork_dict(item))
    value.setProperty("IsPlayable", "false")
    return value
