#!/usr/bin/env python3
"""Smoke test: build demo marks and run every script end to end.

  python3 tools/smoke_test.py              # temp folder, cleaned up
  python3 tools/smoke_test.py --keep out/  # keep the outputs to look at

PNG outputs are only required when this machine has a working renderer (render.py --which).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "noun-to-mark" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import svgkit  # noqa: E402
import render  # noqa: E402

# Simple fictional demo marks (black, 256 x 256) — not real logos.
DEMO = {
    "mark-01.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><path fill-rule="evenodd" '
                   'd="M128 28a100 100 0 1 1 0 200a100 100 0 1 1 0-200zM128 84a44 44 0 1 0 0 88a44 44 0 1 0 0-88z"/>'
                   '<rect x="116" y="28" width="24" height="40" fill="#fff"/></svg>',
    "mark-02.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><path fill-rule="evenodd" '
                   'd="M64 36h76a56 56 0 0 1 14 110l46 74h-40l-42-70h-18v70h-36zM100 70v46h40a23 23 0 0 0 0-46z"/>'
                   '</svg>',
    "mark-03.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><path d="M28 204l64-112 40 70 '
                   '28-48 68 90z"/><path d="M118 204l14-24 14 24z" fill="#000"/></svg>',
    "mark-04.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><path fill-rule="evenodd" '
                   'd="M36 92h100a36 36 0 0 1 0 72h-100a36 36 0 0 1 0-72zM44 116v24h84a12 12 0 0 0 0-24z"/>'
                   '<path fill-rule="evenodd" d="M120 92h100a36 36 0 0 1 0 72h-100a36 36 0 0 1 0-72zM128 116v24h84a12 '
                   '12 0 0 0 0-24z" transform="translate(0 0)"/></svg>',
}


def run(args, expect=0):
    cmd = [sys.executable] + [str(a) for a in args]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    if r.returncode != expect:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit("FAILED (exit %d, expected %d): %s" % (r.returncode, expect, " ".join(cmd[1:])))
    return r.stdout


def must_exist(*paths):
    for p in paths:
        if not Path(p).exists() or Path(p).stat().st_size == 0:
            raise SystemExit("missing output: %s" % p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", default=None, help="write outputs here instead of a temp folder")
    a = ap.parse_args()
    work = Path(a.keep) if a.keep else Path(tempfile.mkdtemp(prefix="noun-to-mark-"))
    if work.exists() and a.keep:
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)
    r1 = work / "04-round-1"
    for name, svg in DEMO.items():
        svgkit.write(r1 / name, svg)

    probe = work / "probe.png"
    can_png = bool(render.render_svg(r1 / "mark-02.svg", probe, 64))
    can_html = can_png and bool(render.find_chrome())
    print("renderer: %s" % (", ".join(n for n, _ in render.available()) or "none"))

    # check.py: Round 1 marks pass; a broken file fails
    print(run([SCRIPTS / "check.py", r1, "--bw"]))
    bad = work / "bad.svg"
    svgkit.write(bad, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><text>Hi</text>'
                      '<image href="x.png"/><circle r="4" fill="#ff0000"/></svg>')
    run([SCRIPTS / "check.py", bad, "--bw", "--final", "--no-render"], expect=1)

    # sheet.py
    sheet = r1 / "round-1.svg"
    print(run([SCRIPTS / "sheet.py", r1, "--numbers", "--title", "Round 1", "-o", sheet] + (["--png"] if can_png else [])))
    must_exist(sheet)
    if can_png:
        must_exist(sheet.with_suffix(".png"))

    # render.py orientation checks
    if can_png:
        print(run([SCRIPTS / "render.py", r1 / "mark-02.svg", "--size", "128", "--mirror", "--out-dir", work / "renders"]))
        must_exist(work / "renders" / "mark-02-mirror-128.png")

    # direction folder: colour mark, badge, small icon, spec
    d = work / "05-directions" / "a"
    mark = svgkit.recolor(DEMO["mark-02.svg"], "#1E5B47")
    svgkit.write(d / "mark.svg", mark)
    svgkit.write(d / "badge.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><circle cx="128" '
                                  'cy="128" r="116" fill="#F26B2A"/>%s</svg>'
                 % svgkit.nest(svgkit.recolor(DEMO["mark-02.svg"], "#F4F1EA"), 58, 58, 140, 140, "b-"))
    svgkit.write(d / "icon-small.svg", svgkit.recolor(DEMO["mark-02.svg"], "#1B1D1F"))
    spec = json.loads((ROOT / "skills" / "noun-to-mark" / "templates" / "direction-spec.example.json")
                      .read_text(encoding="utf-8"))
    spec["mockups"] = ["card", "app-icon", "social", "sign", "tote"]
    svgkit.write(d / "spec.json", json.dumps(spec, indent=2))

    # pattern.py
    print(run([SCRIPTS / "pattern.py", d / "mark.svg", "--layout", "brick", "--rotate", "180", "--color", "#F26B2A",
               "--bg", "#1E5B47", "-o", d / "pattern.svg"] + (["--png"] if can_png else [])))
    print(run([SCRIPTS / "pattern.py", d / "mark.svg", "--tile-only", "-o", d / "tile.svg"]))
    must_exist(d / "pattern.svg", d / "tile.svg")

    # board.py
    board = work / "05-directions" / "board-a.html"
    print(run([SCRIPTS / "board.py", d / "spec.json", "-o", board] + (["--png"] if can_html else [])))
    must_exist(board)
    if can_html:
        must_exist(board.with_suffix(".png"))

    # export.py
    exp = work / "06-final" / "export"
    print(run([SCRIPTS / "export.py", d / "mark.svg", "--name", "demo-mark", "--out-dir", exp, "--mono", "#1E5B47",
               "--icon-bg", "#1E5B47", "--icon-fg", "#F4F1EA"] + (["--png", "256", "--web-icons"] if can_png else [])))
    must_exist(exp / "demo-mark.svg", exp / "demo-mark-black.svg", exp / "demo-mark-white.svg",
               exp / "demo-mark-mono.svg", exp / "demo-mark-icon.svg")
    if can_png:
        must_exist(exp / "demo-mark-256.png", exp / "web" / "favicon.ico", exp / "web" / "icon-512.png",
                   exp / "web" / "site.webmanifest")
        if svgkit.png_size(exp / "web" / "apple-touch-icon.png") != (180, 180):
            raise SystemExit("apple-touch-icon has the wrong size")

    # library.py (only when the library is present)
    lib = ROOT / "skills" / "noun-to-mark" / "assets" / "library" / "catalog.jsonl"
    if lib.exists():
        print(run([SCRIPTS / "library.py", "stats"])[:400])
        out = run([SCRIPTS / "library.py", "search", "--shape", "square", "--limit", "5", "--format", "paths"])
        for line in out.splitlines():
            if line.strip():
                must_exist(line.strip())
        print(run([SCRIPTS / "library.py", "summary", "--shape", "wide"])[:300])
        if can_png:
            r = subprocess.run([sys.executable, str(SCRIPTS / "library.py"), "similar", str(r1 / "mark-02.svg"),
                                "--top", "3", "--sheet", str(work / "lookalikes.svg")] + (["--png"] if can_png else []),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            if r.returncode not in (0, 2):
                print(r.stdout, r.stderr)
                raise SystemExit("library.py similar failed")
            print(r.stdout[:400])
            must_exist(work / "lookalikes.svg")
    else:
        print("library not present: library.py checks skipped")

    # recolour keeps holes and 'none'
    rc = svgkit.recolor('<svg viewBox="0 0 4 4"><path fill="none" stroke="#123456" d="M0 0h4"/><rect fill="red" '
                        'width="1" height="1"/></svg>', "#00FF00")
    assert 'fill="none"' in rc and 'stroke="#00FF00"' in rc and 'fill="#00FF00"' in rc, rc

    print("\nALL OK  (%s)%s" % (work, "" if can_png else "  — PNG steps skipped: no renderer"))
    if not a.keep:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
