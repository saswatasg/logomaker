#!/usr/bin/env python3
"""Assemble the final library inside the skill: SVG files, catalog.jsonl, fingerprints.tsv, stats.json.

  python3 -I tools/library/build_catalog.py --cleaned meta/cleaned-*.jsonl --features meta/features.jsonl \
      --staging LIBRARY_STAGING --dest skills/noun-to-mark/assets/library

Steps: drop logos that rendered blank; drop exact shape duplicates and same-brand near-duplicates (keeping the
richer file); give developer collections the "tech" industry; let logos without an industry borrow it from a
Commons logo of the same brand; name the colours; write everything sorted by id.
"""
import argparse
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "skills" / "noun-to-mark" / "scripts"))
from common import read_jsonl  # noqa: E402
from library import colour_name, fp_bytes, similarity  # noqa: E402

PRIORITY = {"gilbarbara-logos": 0, "wikimedia-commons": 1, "devicon": 2, "simple-icons": 3}
FIELDS = ["id", "name", "aliases", "source", "license", "variant", "shape", "aspect", "colours", "colour_names",
          "mono", "gradients", "ink", "industries", "countries", "uses", "bytes", "complexity", "file", "source_url",
          "brand_url", "brand_hex", "tags"]


def norm(name):
    n = re.sub(r"\b(logo|icon|wordmark|original|plain|inc|ltd|llc|gmbh|sa|ag|plc|corp|corporation|company|co)\b",
               " ", name.lower())
    return re.sub(r"[^a-z0-9]+", "", n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cleaned", nargs="+", required=True)
    ap.add_argument("--features", required=True)
    ap.add_argument("--staging", required=True, help="library folder written by clean.py")
    ap.add_argument("--dest", required=True)
    a = ap.parse_args()
    feats = {f["id"]: f for f in read_jsonl(a.features)}
    rows = []
    blank = missing = 0
    for c in a.cleaned:
        for r in read_jsonl(c):
            if r.get("status") != "ok":
                continue
            f = feats.get(r["id"])
            if not f:
                missing += 1
                continue
            if f.get("blank"):
                blank += 1
                continue
            r.update(fp=f["fp"], aspect=f["aspect"], ink=f["ink"], colours=f["colours"], shape=f["shape"])
            rows.append(r)
    print("rendered ok: %d (blank %d, not rendered %d)" % (len(rows), blank, missing))

    # 1. exact shape duplicates (same fingerprint and same colours) -> keep the higher-priority source
    rows.sort(key=lambda r: (PRIORITY[r["source"]], -(r.get("uses") or 0), r["id"]))
    seen, kept = set(), []
    for r in rows:
        key = (r["fp"], tuple(r["colours"][:2]))
        if key in seen:
            continue
        seen.add(key)
        kept.append(r)
    print("after exact-duplicate removal: %d" % len(kept))

    # 2. same brand, near-identical shape and same variant -> keep one
    groups = defaultdict(list)
    for r in kept:
        groups[norm(r["name"])].append(r)
    final = []
    for key, items in groups.items():
        chosen = []
        for r in items:
            fb = fp_bytes(r["fp"])
            if any(c["variant"] == r["variant"] and similarity(fb, fp_bytes(c["fp"])) >= 0.97 for c in chosen):
                continue
            chosen.append(r)
        final += chosen
    print("after near-duplicate removal: %d" % len(final))

    # 3. industries
    by_brand = defaultdict(lambda: (set(), set()))
    for r in final:
        if r["source"] == "wikimedia-commons" and r.get("industries"):
            inds, ctry = by_brand[norm(r["name"])]
            inds.update(r["industries"])
            ctry.update(r.get("countries") or [])
    borrowed = 0
    for r in final:
        r.setdefault("industries", [])
        r.setdefault("countries", [])
        if r["source"] in ("devicon", "gilbarbara-logos") and "tech" not in r["industries"]:
            r["industries"] = ["tech"] + r["industries"]
        if r["source"] != "wikimedia-commons":
            inds, ctry = by_brand.get(norm(r["name"]), (set(), set()))
            if inds:
                r["industries"] = sorted(set(r["industries"]) | inds)
                r["countries"] = sorted(set(r["countries"]) | ctry)
                borrowed += 1
    print("industries borrowed from Commons by brand name: %d" % borrowed)

    # 4. write
    dest = Path(a.dest)
    if (dest / "svg").exists():
        shutil.rmtree(dest / "svg")
    dest.mkdir(parents=True, exist_ok=True)
    final.sort(key=lambda r: r["id"])
    with (dest / "catalog.jsonl").open("w", encoding="utf-8") as cat, \
            (dest / "fingerprints.tsv").open("w", encoding="utf-8") as fps:
        for r in final:
            names = [colour_name(c) for c in r["colours"]]
            r["colour_names"] = sorted(set(names), key=names.index)
            r["mono"] = len([n for n in r["colour_names"] if n != "white"]) <= 1
            r["complexity"] = r.get("numbers")
            r["aliases"] = r.get("aliases") or []
            r["tags"] = (r.get("tags") or [])[:8]
            row = {k: r.get(k) for k in FIELDS if r.get(k) not in (None, [], "")}
            cat.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
            fps.write("%s\t%s\n" % (r["id"], r["fp"]))
            target = dest / r["file"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(a.staging) / r["file"], target)
    stats = {
        "built": date.today().isoformat(), "total": len(final),
        "by_source": dict(Counter(r["source"] for r in final).most_common()),
        "by_shape": dict(Counter(r["shape"] for r in final).most_common()),
        "by_industry": dict(Counter(i for r in final for i in r["industries"]).most_common()),
        "without_industry": sum(1 for r in final if not r["industries"]),
        "countries": len({c for r in final for c in r["countries"]}),
        "by_colour": dict(Counter(c for r in final for c in r["colour_names"]).most_common()),
        "bytes": sum(r.get("bytes") or 0 for r in final),
    }
    (dest / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
