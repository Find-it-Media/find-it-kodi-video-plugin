# Find It

Find It is a Kodi-native metadata discovery add-on driven by a
Stremio-compatible manifest. AIOMetadata is the primary supported backend, but
the implementation does not hard-code providers, catalogues, media types, or
filters.

Version 1.2.0 implements metadata discovery plus optional, explicitly enabled
Stremio stream playback.

## Features

- Manifest-driven Movies, TV Shows, Anime, Discover, and All Catalogues views.
- Up to three manifest URLs combined into one source-aware navigation tree.
- Automatic catalogue filters plus cross-catalogue genres, years, languages,
  lists, and provider views.
- Catalogue and list clicks open content directly; optional filters live in a
  compact context action instead of intercepting navigation.
- Catalogue pagination and preview rendering without N+1 metadata requests.
- Full movie and series metadata, trailers, artwork, seasons, specials, and
  numerically ordered episodes.
- Wall view by default for movie, show, season, episode, search, favourite, and
  recent-item grids, plus every navigation and utility folder in the add-on.
- Find It-branded artwork for dynamically discovered genres, including a
  branded fallback for genre names introduced by future manifests.
- Branded artwork for primary navigation, search, lists, years, languages,
  providers, favourites, history, diagnostics, settings, and Smart Picks.
- Local Smart Picks built from browsing knowledge: Most Recommended, Seen
  Everywhere, and ranked catalogue intersections without extra network calls.
- Cross-manifest metadata fallback for titles originating in catalogue-only
  manifests.
- Local More Like This results ranked by explicit shared genres from titles
  already indexed while browsing.
- Rename and pin catalogues from their context menus; custom names also flow
  through list-membership and Smart Picks views.
- Browse a title's cast and open locally indexed movies and shows featuring an
  exact cast-member match, without a separate people service.
- Previous and next catalogue-page navigation with stable page-size tracking.
- Versioned favourites export and non-destructive merge-import in the add-on
  profile folder.
- Artwork fallback across poster, thumbnail, landscape, and fanart, including
  show-level artwork for episodes without their own thumbnails.
- Native Kodi information dialogs on click, with browsing and maintenance
  actions available from each item's context menu.
- Per-manifest playback consent, combined Stremio stream discovery, a stream
  chooser or autoplay, configurable sorting, subtitles, YouTube routing, and
  proxy request headers.
- Opt-in Trakt watch-progress scrobbling for Find It playback only, using
  Trakt's device-code authorization and a protected local OAuth token.
- Per-title Kodi library export with persistent `.strm` and `.nfo` files plus
  optional cached posters, fanart, and episode thumbnails.
- Scheduled Popular and Trending movie/show export, with a configurable first-X
  limit from 1 to 500 and paginated catalogue traversal.
- A Library Manager with separate movie/show/episode limits, a storage ceiling,
  persistent job status, cancellation, configured-source detection, and safe
  marker-based pruning.
- Bounded multi-catalogue search with conservative deduplication, provenance,
  and partial-failure handling.
- Local favourites, recently viewed items, search history, and learned
  item-to-catalogue membership.
- Schema-versioned SQLite caches with TTLs, ETags, and stale offline fallback.
- Manifest, catalogue, and metadata inspectors plus explicit raw JSON views.
- Secret-redacted request logging and synthetic test fixtures.

## Install in Kodi

Build the installable archive:

```bash
python3 tools/build_zip.py
```

The result is `dist/plugin.video.findit-1.2.0.zip`. In Kodi:

1. Enable installation from unknown sources if required.
2. Choose **Add-ons → Install from zip file**.
3. Select the generated archive.
4. Open **Find It → Settings** and paste between one and three complete
   Stremio-compatible URLs ending in `manifest.json`.
5. For each manifest whose streams you are legally authorised to access,
   enable the acknowledgement immediately below that URL. Unchecked manifests
   remain metadata-only.
6. In **Playback**, choose a stream list or autoplay and the preferred sort.
7. Open Find It. Its navigation is generated from the live manifests.

Find It targets Kodi Matrix or newer and Python 3. It has no third-party
runtime dependencies.

## Usage

- **Discover** shows home-suitable catalogues in upstream order.
- **Movies**, **TV Shows**, and **Anime** appear only when advertised.
- **All Catalogues** preserves the complete, ordered manifest view.
- Long-press or right-click a catalogue to rename it, reset its name, or pin it
  above the upstream order.
- With multiple manifests, catalogue names are prefixed with their manifest
  name only when needed to disambiguate a collision. Account suffixes are
  hidden from display labels, while duplicate catalogue IDs remain independent.
- **Genres**, **Years**, **Languages**, **Lists**, and **Providers** appear only
  when supported or conservatively inferable.
- **Search** queries compatible searchable catalogues with at most four workers
  and retains successes if one source fails.
- Opening a title or episode shows Kodi's native information screen. Use the
  context menu (right-click, long-press, or the remote's menu button) for
  Play, seasons, trailers, favourites, refresh, list membership, and More
  Options.
- **More Options → Cast** opens the cast wall. Selecting a person shows titles
  already learned by Find It that contain the same cast name.
- **Export to Kodi Library** writes persistent library files below the configured
  export directory. The default is Find It's Kodi profile under `library/`, not
  the replaceable installed add-on directory.
- Playback asks every acknowledged compatible stream manifest, allowing a
  stream-only manifest to play an item discovered through another metadata
  manifest.
- **Appears In Lists** reports catalogue membership learned while browsing.
- Advanced settings expose inspectors, refresh actions, and raw JSON viewers.

Find It never fetches full metadata for every catalogue card. Play is hidden
until an acknowledged manifest advertises a compatible stream resource.

## Trakt watch progress

Find It deliberately integrates only playback progress. It does not import or
modify Trakt lists, ratings, collection, watchlist, or historic plays.

1. Create a personal API application at
   [Trakt API Applications](https://trakt.tv/oauth/applications). Use
   `urn:ietf:wg:oauth:2.0:oob` as its redirect URI.
2. In **Find It → Settings → Trakt Watch Progress**, enter its client ID and
   client secret.
3. Select **Connect Trakt account**, visit the displayed activation URL, enter
   the device code, and approve access.
4. Enable **Scrobble Find It playback progress**.

Find It's background service then sends start, pause/resume, and stop/finish
events only for playback launched by Find It. OAuth tokens are stored in
`trakt-token.json` in the add-on profile with owner-only permissions.

## Kodi library export

Use a title's context menu or **More Options → Export to Kodi Library**. The
default export root is:

```text
special://profile/addon_data/plugin.video.findit/library/
├── Movies/<Title>/...strm, movie.nfo, poster.jpg, fanart.jpg
└── TV Shows/<Show>/tvshow.nfo, S01E01.strm, S01E01.nfo, ...
```

Add the generated `Movies` and `TV Shows` directories as Kodi video sources to
make them part of Kodi's main library. They live in user data because Kodi add-on
upgrades can replace everything beneath `special://home/addons/`.

For bulk export, long-press a catalogue and choose **Export First X to Kodi
Library**. Under **Settings → Kodi Library Export**, select the per-catalogue
movie and show limits (up to 500), the episode cap per show, and the storage
ceiling. Enable or disable automatic Popular/Trending movies and TV shows,
choose the refresh interval, or run the automatic export immediately.
Automatic jobs run quietly in the background and deduplicate overlapping
catalogues before performing one Kodi library scan.

**Open Library Manager status** shows the current catalogue, selected/exported/
failed counts, disk usage, managed and legacy folder counts, configured Kodi
sources, and active limits. **Cancel active library export** stops safely after
the current title. **Prune stale managed automatic exports** is deliberately
conservative: it is available only after a completely successful run and only
deletes stale automatic folders carrying a valid Find It ownership marker.
Manual exports and legacy unmarked folders are never pruned.

## Repository map

```text
.
├── addon.xml                 # Kodi add-on metadata and entry point
├── addon.py                  # Minimal executable entry point
├── resources/
│   ├── settings.xml          # Kodi settings schema
│   ├── language/             # Localised UI strings
│   ├── media/                # Release icon and fanart
│   └── lib/
│       ├── manifest/         # Manifest fetch, parse, and capabilities
│       ├── stremio/          # Protocol clients, URLs, and HTTP transport
│       ├── models/           # Kodi-independent internal data models
│       ├── kodi/             # Kodi API adapters and renderers
│       ├── discovery/        # Dynamic roots, filters, and grouping
│       ├── search/           # Search, deduplication, and history
│       ├── cache/            # SQLite migrations and repositories
│       ├── favourites/       # Local favourites
│       ├── diagnostics/      # Inspectors, raw viewers, and safe logging
│       ├── playback/         # Optional playback interface
│       └── util/             # Small shared utilities
├── tests/                    # Unit, integration, and router smoke tests
├── tools/build_zip.py        # Deterministic Kodi package builder
└── docs/                     # Architecture and development documentation
```

## Architecture

Remote JSON is never rendered directly:

```text
manifest/catalogue/meta JSON
        -> parser
        -> internal models
        -> cache/local intelligence
        -> Kodi navigation and rendering
```

Every network request passes through one transport abstraction. Kodi imports
stay out of parsers, models, discovery logic, cache policy, URL building, and
deduplication so those components run under ordinary Python tests.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Public configuration, security, and
release guidance lives in [docs/CONFIGURATION.md](docs/CONFIGURATION.md),
[SECURITY.md](SECURITY.md), and [docs/RELEASING.md](docs/RELEASING.md).

## Development and verification

```bash
python3 -m unittest discover -s tests -v
python3 tools/build_zip.py
unzip -t dist/plugin.video.findit-1.2.0.zip
```

The suite includes a synthetic HTTP Stremio service and fake Kodi APIs for an
end-to-end root → catalogue → metadata router smoke test.

## Configuration and privacy

Manifest URLs can contain private configuration tokens. Never commit a real
manifest URL to fixtures, screenshots, issues, or logs. URL path secrets,
sensitive query parameters, authorization headers, and cookies are redacted in
routine diagnostics.

Raw manifest or metadata views may contain upstream private values and are
therefore shown only after an explicit advanced diagnostic action.

Find It cannot determine whether an upstream source is lawful. Playback stays
disabled for each manifest until the user confirms they are authorised to
access the streams it provides.

## Troubleshooting

- **Only Settings appears:** enter a URL ending in `manifest.json`.
- **A catalogue is missing:** reload the manifest and confirm the backend still
  advertises it.
- **A filter is missing:** only advertised or safely inferred options appear.
- **The backend is offline:** previously cached data is used when stale fallback
  is enabled.
- **Search is incomplete:** a notification reports partial source failure while
  successful results remain usable.
- **A YouTube trailer will not start:** install Kodi's YouTube add-on. Find It
  deliberately does not pass YouTube webpages to Kodi as direct video files.
- **One manifest is unavailable:** Find It reports it and continues with any
  other configured manifests that loaded successfully.
- **Play is missing:** enable the legal-content acknowledgement below a
  configured manifest that advertises the Stremio `stream` resource.
- **No Kodi-playable streams:** direct URLs and YouTube IDs are supported.
  Torrent hashes and external webpages are intentionally ignored.

## Project documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains system boundaries.
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md) explains settings and data paths.
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) documents the contributor workflow.
- [docs/DECISIONS.md](docs/DECISIONS.md) records major technical decisions.
- [docs/RELEASING.md](docs/RELEASING.md) contains the release checklist.
- [CHANGELOG.md](CHANGELOG.md) contains release changes.

## License

Find It is available under the [MIT License](LICENSE).

Find It is an independent community project. It is not affiliated with or
endorsed by Kodi, the Kodi Foundation, Stremio, or Trakt.
