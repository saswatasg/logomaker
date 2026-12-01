#!/usr/bin/env python3
"""Contact sheet: many SVG marks on one numbered sheet (SVG, optionally PNG).

Used for the rough-sketch wall (Step 3) and the Round 1 presentation of 15 black-and-white marks (Step 4).

  sheet.py 04-round-1/mark-*.svg --numbers --title "Round 1" -o 04-round-1/round-1.svg --png
  sheet.py 03-sketches/ --numbers --cols 8 --cell 160 -o 03-sketches/sketches.svg --png
  sheet.py a.svg b.svg --labels "Idea A" "Idea B" --fg "#000000" -o compare.svg

Marks keep their own colours unless --fg flattens them to one colour. Inputs may be files or folders.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
import render  # noqa: E402

FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"


def auto_cols(n):
    if n <= 4:
        return max(n, 1)
    if n <= 9:
        return 3
    if n <= 12:
        return 4
    if n <= 15:
        return 5
    if n <= 36:
        return 6
    return 8


def build(files, cols=None, cell=240, pad=None, margin=56, title=None, numbers=False, labels=None,
          bg="#FFFFFF", fg=None, ink="#1A1A1A", small=False, grid=True):
    n = len(files)
    cols = cols or auto_cols(n)
    rows = -(-n // cols)
    pad = cell * 0.14 if pad is None else pad
    label_h = 34 if (numbers or labels) else 0
    title_h = 72 if title else 0
    gap = 16
    width = margin * 2 + cols * cell + (cols - 1) * gap
    height = margin * 2 + title_h + rows * (cell + label_h) + (rows - 1) * gap

    out = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           'width="%d" height="%d" viewBox="0 0 %d %d">' % (width, height, width, height),
           '<rect width="100%%" height="100%%" fill="%s"/>' % bg]
    if title:
        out.append('<text x="%d" y="%d" font-family="%s" font-size="26" font-weight="600" fill="%s">%s</text>'
                   % (margin, margin + 30, FONT, ink, svgkit.esc(title)))
        out.append('<text x="%d" y="%d" font-family="%s" font-size="15" fill="%s" opacity="0.55">%d marks</text>'
                   % (margin, margin + 54, FONT, ink, n))
    rule = "#E4E4E4" if svgkit.luminance(bg) > 0.5 else "#333333"
    for i, path in enumerate(files):
        r, c = divmod(i, cols)
        x = margin + c * (cell + gap)
        y = margin + title_h + r * (cell + label_h + gap)
        if grid:
            out.append('<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="%s" stroke-width="1"/>'
                       % (x + 0.5, y + 0.5, cell - 1, cell - 1, rule))
        svg = svgkit.read(path)
        if fg:
            svg = svgkit.recolor(svg, fg)
        out.append(svgkit.nest(svg, x + pad, y + pad, cell - 2 * pad, cell - 2 * pad, "m%d-" % i))
        if small:
            for j, s in enumerate((32, 16)):
                sx = x + cell - 8 - s - (0 if j == 0 else 32 + 8)
                out.append(svgkit.nest(svg, sx, y + cell - 8 - s, s, s, "m%ds%d-" % (i, s)))
        caption = []
        if numbers:
            caption.append(str(i + 1))
        if labels and i < len(labels) and labels[i]:
            caption.append(labels[i])
        if caption:
            out.append('<text x="%g" y="%g" text-anchor="middle" font-family="%s" font-size="16" fill="%s">%s</text>'
                       % (x + cell / 2.0, y + cell + 23, FONT, ink, svgkit.esc("  ·  ".join(caption))))
    out.append("</svg>")
    return "\n".join(out), width, height


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="SVG files or folders")
    ap.add_argument("-o", "--output", default="sheet.svg")
    ap.add_argument("--cols", type=int, default=None)
    ap.add_argument("--cell", type=int, default=240, help="cell size in px")
    ap.add_argument("--title", default=None)
    ap.add_argument("--numbers", action="store_true", help="number the marks 1..n")
    ap.add_argument("--labels", nargs="*", default=None, help="a caption per mark")
    ap.add_argument("--bg", default="#FFFFFF")
    ap.add_argument("--fg", default=None, help="flatten every mark to this colour")
    ap.add_argument("--ink", default="#1A1A1A", help="caption colour")
    ap.add_argument("--small", action="store_true", help="also show each mark at 32 and 16 px in its cell")
    ap.add_argument("--no-grid", action="store_true", help="hide the cell outlines")
    ap.add_argument("--png", action="store_true", help="also render a PNG next to the SVG")
    a = ap.parse_args()

    target = Path(a.output).resolve()
    files = [f for f in svgkit.expand_inputs(a.inputs) if f.resolve() != target]  # never include the sheet itself
    if not files:
        ap.error("no SVG files found")
    svg, width, _ = build(files, a.cols, a.cell, None, 56, a.title, a.numbers, a.labels, a.bg, a.fg, a.ink,
                          a.small, not a.no_grid)
    out = svgkit.write(a.output, svg)
    print("%s  (%d marks)" % (out, len(files)))
    if a.png:
        png = out.with_suffix(".png")
        used = render.render_svg(out, png, size=max(width, 1))
        if used:
            print("%s  (%s)" % (png, used))
        else:
            print("PNG not rendered: no working renderer (render.py --which). Open the SVG in a browser instead.",
                  file=sys.stderr)
    for i, f in enumerate(files, 1):
        print("%3d  %s" % (i, f))
    return 0


if __name__ == "__main__":
    sys.exit(main())
