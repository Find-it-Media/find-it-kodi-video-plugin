"""Safe Stremio-compatible resource URL construction."""

from typing import Mapping
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

from ..exceptions import ConfigurationError


def manifest_base_url(manifest_url: str) -> str:
    try:
        parts = urlsplit((manifest_url or "").strip())
    except ValueError as exc:
        raise ConfigurationError("Manifest URL is invalid") from exc
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ConfigurationError("Manifest URL must use HTTP or HTTPS")
    path = parts.path.rstrip("/")
    if path.lower().endswith("/manifest.json"):
        path = path[: -len("/manifest.json")]
    elif path.lower() == "manifest.json":
        path = ""
    else:
        raise ConfigurationError("Manifest URL must end with manifest.json")
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def resource_url(base_url: str, resource: str, media_type: str, item_id: str) -> str:
    base = base_url.rstrip("/")
    return "{}/{}/{}/{}.json".format(
        base,
        quote(resource, safe=""),
        quote(media_type, safe=""),
        quote(item_id, safe=""),
    )


def catalog_url(
    base_url: str,
    media_type: str,
    catalog_id: str,
    extras: Mapping[str, object] = None,
) -> str:
    base = "{}/catalog/{}/{}".format(
        base_url.rstrip("/"), quote(media_type, safe=""), quote(catalog_id, safe="")
    )
    clean = [(str(key), str(value)) for key, value in (extras or {}).items() if value is not None]
    if not clean:
        return base + ".json"
    return "{}/{}.json".format(base, urlencode(clean, doseq=False, safe=""))


def metadata_url(base_url: str, media_type: str, item_id: str) -> str:
    return resource_url(base_url, "meta", media_type, item_id)


def stream_url(base_url: str, media_type: str, video_id: str) -> str:
    return resource_url(base_url, "stream", media_type, video_id)
