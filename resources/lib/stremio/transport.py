"""Dependency-light HTTP JSON transport with bounded transient retry."""

import json
import socket
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..exceptions import HttpStatusError, JsonDecodeError, TransportError


@dataclass
class HttpJsonResponse:
    payload: Any
    status: int
    headers: Dict[str, str] = field(default_factory=dict)
    etag: Optional[str] = None
    elapsed_ms: int = 0
    not_modified: bool = False


class Transport:
    """Perform all remote JSON reads for the add-on."""

    TRANSIENT_STATUS = {502, 503, 504}

    def __init__(self, timeout: int = 10, user_agent: str = "Find-It/1.2.0", logger=None):
        self.timeout = max(1, int(timeout))
        self.user_agent = user_agent
        self.logger = logger

    def get_json(
        self,
        url: str,
        *,
        headers: Optional[Mapping[str, str]] = None,
        etag: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> HttpJsonResponse:
        request_headers = {"Accept": "application/json", "User-Agent": self.user_agent}
        request_headers.update(dict(headers or {}))
        if etag:
            request_headers["If-None-Match"] = etag
        if self.logger:
            self.logger.request(url, request_headers)
        last_error = None
        for attempt in range(2):
            started = time.monotonic()
            request = Request(url, headers=request_headers, method="GET")
            try:
                with urlopen(request, timeout=timeout or self.timeout) as response:
                    status = int(getattr(response, "status", response.getcode()))
                    response_headers = {str(key): str(value) for key, value in response.headers.items()}
                    content_type = response_headers.get("Content-Type", "").lower()
                    raw = response.read()
                    if content_type and "json" not in content_type:
                        raise TransportError("Endpoint did not return JSON content")
                    try:
                        payload = json.loads(raw.decode("utf-8-sig"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise JsonDecodeError("Endpoint returned invalid JSON") from exc
                    result = HttpJsonResponse(
                        payload=payload,
                        status=status,
                        headers=response_headers,
                        etag=response_headers.get("ETag"),
                        elapsed_ms=int((time.monotonic() - started) * 1000),
                    )
                    if self.logger:
                        self.logger.debug("HTTP %s in %sms", result.status, result.elapsed_ms)
                    return result
            except HTTPError as exc:
                if exc.code == 304:
                    return HttpJsonResponse(
                        payload=None,
                        status=304,
                        headers={str(key): str(value) for key, value in exc.headers.items()},
                        etag=etag,
                        elapsed_ms=int((time.monotonic() - started) * 1000),
                        not_modified=True,
                    )
                last_error = HttpStatusError("Endpoint returned HTTP {}".format(exc.code))
                if exc.code not in self.TRANSIENT_STATUS or attempt:
                    raise last_error from exc
            except (URLError, socket.timeout, TimeoutError, OSError) as exc:
                last_error = TransportError("Could not reach the endpoint")
                if attempt:
                    raise last_error from exc
        raise last_error or TransportError("Could not reach the endpoint")
