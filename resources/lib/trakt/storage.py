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
