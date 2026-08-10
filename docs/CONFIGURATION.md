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
