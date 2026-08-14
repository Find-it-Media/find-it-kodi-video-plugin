#!/usr/bin/env python3
"""Create or verify the functional public-export content manifest."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "PUBLIC_EXPORT_SHA256SUMS"
ROOT_FILES = ("addon.py", "addon.xml", "service.py")
ROOT_DIRS = ("resources", "tests", "tools")
IGNORED_PARTS = {"__pycache__", "dist"}
IGNORED_SUFFIXES = {".pyc", ".zip"}


def exported_files() -> list[Path]:
    paths = [ROOT / name for name in ROOT_FILES]
    for directory in ROOT_DIRS:
        paths.extend(path for path in (ROOT / directory).rglob("*") if path.is_file())
    return sorted(
        path
        for path in paths
        if not any(part in IGNORED_PARTS for part in path.relative_to(ROOT).parts)
        and path.suffix not in IGNORED_SUFFIXES
    )


def render() -> str:
    lines = []
    for path in exported_files():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(ROOT).as_posix()}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    expected = render()
    if args.write:
        MANIFEST.write_text(expected, encoding="utf-8")
        return
    if not MANIFEST.exists() or MANIFEST.read_text(encoding="utf-8") != expected:
        raise SystemExit("public export manifest is stale; run tools/check_public_export.py --write")


if __name__ == "__main__":
    main()
