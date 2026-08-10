"""Kodi plugin URL construction and runtime argument parsing."""

import sys
from typing import Dict, Mapping
from urllib.parse import parse_qs, urlencode


def parse_plugin_params(query: str) -> Dict[str, str]:
    return {
        key: values[-1]
        for key, values in parse_qs((query or "").lstrip("?"), keep_blank_values=True).items()
    }


def plugin_url(base_url: str, action: str, params: Mapping[str, object] = None) -> str:
    values = {"action": action}
    values.update({key: str(value) for key, value in (params or {}).items() if value is not None})
    return "{}?{}".format(base_url, urlencode(values))


def runtime_arguments():
    base_url = sys.argv[0] if len(sys.argv) > 0 else "plugin://plugin.video.findit/"
    try:
        handle = int(sys.argv[1])
    except (IndexError, TypeError, ValueError):
        handle = -1
    query = sys.argv[2] if len(sys.argv) > 2 else ""
    return base_url, handle, parse_plugin_params(query)
