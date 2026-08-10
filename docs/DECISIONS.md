# Architecture Decisions

## 001 — Product identity

- Status: accepted
- Decision: use the display name **Find It** and Kodi add-on ID
  `plugin.video.findit`.
- Context: `PLAN.md` used AIO Explorer and `plugin.video.aioexplorer` as working
  suggestions; the project owner named the project Find It.
- Consequence: package names, plugin URLs, settings paths, and user-facing text
  use Find It. AIOMetadata remains the primary backend, not the product name.

## 002 — Repository root is the add-on root

- Status: accepted
- Decision: keep `addon.xml`, `addon.py`, `resources`, and `tests` at this
  repository root rather than adding a redundant nested package directory.
- Consequence: release packaging must create a `plugin.video.findit/` wrapper
  directory inside the zip.

## 003 — MIT license for the public add-on

- Status: accepted
- Decision: publish the Kodi add-on under the MIT License.
- Consequence: redistribution and modification are permitted under the terms in
  `LICENSE`; third-party services and artwork retain their own marks and terms.

## 004 — Artwork deferred during scaffolding

- Status: superseded by the completed branded icon, fanart, and genre artwork
- Decision: reserve `resources/media` now, but do not create blank or misleading
  image files.
- Consequence: final icon and fanart are explicit Phase 0 tasks and add-on XML
  will reference them only once valid assets exist.

## 005 — Direct Stremio playback scope

- Status: accepted
- Decision: resolve direct stream URLs and YouTube IDs returned by acknowledged
  Stremio manifests. Do not add torrent-hash or external-page resolvers.
- Consequence: unsupported stream kinds are ignored; playback remains simple,
  source-aware, and sufficient for the configured direct-stream provider.
