"""Small presentation-only label cleanup helpers."""

import re


_AIO_ACCOUNT_SUFFIX = re.compile(
    r"^(aio\s*(?:streams?|metadata))\s*[-:]\s*.+$", re.IGNORECASE
)
_STREAM_DETAIL = re.compile(
    r"\b(?:4k|uhd|2160p?|1440p?|1080p?|720p?|576p?|480p?|hdr|dv|dolby|remux|web[- ]?rip|blu[- ]?ray|x26[45]|hevc|av1|rd\+|ad\+|\d+(?:\.\d+)?\s*(?:gb|mb))\b",
    re.IGNORECASE,
)


def source_display_name(value: str) -> str:
    """Hide account suffixes while retaining the provider's useful name."""
    name = " ".join((value or "").split()).strip()
    if not name:
        return "Manifest"
    if "|" in name:
        name = name.split("|", 1)[0].strip()
    match = _AIO_ACCOUNT_SUFFIX.match(name)
    if match:
        name = match.group(1)
    return name or "Manifest"


def stream_display_name(value: str, source_name: str = "") -> str:
    """Remove repeated provider/account prefixes from a stream name."""
    name = " ".join((value or "").split()).strip()
    provider = source_display_name(source_name) if source_name else ""
    if provider and name.casefold().startswith(provider.casefold()):
        remainder = name[len(provider) :].lstrip(" |:-–—")
        segments = [part.strip() for part in re.split(r"\s*[|:]\s*", remainder) if part.strip()]
        while segments and not _STREAM_DETAIL.search(segments[0]):
            segments.pop(0)
        name = " | ".join(segments)
    return name
