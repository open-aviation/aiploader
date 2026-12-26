---
name: aiploader-dev
description: Maintain and extend aiploader. Read before building or rebuilding the archives of a new AIRAC cycle, checking which editions are published or in effect, fixing a reader after a site changed its layout, comparing two editions, or adding a country. Keep the $AIRAC_DATA layout, never guess what a source does not say, never redistribute the source files of China or Japan.
---

# aiploader maintenance and development

Read repository `agents.md` first, then the reference for the task:

- `references/maintenance.md` — the editions of each country, building and rebuilding the archives cycle after cycle, a site whose layout changed, comparing an edition with the previous one.
- `references/new-country.md` — practical checklist to add a country; the full description is `docs/adding-a-country.md`.

The documentation (`docs/*.md`) describes each source and reader: read the page of the country before changing its code. `docs/format.md` is the contract with thrust and traffic.

## Operating rules

- Base every statement and change on the current code (`src/aiploader/cli.py` for the commands) and on the source itself. Do not invent commands or options.
- Archives go to `$AIRAC_DATA/aiploader/<region>/<country>/<YYYY-MM-DD>.tar.zst`, named after the effective date. `AIRAC_DATA` is the folder of all AIRAC data (`~/Documents/data/airac` on the owner's machines), one subfolder per source. Never write data to `~/.local/share` or into the repository.
- Files downloaded by hand stay where the commands look for them: `$AIRAC_DATA/aiploader/asia/japan/swim/<YYYYMMDD>/`, `$AIRAC_DATA/aiploader/asia/china/eaip/<YYYY-MM-DD>/`, `$AIRAC_DATA/sia_france/<YYYYMMDD>/`. The cache of the words of the PDF of Japan is `$XDG_CACHE_HOME/aiploader/japan` and may be removed.
- Never commit, publish or attach the files of the SWIM portal (Japan), of the eAIP of China, or of its AIXM data set. Tests use small hand-written samples with invented names and coordinates.
- What a reader does not understand is left out and reported, never guessed (an arc without direction, limits `By NOTAM`, a polygon crossing itself). Do not "fix" a count by guessing geometry.
- Use the project environment: `.venv/bin/aiploader`, `.venv/bin/pytest -q`, `.venv/bin/ruff check src tests`, `.venv/bin/ruff format --check src tests`.
- Never commit, push, merge or release without explicit approval.
