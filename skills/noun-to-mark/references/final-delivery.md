# Final: refine, test, deliver

## 1. Refine

- Apply every change agreed at Gate E (keep the checklist you read back to the user, and tick it off).
- **Geometry pass:** snap angles, unify radii and stroke weights, remove redundant anchor points, and clean every
  junction (no notches, slivers or lumps).
- **Optical pass:** overshoot round and pointed forms, centre optically, slightly thin horizontals, and thin the
  reversed (light-on-dark) version by about 2–3 %, because light on dark looks heavier.
- **Small-size cut** for ≤ 32 px if the master's details close up.

## 2. Outline the type

Master files must not contain live `<text>`: fonts may be missing on the user's machine, and printers reject live text.
In order of preference:

1. **Inkscape** is installed: `inkscape lockup.svg --export-text-to-path --export-plain-svg --export-filename=lockup-outlined.svg`
2. **Draw the letters as paths** yourself. This works well for short wordmarks and monograms, and it's the most ownable
   result.
3. **The user converts it**: Figma (*Outline stroke* / *Flatten*), Illustrator (*Type → Create Outlines*), Affinity
   (*Convert to Curves*).

If nothing works, deliver the text version clearly named `…-NEEDS-OUTLINING.svg` and say so in the handover.

## 3. Final tests

Run every test, and report the results honestly, including anything you couldn't check.

| Test | How | Passes when |
|---|---|---|
| **Lint** | `check.py 06-final/masters/*.svg` | No errors |
| **Small sizes** | `render.py mark.svg --size 16`, `--size 32`, `--size 64` | The idea still reads; no gaps close |
| **One colour** | Black and white exports | Works without colour |
| **Reversed** | On the dark brand colour | Holds up (thinned if needed) |
| **Mirror / 180°** | `render.py --mirror`, `--rotate 180` | No unintended shapes or meanings |
| **Look-alike** | `library.py similar masters/mark.svg --top 12 --sheet lookalikes.svg --png`, then describe the mark in words and ask which known logo it resembles | Nothing confusable on the sheet or from memory |
| **Contrast** | Each colour on each approved background | Mark ≥ 3 : 1, text ≥ 4.5 : 1 |
| **Large and worn** | Final board, hat mockup | Still proud of it |

## 4. Export

```bash
python3 scripts/export.py 06-final/masters/mark.svg --name brand-mark --out-dir 06-final/export \
    --mono "#1E5B47" --icon-bg "#1E5B47" --icon-fg "#F4F1EA" --png 512 1024 --web-icons
python3 scripts/export.py 06-final/masters/lockup-horizontal.svg --name brand-lockup --out-dir 06-final/export \
    --mono "#1E5B47" --png 1200
```

Use `--favicon-source small-mark.svg` when you drew a small-size cut. The delivered set:

```
06-final/
├── masters/        mark.svg, mark-black.svg, mark-white.svg, lockup-horizontal.svg, lockup-stacked.svg, submark.svg
├── export/         colour / black / white / mono SVGs and PNGs, app icon
│   └── web/        favicon.ico, favicon.svg, apple-touch-icon.png, icon-192.png, icon-512.png,
│                   site.webmanifest, head-snippet.html
├── pattern.svg (+ .png)
├── board-final.html (+ .png)
└── usage-guide.md
```

Build a final board from the chosen direction's spec (updated to the final files) for the sign-off message.

## 5. Usage guide

Fill in `templates/usage-guide.md`: the idea behind the mark in two sentences, the logo versions and when to use each,
clear space and minimum sizes, the colour codes, the typography (font names, licence, link), approved backgrounds,
the pattern, and a short "don'ts" list. Keep it to one page.

## 6. Handover note (after Gate F)

Keep it short:

- What was delivered (the folder tree above).
- Fonts used, with licence and link.
- The colour codes.
- Open items: outlining still to do, a trademark and reverse image search before launch, and print proofs for exact
  colours.
- How to resume: `decisions.md` records every decision in this project.
