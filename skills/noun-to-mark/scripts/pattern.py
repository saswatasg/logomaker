#!/usr/bin/env python3
"""Brand pattern from one or more marks.

  pattern.py mark.svg --layout halfdrop --tile 140 --scale 0.5 --color "#F26B2A" --bg "#1E5B47" -o pattern.svg
  pattern.py mark.svg fragment.svg --layout grid --rotate 90 --color "#FFFFFF" --opacity 0.12 --bg "#1E5B47" -o p.svg
  pattern.py mark.svg --tile-only -o tile.svg          # one seamless repeat tile, for designers and developers

Layouts: grid, halfdrop (every other column shifted half a tile), brick (every other row shifted).
Several marks alternate in a checkerboard; --rotate turns every other mark. --opacity makes tone-on-tone textures.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
import render  # noqa: E402

# Logical cells of a 2 x 2 super-tile; each cell may need copies at the edges so the repeat is seamless.
LAYOUTS = {
    "grid": [[(0.5, 0.5)], [(1.5, 0.5)], [(1.5, 1.5)], [(0.5, 1.5)]],
    "halfdrop": [[(0.5, 0.5)], [(1.5, 1.0)], [(0.5, 1.5)], [(1.5, 0.0), (1.5, 2.0)]],
    "brick": [[(0.5, 0.5)], [(1.5, 0.5)], [(1.0, 1.5)], [(0.0, 1.5), (2.0, 1.5)]],
}


def build_pattern(marks, layout="grid", tile=140, scale=0.5, rotate=0, color=None, bg="#FFFFFF", opacity=1.0,
                  width=1200, height=800, tile_only=False, pattern_id="brand-pattern"):
    """Return a standalone SVG string. `marks` are SVG strings."""
    if layout not in LAYOUTS:
        raise ValueError("layout must be one of %s" % ", ".join(LAYOUTS))
    defs = []
    for i, svg in enumerate(marks):
        if color:
            svg = svgkit.recolor(svg, color)
        defs.append(svgkit.symbol(svg, "%s-m%d" % (pattern_id, i), "%s-%d-" % (pattern_id, i)))
    size = tile * scale
    uses = []
    for k, copies in enumerate(LAYOUTS[layout]):
        ref = "#%s-m%d" % (pattern_id, k % len(marks))
        angle = rotate if (rotate and k % 2 == 1) else 0
        for (cx, cy) in copies:
            px, py = cx * tile, cy * tile
            rot = ' transform="rotate(%g %g %g)"' % (angle, px, py) if angle else ""
            uses.append('<use href="%s" xlink:href="%s" x="%g" y="%g" width="%g" height="%g"%s/>'
                        % (ref, ref, px - size / 2, py - size / 2, size, size, rot))
    span = 2 * tile
    if tile_only:
        width = height = span
        body = ('<rect width="%g" height="%g" fill="%s"/><g opacity="%g">%s</g>'
                % (span, span, bg, opacity, "".join(uses)))
        return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                'width="%g" height="%g" viewBox="0 0 %g %g"><defs>%s</defs>%s</svg>'
                % (span, span, span, span, "".join(defs), body))
    defs.append('<pattern id="%s" width="%g" height="%g" patternUnits="userSpaceOnUse">%s</pattern>'
                % (pattern_id, span, span, "".join(uses)))
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>'
            '<rect width="%d" height="%d" fill="%s"/>'
            '<rect width="%d" height="%d" fill="url(#%s)" opacity="%g"/></svg>'
            % (width, height, width, height, "".join(defs), width, height, bg, width, height, pattern_id, opacity))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("marks", nargs="+", help="one or more SVG marks")
    ap.add_argument("-o", "--output", default="pattern.svg")
    ap.add_argument("--layout", default="halfdrop", choices=sorted(LAYOUTS))
    ap.add_argument("--tile", type=float, default=140, help="repeat cell size in px")
    ap.add_argument("--scale", type=float, default=0.5, help="mark size as a fraction of the cell")
    ap.add_argument("--rotate", type=float, default=0, help="rotate every other mark by this many degrees")
    ap.add_argument("--color", default=None, help="flatten marks to this colour (default: keep their colours)")
    ap.add_argument("--bg", default="#FFFFFF")
    ap.add_argument("--opacity", type=float, default=1.0)
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--height", type=int, default=800)
    ap.add_argument("--tile-only", action="store_true", help="write a single seamless repeat tile")
    ap.add_argument("--png", action="store_true", help="also render a PNG")
    a = ap.parse_args()

    marks = [svgkit.read(p) for p in svgkit.expand_inputs(a.marks)]
    svg = build_pattern(marks, a.layout, a.tile, a.scale, a.rotate, a.color, a.bg, a.opacity, a.width, a.height,
                        a.tile_only)
    out = svgkit.write(a.output, svg)
    print(out)
    if a.png:
        png = out.with_suffix(".png")
        used = render.render_svg(out, png, size=max(a.width, a.height) if not a.tile_only else int(2 * a.tile))
        print("%s  (%s)" % (png, used) if used else "PNG not rendered: no working renderer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
