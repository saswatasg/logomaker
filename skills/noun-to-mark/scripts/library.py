#!/usr/bin/env python3
"""Search the reference library of real-world logos, see a category's conventions, and check new marks for
look-alikes. The library is for studying and avoiding — never for copying or tracing.

  library.py stats
  library.py search --industry "food & drink" --color red --shape square --limit 40 --sheet refs.svg --png
  library.py search --name "coffee|roast" --format paths
  library.py summary --industry finance [--country germany] [--sheet finance.svg --png]
  library.py similar 04-round-1/mark-*.svg --top 8 --sheet lookalikes.svg --png
  library.py show wc-deutsche-bank-logo
  library.py industries

Filters: --name (regex on name/aliases), --industry, --country, --color (red, orange, yellow, green, teal, blue,
purple, pink, brown, black, grey, white), --shape (square, wide, tall), --source, --variant (icon, wordmark, logo),
--mono, --min-uses (Wikipedia usage), --random (sample instead of ranking).
`similar` renders each mark, compares its shape fingerprint with every logo in the library (also mirrored), and
lists the closest. A high score means "look at these side by side", not "this is a copy".
"""
import argparse
import colorsys
import json
import os
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402

LIB = Path(os.environ.get("NOUN_TO_MARK_LIBRARY") or Path(__file__).resolve().parent.parent / "assets" / "library")
FP = 16  # fingerprint grid
_NIBBLE = bytes.maketrans(b"0123456789abcdef", bytes(range(16)))
COLOURS = ["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink", "brown", "black", "grey", "white"]


# ---------------------------------------------------------------- features (shared with the library builder)

def colour_name(hexval):
    r, g, b = (c / 255.0 for c in svgkit.hex_to_rgb(hexval))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    h *= 360
    if v < 0.18:
        return "black"
    if s < 0.16:
        return "white" if v > 0.9 else ("black" if v < 0.3 else "grey")
    if s < 0.3 and v < 0.55:
        return "grey"
    if 15 <= h < 45 and v < 0.6:
        return "brown"
    if h < 15 or h >= 345:
        return "red"
    if h < 42:
        return "orange"
    if h < 68:
        return "yellow"
    if h < 165:
        return "green"
    if h < 195:
        return "teal"
    if h < 255:
        return "blue"
    if h < 290:
        return "purple"
    return "pink"


def features(rows, x0, y0, w, h):
    """Features of one rendered logo inside an RGBA image region (rows from svgkit.png_read).

    Ink is measured against white (so white details inside coloured shapes count as holes). Returns None if blank.
    """
    ink = []
    xs, ys = [], []
    bins = {}
    for y in range(y0, y0 + h):
        row = rows[y]
        line = []
        for x in range(x0, x0 + w):
            k = x * 4
            a = row[k + 3]
            if a == 0:
                line.append(0)
                continue
            r, g, b = row[k], row[k + 1], row[k + 2]
            cr = (r * a + 255 * (255 - a)) // 255
            cg = (g * a + 255 * (255 - a)) // 255
            cb = (b * a + 255 * (255 - a)) // 255
            val = 255 - min(cr, cg, cb)
            line.append(val)
            if a > 200:
                key = (r >> 5, g >> 5, b >> 5)
                acc = bins.get(key)
                if acc is None:
                    bins[key] = [r, g, b, 1]
                else:
                    acc[0] += r
                    acc[1] += g
                    acc[2] += b
                    acc[3] += 1
            if val > 40:
                xs.append(x - x0)
                ys.append(y - y0)
        ink.append(line)
    # colours from opaque pixels (white included: it's part of many logos)
    total = sum(v[3] for v in bins.values())
    colours = []
    if total:
        for acc in sorted(bins.values(), key=lambda v: -v[3]):
            if acc[3] / float(total) < 0.06 or len(colours) >= 4:
                break
            n = acc[3]
            colours.append("#%02X%02X%02X" % (acc[0] // n, acc[1] // n, acc[2] // n))
    if len(xs) < 6:
        return None
    bx0, bx1, by0, by1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    bw, bh = bx1 - bx0, by1 - by0
    side = max(bw, bh)
    ox, oy = bx0 - (side - bw) / 2.0, by0 - (side - bh) / 2.0
    n2 = FP * 2
    cell = side / float(n2)
    fine = []  # 32 x 32 ink averages over the square-padded bounding box
    for gy in range(n2):
        frow = []
        for gx in range(n2):
            sx0, sy0 = ox + gx * cell, oy + gy * cell
            tot = cnt = 0
            yy0, yy1 = int(sy0), max(int(sy0) + 1, int(sy0 + cell))
            xx0, xx1 = int(sx0), max(int(sx0) + 1, int(sx0 + cell))
            for yy in range(yy0, yy1):
                if 0 <= yy < h:
                    line = ink[yy]
                    for xx in range(xx0, xx1):
                        if 0 <= xx < w:
                            tot += line[xx]
                        cnt += 1
                else:
                    cnt += xx1 - xx0
            frow.append(tot / float(max(cnt, 1)))
        fine.append(frow)
    ink16, edge16 = [], []
    for y in range(FP):
        for x in range(FP):
            ys2, xs2 = 2 * y, 2 * x
            avg = (fine[ys2][xs2] + fine[ys2][xs2 + 1] + fine[ys2 + 1][xs2] + fine[ys2 + 1][xs2 + 1]) / 4.0
            ink16.append(min(15, int(avg) // 16))
            e = 0.0
            for yy in (ys2, ys2 + 1):
                for xx in (xs2, xs2 + 1):
                    v = fine[yy][xx]
                    right = fine[yy][xx + 1] if xx + 1 < n2 else 0.0
                    down = fine[yy + 1][xx] if yy + 1 < n2 else 0.0
                    e += abs(v - right) + abs(v - down)
            edge16.append(min(15, int(e / 68.0)))
    ink_ratio = sum(1 for line in ink for v in line if v > 40) / float(w * h)
    aspect = bw / float(bh)
    return {"fp": "".join("%x" % v for v in ink16 + edge16), "aspect": round(aspect, 3), "ink": round(ink_ratio, 4),
            "colours": colours, "shape": "wide" if aspect >= 1.8 else ("tall" if aspect <= 0.6 else "square")}


def fp_bytes(fp):
    return fp.encode("ascii").translate(_NIBBLE)


def mirror(fpb):
    """Mirror both halves (ink map and edge map) left-right."""
    out = bytearray()
    for half in range(len(fpb) // (FP * FP)):
        base = half * FP * FP
        for y in range(FP):
            out += bytes(reversed(fpb[base + y * FP:base + (y + 1) * FP]))
    return bytes(out)


def _bray_curtis(a, b):
    num = sum(abs(x - y) for x, y in zip(a, b))
    den = sum(a) + sum(b)
    return 1.0 - num / float(den) if den else 1.0


def similarity(a, b):
    """0..1 shape similarity: 35% filled-area map, 65% edge map (inner details), ignoring shared empty space."""
    n = FP * FP
    if len(a) < 2 * n or len(b) < 2 * n:
        return _bray_curtis(a[:n], b[:n])
    return 0.35 * _bray_curtis(a[:n], b[:n]) + 0.65 * _bray_curtis(a[n:], b[n:])


# ---------------------------------------------------------------- catalog

def load(lib=LIB):
    path = lib / "catalog.jsonl"
    if not path.exists():
        raise SystemExit("library not found: %s (see the skill README for the library download)" % path)
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_fingerprints(lib=LIB):
    fps = {}
    with (lib / "fingerprints.tsv").open(encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) == 2:
                fps[parts[0]] = parts[1]
    return fps


def matches(row, a):
    if a.industry and not any(a.industry.lower() in i for i in row.get("industries", [])):
        return False
    if a.country and not any(a.country.lower() in c for c in row.get("countries", [])):
        return False
    if a.color and a.color.lower() not in row.get("colour_names", []):
        return False
    if a.shape and row.get("shape") != a.shape:
        return False
    if a.source and row.get("source") != a.source:
        return False
    if a.variant and row.get("variant") != a.variant:
        return False
    if a.mono and not row.get("mono"):
        return False
    if a.min_uses and (row.get("uses") or 0) < a.min_uses:
        return False
    if a.name:
        hay = " ".join([row.get("name", "")] + row.get("aliases", []))
        if not re.search(a.name, hay, re.I):
            return False
    return True


def select(rows, a):
    found = [r for r in rows if matches(r, a)]
    if getattr(a, "random", False):
        random.Random(a.seed).shuffle(found)
    else:
        found.sort(key=lambda r: (-(r.get("uses") or 0), r.get("name", "").lower()))
    return found


def make_sheet(paths, labels, out, title, png, cols=None):
    import sheet
    pairs = [(p, l) for p, l in zip(paths, labels) if Path(p).exists()]
    if len(pairs) < len(paths):
        print("note: %d logo file(s) missing (lite install?) and left off the sheet" % (len(paths) - len(pairs)))
    if not pairs:
        return
    paths, labels = [p for p, _ in pairs], [l for _, l in pairs]
    svg, width, _ = sheet.build(paths, cols=cols, cell=180, title=title, labels=labels)
    out = svgkit.write(out, svg)
    print("sheet: %s" % out)
    if png:
        import render
        p = out.with_suffix(".png")
        used = render.render_svg(out, p, size=width)
        print("sheet: %s (%s)" % (p, used) if used else "PNG not rendered (no renderer)")


def show_rows(rows, fmt, lib):
    if fmt == "paths":
        for r in rows:
            print(lib / r["file"])
    elif fmt == "json":
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
    else:
        for r in rows:
            print("%-42s %-30s %-7s %-22s %s" % (r["id"][:42], r.get("name", "")[:30], r.get("shape", ""),
                                               ",".join(r.get("colour_names", []))[:22],
                                               ", ".join(r.get("industries", []))[:40]))


# ---------------------------------------------------------------- commands

def cmd_stats(a):
    rows = load()
    print("logos: %d" % len(rows))
    for key in ("source", "shape", "variant"):
        print("\nby %s:" % key)
        for k, v in Counter(r.get(key) for r in rows).most_common():
            print("  %-22s %6d" % (k, v))
    print("\nby industry (a logo can have several):")
    for k, v in Counter(i for r in rows for i in r.get("industries", [])).most_common():
        print("  %-28s %6d" % (k, v))
    print("  %-28s %6d" % ("(no industry)", sum(1 for r in rows if not r.get("industries"))))
    print("\ncountries: %d distinct" % len({c for r in rows for c in r.get("countries", [])}))


def cmd_industries(a):
    rows = load()
    for k, v in Counter(i for r in rows for i in r.get("industries", [])).most_common():
        print("%-28s %6d" % (k, v))


def cmd_search(a):
    rows = select(load(), a)
    print("%d match(es)" % len(rows), file=sys.stderr)
    rows = rows[:a.limit]
    show_rows(rows, a.format, LIB)
    if a.sheet:
        make_sheet([LIB / r["file"] for r in rows], [r.get("name", "")[:22] for r in rows], a.sheet,
                   "Library: %d logos" % len(rows), a.png)


def cmd_summary(a):
    rows = select(load(), a)
    n = len(rows)
    if not n:
        raise SystemExit("no logos match")
    print("%d logos match.\n" % n)
    print("Colours (share of logos using each):")
    cc = Counter(c for r in rows for c in set(r.get("colour_names", [])) if c != "white")
    for k, v in cc.most_common():
        print("  %-8s %5.1f%%  %s" % (k, 100.0 * v / n, "#" * int(40.0 * v / n)))
    mono = sum(1 for r in rows if r.get("mono"))
    print("\nOne colour: %.0f%% · gradients: %.0f%%" % (100.0 * mono / n,
                                                       100.0 * sum(1 for r in rows if r.get("gradients")) / n))
    print("Shapes: " + ", ".join("%s %.0f%%" % (k, 100.0 * v / n)
                                 for k, v in Counter(r.get("shape") for r in rows).most_common()))
    words = Counter(w for r in rows for w in re.findall(r"[a-z]{4,}", r.get("name", "").lower())
                    if w not in ("logo", "the", "and", "group", "company", "club", "official"))
    if words:
        print("Frequent name words: " + ", ".join("%s (%d)" % kv for kv in words.most_common(15)))
    print("\nWhat this means for a new mark: the most common colours and shapes above are the category's "
          "conventions. Use them on purpose, or depart from them to stand out. Look at the sample sheet for "
          "recurring symbols (the clichés).")
    if a.sheet:
        sample = list(rows)
        random.Random(a.seed).shuffle(sample)
        sample = sample[:a.limit]
        make_sheet([LIB / r["file"] for r in sample], [r.get("name", "")[:22] for r in sample], a.sheet,
                   "Category sample: %d of %d" % (len(sample), n), a.png)


def mark_fingerprint(path):
    import render
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "m.png"
        if not render.render_svg(path, png, size=128):
            raise SystemExit("could not render %s (render.py --which)" % path)
        w, h, rows = svgkit.png_read(png)
        f = features(rows, 0, 0, w, h)
    if not f:
        raise SystemExit("%s renders blank" % path)
    return f


def cmd_similar(a):
    rows = select(load(), a)
    fps = load_fingerprints()
    pool = [(r, fp_bytes(fps[r["id"]])) for r in rows if r["id"] in fps]
    exit_code = 0
    for path in a.marks:
        f = mark_fingerprint(path)
        q = fp_bytes(f["fp"])
        qm = mirror(q)
        scored = []
        for r, b in pool:
            s = max(similarity(q, b), similarity(qm, b))
            if abs((r.get("aspect") or 1) - f["aspect"]) > 0.6 * max(f["aspect"], 1):
                s -= 0.05  # very different proportions: unlikely confusion
            scored.append((s, r))
        scored.sort(key=lambda t: -t[0])
        top = scored[:a.top]
        flag = top and top[0][0] >= a.threshold
        print("\n%s%s" % (path, "  ← CHECK CLOSELY" if flag else ""))
        for s, r in top:
            print("  %5.1f%%  %-40s %s" % (100 * s, r["id"][:40], r.get("name", "")))
        if flag:
            exit_code = 2
        if a.sheet:
            out = Path(a.sheet)
            if len(a.marks) > 1:
                out = out.with_name("%s-%s%s" % (out.stem, Path(path).stem, out.suffix))
            make_sheet([Path(path)] + [LIB / r["file"] for _, r in top],
                       ["YOUR MARK"] + ["%.0f%% %s" % (100 * s, r.get("name", "")[:16]) for s, r in top],
                       out, "Look-alike check: %s" % Path(path).name, a.png, cols=min(len(top) + 1, 7))
    print("\nHow to read the scores: random pairs of logos score about 40%% (99%% of them stay below 65%%); the same "
          "logo redrawn by two collections scores about 80%%. Anything from 65%% up deserves a side-by-side look, and "
          "%.0f%%+ is flagged. Judge whether the idea and details would be confused, and change or drop the mark if "
          "they would." % (100 * a.threshold))
    return exit_code


def cmd_show(a):
    rows = {r["id"]: r for r in load()}
    for i in a.ids:
        r = rows.get(i)
        if not r:
            print("not found: %s" % i)
            continue
        print(json.dumps(r, indent=2, ensure_ascii=False))
        print("file: %s" % (LIB / r["file"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")

    def filters(p):
        p.add_argument("--name")
        p.add_argument("--industry")
        p.add_argument("--country")
        p.add_argument("--color", "--colour", dest="color", choices=COLOURS)
        p.add_argument("--shape", choices=["square", "wide", "tall"])
        p.add_argument("--source", choices=["wikimedia-commons", "simple-icons", "gilbarbara-logos", "devicon"])
        p.add_argument("--variant", choices=["icon", "wordmark", "logo"])
        p.add_argument("--mono", action="store_true")
        p.add_argument("--min-uses", type=int, default=0)
        p.add_argument("--random", action="store_true")
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--limit", type=int, default=40)
        p.add_argument("--sheet")
        p.add_argument("--png", action="store_true")

    sub.add_parser("stats")
    sub.add_parser("industries")
    p = sub.add_parser("search")
    filters(p)
    p.add_argument("--format", choices=["table", "paths", "json"], default="table")
    p = sub.add_parser("summary")
    filters(p)
    p = sub.add_parser("similar")
    p.add_argument("marks", nargs="+")
    filters(p)
    p.add_argument("--top", type=int, default=8)
    p.add_argument("--threshold", type=float, default=0.80)
    p = sub.add_parser("show")
    p.add_argument("ids", nargs="+")
    a = ap.parse_args()
    if not a.cmd:
        ap.print_help()
        return 1
    return {"stats": cmd_stats, "industries": cmd_industries, "search": cmd_search, "summary": cmd_summary,
            "similar": cmd_similar, "show": cmd_show}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
