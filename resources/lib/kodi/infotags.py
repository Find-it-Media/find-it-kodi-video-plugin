"""Map normalised media fields onto Kodi-compatible info dictionaries."""

from ..models.media import Episode, MediaItem, MediaPreview


def preview_info(item: MediaPreview) -> dict:
    values = {
        "title": item.name,
        "plot": item.description,
        "year": item.year,
        "genre": item.genres,
        "rating": item.imdb_rating,
        "mediatype": "tvshow" if item.type in {"series", "anime"} else "movie",
    }
    return {key: value for key, value in values.items() if value not in (None, "", [])}


def media_info(item: MediaItem) -> dict:
    values = {
        "title": item.title,
        "originaltitle": item.original_title,
        "plot": item.plot,
        "year": item.year,
        "duration": item.runtime_seconds,
        "genre": item.genres,
        "director": item.directors,
        "writer": item.writers,
        "cast": [member.name for member in item.cast],
        "rating": item.ratings.get("imdb"),
        "country": item.country,
        "mediatype": "tvshow" if item.type in {"series", "anime"} else "movie",
    }
    return {key: value for key, value in values.items() if value not in (None, "", [])}


def episode_info(item: Episode, show_title: str = "") -> dict:
    values = {
        "title": item.title,
        "tvshowtitle": show_title,
        "plot": item.plot,
        "season": item.season,
        "episode": item.episode,
        "aired": (item.released or "")[:10],
        "duration": item.runtime_seconds,
        "mediatype": "episode",
    }
    return {key: value for key, value in values.items() if value not in (None, "")}
