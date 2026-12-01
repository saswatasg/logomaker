#!/usr/bin/env python3
"""Export final logo files: colour / black / white / brand-mono SVGs, an app icon, PNGs and a web icon set.

  export.py mark.svg --name ridgeback-mark --out-dir 06-final/export --mono "#1E5B47" \
      --icon-bg "#1E5B47" --icon-fg "#F4F1EA" --png 512 1024 --web-icons [--favicon-source small-mark.svg]
  export.py lockup-horizontal.svg --name ridgeback-lockup --out-dir 06-final/export --only colour black white --png 1200

Outputs <name>.svg, <name>-black.svg, <name>-white.svg, <name>-mono.svg, <name>-icon.svg (square, full-bleed
background; platforms round the corners), PNGs at each --png size (longest side), and with --web-icons a web/ folder:
favicon.ico (16/32/48), favicon.svg, apple-touch-icon.png (180), icon-192.png, icon-512.png, icon-maskable-512.png,
site.webmanifest and head-snippet.html. PNGs need a renderer (render.py --which).
"""
import argparse
import json
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
import render  # noqa: E402
import check  # noqa: E402

VARIANTS = ("colour", "black", "white", "mono", "icon")


def icon_svg(mark_svg, bg, fg=None, fraction=0.62, size=512):
    """Square icon: full-bleed background with the mark centred at `fraction` of the side."""
    if fg:
        mark_svg = svgkit.recolor(mark_svg, fg)
    s = size * fraction
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="%s"/>%s</svg>'
            % (size, size, size, size, bg, svgkit.nest(mark_svg, (size - s) / 2, (size - s) / 2, s, s, "icon-")))


def clean(svg):
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svgkit.ensure_xmlns(svgkit.strip_prolog(svg)) + "\n"


def write_ico(png_paths, out):
    images = [(svgkit.png_size(p)[0], Path(p).read_bytes()) for p in png_paths]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries, blob = b"", b""
    for size, data in images:
        dim = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset + len(blob))
        blob += data
    Path(out).write_bytes(header + entries + blob)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg", help="master SVG (the colour version)")
    ap.add_argument("--name", default=None, help="file name stem (default: the input's stem)")
    ap.add_argument("--out-dir", default="export")
    ap.add_argument("--mono", default=None, help="brand colour for the one-colour version")
    ap.add_argument("--icon-bg", default=None, help="app-icon background (default: --mono or #111111)")
    ap.add_argument("--icon-fg", default="#FFFFFF", help="mark colour on the icon; 'keep' keeps the original colours")
    ap.add_argument("--icon-size", type=float, default=0.62, help="mark size as a fraction of the icon")
    ap.add_argument("--png", nargs="*", type=int, default=[], help="PNG sizes (longest side)")
    ap.add_argument("--web-icons", action="store_true", help="favicon.ico, PNG icons, webmanifest, <head> snippet")
    ap.add_argument("--favicon-source", default=None, help="simplified small-size SVG for favicons")
    ap.add_argument("--only", nargs="*", choices=VARIANTS, default=None, help="limit the SVG variants")
    a = ap.parse_args()

    src = Path(a.svg)
    master = svgkit.read(src)
    name = a.name or src.stem
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    for level, msg in check.static_checks(master, final=True):
        if level in ("ERROR", "WARN"):
            print("check %s: %s" % (level, msg), file=sys.stderr)

    icon_bg = a.icon_bg or a.mono or "#111111"
    icon_fg = None if a.icon_fg == "keep" else a.icon_fg
    wanted = a.only or list(VARIANTS)
    variants = {}
    if "colour" in wanted:
        variants["colour"] = master
    if "black" in wanted:
        variants["black"] = svgkit.recolor(master, "#000000")
    if "white" in wanted:
        variants["white"] = svgkit.recolor(master, "#FFFFFF")
    if "mono" in wanted and a.mono:
        variants["mono"] = svgkit.recolor(master, a.mono)
    if "icon" in wanted:
        variants["icon"] = icon_svg(master, icon_bg, icon_fg, a.icon_size)

    written = []
    for key, svg in variants.items():
        path = out / ("%s.svg" % name if key == "colour" else "%s-%s.svg" % (name, key))
        svgkit.write(path, clean(svg))
        written.append(path)
        for size in a.png:
            png = path.with_name("%s-%d.png" % (path.stem, size))
            if render.render_svg(path, png, size):
                written.append(png)
            else:
                print("PNG skipped (no renderer): %s" % png, file=sys.stderr)

    if a.web_icons:
        web = out / "web"
        web.mkdir(exist_ok=True)
        fav_src = svgkit.read(a.favicon_source) if a.favicon_source else master
        svgkit.write(web / "favicon.svg", clean(fav_src))
        written.append(web / "favicon.svg")
        app_icon = icon_svg(fav_src if a.favicon_source else master, icon_bg, icon_fg, a.icon_size)
        maskable = icon_svg(fav_src if a.favicon_source else master, icon_bg, icon_fg, min(a.icon_size, 0.5))
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "fav.svg").write_text(fav_src, encoding="utf-8")
            (tmp / "icon.svg").write_text(app_icon, encoding="utf-8")
            (tmp / "mask.svg").write_text(maskable, encoding="utf-8")
            ico_parts = []
            ok = True
            for s in (16, 32, 48):
                p = tmp / ("fav-%d.png" % s)
                ok = ok and bool(render.render_svg(tmp / "fav.svg", p, s))
                ico_parts.append(p)
            if ok:
                write_ico(ico_parts, web / "favicon.ico")
                written.append(web / "favicon.ico")
            for fname, svgfile, s in (("apple-touch-icon.png", "icon.svg", 180), ("icon-192.png", "icon.svg", 192),
                                      ("icon-512.png", "icon.svg", 512), ("icon-maskable-512.png", "mask.svg", 512)):
                if render.render_svg(tmp / svgfile, web / fname, s):
                    written.append(web / fname)
                else:
                    ok = False
            if not ok:
                print("Some web icons were skipped: no renderer (render.py --which)", file=sys.stderr)
        manifest = {
            "name": name, "short_name": name,
            "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "theme_color": icon_bg, "background_color": icon_bg, "display": "standalone",
        }
        svgkit.write(web / "site.webmanifest", json.dumps(manifest, indent=2) + "\n")
        svgkit.write(web / "head-snippet.html",
                     '<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
                     '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
                     '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
                     '<link rel="manifest" href="/site.webmanifest">\n'
                     '<meta name="theme-color" content="%s">\n' % icon_bg)
        written += [web / "site.webmanifest", web / "head-snippet.html"]

    for p in written:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
