# Development

## Requirements

- Python 3 compatible with the selected Kodi runtime.
- Kodi 21 (Omega), the supported and release-tested compatibility target.
- Standard-library SQLite and HTTP unless a small Kodi-compatible dependency is
  proven necessary.

No runtime dependency should be added without documenting why the standard
library or an existing abstraction is insufficient.

## Local workflow

Create an isolated environment and run the Kodi-independent suite:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m unittest discover -s tests
```

Pure business logic should be testable without Kodi installed. Introduce narrow
Kodi adapters and test doubles rather than mocking Kodi throughout every test.

## Implementation status

The metadata-first V1 and optional playback, Trakt-progress, and Kodi-library
features are implemented. Use the changelog and open GitHub issues for current
release scope and planned work.

## Code conventions

- Prefer dataclasses and clear functions over deep inheritance.
- Use type hints on public interfaces.
- Keep parsing tolerant but validate structurally essential fields.
- Preserve raw upstream objects on normalised models for diagnostics.
- Keep user-facing text in Kodi localisation resources.
- Keep stable route names and URL-encode all route/resource values.
- Preserve upstream ordering unless a documented virtual view defines sorting.
- Do not log complete payloads or unredacted endpoints in normal modes.

## Tests and fixtures

Fixtures live under `tests/fixtures` and must be synthetic. Never paste a real
private manifest URL or token. Test names should express the behavior and the
failure boundary, especially for malformed individual items and partial remote
failure.

Before submitting a change, run the full unit suite. Parser, URL builder,
security, cache, dedupe, and membership changes require focused regression
tests in the same change.

## Packaging

Kodi zips contain `plugin.video.findit/` as their top-level directory, with
`addon.xml` directly inside it. Run `python3 tools/build_zip.py`; the builder:

1. exclude development files, caches, and real configuration;
2. include all referenced localisation and artwork assets;
3. validate XML before producing the archive; and
4. install-test the exact produced zip rather than only the source checkout.

## Security review checklist

- No real tokens or private endpoints in tracked files.
- URL path secrets and sensitive query values are redacted.
- Authorization, cookies, and custom authentication headers are redacted.
- Raw diagnostic disclosure requires an explicit user action.
- SQLite does not become an unplanned credential store.
