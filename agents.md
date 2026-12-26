# Agent development guide

## Read the applicable skill

- Building or rebuilding archives, checking editions, fixing a reader after
  a site changed, adding a country: `.agents/skills/aiploader-dev/SKILL.md`.
- The documentation is in `docs/` (one page per country and reader);
  `docs/format.md` is the contract with thrust and traffic.

Commands, data layout and validation belong in the skill and its
references, not in this routing file.

## Repository rules

- Never commit, push, merge or release without explicit approval.
- Work on a feature branch; never commit directly to main.
- Never add to the repository the source files of China or Japan, nor any
  file whose terms forbid redistributing it; data stay in `$AIRAC_DATA`.
- Files are named in lowercase (`readme.md`, `license.md`).
- `docs/index.md` is generated from `readme.md` by `tools/index.sh`: edit
  the readme, and keep its links to `docs/...md` working on GitHub.
- Documentation: plain, factual English, short sentences.
