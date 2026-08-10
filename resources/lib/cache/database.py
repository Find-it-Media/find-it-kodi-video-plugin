"""SQLite connection management and forward-only migration runner."""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Union

from ..exceptions import CacheError
from .schema import MIGRATIONS, SCHEMA_VERSION


class Database:
    def __init__(self, path: Union[str, Path]):
        self.path = str(path)
        self._lock = threading.RLock()
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self.migrate()

    def migrate(self) -> None:
        with self._lock:
            try:
                exists = self.connection.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'"
                ).fetchone()
                current = 0
                if exists:
                    row = self.connection.execute("SELECT version FROM schema_version LIMIT 1").fetchone()
                    current = int(row[0]) if row else 0
                if current > SCHEMA_VERSION:
                    raise CacheError("Database schema is newer than this add-on")
                for version in range(current + 1, SCHEMA_VERSION + 1):
                    self.connection.executescript(MIGRATIONS[version])
                    self.connection.execute("DELETE FROM schema_version")
                    self.connection.execute(
                        "INSERT INTO schema_version(version) VALUES (?)", (version,)
                    )
                self.connection.commit()
            except sqlite3.Error as exc:
                self.connection.rollback()
                raise CacheError("Could not migrate the local database") from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            try:
                yield self.connection
                self.connection.commit()
            except Exception:
                self.connection.rollback()
                raise

    def close(self) -> None:
        with self._lock:
            self.connection.close()
