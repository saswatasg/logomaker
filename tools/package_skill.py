#!/usr/bin/env python3
"""Zip the skill for Claude.ai / Claude Desktop upload (Settings → Capabilities → Skills).

  python3 tools/package_skill.py
    → dist/noun-to-mark.zip       everything, including the logo library's SVG files
    → dist/noun-to-mark-lite.zip  without the library SVGs (search, summaries and look-alike scores still work;
                                  sheets can't show the reference logos) — for uploads with a size limit
"""
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "noun-to-mark"
SKIP = {"__pycache__", ".DS_Store"}


def build(out, lite):
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(SKILL.rglob("*")):
            rel = path.relative_to(SKILL)
            if not path.is_file() or set(path.parts) & SKIP or path.suffix == ".pyc":
                continue
            if lite and rel.parts[:3] == ("assets", "library", "svg"):
                continue
            z.write(path, Path("noun-to-mark") / rel)
            count += 1
    print("%s  (%d files, %.1f MB)" % (out, count, out.stat().st_size / 1e6))


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    build(dist / "noun-to-mark.zip", lite=False)
    build(dist / "noun-to-mark-lite.zip", lite=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
