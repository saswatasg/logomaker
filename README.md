# Noun to Mark: a designer's logo process, as an AI skill

An **Agent Skill** that makes Claude (or any agent that supports skills) run a logo project the way a working brand
designer runs it, with **you in the client's seat**. It asks the questions a designer asks a client. At every point
where a client would decide, it stops and waits for your answer. Between those points it does the designer's work:
the noun list, the sketching, the black-and-white round, the colour and type, and the files.

Most AI logo tools jump straight to a polished image. This skill follows the slower process that produces better
marks: **subject matter first, quantity before quality, black and white before colour, and you decide at every
step.** It ships with a **reference library of 28,780 real-world logos** from 149 countries. The skill uses it to
study your category before sketching and to check every mark it shows you for look-alikes.

---

## How it works

```mermaid
flowchart TD
    A["0 · Kickoff<br/>8 questions about your business"] -->|"Gate A: you answer"| B
    B["1 · Brand noun list<br/>25–40 drawable building blocks"] -->|"Gate B: you add & remove"| C
    C["2 · Narrow the list"] -->|"Gate C: you keep 10–15"| D
    D["3 · Rough sketches (private)<br/>50–100 combinations: 'what if the letter met the object?'"] --> E
    E["4 · Round 1<br/>15 black-and-white marks<br/>no type · no colour · no mockups"] -->|"Gate D: you pick 3"| F
    F["5 · Round 2: three directions<br/>colour · typography · brand family · pattern · the hat test"] -->|"Gate E: you pick 1"| G
    G["6 · Final<br/>refine · test · export · usage guide"] -->|"Gate F: you sign off"| H((Done))
    E -.->|"none of these"| C
    F -.->|"not quite"| E
```

### The decisions you make

| Gate | The designer asks you | You answer with |
|---|---|---|
| **A** | Name, what you do, who it's for, 3–5 personality words, competitors, where the logo lives, must-haves and no-gos, the story | Short answers (skip what you don't know) |
| **B** | "Here's your brand noun list. **What would you add?**" | Additions and removals |
| **C** | "**Which 10–15** should we keep as building blocks?" | Numbers from the list |
| **D** | "Here are 15 marks in black and white. **Which 3 should I develop?**" | Three numbers (or "the X of #4 with the Y of #9") |
| **E** | "Three directions with colour, type, family, pattern and the hat. **Which one goes to final?**" | A letter, with or without changes |
| **F** | "Here's the final mark and all the files. **Happy to sign off?**" | Yes, or last tweaks |

Say **"you decide"** at any gate and the skill makes the call, tells you what it chose, and carries on. Say **"don't
ask, just do it all"** and it runs straight through, logging every decision it made for you.

### Why this process

- **The brand noun list.** The logo is built from subject matter you helped choose: the letters of your name, your
  products, your place, your story, your personality turned into objects. Every mark traces back to it.
- **50–100 rough sketches.** Good marks are found by combining building blocks ("what happens when I combine the
  letter G with a golf ball?") and by noticing happy accidents while drawing, such as negative space that turns out to
  be a second object.
- **Fifteen marks, black and white only.** No colour, type or mockups in the first round, so the conversation stays
  on the idea. If an idea isn't good, it won't shine, and no styling hides that.
- **Three directions, fully developed.** Colour, typography, how the brand family works together, a brand pattern,
  and the hat mockup: the *"would you wear it?"* test.

---

## The reference library

`skills/noun-to-mark/assets/library/` holds **28,780 real-world logos** as cleaned, safe SVG files, each with a
catalog record (brand, industry, country, colours, proportions) and a shape fingerprint.

| Source | Logos | Licence of the drawings | Covers |
|---|---|---|---|
| [Wikimedia Commons](https://commons.wikimedia.org/) | 22,466 | Public domain ({{PD-textlogo}}) | Brands from every industry: banks, airlines, clubs, broadcasters, food and drink, retail, transport, universities |
| [Simple Icons](https://github.com/simple-icons/simple-icons) | 3,192 | CC0 | One-colour brand icons |
| [gilbarbara/logos](https://github.com/gilbarbara/logos) | 2,079 | CC0 | Full-colour logos and wordmarks |
| [devicon](https://github.com/devicons/devicon) | 1,043 | MIT | Developer tools |

The Commons logos were picked from about 94,000 candidates. The pick favoured each brand's current logo, kept at most
two files per brand, and capped every industry so that no category dominates. Transit icons, flags, seals and the
emblems of extremist groups were left out. Every file was rebuilt by a sanitiser, and files with embedded images,
live text or auto-traced complexity were rejected. 26 industries are covered, and about four in five logos carry an
industry label.

The skill uses it three ways (`scripts/library.py`):

```bash
library.py summary --industry "food & drink" --sheet category.svg --png   # a category's colours, shapes, clichés
library.py similar 04-round-1/mark-*.svg --sheet lookalikes.svg --png    # look-alike check for new marks
library.py search --industry finance --color green --shape square         # find references
```

The look-alike check compares a shape fingerprint (filled areas plus inner edges, colour ignored, mirrored too) with
every logo. Random pairs of logos score about 40%. The same logo redrawn by two collections scores about 80%.

**Every logo in the library is a trademark of its owner** and is included only for study and comparison; see
[TRADEMARKS.md](TRADEMARKS.md) and [the library's licences](skills/noun-to-mark/assets/library/LICENSES.md). The
skill never uses library logos as material for new work. To rebuild or extend the library, see
[tools/library/README.md](tools/library/README.md).

---

## Install

### Claude Code: plugin marketplace (recommended)

```
/plugin marketplace add saswatasg/noun-to-mark-logo-design
/plugin install noun-to-mark@noun-to-mark-logo-design
```

### Claude Code: manual

```bash
git clone https://github.com/saswatasg/noun-to-mark-logo-design.git
cp -r noun-to-mark-logo-design/skills/noun-to-mark ~/.claude/skills/noun-to-mark        # all projects
# or: cp -r noun-to-mark-logo-design/skills/noun-to-mark .claude/skills/noun-to-mark   # this project only
```

### Claude.ai / Claude Desktop

Clone the repository and run `python3 tools/package_skill.py`. It builds `dist/noun-to-mark.zip` (about 98 MB, with
the full logo library) and `dist/noun-to-mark-lite.zip` (about 6 MB, without the library's SVG files). Upload one
under **Settings → Capabilities → Skills**.

### Codex CLI, Gemini CLI, Cursor and other agents

The skill uses the open **Agent Skills** format (a folder with a `SKILL.md`), so any agent that supports skills can
load it. Copy the folder into that agent's skills directory:

```bash
cp -r noun-to-mark-logo-design/skills/noun-to-mark ~/.codex/skills/noun-to-mark      # Codex CLI
cp -r noun-to-mark-logo-design/skills/noun-to-mark ~/.gemini/skills/noun-to-mark     # Gemini CLI
```

### ChatGPT and other chat apps

If your ChatGPT plan supports skills, upload `noun-to-mark.zip`. Otherwise, create a **Project** (or a custom GPT),
upload `SKILL.md` and the `references/` and `templates/` files as knowledge, and add the instruction *"Follow SKILL.md
step by step and stop at every gate."* The questions and gates work in any chat. The scripts need an environment
that can run Python; without one, the assistant shows its SVGs inline instead.

---

## Use

Start a new session and describe what you need. The skill picks itself up from its description:

> I need a logo for my sourdough bakery, "Night Owl Bakehouse".

> Let's design a brand mark for my bike repair shop. Run the full designer process with me.

> Resume my logo project (with a `<brand>-logo/decisions.md` in the folder).

Everything for a project is saved in `./<brand>-logo/`: the brief, the noun list, the sketches, both rounds, the final
files, and `decisions.md`, a log of every decision so you can pick up in a later session.

The skill works best with a model that can **see images**, because it renders its own drafts and looks at them before
showing you anything.

---

## What's inside

```
skills/noun-to-mark/
├── SKILL.md                     the process, the gates and the rules
├── references/
│   ├── questions.md             the exact question at every gate, and how to handle answers
│   ├── noun-list.md             building and narrowing the brand noun list
│   ├── combinations.md          combination techniques, rough sketching, picking 15
│   ├── round-1.md               clean black-and-white marks and how to present them
│   ├── directions.md            colour, typography, brand family, pattern, the hat test
│   ├── final-delivery.md        refinement, tests, outlines, exports, usage guide
│   └── library.md               using the reference library; reading look-alike scores
├── assets/library/              28,780 reference logos: svg/, catalog.jsonl, fingerprints.tsv, stats.json, LICENSES.md
├── scripts/                     dependency-free Python 3
│   ├── render.py                SVG / HTML → PNG (cairosvg, rsvg-convert, Inkscape or headless Chrome)
│   ├── sheet.py                 numbered contact sheets (sketch wall, Round 1)
│   ├── check.py                 logo lint: live text, images, filters, colours, centring, margins
│   ├── pattern.py               brand patterns (grid, half-drop, brick)
│   ├── board.py                 direction boards: palette, type, lockups, family, pattern, hat, mockups
│   ├── export.py                colour/black/white/mono SVG + PNG, app icon, favicon set, webmanifest
│   └── library.py               search the library, category summaries, look-alike check
└── templates/
    ├── direction-spec.example.json
    ├── decisions.md
    └── usage-guide.md
```

**Requirements:** Python 3.8+. To render PNGs, any one of Google Chrome / Chromium / Edge, `rsvg-convert` (librsvg),
`pip install cairosvg`, or Inkscape. Run `python3 skills/noun-to-mark/scripts/render.py --which` to see what you have.
Without a renderer everything still works as SVG and HTML.

**Size:** the logo library adds about 245 MB to the repository (28,780 small files), and `noun-to-mark.zip` is about
98 MB. For uploads with a size limit, use `noun-to-mark-lite.zip` (about 6 MB), which leaves out the library's SVG
files. Search, category summaries and look-alike scores
still work; the sheets just can't show the reference logos.

**Tests:** `python3 tools/smoke_test.py` builds demo marks and runs every script.

---

## Honest limits

- The skill can't guarantee a mark is legally clear. Do a trademark search and a reverse image search before launch.
- Board typography uses openly licensed Google Fonts. Final lockups need the type converted to outlines, and the skill
  tells you if it couldn't do that itself.
- The library is a large sample, not a trademark register. A clean look-alike check doesn't prove a mark is legally
  clear, and industry labels come from Commons categories, so some are missing or approximate. Coverage follows
  Commons' contributors: Germany, the United States and Japan account for about half of the logos with a known
  country.
- AI-drawn SVG has limits. Treat the output as strong design direction and production-ready files for most uses, and
  have a designer polish it for high-stakes launches.

## Credits

- The process follows a working brand designer's publicly described method: brand noun list → 50–100 rough sketches →
  15 black-and-white marks → 3 developed directions with the hat test. This project is not affiliated with or
  endorsed by that designer.
- Structure and tooling ideas were inspired by
  [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) (MIT). No code or logo library
  was copied from it.
- The reference library is built from Wikimedia Commons' public-domain logos, Simple Icons (CC0), gilbarbara/logos
  (CC0) and devicon (MIT). Thanks to their contributors.

## License

[MIT](LICENSE)
