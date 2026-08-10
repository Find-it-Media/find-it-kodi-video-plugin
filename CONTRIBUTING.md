# Contributing to Find It

Thank you for helping improve Find It. Keep changes focused, testable, and safe
for users whose manifest URLs may contain private credentials.

## Development workflow

1. Create a topic branch from `main`.
2. Make the smallest coherent change and add regression coverage.
3. Run `python3 -m unittest discover -s tests -v`.
4. Run `python3 tools/build_zip.py` and test the produced archive.
5. Open a pull request describing the user-visible effect and verification.

Kodi-independent modules must remain importable under ordinary Python. Keep
Kodi calls in the adapter and routing layers, and route all remote requests
through the shared transport abstraction.

## Test data and privacy

Fixtures must be synthetic. Never submit a real manifest URL, API key, OAuth
token, cookie, exported library, Kodi database, log containing private paths,
or a copy of `special://profile/addon_data/plugin.video.findit/`.

## Project scope

Find It resolves direct URLs and YouTube IDs returned by explicitly
acknowledged Stremio-compatible manifests. Torrent resolvers, piracy-specific
integrations, credential sharing, and mechanisms intended to bypass access
controls are outside the project scope.
