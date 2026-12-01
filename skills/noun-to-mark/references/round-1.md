# Round 1: fifteen black-and-white marks

The first presentation is deliberately bare: fifteen marks, black on white, with no typography, no colour and no
mockups. It keeps the conversation about the **idea**. There's no smoke and mirrors: if an idea isn't good, it won't
shine here, and that's exactly what you want to find out before investing in it.

## 1. From rough to clean

For each of the fifteen picks:

1. **Describe the construction** in a sentence or two: the primitives, the grid, the key radii and angles.
2. **Write clean SVG** (rules below).
3. **Render, look, fix.** Save versions (`mark-07-v2.svg`) when you change a lot. The final files are
   `mark-01.svg` … `mark-15.svg`.

## 2. SVG rules

- `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">` with no fixed width or height.
- **Black fills only** (`#000`). No colour, gradients, opacity, filters, masks, embedded images or `<text>`. Build
  letters as paths.
- Prefer **filled shapes** over strokes. If you do use strokes, keep one weight per mark and consistent caps.
- **Real holes**: `fill-rule="evenodd"` or compound paths. White shapes painted on top are fake holes and fail on any
  coloured background.
- **Exact geometry**: angles of 0/15/30/45/60/90°, consistent radii, few anchor points, arcs (`A`) for circular
  curves.
- **Live area**: fit the artwork inside roughly 208 × 208 centred on the canvas. Round shapes should be slightly
  larger than square ones (optical size). Symmetric shapes sit slightly above the geometric centre.
- **Minimum detail**: no gap or stroke thinner than ~6 units (about 1/40 of the canvas), or it will vanish at 32 px.

## 3. Consistency across the set

- Same canvas, same margins, similar visual mass. A hairline mark next to a heavy blob isn't a fair comparison.
- **Same level of finish.** No mark should win because you polished it more.
- **Different ideas.** Check you haven't made fifteen variations of three ideas.

## 4. Checks before presenting

```bash
python3 scripts/check.py 04-round-1/mark-*.svg
python3 scripts/render.py 04-round-1/mark-*.svg --size 512 --out-dir 04-round-1/png
python3 scripts/render.py 04-round-1/mark-*.svg --size 32 --out-dir 04-round-1/png-32
```

Fix every `ERROR` from `check.py`. Look at both sets of renders and ask of each mark:

- Does it read in one second?
- Any unintended reading when mirrored, upside down or tiny? (`render.py --mirror` / `--rotate 180`)
- Lumps, notches or slivers where shapes meet?
- Does it look like an existing logo? Run the library check and look at every sheet:
  `python3 scripts/library.py similar 04-round-1/mark-*.svg --top 8 --sheet 04-round-1/lookalikes.svg --png`
  (scores explained in `library.md` §2). Change or replace anything that could be confused.

## 5. Presenting

```bash
python3 scripts/sheet.py 04-round-1/mark-*.svg --numbers --title "Round 1" -o 04-round-1/round-1.svg --png
```

- **One sheet**, black on white, every mark the same size, numbered 1–15. Order them so similar ideas aren't side by
  side, which helps the user judge each on its own.
- **No brand name, no type, no colour, no mockups, no favourites**, on the sheet or in the message.
- Under the sheet, one line per mark (≤ 12 words) naming the idea and its building blocks:

  ```
  1 — the R's leg is a hairpin road climbing a hill (R × switchback)
  2 — three wrenches turning into a wheel (wrench × spoke wheel)
  …
  ```

- Then ask Gate D (`questions.md` §D) and stop.

## 6. After Gate D

Log the picks in `decisions.md` with their numbers and file names. Copy each picked file into
`05-directions/a/`, `b/`, `c/` as `mark.svg`. For a mix, note both sources and build the merged mark first.
