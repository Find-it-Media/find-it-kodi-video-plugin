# Architecture

## System flow

```text
Up to three configured manifest URLs
        -> independent manifest clients
        -> source-aware manifest aggregation
        -> capability and catalogue registry
        -> Stremio catalogue/meta clients
        -> normalised internal models
        -> SQLite cache and local intelligence
        -> Kodi navigation and metadata rendering
        -> optional playback provider
```

Find It treats a Stremio manifest as a live navigation and capability schema.
Provider and category inference may improve presentation, but never determines
whether a valid catalogue is usable.

## Dependency direction

Pure modules may depend on other pure modules but never on Kodi:

- `models`: internal data contracts and no I/O.
- `manifest`: fetching orchestration, parsing, and capability analysis.
- `stremio`: protocol URL construction, transport, catalogue, and metadata I/O.
- `cache`: SQLite migrations, persistence repositories, and expiry policy.
- `discovery`: navigation decisions based on capabilities and catalogue data.
- `search`: bounded orchestration, conservative dedupe, and history.
- `favourites`: local persistence behavior.
- `util`: small dependency-light helpers.

Kodi integration is an outer adapter:

- `kodi`: list items, info tags, artwork, dialogs, context menus, and directory
  finalisation.
- `router`: composes use cases and routes; it does not parse remote payloads or
  issue ad hoc HTTP requests.
- `addon.py`: obtains runtime arguments, invokes the router, and handles only
  the outermost expected failure boundary.

Diagnostics consume the same clients and repositories as normal routes. They
must not create a second network or parsing path.

## Core invariants

1. Arbitrary upstream JSON is normalised before rendering.
2. Unknown optional fields are retained in `raw` and do not fail parsing.
3. One malformed catalogue item or failed search source does not fail its peers.
4. Every HTTP operation uses the single transport abstraction.
5. Catalogue browsing never triggers N+1 full-metadata requests.
6. Manifest and catalogue order is retained and All Catalogues is complete.
7. Membership is learned opportunistically from fetched pages.
8. Source profile IDs isolate cache, catalogue, metadata, and membership data.
9. Secrets are redacted before logging or ordinary diagnostics.
10. Playback remains isolated from metadata parsing and requires explicit
    per-manifest authorisation.
11. Smart Picks and catalogue intersections are derived from local membership
    knowledge and never trigger eager remote catalogue scans.

## Persistence ownership

The database begins with explicit schema versioning. Migrations are additive and
upgrade user data in place; deleting the database is never an upgrade strategy.

The cache repository owns remote payload expiry and ETags. Domain repositories
own catalogue definitions, media IDs, membership, favourites, recents, and
search history. Manifest refresh replaces active catalogue definitions
transactionally while retaining learned historical membership and media cache.

## Failure policy

Fresh valid cache is preferred when allowed. When a network refresh fails and
offline fallback is enabled, stale valid JSON may be returned with a lightweight
notification. A bad fresh response must not overwrite a valid cached manifest.
Expected failures become plain-language Kodi messages; debug logs may retain
stack traces only after redaction.

## Optional capabilities

`playback/base.py` defines the provider contract. The Stremio playback adapter
normalises stream responses, combines eligible sources, applies local sorting,
and resolves only Kodi-compatible URLs or YouTube IDs. Library files and
third-party synchronisation remain post-V1 work.
Multi-manifest aggregation is source-aware: shared upstream catalogue IDs do
not share clients or cache keys, while search may conservatively deduplicate
the same external title across sources.
