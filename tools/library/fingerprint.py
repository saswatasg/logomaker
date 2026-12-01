#!/usr/bin/env python3
"""Render every cleaned logo (in batches, one headless-Chrome screenshot per 196 logos) and compute its features:
shape fingerprint, ink bounding-box aspect, ink coverage and main colours. Logos that render blank are flagged.
Resumable.

  python3 -I tools/library/fingerprint.py meta/cleaned.jsonl [more.jsonl] --lib LIBRARY_DIR --out meta/features.jsonl
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "skills" / "noun-to-mark" / "scripts"))
import svgkit  # noqa: E402
import render  # noqa: E402
from library import features  # noqa: E402
from common import append_jsonl, read_jsonl  # noqa: E402

CELL, COLS = 96, 14


def batch_page(paths):
    cells = "".join('<div><img src="%s"></div>' % p.resolve().as_uri() for p in paths)
    return ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}'
            'body{display:grid;grid-template-columns:repeat(%d,%dpx);grid-auto-rows:%dpx}'
            'div{width:%dpx;height:%dpx;overflow:hidden}img{width:100%%;height:100%%;object-fit:contain;display:block}'
            '</style></head><body>%s</body></html>' % (COLS, CELL, CELL, CELL, CELL, cells))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cleaned", nargs="+")
    ap.add_argument("--lib", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lib = Path(a.lib)
    rows = [r for c in a.cleaned for r in read_jsonl(c) if r.get("status") == "ok"]
    done = {r["id"] for r in read_jsonl(a.out)}
    todo = [r for r in rows if r["id"] not in done]
    print("to render: %d (done %d)" % (len(todo), len(done)), flush=True)
    per = COLS * COLS
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i in range(0, len(todo), per):
            chunk = todo[i:i + per]
            page, shot = tmp / "batch.html", tmp / "batch.png"
            page.write_text(batch_page([lib / r["file"] for r in chunk]), encoding="utf-8")
            rows_needed = -(-len(chunk) // COLS)
            if shot.exists():
                shot.unlink()
            if not render.render_html(page, shot, COLS * CELL, rows_needed * CELL, wait_ms=6000):
                raise SystemExit("Chrome screenshot failed at batch %d" % (i // per))
            _, _, px = svgkit.png_read(shot)
            out = []
            for j, r in enumerate(chunk):
                y, x = divmod(j, COLS)
                f = features(px, x * CELL, y * CELL, CELL, CELL)
                out.append(dict({"id": r["id"], "blank": f is None}, **(f or {})))
            append_jsonl(a.out, out)
            print("  %d / %d" % (i + len(chunk), len(todo)), flush=True)
    print("DONE -> %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
