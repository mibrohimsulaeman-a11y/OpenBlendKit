#!/usr/bin/env python3
"""Package OpenBlendKit as a Blender add-on zip.

The zip keeps the importable add-on package at the archive root and includes the
project license/readme for distribution hygiene.
"""

from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "openblendkit"
DIST = ROOT / "dist"
INCLUDE_ROOT_FILES = ("LICENSE", "README.md")


def main() -> None:
    DIST.mkdir(exist_ok=True)
    target = DIST / "openblendkit-addon.zip"
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in sorted(PACKAGE.rglob("*.py")):
            archive.write(path, path.relative_to(ROOT))
        for filename in INCLUDE_ROOT_FILES:
            path = ROOT / filename
            if path.exists():
                archive.write(path, path.name)
    print(target)


if __name__ == "__main__":
    main()
