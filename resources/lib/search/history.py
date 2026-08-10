"""Persistent, bounded search history."""

from dataclasses import dataclass
from typing import List, Optional

from ..cache.database import Database
from ..constants import MAX_SEARCH_HISTORY
from ..util.time import now as system_now


@dataclass(frozen=True)
class SearchHistoryItem:
    id: int
    query: str
    media_type: Optional[str]
    searched_at: int


class SearchHistoryRepository:
    def __init__(self, database: Database, clock=system_now, limit: int = MAX_SEARCH_HISTORY):
        self.database = database
        self.clock = clock
        self.limit = max(1, int(limit))

    def add(self, query: str, media_type: Optional[str] = None) -> None:
        clean = " ".join((query or "").split())
        if not clean:
            return
        with self.database.transaction() as connection:
            connection.execute(
                "DELETE FROM search_history WHERE lower(query)=lower(?) AND media_type IS ?",
                (clean, media_type),
            )
            connection.execute(
                "INSERT INTO search_history(query,media_type,searched_at) VALUES(?,?,?)",
                (clean, media_type, self.clock()),
            )
            connection.execute(
                "DELETE FROM search_history WHERE id NOT IN "
                "(SELECT id FROM search_history ORDER BY searched_at DESC,id DESC LIMIT ?)",
                (self.limit,),
            )

    def list(self) -> List[SearchHistoryItem]:
        rows = self.database.connection.execute(
            "SELECT id,query,media_type,searched_at FROM search_history "
            "ORDER BY searched_at DESC,id DESC LIMIT ?",
            (self.limit,),
        ).fetchall()
        return [SearchHistoryItem(int(row["id"]), row["query"], row["media_type"], int(row["searched_at"])) for row in rows]

    def remove(self, item_id: int) -> None:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM search_history WHERE id=?", (int(item_id),))

    def clear(self) -> None:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM search_history")
