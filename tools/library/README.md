# Rebuilding the reference library

These scripts rebuild `skills/noun-to-mark/assets/library/` from its four open sources. They're for maintainers;
the skill itself only needs the finished library. Everything is dependency-free Python 3. Fingerprinting needs
Chrome or Chromium.

Keep downloads in their own folders (`WORK` below, outside the repo) and run the scripts with `python3 -I`: the
downloaded SVGs are untrusted input until `clean.py` has rebuilt them.

**Set a contact before the Commons steps.** Wikimedia's
[User-Agent policy](https://meta.wikimedia.org/wiki/User-Agent_policy) asks bulk clients to identify themselves, and
anonymous clients are throttled hard. `export WIKIMEDIA_CONTACT=you@example.com` (or a URL). The builder adds it to
its User-Agent and never writes it anywhere. Keep the computer awake for the run: the metadata step takes about an
hour, and the download a few hours.

```bash
WORK=/path/to/work   # outside the repository
T=tools/library

# 1. GitHub collections (codeload tarballs of the default branches)
mkdir -p $WORK/raw-github && cd $WORK/raw-github
curl -L -o simple-icons.tar.gz     https://codeload.github.com/simple-icons/simple-icons/tar.gz/refs/heads/develop
curl -L -o gilbarbara-logos.tar.gz https://codeload.github.com/gilbarbara/logos/tar.gz/refs/heads/main
curl -L -o devicon.tar.gz          https://codeload.github.com/devicons/devicon/tar.gz/refs/heads/master
cd -
python3 -I $T/import_github.py $WORK/raw-github --out $WORK/staging-github

# 2. Wikimedia Commons: public-domain ({{PD-textlogo}}) + {{Trademarked}} SVG logos
python3 -I $T/commons_enumerate.py --out $WORK/meta/titles.txt                       # ~95k titles, slow API
python3 -I $T/commons_metadata.py $WORK/meta/titles.txt --out $WORK/meta/commons-meta.jsonl
python3 -I $T/commons_select.py $WORK/meta/commons-meta.jsonl --target 23500 --out $WORK/meta/commons-selected.jsonl
python3 -I $T/commons_download.py $WORK/meta/commons-selected.jsonl --dest $WORK/raw-commons \
    --out $WORK/raw-commons/candidates.jsonl

# 3. Clean, render, assemble
python3 -I $T/clean.py $WORK/staging-github/candidates.jsonl $WORK/raw-commons/candidates.jsonl \
    --lib $WORK/library --out $WORK/meta/cleaned.jsonl
python3 -I $T/fingerprint.py $WORK/meta/cleaned.jsonl --lib $WORK/library --out $WORK/meta/features.jsonl
python3 -I $T/build_catalog.py --cleaned $WORK/meta/cleaned.jsonl --features $WORK/meta/features.jsonl \
    --staging $WORK/library --dest skills/noun-to-mark/assets/library
```

| Script | Does |
|---|---|
| `import_github.py` | Reads the three archives in memory and stages the SVGs plus metadata. Skips Simple Icons that carry their own licence |
| `commons_enumerate.py` | Lists every matching Commons file, partitioning the search by file size to get past the 10,000-result cap |
| `commons_metadata.py` | Download URL, sha1, categories and Wikipedia usage per file (resumable) |
| `commons_select.py` | Drops non-brand files (transit icons, flags, seals) and extremist emblems, ranks by Wikipedia usage or documentation, penalises historical/variant files, keeps ≤ 2 per brand, caps each industry |
| `commons_download.py` | Throttled, resumable downloads, verified against the API's sha1 |
| `clean.py` | Sanitises and optimises every SVG, rejects unsafe or low-quality files, drops exact duplicates |
| `fingerprint.py` | Renders 196 logos per Chrome screenshot and computes shape fingerprints, colours and proportions |
| `build_catalog.py` | Drops blanks and near-duplicates, fills industries, writes the SVGs, `catalog.jsonl`, `fingerprints.tsv`, `stats.json` |
| `industries.py` | Category / title / tag → industry and country rules |
