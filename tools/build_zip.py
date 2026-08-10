#!/usr/bin/env python3
"""Build a deterministic Kodi-installable Find It archive."""

import argparse
import os
import zipfile
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = "plugin.video.findit"
EXCLUDED_PARTS = {".git", ".github", ".venv", "__pycache__", ".pytest_cache", "build", "dist", "tools", "tests", "docs"}
EXCLUDED_NAMES = {"PLAN.md", "TASKS.md", ".gitignore"}


def validate() -> str:
    addon = ElementTree.parse(ROOT / "addon.xml").getroot()
    if addon.attrib.get("id") != PACKAGE_NAME:
        raise SystemExit("addon.xml ID does not match package name")
    version = addon.attrib.get("version", "")
    if not version:
        raise SystemExit("addon.xml has no version")
    ElementTree.parse(ROOT / "resources" / "settings.xml")
    for relative in ("addon.py", "resources/media/icon.png", "resources/media/fanart.jpg"):
        if not (ROOT / relative).is_file():
            raise SystemExit("Missing required package file: {}".format(relative))
    return version


def package_files():
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if not path.is_file() or any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        if path.name in EXCLUDED_NAMES or path.suffix in {".pyc", ".zip"}:
            continue
        yield path, relative


def build(output_dir: Path) -> Path:
    version = validate()
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "{}-{}.zip".format(PACKAGE_NAME, version)
    timestamp = (2026, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for source, relative in package_files():
            info = zipfile.ZipInfo(str(Path(PACKAGE_NAME) / relative), timestamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if os.access(source, os.X_OK) else 0o644) << 16
            archive.writestr(info, source.read_bytes())
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    print(build(args.output_dir))


if __name__ == "__main__":
    main()
