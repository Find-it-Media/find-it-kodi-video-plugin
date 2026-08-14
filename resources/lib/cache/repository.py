"""Remote-response cache and local-intelligence repositories."""

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Iterable, List, Mapping, Optional

from ..models.manifest import CatalogDefinition
from ..models.media import MediaItem, MediaPreview
from ..util.jsonutil import compact_json
from ..util.time import now as system_now
from .database import Database


def stable_hash(*values: object) -> str:
    joined = "\x1f".join(str(value) for value in values)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CacheEntry:
    payload: Any
    fetched_at: int
    expires_at: int
    etag: Optional[str]
    stale: bool


class CacheRepository:
    def __init__(self, database: Database, clock=system_now):
        self.database = database
        self.clock = clock

    def get_manifest(self, profile_id: str, url_hash: str, allow_stale: bool = False) -> Optional[CacheEntry]:
        row = self.database.connection.execute(
            "SELECT json, fetched_at, expires_at, etag FROM manifest_cache "
            "WHERE profile_id=? AND manifest_url_hash=?",
            (profile_id, url_hash),
        ).fetchone()
        return self._entry(row, "json", allow_stale)

    def put_manifest(
        self, profile_id: str, url_hash: str, payload: Any, ttl: int, etag: str = None
    ) -> None:
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO manifest_cache(profile_id, manifest_url_hash, etag, fetched_at, expires_at, json) "
                "VALUES(?,?,?,?,?,?) ON CONFLICT(profile_id) DO UPDATE SET "
                "manifest_url_hash=excluded.manifest_url_hash, etag=excluded.etag, "
                "fetched_at=excluded.fetched_at, expires_at=excluded.expires_at, json=excluded.json",
                (profile_id, url_hash, etag, stamp, stamp + max(0, ttl), compact_json(payload)),
            )

    def get_catalog(self, cache_key: str, allow_stale: bool = False) -> Optional[CacheEntry]:
        row = self.database.connection.execute(
            "SELECT response_json, fetched_at, expires_at, etag FROM catalog_cache WHERE cache_key=?",
            (cache_key,),
        ).fetchone()
        return self._entry(row, "response_json", allow_stale)

    def put_catalog(
        self,
        cache_key: str,
        catalog_key: str,
        profile_id: str,
        request: Any,
        payload: Any,
        ttl: int,
        etag: str = None,
    ) -> None:
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO catalog_cache(cache_key,catalog_key,profile_id,request_json,response_json,fetched_at,expires_at,etag) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(cache_key) DO UPDATE SET response_json=excluded.response_json, "
                "fetched_at=excluded.fetched_at,expires_at=excluded.expires_at,etag=excluded.etag",
                (cache_key, catalog_key, profile_id, compact_json(request), compact_json(payload), stamp, stamp + max(0, ttl), etag),
            )

    def get_metadata(self, cache_key: str, allow_stale: bool = False) -> Optional[CacheEntry]:
        row = self.database.connection.execute(
            "SELECT response_json, fetched_at, expires_at, etag FROM metadata_cache WHERE cache_key=?",
            (cache_key,),
        ).fetchone()
        return self._entry(row, "response_json", allow_stale)

    def put_metadata(
        self,
        cache_key: str,
        profile_id: str,
        item_key: str,
        media_type: str,
        upstream_id: str,
        payload: Any,
        ttl: int,
        etag: str = None,
    ) -> None:
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO metadata_cache(cache_key,profile_id,item_key,media_type,upstream_id,response_json,fetched_at,expires_at,etag) "
                "VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(cache_key) DO UPDATE SET response_json=excluded.response_json, "
                "item_key=excluded.item_key,fetched_at=excluded.fetched_at,expires_at=excluded.expires_at,etag=excluded.etag",
                (cache_key, profile_id, item_key, media_type, upstream_id, compact_json(payload), stamp, stamp + max(0, ttl), etag),
            )

    def touch(self, table: str, cache_key: str, ttl: int) -> None:
        if table not in {"catalog_cache", "metadata_cache", "search_cache"}:
            raise ValueError("Unsupported cache table")
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE {} SET fetched_at=?, expires_at=? WHERE cache_key=?".format(table),
                (stamp, stamp + max(0, ttl), cache_key),
            )

    def invalidate(self, kind: str, key: str = None) -> None:
        tables = {
            "manifest": ("manifest_cache", "profile_id"),
            "catalog": ("catalog_cache", "cache_key"),
            "metadata": ("metadata_cache", "cache_key"),
            "search": ("search_cache", "cache_key"),
        }
        table, column = tables[kind]
        with self.database.transaction() as connection:
            if key is None:
                connection.execute("DELETE FROM {}".format(table))
            else:
                connection.execute("DELETE FROM {} WHERE {}=?".format(table, column), (key,))

    def _entry(self, row: Any, payload_column: str, allow_stale: bool) -> Optional[CacheEntry]:
        if row is None:
            return None
        stale = int(row["expires_at"]) <= self.clock()
        if stale and not allow_stale:
            return None
        try:
            payload = json.loads(row[payload_column])
        except (TypeError, json.JSONDecodeError):
            return None
        return CacheEntry(payload, int(row["fetched_at"]), int(row["expires_at"]), row["etag"], stale)


class CatalogRegistry:
    def __init__(self, database: Database):
        self.database = database

    def replace(self, profile_id: str, catalogs: Iterable[CatalogDefinition]) -> None:
        with self.database.transaction() as connection:
            connection.execute("UPDATE catalogs SET active=0 WHERE profile_id=?", (profile_id,))
            for catalog in catalogs:
                connection.execute(
                    "INSERT INTO catalogs(catalog_key,profile_id,catalog_id,media_type,name,provider,display_order,definition_json,active) "
                    "VALUES(?,?,?,?,?,?,?,?,1) ON CONFLICT(profile_id,catalog_key) DO UPDATE SET "
                    "catalog_id=excluded.catalog_id,media_type=excluded.media_type,name=excluded.name,provider=excluded.provider,"
                    "display_order=excluded.display_order,definition_json=excluded.definition_json,active=1",
                    (catalog.key, profile_id, catalog.id, catalog.type, catalog.name, catalog.provider, catalog.display_order, compact_json(catalog.raw)),
                )

    def names_for_item(self, profile_id: str, item_key: str) -> List[str]:
        rows = self.database.connection.execute(
            "SELECT COALESCE(p.alias,c.name) AS name FROM item_catalog_membership m JOIN catalogs c "
            "ON c.profile_id=m.profile_id AND c.catalog_key=m.catalog_key "
            "LEFT JOIN catalog_preferences p ON p.profile_id=c.profile_id AND p.catalog_key=c.catalog_key "
            "WHERE m.profile_id=? AND m.item_key=? ORDER BY c.display_order",
            (profile_id, item_key),
        ).fetchall()
        return [row["name"] for row in rows]

    def preference(self, profile_id: str, catalog_key: str) -> dict:
        row = self.database.connection.execute(
            "SELECT alias,pinned FROM catalog_preferences WHERE profile_id=? AND catalog_key=?",
            (profile_id, catalog_key),
        ).fetchone()
        return {"alias": row["alias"], "pinned": bool(row["pinned"])} if row else {"alias": None, "pinned": False}

    def set_alias(self, profile_id: str, catalog_key: str, alias: str = None) -> None:
        value = (alias or "").strip() or None
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO catalog_preferences(profile_id,catalog_key,alias,pinned) VALUES(?,?,?,0) "
                "ON CONFLICT(profile_id,catalog_key) DO UPDATE SET alias=excluded.alias",
                (profile_id, catalog_key, value),
            )

    def set_pinned(self, profile_id: str, catalog_key: str, pinned: bool) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO catalog_preferences(profile_id,catalog_key,alias,pinned) VALUES(?,?,NULL,?) "
                "ON CONFLICT(profile_id,catalog_key) DO UPDATE SET pinned=excluded.pinned",
                (profile_id, catalog_key, int(bool(pinned))),
            )

    def display_name(self, catalog: CatalogDefinition) -> str:
        return self.preference(catalog.source_id, catalog.key)["alias"] or catalog.name

    def order_catalogs(self, catalogs: Iterable[CatalogDefinition]) -> List[CatalogDefinition]:
        values = list(catalogs)
        return sorted(
            values,
            key=lambda catalog: (
                not self.preference(catalog.source_id, catalog.key)["pinned"],
                catalog.display_order,
            ),
        )


class MediaRepository:
    def __init__(self, database: Database, clock=system_now):
        self.database = database
        self.clock = clock

    def index_preview(self, preview: MediaPreview) -> str:
        from ..models.ids import canonical_item_key

        item_key = canonical_item_key(preview.type, preview.id, preview.ids, preview.name, preview.year)
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO media_index(item_key,media_type,upstream_id,title,year,poster,snapshot_json,last_seen) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET title=excluded.title,year=excluded.year,"
                "poster=excluded.poster,snapshot_json=excluded.snapshot_json,last_seen=excluded.last_seen",
                (item_key, preview.type, preview.id, preview.name, preview.year, preview.poster, compact_json(preview.raw), stamp),
            )
            self._store_ids(connection, item_key, preview.ids)
        return item_key

    def index_item(self, item: MediaItem) -> str:
        stamp = self.clock()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO media_index(item_key,media_type,upstream_id,title,year,poster,snapshot_json,last_seen) "
                "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET title=excluded.title,year=excluded.year,"
                "poster=excluded.poster,snapshot_json=excluded.snapshot_json,last_seen=excluded.last_seen",
                (item.canonical_id, item.type, item.upstream_id, item.title, item.year, item.artwork.poster, compact_json(item.raw), stamp),
            )
            self._store_ids(connection, item.canonical_id, item.ids)
        return item.canonical_id

    def record_membership(
        self, profile_id: str, catalog_key: str, previews: Iterable[MediaPreview]
    ) -> None:
        stamp = self.clock()
        for position, preview in enumerate(previews):
            item_key = self.index_preview(preview)
            with self.database.transaction() as connection:
                connection.execute(
                    "INSERT INTO item_catalog_membership(item_key,catalog_key,profile_id,position,first_seen,last_seen) "
                    "VALUES(?,?,?,?,?,?) ON CONFLICT(item_key,catalog_key,profile_id) DO UPDATE SET "
                    "position=excluded.position,last_seen=excluded.last_seen",
                    (item_key, catalog_key, profile_id, position, stamp, stamp),
                )

    def record_recent(self, item: MediaItem, limit: int = 100) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO recent_items(item_key,media_type,upstream_id,title,poster,viewed_at,source_id) "
                "VALUES(?,?,?,?,?,?,?) ON CONFLICT(item_key) DO UPDATE SET title=excluded.title,"
                "poster=excluded.poster,viewed_at=excluded.viewed_at,source_id=excluded.source_id",
                (item.canonical_id, item.type, item.upstream_id, item.title, item.artwork.poster, self.clock(), item.source_id),
            )
            connection.execute(
                "DELETE FROM recent_items WHERE item_key NOT IN "
                "(SELECT item_key FROM recent_items ORDER BY viewed_at DESC LIMIT ?)",
                (max(1, int(limit)),),
            )

    def recent(self, media_type: str = "") -> List[dict]:
        sql = "SELECT * FROM recent_items"
        args = ()
        if media_type:
            sql += " WHERE media_type=?"
            args = (media_type,)
        sql += " ORDER BY viewed_at DESC"
        return [dict(row) for row in self.database.connection.execute(sql, args).fetchall()]

    def clear_recent(self) -> None:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM recent_items")
    def most_recommended(
        self, media_type: str = "", minimum_catalogs: int = 2, limit: int = 100
    ) -> List[dict]:
        """Return locally indexed titles seen in several active catalogues."""
        sql = (
            "SELECT mi.*, MIN(m.profile_id) AS source_id, "
            "COUNT(DISTINCT m.profile_id || ':' || m.catalog_key) AS catalog_count "
            "FROM media_index mi JOIN item_catalog_membership m ON m.item_key=mi.item_key "
            "JOIN catalogs c ON c.profile_id=m.profile_id AND c.catalog_key=m.catalog_key AND c.active=1 "
        )
        args = []
        if media_type:
            sql += "WHERE mi.media_type=? "
            args.append(media_type)
        sql += (
            "GROUP BY mi.item_key HAVING catalog_count>=? "
            "ORDER BY catalog_count DESC, MAX(m.last_seen) DESC, mi.title COLLATE NOCASE LIMIT ?"
        )
        args.extend((max(2, int(minimum_catalogs)), max(1, int(limit))))
        return [dict(row) for row in self.database.connection.execute(sql, args).fetchall()]

    def catalog_intersections(
        self, media_type: str = "", minimum_items: int = 2, limit: int = 100
    ) -> List[dict]:
        """Rank pairs of active catalogues by locally learned overlap."""
        sql = (
            "SELECT m1.profile_id AS left_source, m1.catalog_key AS left_key, COALESCE(p1.alias,c1.name) AS left_name, "
            "m2.profile_id AS right_source, m2.catalog_key AS right_key, COALESCE(p2.alias,c2.name) AS right_name, "
            "COUNT(DISTINCT m1.item_key) AS item_count "
            "FROM item_catalog_membership m1 "
            "JOIN item_catalog_membership m2 ON m2.item_key=m1.item_key AND "
            "(m1.profile_id < m2.profile_id OR (m1.profile_id=m2.profile_id AND m1.catalog_key < m2.catalog_key)) "
            "JOIN media_index mi ON mi.item_key=m1.item_key "
            "JOIN catalogs c1 ON c1.profile_id=m1.profile_id AND c1.catalog_key=m1.catalog_key AND c1.active=1 "
            "JOIN catalogs c2 ON c2.profile_id=m2.profile_id AND c2.catalog_key=m2.catalog_key AND c2.active=1 "
            "LEFT JOIN catalog_preferences p1 ON p1.profile_id=c1.profile_id AND p1.catalog_key=c1.catalog_key "
            "LEFT JOIN catalog_preferences p2 ON p2.profile_id=c2.profile_id AND p2.catalog_key=c2.catalog_key "
        )
        args = []
        if media_type:
            sql += "WHERE mi.media_type=? "
            args.append(media_type)
        sql += (
            "GROUP BY m1.profile_id,m1.catalog_key,m2.profile_id,m2.catalog_key "
            "HAVING item_count>=? ORDER BY item_count DESC,c1.name COLLATE NOCASE,c2.name COLLATE NOCASE LIMIT ?"
        )
        args.extend((max(1, int(minimum_items)), max(1, int(limit))))
        return [dict(row) for row in self.database.connection.execute(sql, args).fetchall()]

    def intersection_items(
        self,
        left_source: str,
        left_key: str,
        right_source: str,
        right_key: str,
        limit: int = 100,
    ) -> List[dict]:
        rows = self.database.connection.execute(
            "SELECT mi.*, ? AS source_id, 2 AS catalog_count FROM media_index mi "
            "JOIN item_catalog_membership m1 ON m1.item_key=mi.item_key AND m1.profile_id=? AND m1.catalog_key=? "
            "JOIN item_catalog_membership m2 ON m2.item_key=mi.item_key AND m2.profile_id=? AND m2.catalog_key=? "
            "ORDER BY MAX(m1.last_seen,m2.last_seen) DESC,mi.title COLLATE NOCASE LIMIT ?",
            (left_source, left_source, left_key, right_source, right_key, max(1, int(limit))),
        ).fetchall()
        return [dict(row) for row in rows]

    def similar_titles(self, item: MediaItem, limit: int = 50) -> List[dict]:
        """Rank locally indexed titles by explicit shared genres."""
        wanted = {value.casefold() for value in item.genres if value}
        if not wanted:
            return []
        rows = self.database.connection.execute(
            "SELECT mi.*, (SELECT MIN(m.profile_id) FROM item_catalog_membership m "
            "WHERE m.item_key=mi.item_key) AS source_id FROM media_index mi "
            "WHERE mi.media_type=? AND mi.item_key<>? ORDER BY mi.last_seen DESC LIMIT 2500",
            (item.type, item.canonical_id),
        ).fetchall()
        ranked = []
        for row in rows:
            try:
                snapshot = json.loads(row["snapshot_json"] or "{}")
            except (TypeError, json.JSONDecodeError):
                continue
            values = snapshot.get("genres", snapshot.get("genre", []))
            if isinstance(values, str):
                values = [values]
            candidate = {str(value).casefold() for value in values or [] if value}
            shared = wanted & candidate
            if not shared:
                continue
            union = wanted | candidate
            result = dict(row)
            result["similarity_score"] = len(shared) / max(1, len(union))
            result["shared_genres"] = sorted(shared)
            result["source_id"] = result.get("source_id") or item.source_id
            ranked.append(result)
        ranked.sort(
            key=lambda value: (
                -value["similarity_score"],
                abs((value.get("year") or item.year or 0) - (item.year or value.get("year") or 0)),
                -int(value.get("last_seen") or 0),
                value["title"].casefold(),
            )
        )
        return ranked[: max(1, int(limit))]

    def titles_for_person(self, name: str, media_type: str = "", limit: int = 100) -> List[dict]:
        """Find locally indexed titles whose cached cast includes an exact name."""
        sql = (
            "SELECT mi.*, (SELECT MIN(m.profile_id) FROM item_catalog_membership m "
            "WHERE m.item_key=mi.item_key) AS source_id FROM media_index mi"
        )
        args = []
        if media_type:
            sql += " WHERE mi.media_type=?"
            args.append(media_type)
        sql += " ORDER BY mi.last_seen DESC LIMIT 3000"
        wanted = name.strip().casefold()
        results = []
        for row in self.database.connection.execute(sql, args).fetchall():
            try:
                snapshot = json.loads(row["snapshot_json"] or "{}")
            except (TypeError, json.JSONDecodeError):
                continue
            role = ""
            matched = False
            for member in snapshot.get("cast") or []:
                if isinstance(member, str):
                    member_name = member
                    member_role = ""
                elif isinstance(member, Mapping):
                    member_name = str(member.get("name") or "")
                    member_role = str(member.get("character", member.get("role")) or "")
                else:
                    continue
                if member_name.strip().casefold() == wanted:
                    matched = True
                    role = member_role
                    break
            if matched:
                value = dict(row)
                value["person_role"] = role
                value["source_id"] = value.get("source_id") or "default"
                results.append(value)
                if len(results) >= max(1, int(limit)):
                    break
        return results

    @staticmethod
    def _store_ids(connection: Any, item_key: str, ids: Mapping[str, str]) -> None:
        for provider, external_id in ids.items():
            try:
                connection.execute(
                    "INSERT INTO media_ids(item_key,provider,external_id) VALUES(?,?,?) "
                    "ON CONFLICT(provider,external_id) DO UPDATE SET item_key=excluded.item_key",
                    (item_key, provider, external_id),
                )
            except Exception:
                continue


class EnrichmentRepository:
    """Bounded candidate selection and restart-safe enrichment run state."""

    def __init__(self, database: Database, clock=system_now):
        self.database = database
        self.clock = clock

    def candidates(self, limit: int = 20, recent_days: int = 14) -> List[dict]:
        cutoff = self.clock() - max(1, int(recent_days)) * 86400
        rows = self.database.connection.execute(
            "SELECT source_id,media_type,upstream_id,MAX(priority) AS priority,MAX(touched) AS touched FROM ("
            "SELECT source_id,media_type,upstream_id,3 AS priority,viewed_at AS touched FROM recent_items "
            "UNION ALL SELECT source_id,media_type,upstream_id,2 AS priority,added_at AS touched FROM favourites "
            "UNION ALL SELECT m.profile_id,mi.media_type,mi.upstream_id,1 AS priority,mi.last_seen AS touched "
            "FROM item_catalog_membership m JOIN media_index mi ON mi.item_key=m.item_key WHERE mi.last_seen>=?"
            ") GROUP BY source_id,media_type,upstream_id "
            "ORDER BY priority DESC,touched DESC LIMIT ?",
            (cutoff, min(100, max(1, int(limit)))),
        ).fetchall()
        return [dict(row) for row in rows]

    def status(self) -> dict:
        row = self.database.connection.execute(
            "SELECT status,last_started,last_finished,attempted,succeeded,failed "
            "FROM enrichment_state WHERE id=1"
        ).fetchone()
        return dict(row) if row else {
            "status": "idle", "last_started": 0, "last_finished": 0,
            "attempted": 0, "succeeded": 0, "failed": 0,
        }

    def due(self, interval_hours: int, stale_running_seconds: int = 3600) -> bool:
        state = self.status()
        now = self.clock()
        if state["status"] == "running":
            return now - state["last_started"] >= stale_running_seconds
        anchor = state["last_finished"] or state["last_started"]
        return not anchor or now - anchor >= max(1, int(interval_hours)) * 3600

    def start(self) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE enrichment_state SET status='running',last_started=?,attempted=0,succeeded=0,failed=0 WHERE id=1",
                (self.clock(),),
            )

    def finish(self, status: str, attempted: int, succeeded: int, failed: int) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE enrichment_state SET status=?,last_finished=?,attempted=?,succeeded=?,failed=? WHERE id=1",
                (status, self.clock(), attempted, succeeded, failed),
            )
