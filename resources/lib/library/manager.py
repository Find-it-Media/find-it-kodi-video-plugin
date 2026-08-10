"""Persistent state and cancellation controls for library export jobs."""

import json
import os
from pathlib import Path


class LibraryJob:
    def __init__(self, profile_path: Path):
        self.profile_path = Path(profile_path)
        self.state_path = self.profile_path / "library-job.json"
        self.cancel_path = self.profile_path / "library-export.cancel"

    def state(self) -> dict:
        try:
            value = json.loads(self.state_path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError, TypeError):
            return {}

    def update(self, **values) -> dict:
        state = self.state()
        state.update(values)
        self.profile_path.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix(".json.part")
        temporary.write_text(json.dumps(state, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        os.chmod(temporary, 0o600)
        temporary.replace(self.state_path)
        return state

    def request_cancel(self) -> None:
        self.profile_path.mkdir(parents=True, exist_ok=True)
        self.cancel_path.write_text("cancel\n", encoding="utf-8")
        os.chmod(self.cancel_path, 0o600)

    def cancelled(self) -> bool:
        return self.cancel_path.is_file()

    def clear_cancel(self) -> None:
        try:
            self.cancel_path.unlink()
        except FileNotFoundError:
            pass


def format_size(value: int) -> str:
    amount = float(max(0, int(value)))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return "{:.1f} {}".format(amount, unit)
        amount /= 1024
