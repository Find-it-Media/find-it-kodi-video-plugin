# Find It for Kodi

<p align="center">
  <img src="resources/media/icon.png" width="150" alt="Find It icon">
</p>

<p align="center">
  <strong>Your compatible catalogues. One calm, cinematic Kodi experience.</strong><br>
  Browse films, shows and anime from up to three Stremio-compatible manifests,
  then play only the sources you explicitly confirm you are authorised to use.
</p>

<p align="center">
  <a href="https://github.com/Find-it-Media/find-it-kodi-repository/releases/download/v1.1.1/repository.findit-1.1.1.zip"><strong>Install the Find It repository</strong></a>
  · <a href="https://github.com/Find-it-Media/find-it-kodi-video-plugin/releases/latest">Direct add-on ZIP</a>
  · <a href="docs/CONFIGURATION.md">Configuration</a>
  · <a href="SECURITY.md">Security</a>
  · <a href="https://github.com/Find-it-Media/find-it-kodi-video-plugin/issues">Get help</a>
</p>

![Find It home](docs/screenshots/find-it-home.png)

## Why Find It?

Find It turns the catalogues advertised by your manifests into a native Kodi
library experience. It does not hard-code a provider or force every source into
one capability model: navigation, filters, search, metadata and playback adapt
to what each configured manifest actually supports.

- Combine up to three manifests without losing source identity.
- Browse Movies, Shows, Anime, Discover, Lists, Genres and Providers.
- Search compatible catalogues concurrently with conservative deduplication.
- Use cinematic metadata, seasons, episodes, trailers, artwork and cast views.
- Resume locally and install Kodi's official Trakt scrobbler from a curated
  integrations hub; Find It's built-in scrobbler remains a legacy option.
- Install or configure IPTV Simple Client, TVTunes, and TheIntroDB from the
  same remote-safe integrations screen. TheIntroDB can skip intros, recaps,
  credits, and previews when playback exposes a TMDb or IMDb ID.
- Export persistent `.strm` and `.nfo` libraries with optional local artwork.
- Keep Popular and Trending libraries refreshed with safe, bounded automation.
- Continue browsing from cached data when a remote service is temporarily down.

The bundled navigation and genre artwork uses the same obsidian/crimson visual
system as the optional Find It skin.

## See it in action

| Search | Media wall |
| --- | --- |
| ![Branded search destinations](docs/screenshots/find-it-search.png) | ![Six-across media wall](docs/screenshots/find-it-wall.png) |

| Cinematic details |
| --- |
| ![Movie details and actions](docs/screenshots/find-it-details.png) |

## Install

### Recommended: Find It repository

Install the Find It repository ZIP once, then install **Find It** from that
repository. Kodi can subsequently discover new versions of both the video
add-on and optional skin.

**[Download the Find It Repository ZIP](https://github.com/Find-it-Media/find-it-kodi-repository/releases/download/v1.1.1/repository.findit-1.1.1.zip)**
· [View its source and verification details](https://github.com/Find-it-Media/find-it-kodi-repository)

### Direct ZIP

1. Download `plugin.video.findit-1.3.1.zip` from the
   [latest release](https://github.com/Find-it-Media/find-it-kodi-video-plugin/releases/latest).
2. In Kodi, open **Add-ons → Install from zip file**.
3. Select the downloaded ZIP.
4. Open **Find It → Settings** and add one to three complete URLs ending in
   `manifest.json`.

Find It and its companion skin are supported and release-tested on Kodi 21
(Omega) with Python 3. Older Kodi releases are not part of the supported
release matrix.

Optional background metadata enrichment can refresh a deliberately bounded set
of recent, saved, or recently cached titles. It is off by default, shares the
normal cache and timeout policy, and is configurable up to 100 titles per run.

## Playback and lawful access

Manifest metadata can be browsed without enabling playback. For each manifest
that offers streams, Find It requires a separate acknowledgement that you are
authorised to access what it provides. Unchecked manifests remain metadata-only.

Supported playback inputs include direct media URLs, YouTube identifiers,
remote subtitles and Stremio proxy request headers. Torrent hashes and ordinary
web pages are intentionally not passed to Kodi as playable files.

Find It cannot determine whether a third-party source is lawful. You are
responsible for the manifests and content sources you configure.

## First-run setup

1. Add your manifest URL under **Settings → Manifest sources**.
2. Add optional second and third manifests.
3. Enable the legal-access acknowledgement only for authorised stream sources.
4. Choose **Show stream list** or **Autoplay first sorted stream**.
5. Pick a sort order: manifest order, quality high/low, or name.

Account suffixes and repeated provider prefixes are kept out of display titles,
while internal source identity remains intact for reliable metadata and play.

## Smart discovery

Find It learns useful relationships while you browse—without uploading a
private viewing profile:

- **Smart Picks** highlights recommendations and catalogue intersections.
- **More Like This** ranks locally known titles by shared genres.
- **Cast** finds locally indexed titles with exact cast-name matches.
- **Appears In Lists** shows learned catalogue membership.
- **Favourites**, recent items and search history stay local to Kodi.

## Trakt progress

The recommended setup is **Find It → Integrations → Trakt**. This asks Kodi to
install the official `script.trakt` service from Kodi's own repository, then
opens its settings on later visits. Find It's small local resume record still
powers Continue Watching for plug-in streams.

The built-in Find It scrobbler described below is retained for compatibility,
is disabled by default, and should not be enabled alongside official Trakt.

The optional Trakt integration is deliberately narrow: it reports playback
progress for content started through Find It. It does not import or modify your
lists, ratings, collection, watchlist or historic plays.

See [configuration](docs/CONFIGURATION.md) for device-code setup and token
storage details.

## Kodi library export

Exported media is written below Kodi's add-on profile rather than the
replaceable installed add-on directory:

```text
special://profile/addon_data/plugin.video.findit/library/
├── Movies/<Title>/...strm, movie.nfo, poster.jpg, fanart.jpg
└── TV Shows/<Show>/tvshow.nfo, S01E01.strm, S01E01.nfo, ...
```

Add the generated Movies and TV Shows directories as Kodi video sources.
Manual exports are never pruned. Automatic pruning only touches folders bearing
a valid Find It ownership marker after a completely successful refresh.

## Privacy and security

- Manifest URLs, tokens and user data are never bundled in releases.
- Routine diagnostics redact URL secrets, sensitive headers and cookies.
- OAuth tokens live in protected Kodi profile storage.
- Raw upstream JSON is exposed only through explicit advanced diagnostics.
- The public test suite uses synthetic hosts and fake credentials.

Read [SECURITY.md](SECURITY.md) before reporting a sensitive issue.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 tools/build_zip.py
unzip -t dist/plugin.video.findit-1.3.0.zip
```

The project keeps parsing, models, cache policy, search and URL construction
independent from Kodi APIs. See [architecture](docs/ARCHITECTURE.md),
[development](docs/DEVELOPMENT.md), [release guidance](docs/RELEASING.md) and
the [changelog](CHANGELOG.md).

## License

Find It is released under the [MIT License](LICENSE). It is an independent
community project and is not affiliated with or endorsed by Kodi, the Kodi
Foundation, Stremio or Trakt.
