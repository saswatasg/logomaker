#!/usr/bin/env python3
"""Sanitise, optimise and quality-filter candidate SVGs into the library folder.

  python3 -I tools/library/clean.py CANDIDATES.jsonl [more.jsonl ...] --lib LIBRARY_DIR --out meta/cleaned.jsonl

For every candidate (see import_github.py / commons_download.py for the format) the SVG is parsed and rebuilt:
  removed   scripts, event handlers, foreignObject, external links, editor metadata (Inkscape, Illustrator,
            Sodipodi, RDF), comments, titles, unused ids, width/height on the root
  rejected  entity declarations, embedded or linked images, live text (font-dependent), external <use>/CSS imports,
            no drawable content, extreme aspect ratios, auto-traced complexity, files over 300 KB after cleaning
  kept      a viewBox (derived from width/height when missing), coordinates rounded to 3-4 decimals
Exact duplicates (same cleaned bytes) are dropped. The output JSONL has one row per candidate with status ok/reject.
"""
import argparse
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read_jsonl, slugify  # noqa: E402

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", XLINK)
PREFIX = {"simple-icons": "si", "gilbarbara-logos": "gl", "devicon": "dv", "wikimedia-commons": "wc"}
DRAWABLE = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "use"}
DROP_TAGS = {"metadata", "script", "foreignObject", "title", "desc"}
TEXT_TAGS = {"text", "tspan", "textPath", "flowRoot", "flowPara", "flowRegion"}
UNITS = {"": 1.0, "px": 1.0, "pt": 4.0 / 3.0, "pc": 16.0, "mm": 96 / 25.4, "cm": 96 / 2.54, "in": 96.0}
NUM_ATTRS = {"d", "points", "transform", "gradientTransform", "patternTransform", "x", "y", "x1", "y1", "x2", "y2",
             "cx", "cy", "r", "rx", "ry", "fx", "fy", "width", "height", "stroke-width", "viewBox"}
MAX_IN, MAX_OUT = 400 * 1024, 300 * 1024


class Reject(Exception):
    pass


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def ns(tag):
    return tag[1:].split("}", 1)[0] if isinstance(tag, str) and tag.startswith("{") else ""


def length(value):
    m = re.match(r"^\s*([0-9.]+(?:e[-+]?\d+)?)\s*([a-z%]*)\s*$", value or "", re.I)
    if not m or m.group(2) == "%":
        return None
    return float(m.group(1)) * UNITS.get(m.group(2).lower(), 1.0)


def round_numbers(text, decimals):
    return re.sub(r"-?\d*\.\d{%d,}(?:e[-+]?\d+)?" % (decimals + 1),
                  lambda m: ("%.*f" % (decimals, float(m.group(0)))).rstrip("0").rstrip(".") or "0", text)


def clean_svg(raw):
    if len(raw) > MAX_IN:
        raise Reject("over 400 KB")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    if re.search(r"<!ENTITY", text, re.I):
        # Illustrator declares namespace shortcuts as entities (<!ENTITY ns_svg "http://...">). Expand simple,
        # non-nested ones by plain text substitution; anything else (nesting, markup, huge values) is rejected.
        decls = re.findall(r"<!ENTITY\s+([\w.-]+)\s+(?:\"([^\"]*)\"|'([^']*)')\s*>", text)
        if len(decls) != len(re.findall(r"<!ENTITY", text)) or len(decls) > 40:
            raise Reject("entity declarations")
        values = {}
        for name, v1, v2 in decls:
            value = v1 or v2
            if len(value) > 300 or "&" in value or "<" in value or "%" in value:
                raise Reject("entity declarations")
            values[name] = value
        text = re.sub(r"<!DOCTYPE[^>\[]*(\[.*?\])?\s*>", "", text, count=1, flags=re.I | re.S)
        text = re.sub(r"&([\w.-]+);", lambda m: values.get(m.group(1), m.group(0)), text)
    text = re.sub(r"<!DOCTYPE[^>\[]*(\[[^\]]*\])?\s*>", "", text, flags=re.I | re.S)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise Reject("not well-formed XML (%s)" % str(e)[:40])
    if local(root.tag) != "svg" or ns(root.tag) != SVG:
        raise Reject("root is not an SVG element")

    # 1. structural sanitising
    def walk(parent):
        for child in list(parent):
            tag = local(child.tag)
            if not isinstance(child.tag, str):
                parent.remove(child)
                continue
            if ns(child.tag) != SVG or tag in DROP_TAGS:
                parent.remove(child)
                continue
            if tag == "image":
                raise Reject("embedded/linked image")
            if tag in TEXT_TAGS:
                if "".join(child.itertext()).strip():
                    raise Reject("live text (font-dependent)")
                parent.remove(child)
                continue
            if tag == "a":
                child.tag = "{%s}g" % SVG
            if tag == "style":
                css = child.text or ""
                if re.search(r"@import|url\(\s*['\"]?(?!#)|javascript:|expression\(", css, re.I):
                    raise Reject("external CSS reference")
                if "@font-face" in css:
                    raise Reject("embedded font")
            walk(child)
    walk(root)

    for el in root.iter():
        for key in list(el.attrib):
            kns, kname = ns(key), local(key)
            value = el.attrib[key]
            if kns not in ("", XLINK):
                del el.attrib[key]
            elif kname.lower().startswith("on"):
                del el.attrib[key]
            elif kname == "href":
                if not value.startswith("#"):
                    if local(el.tag) in ("use", "pattern", "linearGradient", "radialGradient", "filter"):
                        raise Reject("external reference")
                    del el.attrib[key]
            elif re.search(r"javascript:|url\(\s*['\"]?(?!#)", value, re.I):
                raise Reject("external url() in attribute")
            elif kname == "style" and re.search(r"font-family|font-size", value) and local(el.tag) in TEXT_TAGS:
                pass
        if el.text and not el.text.strip() and local(el.tag) != "style":
            el.text = None
        if el.tail and not el.tail.strip():
            el.tail = None

    # 2. drawable content
    tags = [local(el.tag) for el in root.iter()]
    if not any(t in DRAWABLE for t in tags):
        raise Reject("no drawable shapes")

    # 3. viewBox
    vb = root.get("viewBox")
    if vb:
        parts = [p for p in re.split(r"[\s,]+", vb.strip()) if p]
        try:
            minx, miny, vw, vh = (float(p) for p in parts)
        except ValueError:
            raise Reject("bad viewBox")
    else:
        w, h = length(root.get("width")), length(root.get("height"))
        if not (w and h):
            raise Reject("no viewBox and no usable width/height")
        # without a viewBox, user units are px: convert physical units to px
        minx, miny, vw, vh = 0.0, 0.0, w, h
        root.set("viewBox", "0 0 %g %g" % (vw, vh))
    if vw <= 0 or vh <= 0:
        raise Reject("empty viewBox")
    aspect = vw / vh
    if aspect > 12 or aspect < 1 / 12.0:
        raise Reject("extreme aspect ratio %.1f" % aspect)
    for key in ("width", "height", "x", "y", "version", "enable-background", "preserveAspectRatio"):
        root.attrib.pop(key, None)

    # 4. drop unreferenced ids
    serial = ET.tostring(root, encoding="unicode")
    used = set(re.findall(r"url\(\s*['\"]?#([^)'\"\s]+)", serial)) | set(re.findall(r'href="#([^"]+)"', serial))
    for el in root.iter():
        if "id" in el.attrib and el.attrib["id"] not in used:
            del el.attrib["id"]

    # 5. numbers
    decimals = 3 if max(vw, vh) >= 100 else (4 if max(vw, vh) >= 10 else 5)
    for el in root.iter():
        for key in list(el.attrib):
            if local(key) in NUM_ATTRS:
                v = re.sub(r"\s+", " ", el.attrib[key]).strip()
                el.attrib[key] = round_numbers(v, decimals)

    out = ET.tostring(root, encoding="unicode")
    out = re.sub(r">\s+<", "><", out)
    if len(out.encode("utf-8")) > MAX_OUT:
        raise Reject("over 300 KB after cleaning")
    numbers = len(re.findall(r"-?\d*\.?\d+", " ".join(el.get("d", "") + " " + el.get("points", "")
                                                       for el in root.iter())))
    elements = len(tags)
    if elements > 4000 or numbers > 60000:
        raise Reject("too complex (%d elements, %d numbers): likely auto-traced" % (elements, numbers))
    stats = {"bytes": len(out.encode("utf-8")), "elements": elements, "numbers": numbers, "aspect": round(aspect, 3),
             "gradients": sum(1 for t in tags if t in ("linearGradient", "radialGradient")),
             "masks": sum(1 for t in tags if t in ("mask", "clipPath")), "styles": "style" in tags}
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + out + "\n", stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates", nargs="+")
    ap.add_argument("--lib", required=True, help="library folder (svg/ is written inside it)")
    ap.add_argument("--out", required=True, help="cleaned.jsonl")
    a = ap.parse_args()
    lib = Path(a.lib)
    rows = []
    for c in a.candidates:
        rows += read_jsonl(c)
    seen_hash, seen_id = {}, set()
    out_rows, reasons = [], {}
    for r in rows:
        r = dict(r)
        try:
            raw = Path(r["raw_path"]).read_bytes()
            svg, stats = clean_svg(raw)
        except Reject as e:
            r.update(status="reject", reason=str(e))
            key = re.sub(r"[\d.]+$", "", str(e).split(" (")[0]).strip()
            reasons[key] = reasons.get(key, 0) + 1
            out_rows.append(r)
            continue
        except Exception as e:  # anything unexpected: reject, never crash the batch
            r.update(status="reject", reason="error: %s" % str(e)[:60])
            reasons["error"] = reasons.get("error", 0) + 1
            out_rows.append(r)
            continue
        digest = hashlib.sha1(svg.encode("utf-8")).hexdigest()
        if digest in seen_hash:
            r.update(status="reject", reason="duplicate of %s" % seen_hash[digest])
            reasons["duplicate"] = reasons.get("duplicate", 0) + 1
            out_rows.append(r)
            continue
        base = "%s-%s" % (PREFIX[r["source"]], slugify(r.get("slug") or r["name"], 70))
        lib_id, n = base, 2
        while lib_id in seen_id:
            lib_id, n = "%s-%d" % (base, n), n + 1
        seen_id.add(lib_id)
        seen_hash[digest] = lib_id
        shard = lib_id.split("-", 1)[1][:1] or "_"
        rel = "svg/%s/%s/%s.svg" % (r["source"], shard, lib_id)
        dest = lib / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(svg, encoding="utf-8")
        r.update(status="ok", id=lib_id, file=rel, sha1=digest, **stats)
        out_rows.append(r)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out_rows), encoding="utf-8")
    ok = sum(1 for x in out_rows if x["status"] == "ok")
    print("cleaned %d of %d" % (ok, len(out_rows)))
    for k, v in sorted(reasons.items(), key=lambda kv: -kv[1]):
        print("  reject %-45s %d" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
