#!/usr/bin/env python3
"""Render SVG marks or HTML boards to PNG, using whatever renderer this machine has.

  render.py mark.svg [more.svg ...] --size 512 [--out-dir renders] [--bg "#FFFFFF"] [--mirror] [--rotate 180]
  render.py board.html -o board.png [--width 1600 --height 3200]
  render.py --which

SVG renderers, in order of preference: cairosvg (Python module), rsvg-convert, Inkscape, headless
Chrome/Chromium/Edge, macOS Quick Look (last resort: no transparency, may crop). HTML needs Chrome/Chromium/Edge.
--size is the longest side in pixels. --mirror and --rotate help check for unintended readings.
Set CHROME_PATH to point at a specific Chrome/Chromium binary.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
CHROME_NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
                "microsoft-edge"]
CHROME_MIN = 64  # render tiny sizes larger, then downscale


def find_chrome():
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).exists():
        return env
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    for name in CHROME_NAMES:
        p = shutil.which(name)
        if p:
            return p
    return None


def has_cairosvg():
    try:
        import cairosvg  # noqa: F401
        return True
    except Exception:
        return False


def available():
    found = []
    if has_cairosvg():
        found.append(("cairosvg", "python module"))
    for tool in ("rsvg-convert", "inkscape"):
        p = shutil.which(tool)
        if p:
            found.append((tool, p))
    chrome = find_chrome()
    if chrome:
        found.append(("chrome", chrome))
    if sys.platform == "darwin" and shutil.which("qlmanage"):
        found.append(("qlmanage", "macOS Quick Look (last resort)"))
    return found


def _run(cmd, timeout=90):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _chrome_shot(html_path, out_png, width, height, wait_ms=0):
    chrome = find_chrome()
    if not chrome:
        return False
    with tempfile.TemporaryDirectory() as profile:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio", "--no-first-run",
               "--no-default-browser-check", "--disable-extensions", "--force-device-scale-factor=1",
               "--default-background-color=00000000", "--user-data-dir=" + profile,
               "--window-size=%d,%d" % (width, height), "--screenshot=" + str(Path(out_png).resolve())]
        if wait_ms:
            cmd += ["--run-all-compositor-stages-before-draw", "--virtual-time-budget=%d" % wait_ms]
        cmd.append(Path(html_path).resolve().as_uri())
        ok = _run(cmd, timeout=120) and Path(out_png).exists()
        if not ok and os.environ.get("CI"):  # CI containers often can't use Chrome's sandbox
            ok = _run(cmd[:1] + ["--no-sandbox"] + cmd[1:], timeout=120) and Path(out_png).exists()
    if ok:
        w, h = svgkit.png_size(out_png)
        if (w, h) != (width, height):  # some Chrome builds add a few pixels; trim to the requested size
            svgkit.png_crop(out_png, out_png, width, height)
    return ok


def _svg_pixels(svg_text, size):
    _, _, vw, vh = svgkit.viewbox(svg_text)
    if vw >= vh:
        return size, max(1, round(size * vh / vw))
    return max(1, round(size * vw / vh)), size


def prepare(svg_text, bg=None, mirror=False, rotate=0):
    """Return SVG text with an optional background and orientation change."""
    if not (bg or mirror or rotate):
        return svgkit.ensure_xmlns(svgkit.strip_prolog(svg_text))
    mx, my, vw, vh = svgkit.viewbox(svg_text)
    cx, cy = mx + vw / 2.0, my + vh / 2.0
    transform = []
    if rotate:
        transform.append("rotate(%g %g %g)" % (rotate, cx, cy))
    if mirror:
        transform.append("translate(%g 0) scale(-1 1)" % (2 * mx + vw))
    body = svgkit.prefix_ids(svgkit.strip_prolog(svg_text), "r-")
    out = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           'viewBox="%g %g %g %g" width="%g" height="%g">' % (mx, my, vw, vh, vw, vh)]
    if bg:
        out.append('<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (mx, my, vw, vh, bg))
    out.append('<g transform="%s"><g%s>%s</g></g></svg>'
               % (" ".join(transform), svgkit.root_presentation(body), svgkit.inner(body)))
    return "".join(out)


def render_svg(svg_path, out_png, size=512, bg=None, mirror=False, rotate=0, prefer=None):
    """Render one SVG file to PNG. Returns the renderer name used, or None."""
    svg_text = prepare(svgkit.read(svg_path), bg, mirror, rotate)
    w, h = _svg_pixels(svg_text, size)
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.svg"
        src.write_text(svg_text, encoding="utf-8")
        order = ["cairosvg", "rsvg-convert", "inkscape", "chrome", "qlmanage"]
        if prefer:
            order = [prefer] + [o for o in order if o != prefer]
        for name in order:
            if name == "cairosvg" and has_cairosvg():
                try:
                    import cairosvg
                    cairosvg.svg2png(url=str(src), write_to=str(out_png), output_width=w, output_height=h)
                    return name
                except Exception:
                    pass
            elif name == "rsvg-convert" and shutil.which("rsvg-convert"):
                if _run(["rsvg-convert", "-w", str(w), "-h", str(h), "-o", str(out_png), str(src)]):
                    return name
            elif name == "inkscape" and shutil.which("inkscape"):
                if _run(["inkscape", str(src), "--export-type=png", "--export-filename=%s" % out_png,
                         "--export-width=%d" % w, "--export-height=%d" % h]):
                    return name
            elif name == "chrome" and find_chrome():
                scale = 1 if max(w, h) >= CHROME_MIN else -(-CHROME_MIN // max(w, h))
                cw, ch = w * scale, h * scale
                page = Path(tmp) / "page.html"
                page.write_text(
                    '<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
                    'background:transparent;overflow:hidden}img{display:block;width:%dpx;height:%dpx}</style>'
                    '</head><body><img src="%s"></body></html>' % (cw, ch, svgkit.data_uri(svg_text)),
                    encoding="utf-8")
                shot = Path(tmp) / "shot.png"
                if _chrome_shot(page, shot, cw, ch):
                    if scale > 1:
                        svgkit.png_downscale(shot, out_png, w, h)
                    else:
                        shutil.copyfile(shot, out_png)
                    return name
            elif name == "qlmanage" and sys.platform == "darwin" and shutil.which("qlmanage"):
                if _run(["qlmanage", "-t", "-s", str(max(w, h)), "-o", tmp, str(src)]):
                    produced = Path(tmp) / "in.svg.png"
                    if produced.exists():
                        shutil.copyfile(produced, out_png)
                        return name
    return None


def page_size_from_html(html_path):
    text = Path(html_path).read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'<meta\s+name="page-size"\s+content="(\d+)x(\d+)"', text)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def render_html(html_path, out_png, width=None, height=None, wait_ms=8000):
    """Screenshot an HTML page (needs Chrome/Chromium/Edge). Size defaults to the page's page-size meta tag."""
    if not (width and height):
        mw, mh = page_size_from_html(html_path)
        width, height = width or mw or 1600, height or mh or 1200
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    return "chrome" if _chrome_shot(html_path, out_png, width, height, wait_ms=wait_ms) else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*", help="SVG files (or one HTML file)")
    ap.add_argument("--size", type=int, default=512, help="longest side in px (SVG)")
    ap.add_argument("--out-dir", default=None, help="folder for PNGs (default: next to each SVG)")
    ap.add_argument("-o", "--output", default=None, help="output PNG (single input only)")
    ap.add_argument("--bg", default=None, help="background colour (default transparent)")
    ap.add_argument("--mirror", action="store_true", help="flip horizontally")
    ap.add_argument("--rotate", type=float, default=0, help="rotate by degrees (e.g. 180)")
    ap.add_argument("--width", type=int, default=None, help="page width (HTML)")
    ap.add_argument("--height", type=int, default=None, help="page height (HTML)")
    ap.add_argument("--renderer", default=None, help="prefer a renderer: cairosvg, rsvg-convert, inkscape, chrome")
    ap.add_argument("--which", action="store_true", help="list available renderers and exit")
    a = ap.parse_args()

    if a.which:
        found = available()
        if not found:
            print("No renderer found. Install one of: pip install cairosvg · librsvg (rsvg-convert) · Inkscape · "
                  "Google Chrome/Chromium.")
            return 1
        for name, where in found:
            print("%-13s %s" % (name, where))
        return 0
    if not a.inputs:
        ap.error("no inputs")
    if a.output and len(a.inputs) > 1:
        ap.error("-o works with a single input; use --out-dir for several")

    failures = 0
    for item in a.inputs:
        src = Path(item)
        if src.suffix.lower() in (".html", ".htm"):
            out = Path(a.output) if a.output else (Path(a.out_dir) if a.out_dir else src.parent) / (src.stem + ".png")
            used = render_html(src, out, a.width, a.height)
        else:
            suffix = ""
            if a.mirror:
                suffix += "-mirror"
            if a.rotate:
                suffix += "-rot%g" % a.rotate
            name = "%s%s-%d.png" % (src.stem, suffix, a.size)
            out = Path(a.output) if a.output else (Path(a.out_dir) if a.out_dir else src.parent) / name
            used = render_svg(src, out, a.size, a.bg, a.mirror, a.rotate, a.renderer)
        if used:
            print("%s  (%s)" % (out, used))
        else:
            failures += 1
            print("FAILED: %s — no working renderer (run with --which)" % src, file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
