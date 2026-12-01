# The reference library

`assets/library/` holds about 28,800 real-world logos as clean SVGs. Most are public-domain brand logos from
Wikimedia Commons, covering 26 industries and 149 countries. The rest come from the open collections Simple Icons,
gilbarbara/logos and devicon. Run `python3 scripts/library.py stats` to see exactly what's installed, and
`library.py industries` to see how many logos each industry has.

**These logos are trademarks of their owners.** The library exists to *study* and to *avoid*: to learn a category's
conventions, to check that a new mark isn't a look-alike, and to see how strong marks are built. Never copy, trace,
adapt or "remix" a library logo into new work.

## 1. When to use it in the process

| Step | Command | What to do with the result |
|---|---|---|
| **Step 1** (before the noun list) | `library.py summary --industry "<closest industry>" --sheet 01-category.svg --png` | Look at the sheet. Note the category's usual colours, shapes and recurring symbols, then flag those symbols as *(common)* on the noun list and record the conventions in `01-brief.md` |
| **Step 3** (optional) | `library.py search --industry … --shape square --random --limit 30 --sheet …` | Look at how category marks handle letterforms, negative space and containers. Learn the construction; don't borrow the idea |
| **Step 4** (before Gate D) | `library.py similar 04-round-1/mark-*.svg --top 8 --sheet 04-round-1/lookalikes.svg --png` | Look at every sheet. Change or replace any mark that would be confused with an existing logo **before** the user sees the round |
| **Step 5** (colour) | `library.py summary --industry … ` | Choose colour on purpose: join the category's colour convention for trust, or leave it to stand out |
| **Step 6** (final) | `library.py similar 06-final/masters/mark.svg --top 12 --sheet 06-final/lookalikes.svg --png` | A last look-alike check on the final mark; report the result in the handover |

Industries: `library.py industries` lists them (finance, food & drink, sports, media, education, health, retail,
fashion & beauty, transport, automotive, tech, energy, hospitality & travel, and more). Pick the closest one. If
there's no close match, run `summary` without `--industry` on a relevant `--country`, or skip the category step and
rely on your own knowledge of the category.

## 2. Reading the look-alike scores

`similar` compares a shape fingerprint (filled areas plus inner edges, colour ignored, mirrored too) with every
logo in the library.

| Score | Meaning |
|---|---|
| < 65 % | Normal: 99 % of random logo pairs score below this |
| 65–80 % | Same family of shapes (e.g. "letter in a circle"). Look side by side, and make sure your idea and details are clearly different |
| ≥ 80 % | Flagged. The same logo redrawn by two different collections scores about this high. Compare carefully; if a viewer could confuse the two, change the mark or drop it |

High scores are common for generic formats (a letter in a solid circle, a plain square monogram). That alone isn't
a problem, but it is a hint that the mark isn't very ownable. A low score does **not** prove that a mark is legally
clear: the library is a sample, not a trademark register.

## 3. Other searches

```bash
python3 scripts/library.py search --name "coffee|roast|bean" --limit 30 --sheet refs.svg --png   # brand names
python3 scripts/library.py search --industry finance --color green --shape square --limit 24 --sheet g.svg --png
python3 scripts/library.py search --industry sports --country italy --format paths                 # files to read
python3 scripts/library.py show wc-<id>                                                           # full record
```

Filters: `--name` (regex on brand names), `--industry`, `--country`, `--color`, `--shape` (square, wide, tall),
`--source`, `--variant`, `--mono`, `--min-uses` (Wikipedia usage), `--random`.

## 4. Limits

- Industry and country come from Commons categories and from brand-name matching. Some logos have none, and a few
  are mislabelled.
- Coverage follows Commons' contributors. Germany, the United States and Japan account for about half of the logos
  with a known country, and small industries (agriculture, religion, automotive) have only a few hundred logos or
  fewer. For a thin category, widen the search with `--name` or a neighbouring industry.
- Emblems of extremist and hate groups were left out on purpose.
- The library has no subject tags (it can't find "every logo with a lion"). Use the category sheets and look.
- Fingerprints compare shape only. Two marks can share an idea with different shapes, and the tool won't see that.
  Your own judgement (the familiarity test) still applies.
