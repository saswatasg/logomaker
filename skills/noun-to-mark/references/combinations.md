# Rough sketching: from nouns to marks

This is the designer's private work between Gate C and Gate D: 50–100 rough ideas, drawn fast, judged only at the end.
Quantity is the method. The good marks are rarely the first ones, and the great ones are often found by accident
while drawing.

Examples use the fictional **Ridgeback Cycles** brief from `noun-list.md`.

## 1. The combination question

For pairs of building blocks, ask: **"What happens when I combine A with B?"**

- **Letter × noun**: the brand initial with every noun on the list. These often give the most ownable marks.
- **Noun × noun**: pairs that share a shape, a story or a contrast.
- **Three-way** occasionally, when a pair is close but missing something.

With 12 nouns plus an initial there are ~78 pairs. You don't need all of them. Run through them quickly and try the
promising ones with one to three techniques each.

## 2. Combination techniques

| Technique | How | Example |
|---|---|---|
| **Substitution** | Replace part of A with B | The bowl of the R becomes a sprocket |
| **Negative space** | B appears in the gap inside or between parts of A | The gap between two hills forms an R |
| **Shared edge** | One contour does two jobs | The top edge of a chain link is also the ridge line |
| **Letter as object** | Draw the initial *as* the noun | The R's leg is a hairpin road climbing a hill |
| **Containment** | B framed inside A | Contour lines inside a tyre |
| **Construction** | Build A out of pieces of B | A hill built from stacked chain links |
| **Silhouette fusion** | The outline reads as A, the inside detail as B | A dog's silhouette whose back is a mountain ridge |
| **Repetition & rotation** | Repeat B to form A | Three wrenches rotated into a wheel |
| **Transformation** | A halfway to becoming B | A spoke wheel unrolling into a road |
| **Crop & zoom** | Crop B until it turns abstract, then pair it | Extreme close-up of tread forming the letter R |
| **Figure–ground** | The same shape reads two ways depending on focus | A keystone that is also a stylised R |

## 3. Writing `combos.md`

One line per idea, numbered:

```
07. R × switchback — letter as object: the R's leg is a hairpin road up a hill
08. R × sprocket — substitution: the R's bowl is a sprocket with six teeth
09. hills × R — negative space: two overlapping hills leave an R-shaped gap
```

- **50–100 lines.** Use every final noun at least three times and every technique at least twice.
- **No judging while writing.** Silly ideas are allowed; they lead to good ones.
- Mark the ones to draw first with **→**, at least 30. You may draw more.

## 4. Drawing rough

Roughs are for discovery, not finish. They're the AI's equivalent of a pencil thumbnail.

- `viewBox="0 0 256 256"`, black on white.
- Basic primitives: circles, rectangles, polygons, short paths with few points. Thick strokes are fine in roughs
  (`stroke-width` 14–24, round caps).
- **5–30 lines of SVG each.** Don't refine curves and don't fix junctions. Speed matters more than accuracy here.
- Variations are cheap: copy a rough and change one thing (`rough-12b.svg`).

Put them all on one wall and **look at it**:

```bash
python3 scripts/sheet.py 03-sketches/rough-*.svg --numbers --title "Rough sketches" -o 03-sketches/sketches.svg --png
```

On the wall, look for:

- **Happy accidents.** Negative space that suggests a second object, a letter hiding inside a shape, a silhouette that
  reads two ways. This is the moment this process is built for: in a letter-and-object combination, the shape left in
  a counter may turn out to match another noun on the list. Refined, that coincidence becomes the mark, and you only
  find it by drawing.
- **Strength at thumbnail size.** Everything on the wall is small, which makes it a free small-size test.
- **Families.** Several sketches circling one idea. Find the best version rather than keeping all of them.

For every happy accident, sketch **3–5 variations**: rotate, mirror, crop, simplify, or swap which part is solid and
which is empty.

## 5. Picking the fifteen

Score each candidate 1–3 on:

| Criterion | Question |
|---|---|
| **Idea** | Can I say it in one sentence, and does it come from the noun list? |
| **Glance** | Does it read in a second at thumbnail size? |
| **Ownable** | Do competitors lack it, and does nothing famous look like it? |
| **Simple** | Few elements, and does it work in one colour? |
| **Fit** | Does it feel like the personality words? |

Then select for **spread**, not just score:

- At least **6 different nouns** and **4 different techniques** represented.
- A mix of mark types: letter-based, pictorial, more abstract, maybe one emblem or badge.
- **At most 2–3 marks per core idea.** Fifteen versions of three ideas is not a round.
- Include **1–2 bolder or unexpected** ones. Clients often surprise you.

**Familiarity check:** if a sketch reminds you of an existing logo, drop it or change it substantially. If it feels
familiar and isn't the user's, it's someone else's.
