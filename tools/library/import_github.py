#!/usr/bin/env python3
"""Read the three GitHub logo collections straight from their release archives (no extraction to disk) and write
the selected SVGs plus a candidates file for clean.py.

  python3 -I tools/library/import_github.py RAW_DIR --out STAGING_DIR

RAW_DIR holds simple-icons.tar.gz, gilbarbara-logos.tar.gz and devicon.tar.gz (codeload tarballs of the default
branches). Licence rules:
  * Simple Icons (CC0-1.0): icons that declare a different licence of their own are skipped.
  * gilbarbara/logos (CC0-1.0): all files.
  * devicon (MIT): the colour symbol ("original", else "plain") and the colour wordmark of each tool.
"""
import argparse
import json
import posixpath
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import slugify  # noqa: E402

MAX_BYTES = 400 * 1024


def members(tar):
    return {m.name: m for m in tar.getmembers() if m.isfile()}


def read(tar, m):
    if m.size > MAX_BYTES:
        return None
    return tar.extractfile(m).read()


def write_svg(staging, source, slug, data):
    path = staging / source / ("%s.svg" % slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def simple_icons(arc, staging):
    out = []
    with tarfile.open(arc, "r:gz") as t:
        mem = members(t)
        root = next(n for n in mem if n.endswith("/data/simple-icons.json")).rsplit("/data/", 1)[0]
        data = json.load(t.extractfile(mem[root + "/data/simple-icons.json"]))
        skipped = 0
        for icon in data:
            lic = icon.get("license")
            if lic and (lic.get("type") if isinstance(lic, dict) else str(lic)) != "CC0-1.0":
                skipped += 1
                continue
            slug = icon.get("slug") or simple_icons_slug(icon["title"])
            m = mem.get("%s/icons/%s.svg" % (root, slug))
            if not m:
                continue
            raw = read(t, m)
            if raw is None:
                continue
            path = write_svg(staging, "simple-icons", slug, raw)
            aka = []
            al = icon.get("aliases") or {}
            for k in ("aka", "dup", "loc"):
                v = al.get(k)
                if isinstance(v, list):
                    aka += [x if isinstance(x, str) else x.get("title", "") for x in v]
                elif isinstance(v, dict):
                    aka += [x if isinstance(x, str) else x.get("title", "") for x in v.values()]
            out.append({"source": "simple-icons", "name": icon["title"], "slug": slug, "raw_path": str(path),
                        "variant": "icon", "license": "CC0-1.0",
                        "source_url": "https://github.com/simple-icons/simple-icons/blob/develop/icons/%s.svg" % slug,
                        "brand_source": icon.get("source"), "guidelines": icon.get("guidelines"),
                        "brand_hex": "#" + icon["hex"] if icon.get("hex") else None,
                        "aliases": [a for a in aka if a], "tags": [], "note": "single-colour icon version"})
        print("simple-icons: %d kept, %d skipped (own licence)" % (len(out), skipped))
    return out


def simple_icons_slug(title):
    # Fallback for old data files without a slug field (mirrors Simple Icons' titleToSlug rules closely enough).
    replace = {"+": "plus", ".": "dot", "&": "and", "đ": "d", "ħ": "h", "ı": "i", "ĸ": "k", "ŀ": "l", "ł": "l",
               "ß": "ss", "ŧ": "t"}
    s = "".join(replace.get(c, c) for c in title.lower())
    import unicodedata
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if c.isalnum() and ord(c) < 128)


def gilbarbara(arc, staging):
    out = []
    with tarfile.open(arc, "r:gz") as t:
        mem = members(t)
        root = next(n for n in mem if n.endswith("/logos.json")).rsplit("/logos.json", 1)[0]
        data = json.load(t.extractfile(mem[root + "/logos.json"]))
        for entry in data:
            for fname in entry.get("files") or []:
                fname = posixpath.basename(fname)
                m = mem.get("%s/logos/%s" % (root, fname))
                if not m:
                    continue
                raw = read(t, m)
                if raw is None:
                    continue
                slug = fname[:-4]
                path = write_svg(staging, "gilbarbara-logos", slug, raw)
                variant = "icon" if slug.endswith("-icon") else ("wordmark" if "wordmark" in slug else "logo")
                out.append({"source": "gilbarbara-logos", "name": entry.get("name") or slug, "slug": slug,
                            "raw_path": str(path), "variant": variant, "license": "CC0-1.0",
                            "source_url": "https://github.com/gilbarbara/logos/blob/main/logos/%s" % fname,
                            "brand_url": entry.get("url"), "tags": list(entry.get("categories") or [])
                            + list(entry.get("tags") or []), "aliases": []})
        print("gilbarbara-logos: %d files" % len(out))
    return out


def devicon(arc, staging):
    out = []
    with tarfile.open(arc, "r:gz") as t:
        mem = members(t)
        root = next(n for n in mem if n.endswith("/devicon.json")).rsplit("/devicon.json", 1)[0]
        data = json.load(t.extractfile(mem[root + "/devicon.json"]))
        for entry in data:
            name = entry["name"]
            versions = (entry.get("versions") or {}).get("svg") or []
            picks = []
            symbol = next((v for v in ("original", "plain") if v in versions), None)
            if symbol:
                picks.append((symbol, "icon"))
            word = next((v for v in ("original-wordmark", "plain-wordmark") if v in versions), None)
            if word:
                picks.append((word, "wordmark"))
            for version, variant in picks:
                fname = "%s-%s.svg" % (name, version)
                m = mem.get("%s/icons/%s/%s" % (root, name, fname))
                if not m:
                    continue
                raw = read(t, m)
                if raw is None:
                    continue
                slug = "%s-%s" % (name, version)
                path = write_svg(staging, "devicon", slug, raw)
                out.append({"source": "devicon", "name": name, "slug": slug, "raw_path": str(path), "variant": variant,
                            "license": "MIT",
                            "source_url": "https://github.com/devicons/devicon/blob/master/icons/%s/%s" % (name, fname),
                            "brand_hex": entry.get("color"), "tags": list(entry.get("tags") or []),
                            "aliases": list(entry.get("altnames") or [])})
        print("devicon: %d files" % len(out))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("--out", required=True, help="staging folder for raw SVGs and candidates.jsonl")
    a = ap.parse_args()
    raw, staging = Path(a.raw_dir), Path(a.out)
    staging.mkdir(parents=True, exist_ok=True)
    rows = simple_icons(raw / "simple-icons.tar.gz", staging) + gilbarbara(raw / "gilbarbara-logos.tar.gz", staging) \
        + devicon(raw / "devicon.tar.gz", staging)
    for r in rows:
        r["industries"] = []
        r["countries"] = []
    out = staging / "candidates.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print("TOTAL %d -> %s" % (len(rows), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
