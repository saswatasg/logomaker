#!/usr/bin/env python3
"""Download the selected Commons SVGs (resumable, throttled, a few parallel connections) and write a candidates
file for clean.py. Files are verified against the sha1 reported by the Commons API.

  python3 -I tools/library/commons_download.py meta/commons-selected.jsonl --dest raw-commons \
      --out raw-commons/candidates.jsonl [--workers 3] [--rate 4]
"""
import argparse
import hashlib
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Throttle, http_get, read_jsonl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("selected")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--rate", type=float, default=4.0, help="max requests per second (all workers)")
    a = ap.parse_args()
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    rows = read_jsonl(a.selected)
    th = Throttle(1.0 / a.rate)
    lock = threading.Lock()
    stats = {"ok": 0, "skip": 0, "fail": 0}

    def fetch(r):
        name = (r.get("sha1") or hashlib.sha1(r["url"].encode()).hexdigest()) + ".svg"
        path = dest / name[:2] / name
        r["raw_path"] = str(path)
        if path.exists() and path.stat().st_size > 0:
            with lock:
                stats["skip"] += 1
            return r
        with lock:
            th.wait()
        try:
            data = http_get(r["url"], None, binary=True)
        except Exception as e:  # keep going; the row is marked failed
            data = None
            print("  fail %s: %s" % (r["title"], e), flush=True)
        if not data or (r.get("sha1") and hashlib.sha1(data).hexdigest() != r["sha1"]):
            with lock:
                stats["fail"] += 1
            r["raw_path"] = None
            return r
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        with lock:
            stats["ok"] += 1
            n = stats["ok"] + stats["skip"] + stats["fail"]
            if n % 500 == 0:
                print("  %d / %d  %s" % (n, len(rows), stats), flush=True)
        return r

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        done = list(pool.map(fetch, rows))
    good = [r for r in done if r.get("raw_path")]
    Path(a.out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in good), encoding="utf-8")
    print("DONE %s -> %d candidates in %s" % (stats, len(good), a.out), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
