"""Local favourites independent of upstream services."""

import json
from dataclasses import dataclass
from typing import Any, List, Optional

from ..cache.database import Database
from ..models.media import MediaItem, MediaPreview
from ..util.jsonutil import compact_json
from ..util.time import now as system_now


@dataclass(frozen=True)
class Favourite:
    item_key: str
    media_type: str
    upstream_id: str
    title: str
    poster: Optional[str]
    snapshot: Any
    added_at: int
    source_id: str = "default"


class FavouritesRepository:
    def __init__(self, database: Database, clock=system_now):
        self.database = database
        self.clock = clock

    def add(self, item: MediaItem) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO favourites(item_key,media_type,upstream_id,title,poster,snapshot_json,added_at,source_id) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET title=excluded.title,poster=excluded.poster,"
                "snapshot_json=excluded.snapshot_json,source_id=excluded.source_id",
                (item.canonical_id, item.type, item.upstream_id, item.title, item.artwork.poster, compact_json(item.raw), self.clock(), item.source_id),
            )

    def remove(self, item_key: str) -> None:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM favourites WHERE item_key=?", (item_key,))

    def contains(self, item_key: str) -> bool:
        return self.database.connection.execute(
            "SELECT 1 FROM favourites WHERE item_key=?", (item_key,)
        ).fetchone() is not None

    def list(self, media_type: str = "") -> List[Favourite]:
        sql = "SELECT * FROM favourites"
        args = ()
        if media_type:
            sql += " WHERE media_type=?"
            args = (media_type,)
        sql += " ORDER BY added_at DESC"
        rows = self.database.connection.execute(sql, args).fetchall()
        return [
            Favourite(
                row["item_key"], row["media_type"], row["upstream_id"], row["title"],
                row["poster"], json.loads(row["snapshot_json"] or "{}"), int(row["added_at"]), row["source_id"]
            )
            for row in rows
        ]

    def export_data(self) -> dict:
        return {
            "format": "findit-favourites",
            "version": 1,
            "exported_at": self.clock(),
            "favourites": [
                {
                    "item_key": item.item_key,
                    "media_type": item.media_type,
                    "upstream_id": item.upstream_id,
                    "title": item.title,
                    "poster": item.poster,
                    "snapshot": item.snapshot,
                    "added_at": item.added_at,
                    "source_id": item.source_id,
                }
                for item in self.list()
            ],
        }

    def import_data(self, payload: Any) -> int:
        if not isinstance(payload, dict) or payload.get("format") != "findit-favourites":
            return 0
        values = payload.get("favourites")
        if not isinstance(values, list):
            return 0
        imported = 0
        with self.database.transaction() as connection:
            for value in values:
                if not isinstance(value, dict):
                    continue
                required = ("item_key", "media_type", "upstream_id", "title")
                if not all(str(value.get(key, "")).strip() for key in required):
                    continue
                try:
                    added_at = int(value.get("added_at") or self.clock())
                except (TypeError, ValueError):
                    added_at = self.clock()
                connection.execute(
                    "INSERT INTO favourites(item_key,media_type,upstream_id,title,poster,snapshot_json,added_at,source_id) "
                    "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET "
                    "media_type=excluded.media_type,upstream_id=excluded.upstream_id,title=excluded.title,"
                    "poster=excluded.poster,snapshot_json=excluded.snapshot_json,source_id=excluded.source_id",
                    (
                        str(value["item_key"]),
                        str(value["media_type"]),
                        str(value["upstream_id"]),
                        str(value["title"]),
                        value.get("poster"),
                        compact_json(value.get("snapshot") or {}),
                        added_at,
                        str(value.get("source_id") or "default"),
                    ),
                )
                imported += 1
        return imported
