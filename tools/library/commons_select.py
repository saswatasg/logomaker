#!/usr/bin/env python3
"""Choose the best Commons logos to download.

Score: used in Wikipedia articles (strongest signal that the file is the brand's real, current logo) and on how
many wikis, minus penalties for historical / variant / tiny / heavy files. At most two files per brand, and no
industry may take more than --cap of the picks, so the library stays varied.

  python3 -I tools/library/commons_select.py meta/commons-meta.jsonl --target 23500 --out meta/commons-selected.jsonl
"""
import argparse
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read_jsonl  # noqa: E402
from industries import classify  # noqa: E402

YEAR = re.compile(r"\b(1[89]\d\d|20[0-3]\d)s?\b")
HISTORIC = re.compile(r"\b(old|former|historic|historical|vintage|retro|previous|defunct|until|pre|1st|first|"
                      r"original)\b", re.I)
VARIANT = re.compile(r"\b(alt|alternate|alternative|variant|negative|inverted|white|black|mono|monochrome|"
                     r"grayscale|greyscale|outline|simplified|simple|small|version|v\d|draft|unofficial|fan|"
                     r"concept|proposal|parody|wikiproject|userbox)\b", re.I)
NOISE = re.compile(r"\b(logo|logos|logotype|logotipo|logotip|wordmark|emblem|symbol|icon|svg|official|current|new|"
                   r"full|colou?r|horizontal|vertical|stacked|text|with|and|the|of|de|del|la|le|el|y|e|und)\b", re.I)


# Tagged as trademarked text logos on Commons, but not brand marks: transit line icons, route bullets, signage,
# flags, heraldry, seals, pictograms, plates, unidentified files.
NOT_BRAND_CAT = re.compile(r"icons/|\bbullets?\b|route (marker|sign|number|shield)|\broutes?\b|line (symbols?|icons?|"
                           r"logos? of lines)|lines? of the|\bsignage\b|\bsigns?\b|pictograms?|station names?|"
                           r"unidentified|\bflags?\b|coats? of arms|heraldry|\bseals?\b|license plates?|"
                           r"number plates?|road shields|highway shields|\bmaps?\b|diagrams?|three letter combinations|"
                           r"two letter combinations|platform|wayfinding", re.I)
NOT_BRAND_TITLE = re.compile(r"\b(flag|coat of arms|seal|bullet|route|pictogram|sign|line \d+|linie|ligne|"
                             r"l[ií]nea|icon)\b", re.I)


# Emblems of extremist and hate groups don't belong in a design reference set (and must never turn up on a
# client's look-alike sheet). Matched on Commons' own categories; anti-fascist organisations are kept.
EXTREMIST = re.compile(r"neo-?fascis|neo-?nazi|\bnazis?\b|nazism|national socialis|(?<!anti-)(?<!anti)(?<!anti )fascis|"
                       r"islamic state|\bisil\b|\bisis\b|al-qa[e']?ida|jihadis|terrorist (group|organi)|"
                       r"designated terrorist|white supremac|white nationalis|ku klux|golden dawn|hate groups?|"
                       r"\bfalang|ustaše|ustasha|iron guard|arrow cross|swastikas? (logos|flags)|nazi swastika", re.I)


def is_extremist(r):
    return bool(EXTREMIST.search(r["title"]) or any(EXTREMIST.search(c) for c in r.get("cats", [])))


def is_brand(r):
    return not (NOT_BRAND_TITLE.search(r["title"]) or any(NOT_BRAND_CAT.search(c) for c in r.get("cats", []))
                or is_extremist(r))


def brand_key(title):
    t = title.split(":", 1)[-1].rsplit(".", 1)[0]
    t = re.sub(r"[_()\[\],.\-–—:;'\"!]+", " ", t)
    t = YEAR.sub(" ", t)
    t = NOISE.sub(" ", t)
    t = VARIANT.sub(" ", t)
    t = HISTORIC.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def nice_name(title):
    t = title.split(":", 1)[-1].rsplit(".", 1)[0].replace("_", " ")
    t = re.sub(r"\s*\b(logo|logotype|wordmark|svg)\b\s*", " ", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" -–") or title


GENERIC_CAT = re.compile(r"\blogos?\b|\bsvg\b|\bicons?\b|\bwordmarks?\b|\bemblems?\b|\bsymbols?\b|\bby\b|\bfiles?\b|"
                         r"\bimages?\b|trademark|public domain|pd[- ]|typography|fonts?\b|\bcolou?rs?\b|\bblack\b|"
                         r"\bwhite\b|\bred\b|\bblue\b|\bgreen\b|\byellow\b|\borange\b|\bcompanies\b|\borganizations\b|"
                         r"\bbrands\b|^\d", re.I)


def has_own_category(r):
    """A category that names the brand itself (e.g. 'Union Bank of India') marks a notable, documented brand."""
    return any(not GENERIC_CAT.search(c) for c in r.get("cats", []))


def score(r):
    if r.get("uses") is not None:
        s = 3.0 * math.log1p(r.get("uses") or 0) + 1.0 * math.log1p(r.get("wikis") or 0)
    else:  # usage not fetched: use documentation signals instead
        s = (2.0 if has_own_category(r) else 0.0) + (1.0 if r.get("industries") else 0.0) \
            + (0.5 if r.get("countries") else 0.0)
    title = r["title"]
    if YEAR.search(title) or HISTORIC.search(title):
        s -= 1.5
    if VARIANT.search(title):
        s -= 0.7
    size = r.get("size") or 0
    if size < 1200:
        s -= 1.0
    if size > 150 * 1024:
        s -= 1.0
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("meta")
    ap.add_argument("--target", type=int, default=23500)
    ap.add_argument("--cap", type=float, default=0.16, help="max share of picks per industry")
    ap.add_argument("--per-brand", type=int, default=2)
    ap.add_argument("--max-kb", type=int, default=70, help="skip files larger than this (heavy files are often "
                                                           "over-detailed or auto-traced)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [r for r in read_jsonl(a.meta) if not r.get("missing") and r.get("url") and r.get("mime") == "image/svg+xml"]
    before = len(rows)
    rows = [r for r in rows if is_brand(r) and (r.get("size") or 0) <= a.max_kb * 1024]
    print("usable metadata rows: %d (dropped %d signage/route/flag/seal/unidentified or over-size files)"
          % (len(rows), before - len(rows)))
    for r in rows:
        r["industries"], r["countries"] = classify(r.get("cats", []), r["title"])
        r["score"] = score(r) + random.Random(r["title"]).random() * 0.01  # stable tie-break
        r["key"] = brand_key(r["title"])
    rows.sort(key=lambda r: -r["score"])
    per_brand, per_ind, picked = defaultdict(int), Counter(), []
    cap = int(a.cap * a.target)
    for r in rows:
        if len(picked) >= a.target:
            break
        if not r["key"] or per_brand[r["key"]] >= a.per_brand:
            continue
        inds = r["industries"] or ["(none)"]
        if any(per_ind[i] >= cap for i in inds if i != "(none)"):
            continue
        per_brand[r["key"]] += 1
        for i in inds:
            per_ind[i] += 1
        picked.append(r)
    out = []
    for r in picked:
        slug = r["title"].split(":", 1)[-1].rsplit(".", 1)[0]
        out.append({"source": "wikimedia-commons", "name": nice_name(r["title"]), "slug": slug, "title": r["title"],
                    "url": r["url"], "size": r.get("size"), "sha1": r.get("sha1"), "page": r.get("page"),
                    "license": "Public domain (PD-textlogo)", "source_url": r.get("page"),
                    "uses": r.get("uses"), "wikis": r.get("wikis"), "industries": r["industries"],
                    "countries": r["countries"], "tags": [c for c in r.get("cats", [])][:8], "variant": "logo",
                    "aliases": []})
    Path(a.out).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8")
    print("picked %d -> %s" % (len(out), a.out))
    known = [x for x in out if x["uses"] is not None]
    if known:
        print("used on Wikipedia: %d%% of %d with usage data" % (100 * sum(1 for x in known if x["uses"]) // len(known),
                                                                  len(known)))
    print("with an industry: %d%%" % (100 * sum(1 for x in out if x["industries"]) // max(len(out), 1)))
    for k, v in per_ind.most_common():
        print("  %-28s %6d" % (k, v))
    print("estimated download: %.0f MB" % (sum(x["size"] or 0 for x in out) / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
