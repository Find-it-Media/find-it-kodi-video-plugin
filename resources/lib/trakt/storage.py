"""Private local persistence for Trakt tokens and pending playback state."""

import json
import os
import time
from pathlib import Path


class JsonStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> dict:
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def save(self, value: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".part")
        temporary.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        os.chmod(temporary, 0o600)
        temporary.replace(self.path)

    def clear(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


class TokenStore(JsonStore):
    def is_connected(self) -> bool:
        return bool(self.load().get("access_token"))


class PendingPlayback(JsonStore):
    def write(self, session: dict) -> None:
        value = dict(session)
        value["created_at"] = int(time.time())
        self.save(value)

    def consume(self, maximum_age: int = 180) -> dict:
        value = self.load()
        self.clear()
        created = int(value.get("created_at") or 0)
        if not created or int(time.time()) - created > maximum_age:
            return {}
        return value


class PlaybackProgress(JsonStore):
    """Small private resume ledger for playback started by Find It."""

    @staticmethod
    def _key(session: dict) -> str:
        if session.get("kind") == "episode":
            return "episode:{}:{}:{}".format(
                session.get("upstream_id") or "",
                int(session.get("season") or 0),
                int(session.get("episode") or 0),
            )
        return "movie:{}".format(session.get("upstream_id") or "")

    def update(self, session: dict, position: float, total: float, completed: bool = False) -> None:
        if not session or not session.get("upstream_id"):
            return
        position = max(0.0, float(position or 0.0))
        total = max(0.0, float(total or 0.0))
        progress = (position / total * 100.0) if total > 0 else 0.0
        key = self._key(session)
        if not completed and (position < 30 or total <= 0):
            return
        values = [
            item
            for item in self.load().get("items", [])
            if isinstance(item, dict) and item.get("key") != key
        ]
        if not completed and progress < 90:
            item = dict(session)
            item.update(
                {
                    "key": key,
                    "position": position,
                    "total": total,
                    "progress": progress,
                    "updated_at": int(time.time()),
                }
            )
            values.insert(0, item)
        if values:
            self.save({"items": values[:100]})
        else:
            self.clear()

    def list(self, media_type: str = "", limit: int = 30):
        values = [item for item in self.load().get("items", []) if isinstance(item, dict)]
        if media_type:
            values = [item for item in values if item.get("media_type") == media_type]
        values.sort(key=lambda item: int(item.get("updated_at") or 0), reverse=True)
        return values[: max(1, int(limit))]
