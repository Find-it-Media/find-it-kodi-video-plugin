"""Dependency-light Trakt OAuth and scrobble client."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..exceptions import TraktError


API_URL = "https://api.trakt.tv"
API_VERSION = "2"


class TraktClient:
    def __init__(self, client_id: str, client_secret: str, token_store, timeout: int = 10):
        self.client_id = (client_id or "").strip()
        self.client_secret = (client_secret or "").strip()
        self.token_store = token_store
        self.timeout = max(1, int(timeout))

    def _require_credentials(self) -> None:
        if not self.client_id or not self.client_secret:
            raise TraktError("Enter a Trakt client ID and client secret in Find It settings first.")

    def _request(self, method: str, path: str, payload=None, authenticated: bool = False):
        self._require_credentials()
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Find-It/1.2.5",
            "trakt-api-key": self.client_id,
            "trakt-api-version": API_VERSION,
        }
        if authenticated:
            token = self._access_token()
            headers["Authorization"] = "Bearer " + token
        data = json.dumps(payload or {}).encode("utf-8") if payload is not None else None
        request = Request(API_URL + path, data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
        except HTTPError as exc:
            try:
                body = json.loads(exc.read().decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                body = {}
            code = str(body.get("error") or exc.code)
            description = str(body.get("error_description") or "Trakt returned HTTP {}".format(exc.code))
            raise TraktError(description, code) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise TraktError("Could not reach Trakt.") from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise TraktError("Trakt returned an invalid response.") from exc

    def begin_device_authorization(self) -> dict:
        return self._request("POST", "/oauth/device/code", {"client_id": self.client_id})

    def poll_device_token(self, device_code: str) -> dict:
        token = self._request(
            "POST",
            "/oauth/device/token",
            {
                "code": device_code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
        )
        self._save_token(token)
        return token

    def _save_token(self, token: dict) -> None:
        value = dict(token)
        created = int(value.get("created_at") or time.time())
        value["expires_at"] = created + int(value.get("expires_in") or 0)
        self.token_store.save(value)

    def _access_token(self) -> str:
        token = self.token_store.load()
        if not token.get("access_token"):
            raise TraktError("Connect a Trakt account in Find It settings first.")
        expires_at = int(token.get("expires_at") or 0)
        if expires_at and expires_at <= int(time.time()) + 60:
            token = self.refresh(token.get("refresh_token", ""))
        return str(token.get("access_token") or "")

    def refresh(self, refresh_token: str) -> dict:
        if not refresh_token:
            raise TraktError("The Trakt connection has expired; connect it again.")
        token = self._request(
            "POST",
            "/oauth/token",
            {
                "refresh_token": refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": "urn:ietf:wg:oauth:2.0:oob",
                "grant_type": "refresh_token",
            },
        )
        self._save_token(token)
        return token

    def settings(self) -> dict:
        return self._request("GET", "/users/settings", authenticated=True)

    def scrobble(self, action: str, session: dict, progress: float) -> dict:
        if action not in {"start", "pause", "stop"}:
            raise ValueError("invalid scrobble action")
        payload = scrobble_payload(session, progress)
        return self._request("POST", "/scrobble/" + action, payload, authenticated=True)


def scrobble_payload(session: dict, progress: float) -> dict:
    value = {"progress": max(0.0, min(100.0, float(progress)))}
    if session.get("kind") == "movie":
        value["movie"] = {
            "title": session.get("title") or "",
            "year": session.get("year"),
            "ids": dict(session.get("ids") or {}),
        }
    elif session.get("kind") == "episode":
        value["show"] = {
            "title": session.get("show_title") or "",
            "year": session.get("show_year"),
            "ids": dict(session.get("show_ids") or {}),
        }
        value["episode"] = {
            "season": int(session.get("season") or 0),
            "number": int(session.get("episode") or 0),
        }
    else:
        raise ValueError("invalid playback session")
    return value
