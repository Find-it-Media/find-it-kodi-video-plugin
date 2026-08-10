"""Selection and Kodi resolution policy for Stremio streams."""

import re
from urllib.parse import urlencode

from ..util.video import youtube_plugin_url
from ..util.labels import source_display_name, stream_display_name


_QUALITY_RE = re.compile(r"(?<!\d)(2160|1440|1080|720|576|540|480|360|240)p?\b", re.IGNORECASE)


def quality(stream) -> int:
    text = "{} {}".format(stream.name, stream.description)
    if "4k" in text.lower() or "uhd" in text.lower():
        return 2160
    match = _QUALITY_RE.search(text)
    return int(match.group(1)) if match else 0


def sort_streams(streams, order: str):
    values = list(streams)
    if order == "quality_desc":
        return sorted(values, key=lambda item: quality(item), reverse=True)
    if order == "quality_asc":
        return sorted(values, key=lambda item: (quality(item) == 0, quality(item)))
    if order == "name":
        return sorted(values, key=lambda item: (item.name + " " + item.description).casefold())
    return values


def stream_label(stream) -> str:
    label = stream_display_name(stream.name, stream.source_name)
    description = " ".join(stream.description.split())
    if label and description:
        label = "{} — {}".format(label, description)
    elif description:
        label = description
    else:
        label = label or "Stream"
    if stream.source_name and stream.show_source_name:
        label = "{}: {}".format(source_display_name(stream.source_name), label)
    return label


def kodi_path(stream) -> str:
    if stream.youtube_id:
        return youtube_plugin_url(stream.youtube_id)
    path = stream.url or ""
    proxy = stream.behavior_hints.get("proxyHeaders")
    if isinstance(proxy, dict) and isinstance(proxy.get("request"), dict):
        headers = [
            (str(key), str(value))
            for key, value in proxy["request"].items()
            if key and value is not None
        ]
        if headers:
            path += "|" + urlencode(headers)
    return path
