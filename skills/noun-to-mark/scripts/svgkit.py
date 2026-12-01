"""Shared helpers for the noun-to-mark scripts. Dependency-free (Python 3.8+).

SVG string utilities (viewBox, inner content, recolouring, id prefixing, nesting), colour maths, and a tiny PNG
reader/writer used for cropping, downscaling and measuring renders without Pillow.
"""
import base64
import html
import re
import struct
import zlib
from pathlib import Path

SVG_OPEN_RE = re.compile(r"<svg\b[^>]*>", re.I | re.S)
NONE_VALUES = {"none", "transparent", "inherit", ""}
PRESENTATION_ATTRS = (
    "fill", "fill-rule", "fill-opacity", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
    "stroke-miterlimit", "stroke-opacity", "clip-rule", "color", "opacity", "style",
)


# ---------------------------------------------------------------- files

def read(path):
    return Path(path).read_text(encoding="utf-8")


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def esc(text):
    return html.escape(str(text), quote=True)


def natural_key(path):
    s = str(path)
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def expand_inputs(items, suffix=".svg"):
    """Expand files and directories (non-recursive) into a naturally sorted list of files."""
    out = []
    for item in items:
        p = Path(item)
        if p.is_dir():
            out.extend(sorted((q for q in p.iterdir() if q.suffix.lower() == suffix), key=natural_key))
        elif p.exists():
            out.append(p)
        else:
            raise SystemExit("not found: %s" % item)
    return out


# ---------------------------------------------------------------- SVG structure

def strip_prolog(svg):
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>", "", svg, flags=re.I)
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    return svg.strip()


def root_tag(svg):
    m = SVG_OPEN_RE.search(svg)
    if not m:
        raise ValueError("no <svg> element found")
    return m.group(0)


def attr(tag, name):
    m = re.search(r'(?<![\w:-])%s\s*=\s*(["\'])(.*?)\1' % re.escape(name), tag, re.S)
    return m.group(2) if m else None


def _num(value):
    if value is None:
        return None
    m = re.match(r"\s*([-+]?\d*\.?\d+(?:e[-+]?\d+)?)", value, re.I)
    return float(m.group(1)) if m else None


def viewbox(svg):
    """(min_x, min_y, width, height) of an SVG string; falls back to width/height, then 256 x 256."""
    tag = root_tag(svg)
    vb = attr(tag, "viewBox")
    if vb:
        parts = [p for p in re.split(r"[\s,]+", vb.strip()) if p]
        if len(parts) == 4:
            return tuple(float(p) for p in parts)
    w, h = _num(attr(tag, "width")), _num(attr(tag, "height"))
    if w and h:
        return (0.0, 0.0, w, h)
    return (0.0, 0.0, 256.0, 256.0)


def inner(svg):
    """Everything between the root <svg ...> tag and its closing tag."""
    svg = strip_prolog(svg)
    m = SVG_OPEN_RE.search(svg)
    end = svg.rfind("</svg>")
    if not m or end < 0:
        raise ValueError("malformed SVG")
    return svg[m.end():end]


def root_presentation(svg):
    """Presentation attributes on the root element, as an attribute string for a wrapping <g>."""
    tag = root_tag(svg)
    parts = []
    for name in PRESENTATION_ATTRS:
        value = attr(tag, name)
        if value is not None:
            parts.append('%s="%s"' % (name, esc(value)))
    return (" " + " ".join(parts)) if parts else ""


def prefix_ids(svg, prefix):
    """Make ids unique so several SVGs can live in one document."""
    ids = set(re.findall(r'(?<![\w:-])id\s*=\s*["\']([^"\']+)["\']', svg))
    if not ids:
        return svg
    svg = re.sub(r'((?<![\w:-])id\s*=\s*["\'])([^"\']+)(["\'])',
                 lambda m: m.group(1) + prefix + m.group(2) + m.group(3), svg)
    svg = re.sub(r'url\(\s*["\']?#([^)"\'\s]+)["\']?\s*\)',
                 lambda m: "url(#%s%s)" % (prefix, m.group(1)) if m.group(1) in ids else m.group(0), svg)
    svg = re.sub(r'(href\s*=\s*["\'])#([^"\']+)(["\'])',
                 lambda m: m.group(1) + "#" + prefix + m.group(2) + m.group(3) if m.group(2) in ids else m.group(0),
                 svg)
    return svg


def nest(svg, x, y, w, h, prefix):
    """Place an SVG inside another one as a nested <svg> element fitted (and centred) in the given box."""
    svg = prefix_ids(strip_prolog(svg), prefix)
    mx, my, vw, vh = viewbox(svg)
    return ('<svg x="%g" y="%g" width="%g" height="%g" viewBox="%g %g %g %g" '
            'preserveAspectRatio="xMidYMid meet" overflow="hidden"><g%s>%s</g></svg>'
            % (x, y, w, h, mx, my, vw, vh, root_presentation(svg), inner(svg)))


def symbol(svg, symbol_id, prefix):
    svg = prefix_ids(strip_prolog(svg), prefix)
    mx, my, vw, vh = viewbox(svg)
    return ('<symbol id="%s" viewBox="%g %g %g %g" overflow="visible"><g%s>%s</g></symbol>'
            % (symbol_id, mx, my, vw, vh, root_presentation(svg), inner(svg)))


_ATTR_COLOR_RE = re.compile(r'((?<![\w:-])(?:fill|stroke|stop-color|flood-color|color)\s*=\s*)(["\'])(.*?)\2', re.S)
_STYLE_COLOR_RE = re.compile(r'((?<![\w-])(?:fill|stroke|stop-color|flood-color|color)\s*:\s*)([^;"\'}]+)')


def recolor(svg, color):
    """Flatten every fill/stroke colour to one colour (keeps 'none'). Elements with no fill inherit it from the root."""
    def attr_sub(m):
        if m.group(3).strip().lower() in NONE_VALUES:
            return m.group(0)
        return m.group(1) + m.group(2) + color + m.group(2)

    def style_sub(m):
        if m.group(2).strip().lower() in NONE_VALUES:
            return m.group(0)
        return m.group(1) + color

    svg = strip_prolog(svg)
    svg = _ATTR_COLOR_RE.sub(attr_sub, svg)
    svg = _STYLE_COLOR_RE.sub(style_sub, svg)
    tag = root_tag(svg)
    if attr(tag, "fill") is None and not tag.endswith("/>"):
        svg = svg.replace(tag, tag[:-1].rstrip() + ' fill="%s">' % color, 1)
    return svg


def ensure_xmlns(svg):
    tag = root_tag(svg)
    new = tag
    if "xmlns=" not in tag:
        new = new.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if "xlink:" in svg and "xmlns:xlink" not in tag:
        new = new.replace("<svg", '<svg xmlns:xlink="http://www.w3.org/1999/xlink"', 1)
    return svg.replace(tag, new, 1)


def data_uri(svg):
    svg = ensure_xmlns(strip_prolog(svg))
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def colours_used(svg):
    """Distinct literal colour values used for fill/stroke/stop-color (lower-cased)."""
    found = set()
    for m in _ATTR_COLOR_RE.finditer(svg):
        found.add(m.group(3).strip().lower())
    for m in _STYLE_COLOR_RE.finditer(svg):
        found.add(m.group(2).strip().lower())
    return {c for c in found if c not in NONE_VALUES and not c.startswith("url(") and c != "currentcolor"}


# ---------------------------------------------------------------- colour

NAMED = {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff"}


def hex_to_rgb(value):
    value = NAMED.get(value.strip().lower(), value).strip().lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    if len(value) != 6 or not re.match(r"^[0-9a-fA-F]{6}$", value):
        raise ValueError("not a hex colour: %r" % value)
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def luminance(value):
    def channel(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in hex_to_rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable_on(bg, dark="#111111", light="#FFFFFF"):
    return dark if contrast(bg, dark) >= contrast(bg, light) else light


# ---------------------------------------------------------------- PNG (8-bit, non-interlaced)

def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: %s" % path)
    return struct.unpack(">II", head[16:24])


def png_read(path):
    """Decode an 8-bit PNG into (width, height, rows of RGBA bytearrays)."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, palette, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if depth != 8 or interlace:
        raise ValueError("only 8-bit non-interlaced PNGs are supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = width * channels
    raw = zlib.decompress(b"".join(idat))
    rows, prev = [], bytearray(stride)
    i = 0
    for _ in range(height):
        ftype = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - channels] if x >= channels else 0
            b = prev[x]
            c = prev[x - channels] if x >= channels else 0
            if ftype == 1:
                line[x] = (line[x] + a) & 255
            elif ftype == 2:
                line[x] = (line[x] + b) & 255
            elif ftype == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 255
        prev = line
        rgba = bytearray(width * 4)
        for x in range(width):
            px = line[x * channels:(x + 1) * channels]
            if ctype == 6:
                rgba[x * 4:x * 4 + 4] = px
            elif ctype == 2:
                rgba[x * 4:x * 4 + 4] = bytes(px) + b"\xff"
            elif ctype == 0:
                rgba[x * 4:x * 4 + 4] = bytes((px[0],) * 3) + b"\xff"
            elif ctype == 4:
                rgba[x * 4:x * 4 + 4] = bytes((px[0],) * 3) + bytes((px[1],))
            else:  # palette
                idx = px[0]
                rgb = palette[idx * 3:idx * 3 + 3]
                alpha = trns[idx] if trns and idx < len(trns) else 255
                rgba[x * 4:x * 4 + 4] = bytes(rgb) + bytes((alpha,))
        rows.append(rgba)
    return width, height, rows


def png_write(path, width, height, rows):
    """Write RGBA rows as a PNG (filter type 0)."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    out = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(out)


def png_crop(path, out, width, height):
    w, h, rows = png_read(path)
    width, height = min(width, w), min(height, h)
    png_write(out, width, height, [r[:width * 4] for r in rows[:height]])


def png_downscale(path, out, width, height):
    """Area-average downscale (premultiplied alpha) — good enough for icon sizes."""
    w, h, rows = png_read(path)
    sx, sy = w / float(width), h / float(height)
    result = []
    for oy in range(height):
        y0, y1 = int(oy * sy), max(int(oy * sy) + 1, int((oy + 1) * sy))
        line = bytearray(width * 4)
        for ox in range(width):
            x0, x1 = int(ox * sx), max(int(ox * sx) + 1, int((ox + 1) * sx))
            r = g = b = a = n = 0
            for yy in range(y0, min(y1, h)):
                row = rows[yy]
                for xx in range(x0, min(x1, w)):
                    k = xx * 4
                    al = row[k + 3]
                    r += row[k] * al
                    g += row[k + 1] * al
                    b += row[k + 2] * al
                    a += al
                    n += 1
            if a:
                line[ox * 4:ox * 4 + 4] = bytes((r // a, g // a, b // a, a // max(n, 1)))
        result.append(line)
    png_write(out, width, height, result)


def png_ink_bbox(path, threshold=24, background=None):
    """Bounding box (x0, y0, x1, y1) of non-background pixels, or None if blank.

    With a transparent render, 'ink' is any pixel with alpha > threshold. With an opaque render, pass the background
    RGB tuple and 'ink' is any pixel that differs from it by more than the threshold.
    """
    w, h, rows = png_read(path)
    x0, y0, x1, y1 = w, h, -1, -1
    for y, row in enumerate(rows):
        for x in range(w):
            k = x * 4
            if background is None:
                ink = row[k + 3] > threshold
            else:
                ink = row[k + 3] > threshold and (abs(row[k] - background[0]) + abs(row[k + 1] - background[1])
                                                  + abs(row[k + 2] - background[2])) > threshold * 3
            if ink:
                if x < x0:
                    x0 = x
                if x > x1:
                    x1 = x
                if y < y0:
                    y0 = y
                if y > y1:
                    y1 = y
    if x1 < 0:
        return None
    return (x0, y0, x1 + 1, y1 + 1)
