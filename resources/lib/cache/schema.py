"""Versioned SQLite schema."""

SCHEMA_VERSION = 4

MIGRATIONS = {
    1: """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS profiles (
            profile_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            manifest_url_hash TEXT,
            enabled INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS manifest_cache (
            profile_id TEXT PRIMARY KEY,
            manifest_url_hash TEXT NOT NULL,
            etag TEXT,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS catalogs (
            catalog_key TEXT NOT NULL,
            profile_id TEXT NOT NULL,
            catalog_id TEXT NOT NULL,
            media_type TEXT NOT NULL,
            name TEXT NOT NULL,
            provider TEXT,
            display_order INTEGER NOT NULL,
            definition_json TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (profile_id, catalog_key)
        );
        CREATE TABLE IF NOT EXISTS catalog_cache (
            cache_key TEXT PRIMARY KEY,
            catalog_key TEXT NOT NULL,
            profile_id TEXT NOT NULL,
            request_json TEXT NOT NULL,
            response_json TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            etag TEXT
        );
        CREATE TABLE IF NOT EXISTS metadata_cache (
            cache_key TEXT PRIMARY KEY,
            profile_id TEXT NOT NULL,
            item_key TEXT NOT NULL,
            media_type TEXT NOT NULL,
            upstream_id TEXT NOT NULL,
            response_json TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            etag TEXT
        );
        CREATE TABLE IF NOT EXISTS search_cache (
            cache_key TEXT PRIMARY KEY,
            profile_id TEXT NOT NULL,
            request_json TEXT NOT NULL,
            response_json TEXT NOT NULL,
            fetched_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            etag TEXT
        );
        CREATE TABLE IF NOT EXISTS media_index (
            item_key TEXT PRIMARY KEY,
            media_type TEXT NOT NULL,
            upstream_id TEXT NOT NULL,
            title TEXT NOT NULL,
            year INTEGER,
            poster TEXT,
            snapshot_json TEXT,
            last_seen INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS media_ids (
            item_key TEXT NOT NULL,
            provider TEXT NOT NULL,
            external_id TEXT NOT NULL,
            PRIMARY KEY (provider, external_id)
        );
        CREATE INDEX IF NOT EXISTS idx_media_ids_item ON media_ids(item_key);
        CREATE TABLE IF NOT EXISTS item_catalog_membership (
            item_key TEXT NOT NULL,
            catalog_key TEXT NOT NULL,
            profile_id TEXT NOT NULL,
            position INTEGER,
            first_seen INTEGER NOT NULL,
            last_seen INTEGER NOT NULL,
            PRIMARY KEY (item_key, catalog_key, profile_id)
        );
        CREATE TABLE IF NOT EXISTS search_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            media_type TEXT,
            searched_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS recent_items (
            item_key TEXT PRIMARY KEY,
            media_type TEXT NOT NULL,
            upstream_id TEXT NOT NULL,
            title TEXT NOT NULL,
            poster TEXT,
            viewed_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS favourites (
            item_key TEXT PRIMARY KEY,
            media_type TEXT NOT NULL,
            upstream_id TEXT NOT NULL,
            title TEXT NOT NULL,
            poster TEXT,
            snapshot_json TEXT,
            added_at INTEGER NOT NULL
        );
    """,
    2: """
        ALTER TABLE recent_items ADD COLUMN source_id TEXT NOT NULL DEFAULT 'default';
        ALTER TABLE favourites ADD COLUMN source_id TEXT NOT NULL DEFAULT 'default';
    """,
    3: """
        CREATE TABLE IF NOT EXISTS catalog_preferences (
            profile_id TEXT NOT NULL,
            catalog_key TEXT NOT NULL,
            alias TEXT,
            pinned INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (profile_id, catalog_key)
        );
    """,
    4: """
        CREATE TABLE IF NOT EXISTS enrichment_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            status TEXT NOT NULL,
            last_started INTEGER NOT NULL DEFAULT 0,
            last_finished INTEGER NOT NULL DEFAULT 0,
            attempted INTEGER NOT NULL DEFAULT 0,
            succeeded INTEGER NOT NULL DEFAULT 0,
            failed INTEGER NOT NULL DEFAULT 0
        );
        INSERT OR IGNORE INTO enrichment_state(id,status) VALUES (1,'idle');
    """,
}
