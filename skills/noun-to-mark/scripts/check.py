#!/usr/bin/env python3
"""Lint logo SVGs before presenting or delivering them.

  check.py 04-round-1/mark-*.svg --bw          # Round 1: black and white only
  check.py 06-final/masters/*.svg --final      # finals: stricter (no live text, no strokes)

Static checks always run. If a renderer is available (render.py --which), the mark is also rendered to measure
where the artwork actually sits: off-centre, touching the edge, or very small in its canvas.
Exit code 1 if any ERROR was found.
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
import render  # noqa: E402

BLACKS = {"#000", "#000000", "black", "#111", "#111111"}
WHITES = {"#fff", "#ffffff", "white"}


def static_checks(text, bw=False, final=False):
    issues = []

    def add(level, msg):
        issues.append((level, msg))

    try:
        tag = svgkit.root_tag(text)
    except ValueError:
        return [("ERROR", "no <svg> root element")]
    if not text.rstrip().endswith("</svg>") and not tag.endswith("/>"):
        add("ERROR", "file does not end with </svg> (truncated?)")
    if svgkit.attr(tag, "viewBox") is None:
        add("WARN", "no viewBox: the mark won't scale cleanly")
    if re.search(r"<text\b", text):
        add("ERROR" if final else "WARN", "live <text>: build letters as paths (or outline the type) for finals")
    if re.search(r"<image\b", text):
        add("ERROR", "embedded <image>: logos must be pure vector")
    if re.search(r"<filter\b|\bfilter\s*=|filter\s*:", text):
        add("ERROR", "filters (blur/shadow): effects don't reproduce in print, embroidery or one colour")
    if re.search(r"<(script|foreignObject)\b", text):
        add("ERROR", "<script>/<foreignObject> not allowed in a logo file")
    if re.search(r"<(linearGradient|radialGradient)\b", text):
        add("ERROR" if bw else "WARN", "gradient: make sure a flat one-colour version exists")
    if re.search(r"<mask\b", text):
        add("WARN", "mask: prefer real holes (fill-rule=\"evenodd\") for robust files")
    if re.search(r'(?<![\w-])opacity\s*[=:]\s*["\']?0?\.\d', text) or re.search(r"(fill|stroke)-opacity", text):
        add("WARN", "transparency: logos should use solid colour")

    colours = svgkit.colours_used(text)
    if bw:
        other = sorted(c for c in colours if c not in BLACKS | WHITES)
        if other:
            add("ERROR", "Round 1 is black and white only; found: %s" % ", ".join(other))
        if colours & WHITES:
            add("WARN", "white shapes found: fake holes fail on coloured backgrounds — use fill-rule=\"evenodd\"")
    elif len(colours) > 3:
        add("WARN", "%d colours (%s): more than three needs a strong reason" % (len(colours), ", ".join(sorted(colours))))

    _, _, vw, vh = svgkit.viewbox(text)
    widths = [float(w) for w in re.findall(r'stroke-width\s*[=:]\s*["\']?([\d.]+)', text)]
    stroked = re.search(r'(?<![\w-])stroke\s*[=:]\s*["\']?(?!none)[#\w]', text)
    if stroked:
        if final:
            add("WARN", "strokes: convert to filled outlines in master files so they scale predictably")
        thin = [w for w in widths if w < max(vw, vh) / 64.0]
        if thin:
            add("WARN", "hairline strokes (%s) will vanish at small sizes" % ", ".join("%g" % w for w in sorted(set(thin))))

    points = len(re.findall(r"[-+]?\d*\.?\d+(?:e[-+]?\d+)?", " ".join(re.findall(r'\sd\s*=\s*"([^"]*)"', text))))
    if points > 1600:
        add("WARN", "very complex paths (%d numbers): simplify — good marks are built from few anchors" % points)
    elif points > 600:
        add("INFO", "fairly complex paths (%d numbers)" % points)
    if abs(vw - vh) > 0.5 and max(vw, vh) / min(vw, vh) > 1.2:
        add("INFO", "non-square canvas (%gx%g): fine for lockups, symbols should be square" % (vw, vh))
    return issues


def geometry_checks(path):
    """Render at 256 px and measure the ink bounding box."""
    issues = []
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "m.png"
        if not render.render_svg(path, png, size=256):
            return [("INFO", "not rendered (no renderer): position not checked")]
        w, h = svgkit.png_size(png)
        try:
            box = svgkit.png_ink_bbox(png)
        except ValueError:
            return [("INFO", "render could not be measured")]
    if box is None:
        return [("ERROR", "renders blank: nothing visible")]
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2.0 - w / 2.0, (y0 + y1) / 2.0 - h / 2.0
    if min(x0, y0, w - x1, h - y1) <= 1:
        issues.append(("WARN", "artwork touches the canvas edge: leave a margin (~8%)"))
    if abs(cx) > w * 0.04:
        issues.append(("WARN", "off-centre horizontally by %.0f%% of the canvas" % (100 * cx / w)))
    if cy > h * 0.03 or cy < -h * 0.06:
        issues.append(("WARN", "off-centre vertically by %.0f%% (optical centre sits ~1-3%% above)" % (100 * cy / h)))
    if max(bw / float(w), bh / float(h)) < 0.5:
        issues.append(("INFO", "artwork fills only %.0f%% of the canvas" % (100 * max(bw / float(w), bh / float(h)))))
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="SVG files or folders")
    ap.add_argument("--bw", action="store_true", help="Round 1 mode: black and white only")
    ap.add_argument("--final", action="store_true", help="final-file mode: live text is an error")
    ap.add_argument("--no-render", action="store_true", help="skip the rendered position checks")
    a = ap.parse_args()

    errors = 0
    for path in svgkit.expand_inputs(a.inputs):
        text = svgkit.read(path)
        issues = static_checks(text, a.bw, a.final)
        if not a.no_render and not any(level == "ERROR" and "root" in msg for level, msg in issues):
            issues += geometry_checks(path)
        errors += sum(1 for level, _ in issues if level == "ERROR")
        status = "ok" if not any(l in ("ERROR", "WARN") for l, _ in issues) else ""
        print("%s %s" % (path, status))
        for level, msg in issues:
            print("  %-5s %s" % (level, msg))
    print("\n%d error(s)" % errors)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
