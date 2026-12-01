# Round 2: developing three directions

Each of the three picked marks becomes a small identity: refined mark, colour, typography, a brand family, a
pattern, and mockups including the hat. Give all three **the same depth of work**. The user is choosing between
ideas, not between levels of effort.

## 1. Refine the mark

- Apply everything the user said at Gate D.
- **Optical corrections.** Let round and pointed parts overshoot the edges by 1–3 %, make horizontals slightly thinner
  than verticals, smooth the "bone" where curves meet straights, and even out every junction.
- **Small-size cut.** If details close up at 32 px, draw a simplified version for icons.
- Keep a black master (`mark-black.svg`) and make the colour versions from it (`mark.svg`, `mark-white.svg`).

## 2. Colour

- Start from the personality words and the competitors. Find colour the category doesn't own: if every competitor is
  navy, don't be navy.
- **Palette:** one primary (*the* brand colour), one or two supporting colours, and two neutrals (a near-black and an
  off-white). Give roles: `primary`, `accent`, `dark`, `light`.
- The mark uses **one or two colours** unless there's a real reason for more, and must still work in a single colour
  (black, white, brand primary).
- **Contrast:** the mark against its background should be ≥ 3 : 1, and text ≥ 4.5 : 1. Note any colour that only works on
  dark backgrounds.
- Give HEX and RGB. CMYK or Pantone values are optional and must be labelled as approximations.
- Let the three directions differ in colour as well as idea, while each still fits the brief.

## 3. Typography

- **Match the mark's construction:** a geometric mark wants a geometric sans, an organic or calligraphic mark a
  humanist sans or serif, a heavy mark heavy type. Deliberate contrast is fine if you can say why.
- **Openly licensed fonts only** (SIL Open Font License, e.g. Google Fonts), so the user can actually use them.
  Starting points:

  | Feel | Typefaces |
  |---|---|
  | Geometric, modern | Manrope, Outfit, Sora, Urbanist, Space Grotesk, Lexend |
  | Humanist, friendly | Nunito Sans, Figtree, Work Sans, Mulish |
  | Bold, display | Archivo Black, Anton, Bebas Neue, Big Shoulders Display, Unbounded |
  | Serif, classic | Fraunces, Playfair Display, DM Serif Display, Cormorant, Libre Caslon Text |
  | Slab, rugged | Roboto Slab, Zilla Slab, Bitter, Arvo |
  | Technical | JetBrains Mono, IBM Plex Mono, Space Mono |

- Set the name: case, weight, tracking (open up tracking for all caps), and optical spacing.
- **Lockups:** *horizontal* (mark left, name right, mark about 1.6–2× the cap height) and *stacked* (mark above,
  name centred). Base the clear space on a unit taken from the mark, such as a stroke width or a counter.
- Optional ownable touch: one letter that echoes the mark, such as a terminal cut at the mark's angle.
- On the boards the name can be live text in a web font. Final files must have it outlined (`final-delivery.md`).

## 4. Brand family

Show how the pieces work together:

- **Primary lockup** (horizontal) and **stacked lockup**, which `board.py` builds automatically from the mark and the
  typeface.
- **Wordmark** on its own.
- **Submark**: a monogram, a badge or seal (mark plus name in a circle or shield), or a simplified mark. Draw it as SVG.
- **Icon**: the mark cut for 16–48 px (app icon, favicon, avatar).

## 5. Brand pattern

Build it from the mark, a fragment of it, or a supporting shape from its construction:

```bash
python3 scripts/pattern.py 05-directions/a/mark.svg --layout halfdrop --tile 140 --scale 0.5 \
    --color "#F26B2A" --bg "#1E5B47" -o 05-directions/a/pattern.svg
```

`--layout grid | halfdrop | brick`, `--rotate 90` (alternating rotation), and `--opacity` for tone-on-tone. A good
pattern is usable on wrapping paper, packaging, app backgrounds, merch linings and social backgrounds.
`board.py` can also build it from the spec.

## 6. Mockups

- **The hat, always.** It's the "would you wear it?" test: people only wear marks they're proud of. `board.py` draws a
  cap in the cap colour with the mark in a thread colour.
- **Plus 2–3** that match where the logo lives (brief question 6): `card` (business card), `app-icon`, `social`
  (avatar), `sign` (shopfront fascia), `tote` (bag).

## 7. The boards

1. Copy `templates/direction-spec.example.json` to `05-directions/a/spec.json`. Paths in a spec are relative to the
   spec file, and colours can be HEX values or palette roles (`primary`, `accent`, `dark`, `light`).
2. Build the board and view the PNG:
   `python3 scripts/board.py 05-directions/a/spec.json -o 05-directions/board-a.html --png`
3. Fix anything that looks off and rebuild. Then do B and C.

The board shows: the header (direction, name, rationale, nouns used), the mark on light and dark, the palette,
typography and lockups, the brand family, the pattern, the hat, and the extra mockups.

**Presenting:** show the three boards one after another, each with its letter, name and a 2–3-sentence rationale
(which nouns, which technique, why it fits the personality words). Use the same structure for all three. If you add an
opinion, label it (*My take:*) and give one honest risk per direction. Then ask Gate E.

## 8. After Gate E

Log the choice and any changes in `decisions.md`, then copy the chosen direction's files into `06-final/` and continue
with `final-delivery.md`.
