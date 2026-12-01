#!/usr/bin/env python3
"""List every public-domain, trademarked SVG logo on Wikimedia Commons.

Query: files with mime image/svg+xml that carry both {{PD-textlogo}} (public domain: below the threshold of
originality) and {{Trademarked}} (a real brand's logo). Search results cap at 10,000 per query, so the query is
partitioned by file-size bands, split recursively until each part fits.

  python3 -I tools/library/commons_enumerate.py --out meta/titles.txt
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Throttle, commons_api  # noqa: E402

BASE = "filemime:image/svg+xml hastemplate:PD-textlogo hastemplate:Trademarked"
CAP = 9900


def total(query, th):
    d = commons_api({"action": "query", "list": "search", "srsearch": query, "srnamespace": 6, "srlimit": 1,
                     "srinfo": "totalhits", "srprop": ""}, th)
    return d["query"]["searchinfo"]["totalhits"]


def fetch_all(query, th):
    titles, offset = [], 0
    while True:
        d = commons_api({"action": "query", "list": "search", "srsearch": query, "srnamespace": 6, "srlimit": 500,
                         "sroffset": offset, "srprop": ""}, th)
        batch = [r["title"] for r in d["query"]["search"]]
        titles += batch
        nxt = d.get("continue", {}).get("sroffset")
        if not batch or nxt is None or nxt >= 10000:
            return titles
        offset = nxt


def parts(lo, hi, th, extra=""):
    q = "%s filesize:%d,%d%s" % (BASE, lo, hi, extra)
    n = total(q, th)
    print("  %-70s %6d" % (q[len(BASE) + 1:], n), flush=True)
    if n <= CAP:
        return [(q, n)]
    if hi - lo > 1:  # size ranges are continuous, so neighbouring parts share their boundary
        mid = (lo + hi) // 2
        return parts(lo, mid, th, extra) + parts(mid, hi, th, extra)
    if not extra:
        return parts(lo, hi, th, " intitle:logo") + parts(lo, hi, th, " -intitle:logo")
    print("  warning: still over the cap, results truncated", flush=True)
    return [(q, n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-kb", type=int, default=400, help="skip files larger than this (likely auto-traced)")
    a = ap.parse_args()
    th = Throttle(1.2)
    edges = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30, 50, 100, a.max_kb]
    bands = list(zip(edges[:-1], edges[1:]))
    queries = []
    for lo, hi in bands:
        queries += parts(lo, hi, th)
    seen = []
    have = set()
    for q, n in queries:
        got = fetch_all(q, th)
        print("fetched %5d / %5d  %s" % (len(got), n, q[len(BASE) + 1:]), flush=True)
        for t in got:
            if t not in have:
                have.add(t)
                seen.append(t)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(seen) + "\n", encoding="utf-8")
    print("TOTAL unique titles: %d -> %s" % (len(seen), a.out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
