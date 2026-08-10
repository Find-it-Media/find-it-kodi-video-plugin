# Releasing Find It

## Release checklist

1. Update the version in `addon.xml` and add a dated `CHANGELOG.md` entry.
2. Run the complete unit suite.
3. Build the deterministic archive with `python3 tools/build_zip.py`.
4. Validate it with `unzip -t dist/plugin.video.findit-<version>.zip`.
5. Inspect the archive: it must have one `plugin.video.findit/` root and contain
   no tests, tools, plans, Git metadata, databases, settings data, or tokens.
6. Install that exact archive in a supported Kodi runtime and smoke-test root
   browsing, metadata, seasons, playback resolution, and settings migration.
7. Tag the public source commit as `v<version>` and attach the archive plus its
   SHA-256 checksum to the GitHub release.

Create release archives from this public checkout so the downloadable artifact
proves the published source is complete. Maintainers sync reviewed changes from
the private development repository before beginning this checklist.
