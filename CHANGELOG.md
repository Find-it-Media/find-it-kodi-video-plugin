# Changelog

All notable changes to Find It will be documented here once implementation
begins.

## 1.3.1 - 2026-08-14

- Added TheIntroDB 1.8.0 to the curated integrations hub for optional intro,
  recap, credits, and preview skipping.
- Recorded its upstream source, Kodi compatibility, update feed, exact package
  identity, and opt-out anonymous usage-reporting behaviour.

## 1.3.0 - 2026-08-14

- Added a curated integrations hub with safe install/configure handoffs for
  IPTV Simple Client, Kodi's official Trakt service, and TVTunes.
- Made official Trakt the recommended scrobbler while retaining Find It's
  disabled-by-default built-in client as a clearly labelled legacy option.
- Added a versioned, tested integration catalogue with source, Kodi version,
  upstream version, and distribution provenance for every recommendation.

## 1.2.5 - 2026-08-14

- Made all always-on skin shelves return quiet empty directories before a
  manifest is configured, including genre and provider shelves.
- Serialized first-run SQLite migrations across Kodi's concurrent widget
  processes and added a concurrent-open regression test.

## 1.2.4 - 2026-08-14

- Added opt-in background metadata enrichment for at most 100 recent, saved,
  or recently cached titles per run, with bounded scheduling, cancellation,
  isolated failures, and restart-safe state.
- Added a forward-only schema v4 migration and enrichment scheduling,
  cancellation, failure-isolation, and restart tests.

## 1.2.3 - 2026-08-14

- Made unconfigured home-shelf requests complete successfully and quietly, so
  a fresh skin profile no longer floods Kodi's log with failed widget paths.
- Made Movies/Shows roots and Discover return the normal in-add-on setup view
  when no manifest is configured.
- Declared Kodi 21 (Omega) as the supported and release-tested runtime.
- Added a core-to-public functional export integrity manifest and CI check.

## 1.2.2 - 2026-08-12

- Replaced the remaining blue/orange legacy add-on icon and fanart with the
  flat crimson mark and obsidian cinematic hero used by the Find It skin.
- Removed unused legacy AI artwork atlases from the source tree.

## 1.2.1 - 2026-08-10

- Rebuilt all navigation and genre artwork around one original obsidian and
  crimson visual system matching the Find It skin, replacing the older mixed
  blue/gold AI-poster formatting with deterministic glyph and label rendering.
- Added clean semantic home feeds that resolve Trending, Popular, Anticipated,
  Recommended, and New catalogues from configured manifests and return actual
  media posters rather than catalogue shortcut cards.
- Added private local Continue Watching progress for Find It playback,
  independent of Trakt, with automatic removal near completion.
- Added widget-safe recent and resume routes without management or empty-state
  items.
- Expanded the complete regression suite to 75 passing tests.

## 1.2.0 - 2026-08-10

- Added a Library Manager status view with persistent progress, disk usage,
  active limits, managed/legacy folder counts, and Kodi source detection.
- Added separate limits for movies per catalogue, shows per catalogue, and
  episodes per show, plus an optional library storage ceiling.
- Added cooperative cancellation that finishes the active title before
  stopping the batch.
- Added hidden ownership markers and conservative pruning that only removes
  stale automatic exports after a completely successful replacement run.
- Protected manual exports and all pre-1.2 unmarked folders from pruning.

## 1.1.0 - 2026-08-10

- Added scheduled automatic export from Popular and Trending movie, series,
  and anime catalogues.
- Added a configurable first-X limit from 1 to 500, defaulting to 100 titles
  per catalogue.
- Added catalogue context actions for bulk export and a settings action to run
  the automatic export immediately.
- Followed short catalogue pages through advertised `skip` pagination, with
  repeated-page detection, cross-catalogue deduplication, isolated item
  failures, cancellation, and a single post-batch Kodi scan.

## 1.0.0 - 2026-08-10

- Added opt-in Trakt watch-progress scrobbling for Find It playback, including
  device authorization, protected token storage, automatic refresh, and
  start/pause/resume/stop/finish events.
- Added persistent Kodi library export for movies and complete shows using
  source-aware `.strm` files and Kodi-compatible movie, TV-show, and episode
  `.nfo` files.
- Added optional bounded downloads of posters, fanart, and episode thumbnails
  beside exported library files.
- Added a configurable export directory, safe filenames, atomic writes, and an
  optional Kodi video-library scan after export.
- Added a background service that ignores all playback not launched by Find It.
- Expanded the complete regression suite to 66 passing tests and verified the
  service starts successfully in the locally installed Kodi 21 runtime.

## 0.9.0 - 2026-08-10

- Added persistent catalogue renaming, name reset, and pinning from catalogue
  context menus while retaining manifest order for unpinned entries.
- Applied catalogue aliases to membership and Smart Picks intersection views.
- Added cast walls and local person browsing using metadata already indexed by
  Find It, with no external people-service dependency.
- Added a forward-only schema v3 migration for catalogue preferences and
  explicit upgrade coverage from schema v2.
- Expanded the complete regression suite to 60 passing tests.

## 0.8.0 - 2026-08-10

- Added local More Like This views ranked by exact shared genres, with source
  metadata and no remote recommendation dependency.
- Added previous-page catalogue navigation and carried the inferred page size
  across routes so short final pages return to the correct offset.
- Added versioned favourites JSON export and safe merge-import in the Kodi
  add-on profile; imports never remove existing favourites.
- Added poster, thumbnail, landscape, and fanart fallback chains, plus show-art
  fallback for episodes missing thumbnails.
- Expanded the complete regression suite to 59 passing tests.

## 0.7.0 - 2026-08-10

- Added Smart Picks with locally ranked Most Recommended and Seen Everywhere
  titles based on catalogue membership already learned while browsing.
- Added ranked pairwise Catalogue Intersections and shared-title views without
  issuing additional remote requests.
- Added metadata fallback across compatible configured manifests when a title
  originates from a catalogue-only source.
- Added 16 Find It-branded navigation tiles across roots, discovery, filters,
  search, history, diagnostics, settings, and Smart Picks.
- Expanded end-to-end coverage through show, season, episode information, and
  playable episode routes; the complete suite now contains 55 tests.

## 0.6.1 - 2026-08-10

- Fixed Kodi retaining its active text-list control even after recording Wall
  view 500 for the Genres route.
- Reasserted content type at the final directory boundary, waited for Kodi to
  commit the new container, and synchronously selected Wall.
- Declared the genre chooser as image content so Estuary renders the branded
  square genre artwork in its dedicated image-wall layout.

## 0.6.0 - 2026-08-10

- Made every Find It directory Wall-compatible by assigning a safe default
  Kodi content type before rendering and applying the configured Wall view at
  every directory boundary.
- Added 39 branded genre tiles matching Find It's midnight-blue, cyan, and gold
  visual identity, plus a fallback for future genre names.
- Added branded fallback artwork to ordinary navigation folders so forced Wall
  views never degrade into blank tiles.
- Added route and package regression tests for universal Wall selection and
  genre artwork.

## 0.5.1 - 2026-08-10

- Connected Kodi's native TV-show information-dialog Browse button to the
  correct Find It seasons directory.
- Kept show information items non-playable so Kodi navigates to seasons rather
  than attempting to play a directory URL.
- Added end-to-end regression coverage for show information and season
  browsing.

## 0.5.0 - 2026-08-10

- Removed account suffixes and repeated AIO provider text from catalogue and
  stream chooser labels without changing internal source identity.
- Showed manifest prefixes only for catalogue-name collisions.
- Made optional catalogue filters non-blocking: lists open directly and expose
  Filter Catalogue from their context menu.
- Reduced title context menus to primary actions and moved maintenance and
  diagnostic actions into More Options.
- Removed genre entries and the duplicate Information entry from More Options;
  the dedicated Genres navigation remains available.
- Recorded successful live movie playback acceptance for version 0.4.1.

## 0.4.1 - 2026-08-10

- Connected the native movie and episode information-dialog Play buttons to
  Find It's source-aware Stremio resolver instead of leaving an empty path.
- Added smoke coverage proving information-dialog items carry the correct
  playable plugin URL.

## 0.4.0 - 2026-08-10

- Fixed the second and third manifest settings labels with dedicated locale
  identifiers.
- Added an independent legal-content acknowledgement below every manifest URL;
  unchecked manifests remain metadata-only.
- Implemented source-aware Stremio stream requests for movies and episodes,
  querying every acknowledged compatible manifest regardless of metadata
  source.
- Added Show stream list and Autoplay first sorted stream modes, with manifest,
  highest-quality, lowest-quality, and name sorting.
- Added direct URL, YouTube, remote subtitle, and Stremio proxy-request-header
  handling through Kodi's resolved playback API.
- Kept torrent hashes and external webpages safely unsupported until a
  dedicated resolver is configured.

## 0.3.0 - 2026-08-10

- Added three manifest URL slots while preserving the original URL as slot 1.
- Combined configured manifests into one ordered Movies, TV, Anime, Discover,
  Lists, filters, providers, and search experience.
- Added source-aware catalogue, metadata, search, favourite, recent-item,
  cache, and membership routing so colliding upstream IDs remain isolated.
- Added partial availability: a broken optional manifest is reported while
  healthy configured sources remain usable.
- Added a forward-only database migration for favourite and recent source IDs.

## 0.2.0 - 2026-08-10

- Made Wall the default view for every movie, show, season, episode, search,
  favourites, and recent-items listing.
- Changed movie, show, and episode clicks to open Kodi's native information
  dialog instead of the large options directory.
- Moved season browsing, trailers, favourites, refresh, membership, IDs, and
  the legacy options directory into item context menus.
- Routed YouTube trailers through Kodi's YouTube add-on and report a clear
  dependency message when it is not installed.
- Added full information-dialog metadata, external IDs, cast, and rating data.

## 0.1.1 - 2026-08-10

- Fixed Kodi 21 rejecting the empty manifest URL setting definition.
- Added safe fallback access so an invalid or migrated string setting cannot
  crash the add-on root.

## 0.1.0 - 2026-08-10

- Added manifest-driven Movies, TV Shows, Anime, discovery, catalogues, dynamic
  filters, pagination, search, metadata, seasons, and episodes.
- Added SQLite caching with stale offline fallback, histories, favourites, and
  catalogue membership intelligence.
- Added diagnostics, refresh actions, safe endpoint logging, settings,
  localisation, release artwork, tests, and deterministic Kodi zip packaging.
- Kept playback disabled behind a provider interface for the metadata-first
  initial release.
