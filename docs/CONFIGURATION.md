# Configuration

## Manifest sources

Find It accepts up to three complete Stremio-compatible URLs ending in
`manifest.json`. Each source is loaded independently, so an unavailable optional
source does not prevent healthy sources from opening.

Manifest URLs are Kodi profile settings, not source files. On a typical Kodi
installation they are persisted by Kodi below:

```text
special://profile/addon_data/plugin.video.findit/settings.xml
```

Do not copy that file into a bug report or repository. URLs may embed private
tokens in their path or query string.

## Playback

Each manifest has a separate legal-content acknowledgement. An unchecked
manifest remains usable for metadata but is never queried for streams. Playback
can show a sorted chooser or automatically select the first sorted playable
result. Find It supports direct URLs and YouTube IDs; torrent hashes and general
web pages are deliberately not resolved.

## Trakt progress

The recommended path is **Settings → Integrations → Install or configure
official Trakt**. Kodi's `script.trakt` add-on then owns authorization,
scrobbling, watched-state synchronisation, and updates. Find It's private local
resume store still powers its Continue Watching shelves.

The built-in integration below is retained for compatibility and is labelled
legacy. Leave it disabled when the official Trakt service is active to avoid
duplicate scrobbles.

## TheIntroDB playback skipping

Open **Settings → Integrations → Install or configure TheIntroDB** to add its
optional playback service. It can show a skip button or auto-skip intros,
recaps, credits, and previews, but only when Kodi exposes a TMDb or IMDb ID;
episodes also need season and episode numbers. Its API key, skip behaviour,
submission feature, and usage reporting are controlled in TheIntroDB's own
settings. Upstream enables anonymous usage reporting by default; turn off
**Anonymous usage reporting** there if you do not want those analytics sent.

Trakt integration is opt-in and limited to playback progress. Supply credentials
for your own Trakt API application, complete device authorization, and then
enable scrobbling. The resulting OAuth token is stored in the Kodi profile and
must never be committed.

## Kodi library export

The default export directory is below the Find It Kodi profile. It must remain
outside the installed add-on directory because Kodi upgrades may replace the
installation. Add its generated `Movies` and `TV Shows` directories as Kodi
video sources if you want Kodi to scan them into the main library.

Automatic export settings control separate movie/show catalogue limits, an
episode cap, a storage ceiling, artwork caching, and scanning. The Library
Manager can report status, cancel safely, and prune only marked automatic
exports after a fully successful replacement run.
