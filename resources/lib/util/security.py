"""Secret redaction for URLs, headers, and diagnostic payloads."""

import re
from typing import Mapping
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


_SENSITIVE_KEYS = re.compile(
    r"(?:api[-_]?key|token|secret|auth|authorization|password|passwd|cookie|signature|sig)",
    re.IGNORECASE,
)
_SAFE_PATH_PARTS = {"manifest.json", "catalog", "meta", "stream", "subtitles"}


def redact_url(url: str) -> str:
    try:
        parts = urlsplit(url)
    except (TypeError, ValueError):
        return "[REDACTED URL]"
    if not parts.scheme or not parts.netloc:
        return "[REDACTED URL]"
    path_parts = [item for item in parts.path.split("/") if item]
    safe_parts = []
    for index, item in enumerate(path_parts):
        is_last = index == len(path_parts) - 1
        if item in _SAFE_PATH_PARTS or item.endswith(".json") or (is_last and not path_parts):
            safe_parts.append(item)
        elif item in {"movie", "series", "anime"}:
            safe_parts.append(item)
        else:
            if not safe_parts or safe_parts[-1] != "[REDACTED]":
                safe_parts.append("[REDACTED]")
    query = urlencode(
        [
            (key, "[REDACTED]" if _SENSITIVE_KEYS.search(key) else value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
        ]
    )
    netloc = parts.hostname or ""
    if parts.port:
        netloc += ":{}".format(parts.port)
    return urlunsplit((parts.scheme, netloc, "/" + "/".join(safe_parts), query, ""))


def redact_headers(headers: Mapping[str, object]) -> dict:
    return {
        str(key): "[REDACTED]" if _SENSITIVE_KEYS.search(str(key)) else str(value)
        for key, value in (headers or {}).items()
    }
