#!/usr/bin/env python3
"""Presentation board for one Round 2 direction, built from a JSON spec.

  board.py 05-directions/a/spec.json -o 05-directions/board-a.html --png
  board.py --list-mockups

Sections: header (direction, rationale, nouns) · the mark on light and dark · palette · typography and lockups ·
brand family · brand pattern · the hat ("would you wear it?") · mockups in use.

Spec format: templates/direction-spec.example.json. Paths are relative to the spec file. Colours may be HEX values or
palette roles (primary, accent, dark, light). The wordmark uses a Google Fonts family loaded over the network; if it
can't load, the board falls back to a system font, so check the PNG.
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import quote_plus

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgkit  # noqa: E402
import render  # noqa: E402
import pattern as patternlib  # noqa: E402

W = 1600
PAD = 72
INNER = W - 2 * PAD
GAP = 24
UI = "-apple-system, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MOCKUPS = {
    "card": "business cards, front and back",
    "app-icon": "app icon on a phone home screen",
    "social": "social profile avatar",
    "sign": "shopfront fascia sign",
    "tote": "canvas tote bag",
}


# ---------------------------------------------------------------- spec helpers

class Board:
    def __init__(self, spec_path):
        self.path = Path(spec_path)
        self.base = self.path.parent
        self.spec = json.loads(self.path.read_text(encoding="utf-8"))
        s = self.spec
        self.roles = self._roles(s.get("palette") or [])
        self.mark = self._svg(s.get("mark"), required=True)
        dark = self._svg(s.get("mark_on_dark"))
        self.mark_dark = dark or svgkit.recolor(self.mark, self.roles["light"])
        tf = s.get("typeface") or {}
        self.family = tf.get("family") or "Inter"
        self.weight = int(tf.get("weight") or 700)
        self.case = {"upper": "uppercase", "lower": "lowercase"}.get((tf.get("case") or "").lower(), "none")
        self.tracking = tf.get("tracking") or "0"
        self.licence = tf.get("licence") or ""
        wm = s.get("wordmark") or {}
        self.name = wm.get("text") or s.get("brand") or "Brand"
        self.secondary = wm.get("secondary") or ""

    def _roles(self, palette):
        roles = {}
        for p in palette:
            if p.get("role") and p["role"] not in roles:
                roles[p["role"]] = p["hex"]
        hexes = [p["hex"] for p in palette] or ["#1A1A1A"]
        roles.setdefault("primary", hexes[0])
        roles.setdefault("accent", hexes[1] if len(hexes) > 1 else roles["primary"])
        darkest = min(hexes, key=svgkit.luminance)
        lightest = max(hexes, key=svgkit.luminance)
        roles.setdefault("dark", darkest if svgkit.luminance(darkest) < 0.08 else "#161616")
        roles.setdefault("light", lightest if svgkit.luminance(lightest) > 0.7 else "#FAF9F6")
        return roles

    def colour(self, value, default):
        if not value:
            return self.roles.get(default, default)
        return self.roles.get(value, value)

    def _svg(self, rel, required=False):
        if not rel:
            if required:
                raise SystemExit("spec is missing a required SVG path")
            return None
        p = (self.base / rel)
        if not p.exists():
            if required:
                raise SystemExit("SVG not found: %s" % p)
            print("warning: %s not found, skipped" % p, file=sys.stderr)
            return None
        return svgkit.read(p)

    # ------------------------------------------------------------ building blocks

    def font_links(self):
        fam = quote_plus(self.family)
        links = ['<link rel="preconnect" href="https://fonts.googleapis.com">',
                 '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>']
        weights = [self.weight] if self.weight == 400 else [self.weight, 400]
        for wgt in weights:  # one link per weight: an unavailable weight can't break the other
            links.append('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=%s:wght@%d&display=block">'
                         % (fam, wgt))
        return "\n".join(links)

    def font_css(self, weight=None):
        return ("font-family:'%s', %s; font-weight:%d; letter-spacing:%s; text-transform:%s"
                % (self.family, UI, weight or self.weight, self.tracking, self.case))

    def img(self, svg, h, extra=""):
        return '<img src="%s" style="height:%dpx;width:auto;display:block%s" alt="">' % (svgkit.data_uri(svg), h, extra)

    def words(self, size, color, align="left"):
        sec = ""
        if self.secondary:
            sec = ('<div style="font-family:\'%s\', %s;font-weight:400;font-size:%dpx;letter-spacing:0.32em;'
                   'text-transform:uppercase;margin-top:%dpx;opacity:.9">%s</div>'
                   % (self.family, UI, max(10, int(size * 0.3)), max(2, int(size * 0.12)), svgkit.esc(self.secondary)))
        return ('<div style="color:%s;text-align:%s;line-height:1"><div style="%s;font-size:%dpx;white-space:nowrap">'
                '%s</div>%s</div>' % (color, align, self.font_css(), size, svgkit.esc(self.name), sec))

    def lockup(self, kind, mark_svg, text_color, mark_h):
        custom = (self.spec.get("lockups") or {}).get(kind)
        if custom:
            svg = self._svg(custom)
            if svg:
                return '<div class="fit">%s</div>' % self.img(svg, int(mark_h * (1.0 if kind == "horizontal" else 1.6)))
        if kind == "horizontal":
            return ('<div class="fit" style="display:inline-flex;align-items:center;gap:%dpx">%s%s</div>'
                    % (int(mark_h * 0.3), self.img(mark_svg, mark_h), self.words(int(mark_h * 0.5), text_color)))
        return ('<div class="fit" style="display:inline-flex;flex-direction:column;align-items:center;gap:%dpx">%s%s</div>'
                % (int(mark_h * 0.22), self.img(mark_svg, mark_h), self.words(int(mark_h * 0.36), text_color, "center")))

    # ------------------------------------------------------------ mockups

    def hat_svg(self, cap, thread, mark_svg):
        stitch = "#FFFFFF" if svgkit.luminance(cap) < 0.35 else "#000000"
        mark = svgkit.nest(mark_svg, 228, 124, 144, 144, "hat-")
        crown = "M92 332 C92 168 184 66 300 66 C416 66 508 168 508 332 Z"
        brim = "M108 316 C196 296 404 296 492 316 C496 352 440 398 300 404 C160 398 104 352 108 316 Z"
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 600 470">'
            '<defs>'
            '<linearGradient id="hs" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".30"/>'
            '<stop offset=".35" stop-color="#000" stop-opacity="0"/><stop offset=".7" stop-color="#000" stop-opacity=".05"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".34"/></linearGradient>'
            '<radialGradient id="hh" cx=".38" cy=".2" r=".6"><stop offset="0" stop-color="#fff" stop-opacity=".24"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="bs" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity=".04"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".38"/></linearGradient>'
            '<filter id="emb" x="-10%%" y="-10%%" width="120%%" height="120%%"><feDropShadow dx="0" dy="1.4" '
            'stdDeviation="0.9" flood-color="#000" flood-opacity=".38"/></filter>'
            '</defs>'
            '<ellipse cx="300" cy="414" rx="210" ry="16" fill="#000" opacity=".14"/>'
            '<path d="%(crown)s" fill="%(cap)s"/><path d="%(crown)s" fill="url(#hs)"/><path d="%(crown)s" fill="url(#hh)"/>'
            '<g fill="none" stroke="#000" stroke-opacity=".3" stroke-width="2.2">'
            '<path d="M300 70 C246 118 200 214 186 330"/><path d="M300 70 C354 118 400 214 414 330"/></g>'
            '<g fill="none" stroke="%(stitch)s" stroke-opacity=".28" stroke-width="1.4" stroke-dasharray="5 5">'
            '<path d="M291 77 C239 125 195 216 181 330"/><path d="M309 77 C361 125 405 216 419 330"/></g>'
            '<circle cx="212" cy="172" r="4.5" fill="#000" fill-opacity=".35"/>'
            '<circle cx="388" cy="172" r="4.5" fill="#000" fill-opacity=".35"/>'
            '<g filter="url(#emb)">%(mark)s</g>'
            '<circle cx="300" cy="68" r="10" fill="%(cap)s" stroke="#000" stroke-opacity=".3" stroke-width="2"/>'
            '<path d="%(brim)s" fill="%(cap)s"/><path d="%(brim)s" fill="url(#bs)"/>'
            '<path d="M110 318 C198 298 402 298 490 318" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="2"/>'
            '<g fill="none" stroke="%(stitch)s" stroke-opacity=".25" stroke-width="1.4" stroke-dasharray="6 5">'
            '<path d="M124 334 C176 368 424 368 476 334"/><path d="M136 352 C196 384 404 384 464 352"/></g>'
            '</svg>' % {"crown": crown, "brim": brim, "cap": cap, "stitch": stitch, "mark": mark})

    def mockup(self, kind, h):
        r = self.roles
        p, light, dark = r["primary"], r["light"], r["dark"]
        if kind == "card":
            back = ('<div style="position:absolute;left:6%%;top:9%%;width:290px;height:166px;background:%s;'
                    'border-radius:6px;box-shadow:0 18px 40px rgba(0,0,0,.18);transform:rotate(-4deg);padding:22px;'
                    'box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between">'
                    '<div style="display:flex">%s</div><div style="font:12px/1.5 %s;color:%s;opacity:.8">'
                    'Firstname Lastname · Founder<br>hello@example.com</div></div>'
                    % (light, self.lockup("horizontal", self.mark, dark, 40), UI, dark))
            front = ('<div style="position:absolute;right:6%%;bottom:9%%;width:290px;height:166px;background:%s;'
                     'border-radius:6px;box-shadow:0 22px 44px rgba(0,0,0,.24);transform:rotate(3deg);display:flex;'
                     'align-items:center;justify-content:center">%s</div>' % (p, self.img(self.mark_dark, 84)))
            return '<div style="position:relative;height:%dpx;background:#E8E5E0">%s%s</div>' % (h, back, front)
        if kind == "app-icon":
            tiles = []
            for i in range(12):
                if i == 5:
                    tiles.append('<div style="text-align:center"><div style="width:84px;height:84px;border-radius:19px;'
                                 'background:%s;display:flex;align-items:center;justify-content:center;'
                                 'box-shadow:0 8px 20px rgba(0,0,0,.25)">%s</div><div style="font:13px %s;color:#fff;'
                                 'margin-top:8px">%s</div></div>' % (p, self.img(self.mark_dark, 52), UI,
                                                                    svgkit.esc(self.name[:12])))
                else:
                    tiles.append('<div style="text-align:center"><div style="width:84px;height:84px;border-radius:19px;'
                                 'background:rgba(255,255,255,.16)"></div><div style="height:12px;width:56px;margin:10px '
                                 'auto 0;border-radius:6px;background:rgba(255,255,255,.18)"></div></div>')
            return ('<div style="height:%dpx;background:linear-gradient(160deg,%s,%s);display:flex;align-items:center;'
                    'justify-content:center"><div style="display:grid;grid-template-columns:repeat(4,84px);gap:20px 22px">'
                    '%s</div></div>' % (h, dark, p, "".join(tiles)))
        if kind == "social":
            return ('<div style="height:%dpx;background:#EFEDEA;display:flex;align-items:center;justify-content:center">'
                    '<div style="width:78%%;background:#fff;border-radius:18px;padding:30px;box-sizing:border-box;'
                    'box-shadow:0 10px 30px rgba(0,0,0,.08);display:flex;gap:24px;align-items:center">'
                    '<div style="flex:none;width:132px;height:132px;border-radius:50%%;background:%s;display:flex;'
                    'align-items:center;justify-content:center">%s</div><div style="flex:1">'
                    '<div style="%s;font-size:26px;color:#111">%s</div><div style="font:15px %s;color:#777;margin:6px 0 16px">'
                    '@%s</div><div style="height:10px;border-radius:5px;background:#E6E3DF;margin-bottom:9px"></div>'
                    '<div style="height:10px;width:70%%;border-radius:5px;background:#E6E3DF"></div></div></div></div>'
                    % (h, p, self.img(self.mark_dark, 78), self.font_css(), svgkit.esc(self.name), UI,
                       svgkit.esc(self.name.lower().replace(" ", ""))))
        if kind == "sign":
            return ('<div style="height:%dpx;background:#2B2A29;position:relative;overflow:hidden">'
                    '<div style="position:absolute;inset:0;background:repeating-linear-gradient(0deg,rgba(255,255,255,.04) 0 2px,'
                    'transparent 2px 34px)"></div>'
                    '<div style="position:absolute;left:7%%;right:7%%;top:12%%;height:34%%;background:%s;border-radius:4px;'
                    'box-shadow:0 14px 30px rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center">%s</div>'
                    '<div style="position:absolute;left:7%%;right:7%%;top:54%%;bottom:0;display:flex;gap:14px">'
                    '<div style="flex:2;background:linear-gradient(180deg,#5d6b72,#38434a);border:8px solid #1c1c1c"></div>'
                    '<div style="flex:1;background:#3a2f27;border:8px solid #1c1c1c"></div></div></div>'
                    % (h, p, self.lockup("horizontal", self.mark_dark, light, 70)))
        if kind == "tote":
            canvas = "#E9E2D2" if svgkit.contrast("#E9E2D2", dark) > 4 else light
            return ('<div style="height:%dpx;background:%s;display:flex;align-items:flex-end;justify-content:center;'
                    'position:relative">'
                    '<div style="position:absolute;left:50%%;bottom:%dpx;width:150px;height:150px;margin-left:-75px;'
                    'border:12px solid %s;border-bottom:none;border-radius:75px 75px 0 0;box-sizing:border-box"></div>'
                    '<div style="width:300px;height:%dpx;margin-bottom:24px;background:%s;border-radius:4px 4px 10px 10px;'
                    'box-shadow:0 16px 34px rgba(0,0,0,.18);display:flex;align-items:center;justify-content:center">%s</div>'
                    '</div>' % (h, r["accent"] if svgkit.contrast(r["accent"], canvas) > 1.6 else "#D9D4CB",
                                24 + int(h * 0.62) - 20, canvas, int(h * 0.62), canvas,
                                self.lockup("stacked", self.mark, dark, 84)))
        raise SystemExit("unknown mockup: %s (use --list-mockups)" % kind)

    # ------------------------------------------------------------ page

    def section(self, number, title, body_h, body):
        return ('<section style="height:%dpx"><div class="label"><span>%02d</span>%s</div>'
                '<div style="height:%dpx;position:relative">%s</div></section>'
                % (48 + body_h, number, svgkit.esc(title), body_h, body))

    def build(self):
        s, r = self.spec, self.roles
        p, light, dark, accent = r["primary"], r["light"], r["dark"], r["accent"]
        parts, heights = [], []

        def add(html, h):
            parts.append(html)
            heights.append(h)

        nouns = " · ".join(svgkit.esc(n) for n in (s.get("nouns") or []))
        add('<header style="height:240px"><div class="kicker">%s · Direction %s</div><h1>%s</h1>'
            '<p class="rationale">%s</p>%s</header>'
            % (svgkit.esc(s.get("brand", "")), svgkit.esc(s.get("direction", "")), svgkit.esc(s.get("title", "")),
               svgkit.esc(s.get("rationale", "")), ('<p class="nouns">Built from: %s</p>' % nouns) if nouns else ""),
            240)

        n = 1
        hero = ('<div style="display:flex;gap:%dpx;height:100%%">'
                '<div class="panel" style="background:%s">%s</div><div class="panel" style="background:%s">%s</div></div>'
                % (GAP, light, self.img(self.mark, 300), p, self.img(self.mark_dark, 300)))
        add(self.section(n, "The mark", 520, hero), 568)

        n += 1
        sw = []
        for item in (s.get("palette") or []):
            hx = item["hex"]
            ink = svgkit.readable_on(hx)
            rgb = ", ".join(str(c) for c in svgkit.hex_to_rgb(hx))
            sw.append('<div class="swatch" style="background:%s;color:%s"><b>%s</b><span>%s</span><span>RGB %s</span>'
                      '<span class="role">%s · on light %.1f:1 · on dark %.1f:1</span></div>'
                      % (hx, ink, svgkit.esc(item.get("name", "")), hx.upper(), rgb, svgkit.esc(item.get("role", "")),
                         svgkit.contrast(hx, light), svgkit.contrast(hx, dark)))
        add(self.section(n, "Colour", 190, '<div style="display:flex;gap:12px;height:100%%">%s</div>' % "".join(sw)), 238)

        n += 1
        specimen = ('<div class="panel col" style="flex:0 0 420px;background:#fff;align-items:flex-start;padding:36px;'
                    'box-sizing:border-box;justify-content:space-between">'
                    '<div style="font-family:\'%s\', %s;font-weight:%d;font-size:120px;line-height:1;color:%s">Aa</div>'
                    '<div><div style="font:600 20px %s;color:#111">%s</div><div style="font:14px/1.5 %s;color:#666">'
                    'Weight %d%s</div><div style="font-family:\'%s\', %s;font-size:20px;line-height:1.4;color:#222;'
                    'margin-top:14px">ABCDEFGHIJKLM<br>nopqrstuvwxyz<br>0123456789 &amp;!?</div></div></div>'
                    % (self.family, UI, self.weight, dark, UI, svgkit.esc(self.family), UI, self.weight,
                       (" · " + svgkit.esc(self.licence)) if self.licence else "", self.family, UI))
        horizontal = '<div class="panel" style="flex:1;background:%s">%s</div>' % (
            light, self.lockup("horizontal", self.mark, dark, 104))
        stacked = '<div class="panel" style="flex:0 0 380px;background:%s">%s</div>' % (
            p, self.lockup("stacked", self.mark_dark, light, 110))
        add(self.section(n, "Typography & lockups", 420,
                         '<div style="display:flex;gap:%dpx;height:100%%">%s%s%s</div>' % (GAP, specimen, horizontal,
                                                                                         stacked)), 468)

        n += 1
        tiles = [("Mark", light, self.img(self.mark, 150)), ("Reversed", p, self.img(self.mark_dark, 150)),
                 ("Wordmark", light, '<div class="fit">%s</div>' % self.words(46, dark, "center"))]
        for item in (s.get("family") or []):
            svg = self._svg(item.get("svg"))
            if svg:
                tiles.append((item.get("label", ""), self.colour(item.get("bg"), "light"), self.img(svg, 150)))
        tiles = tiles[:6]
        fam = "".join('<div class="tile"><div class="panel" style="background:%s;height:228px">%s</div>'
                      '<div class="cap">%s</div></div>' % (bg, body, svgkit.esc(label)) for label, bg, body in tiles)
        add(self.section(n, "Brand family", 270, '<div style="display:flex;gap:16px;height:100%%">%s</div>' % fam), 318)

        n += 1
        ps = s.get("pattern") or {}
        if ps.get("svg") and self._svg(ps["svg"]):
            pat_svg = self._svg(ps["svg"])
        else:
            marks = [m for m in (self._svg(x) for x in (ps.get("marks") or [])) if m] or [self.mark]
            pat_svg = patternlib.build_pattern(
                marks, ps.get("layout", "halfdrop"), float(ps.get("tile", 140)), float(ps.get("scale", 0.5)),
                float(ps.get("rotate", 0)), self.colour(ps.get("color"), "accent"), self.colour(ps.get("bg"), "primary"),
                float(ps.get("opacity", 1)), INNER, 420)
        add(self.section(n, "Brand pattern", 420, '<img src="%s" style="width:100%%;height:100%%;object-fit:cover;'
                                                  'display:block;border-radius:4px" alt="">' % svgkit.data_uri(pat_svg)),
            468)

        n += 1
        hs = s.get("hat") or {}
        cap, thread = self.colour(hs.get("cap"), "dark"), self.colour(hs.get("thread"), "light")
        hat_mark = self._svg(hs.get("mark")) if hs.get("mark") else svgkit.recolor(self.mark, thread)
        hat = ('<div style="display:flex;height:100%%;background:#ECE9E4;border-radius:4px">'
               '<div style="flex:0 0 900px;display:flex;align-items:center;justify-content:center">'
               '<img src="%s" style="height:520px;width:auto" alt=""></div>'
               '<div style="flex:1;display:flex;flex-direction:column;justify-content:center;padding-right:56px">'
               '<div style="font:700 54px/1.05 %s;color:#141414">Would you<br>wear it?</div>'
               '<p style="font:17px/1.55 %s;color:#555;margin:20px 0 0">If you\'d proudly wear it on a cap, the mark '
               'carries meaning beyond the business card.</p><p style="font:14px %s;color:#888;margin-top:18px">'
               'Cap %s · thread %s</p></div></div>'
               % (svgkit.data_uri(self.hat_svg(cap, thread, hat_mark)), UI, UI, UI, cap.upper(), thread.upper()))
        add(self.section(n, "The hat test", 580, hat), 628)

        kinds = [k for k in (s.get("mockups") or []) if k != "hat"]
        if kinds:
            n += 1
            rows = [kinds[i:i + 3] for i in range(0, len(kinds), 3)]
            row_h = 420
            body = "".join('<div style="display:flex;gap:%dpx;height:%dpx;margin-bottom:%dpx">%s</div>' % (
                GAP, row_h, GAP, "".join('<div style="flex:1;border-radius:4px;overflow:hidden">%s</div>'
                                         % self.mockup(k, row_h) for k in row)) for row in rows)
            body_h = len(rows) * row_h + (len(rows) - 1) * GAP
            add(self.section(n, "In use", body_h, body), body_h + 48)

        add('<footer>%s · Direction %s — %s · Round 2 concept, not final artwork</footer>'
            % (svgkit.esc(s.get("brand", "")), svgkit.esc(s.get("direction", "")), svgkit.esc(s.get("title", ""))), 40)

        height = PAD * 2 + sum(heights) + 44 * (len(heights) - 1)
        css = """
*{box-sizing:border-box} html,body{margin:0;background:#F7F6F3}
body{width:%(W)dpx;height:%(H)dpx;padding:%(PAD)dpx;font-family:%(UI)s;color:#141414;overflow:hidden}
body>*{margin-bottom:44px} body>*:last-child{margin-bottom:0}
.kicker{font-size:15px;letter-spacing:.14em;text-transform:uppercase;color:#888}
h1{font-size:60px;line-height:1.05;margin:12px 0 16px;font-weight:700}
.rationale{font-size:21px;line-height:1.5;max-width:1100px;margin:0;color:#333}
.nouns{font-size:15px;color:#888;margin:14px 0 0}
.label{height:48px;font-size:14px;letter-spacing:.14em;text-transform:uppercase;color:#777;display:flex;gap:14px}
.label span{color:#bbb}
.panel{flex:1;display:flex;align-items:center;justify-content:center;border-radius:4px;overflow:hidden;position:relative}
.col{flex-direction:column}
.swatch{flex:1;border-radius:4px;padding:22px;display:flex;flex-direction:column;justify-content:flex-end;gap:4px;font-size:15px}
.swatch b{font-size:19px;margin-bottom:6px} .swatch .role{opacity:.75;font-size:13px;margin-top:6px}
.tile{flex:1;display:flex;flex-direction:column} .cap{font-size:14px;color:#777;margin-top:12px}
.fit{transform-origin:center center}
footer{height:40px;font-size:14px;color:#999;border-top:1px solid #E2E0DC;padding-top:16px}
""" % {"W": W, "H": height, "PAD": PAD, "UI": UI}
        script = """<script>
function fit(){document.querySelectorAll('.fit').forEach(function(el){var p=el.parentElement;
var s=Math.min(1,(p.clientWidth*0.86)/el.scrollWidth,(p.clientHeight*0.8)/el.scrollHeight);el.style.transform='scale('+s+')';});}
if(document.fonts&&document.fonts.ready){document.fonts.ready.then(fit);}else{window.addEventListener('load',fit);}
window.addEventListener('load',fit);
</script>"""
        html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="page-size" content="%dx%d">'
                '<meta name="viewport" content="width=%d"><title>%s — Direction %s</title>%s<style>%s</style></head>'
                '<body>%s%s</body></html>'
                % (W, height, W, svgkit.esc(s.get("brand", "")), svgkit.esc(s.get("direction", "")), self.font_links(),
                   css, "\n".join(parts), script))
        return html, height


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?", help="direction spec JSON")
    ap.add_argument("-o", "--output", default=None, help="output HTML (default: board.html next to the spec)")
    ap.add_argument("--png", action="store_true", help="also screenshot the board to PNG (needs Chrome/Chromium)")
    ap.add_argument("--list-mockups", action="store_true")
    a = ap.parse_args()
    if a.list_mockups:
        print("hat        the hat test (always included)")
        for k, v in MOCKUPS.items():
            print("%-10s %s" % (k, v))
        return 0
    if not a.spec:
        ap.error("spec required")
    board = Board(a.spec)
    html, height = board.build()
    out = svgkit.write(a.output or (Path(a.spec).parent / "board.html"), html)
    print("%s  (%dx%d)" % (out, W, height))
    if a.png:
        png = out.with_suffix(".png")
        used = render.render_html(out, png, W, height)
        print("%s  (%s)" % (png, used) if used else "PNG not rendered: needs Chrome/Chromium/Edge (open the HTML instead)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
