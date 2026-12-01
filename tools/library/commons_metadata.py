#!/usr/bin/env python3
"""Fetch metadata for Commons logo files: download URL, size, sha1, visible categories, and how many Wikipedia
articles use the file (a strong signal that it's the brand's real, current logo). Resumable.

  python3 -I tools/library/commons_metadata.py meta/titles.txt --out meta/commons-meta.jsonl
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Throttle, append_jsonl, commons_api, read_jsonl  # noqa: E402


def fetch_batch(titles, th, usage=False):
    pages = {}
    params = {"action": "query", "titles": "|".join(titles), "prop": "imageinfo|categories",
              "iiprop": "size|url|sha1|mime", "clshow": "!hidden", "cllimit": "max"}
    if usage:  # Wikipedia usage is the expensive part of the query; Commons throttles it hard
        params.update(prop="imageinfo|categories|globalusage", gulimit="max", gunamespace="0")
    cont = {}
    while True:
        d = commons_api(dict(params, **cont), th)
        for p in d.get("query", {}).get("pages", []):
            row = pages.setdefault(p["title"], {"title": p["title"], "cats": [], "uses": 0, "wikis": set()})
            if p.get("missing"):
                row["missing"] = True
                continue
            ii = (p.get("imageinfo") or [None])[0]
            if ii:
                row.update({"url": ii.get("url"), "size": ii.get("size"), "w": ii.get("width"), "h": ii.get("height"),
                            "sha1": ii.get("sha1"), "mime": ii.get("mime"), "page": ii.get("descriptionurl")})
            for c in p.get("categories", []) or []:
                name = c["title"].split(":", 1)[1]
                if name not in row["cats"]:
                    row["cats"].append(name)
            for g in p.get("globalusage", []) or []:
                row["uses"] += 1
                row["wikis"].add(g.get("wiki"))
        if "continue" in d:
            cont = d["continue"]
        else:
            break
    out = []
    for row in pages.values():
        row["wikis"] = len(row["wikis"])
        if not usage:
            row["uses"] = row["wikis"] = None  # unknown, not zero
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("titles")
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--with-usage", action="store_true", help="also count Wikipedia usage (slow, heavily throttled)")
    a = ap.parse_args()
    titles = [t for t in Path(a.titles).read_text(encoding="utf-8").splitlines() if t.strip()]
    done = {r["title"] for r in read_jsonl(a.out)}
    todo = [t for t in titles if t not in done]
    print("titles %d, already done %d, to fetch %d" % (len(titles), len(done), len(todo)), flush=True)
    th = Throttle(1.5)
    for i in range(0, len(todo), a.batch):
        rows = fetch_batch(todo[i:i + a.batch], th, a.with_usage)
        append_jsonl(a.out, rows)
        if (i // a.batch) % 20 == 0:
            print("  %d / %d" % (i + len(rows), len(todo)), flush=True)
    print("DONE metadata -> %s" % a.out, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
