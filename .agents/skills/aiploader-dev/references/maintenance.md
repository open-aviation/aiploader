# Maintaining the archives over AIRAC cycles

## The editions of each country

A new AIRAC cycle starts every 28 days (`pitot.airac.airac_cycle("2026-12-24")`
is `2613`; `airac_interval("2613")` gives its dates). Some states publish
editions between cycles (Korea, Malaysia, Singapore, Japan for its
amendments): an archive is named after the effective date of its edition,
the cycle is in its manifest.

| Country                                          | Where the editions are listed                                                               | Command                             |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------- | ----------------------------------- |
| Korea, Kazakhstan, Thailand, Malaysia, Singapore | the site (eAIP)                                                                             | `aiploader <country> editions`      |
| Bahrain, Emirates, Oman (`docs/mid.md`: terms)   | the site (eAIP), see `countries/mid/eaips.py`                                            | `aiploader <country> editions`      |
| European states (`docs/europe.md`)               | the site (eAIP), see `countries/europe/eaips.py`                                            | `aiploader <country> editions`      |
| Austria, Denmark, North Macedonia, Romania | the site (PDF), see `countries/europe/pdfs.py`; Denmark: the edition online only | `aiploader <country> editions` |
| Georgia, Germany, Spain, United Kingdom | the site (AIXM), see `countries/europe/opendata.py`; `aiploader <country> download` writes to `$AIRAC_DATA/open_aixm/` | `aiploader <country> editions` |
| Uzbekistan, Turkmenistan                         | the site: the edition online only, its effective date the latest date printed on the pages  | none: `routes` takes what is online |
| Japan                                            | folders downloaded by hand, `$AIRAC_DATA/aiploader/apac/japan/swim/<YYYYMMDD>/`                  | `ls` the folder                     |
| China                                            | folders saved by `aiploader china script`, `$AIRAC_DATA/aiploader/apac/china/eaip/<YYYY-MM-DD>/` | `aiploader china editions`          |
| France                                           | exports of the SIA, `$AIRAC_DATA/sia_france/<YYYYMMDD>/`                                    | `aiploader france editions`         |

The archives built so far: `ls $AIRAC_DATA/aiploader/*/*/` (only the
`<region>/<country>/<YYYY-MM-DD>.tar.zst` files are archives).

Sites keeping only the edition in effect (Singapore, Uzbekistan,
Turkmenistan, Czechia, Denmark, Norway, Poland, Serbia) or the next one too (Kazakhstan, Japan, China, France) must be
read while the edition is online: a missed edition cannot be built later.

## Building

```sh
.venv/bin/aiploader korea routes                    # the edition in effect today
.venv/bin/aiploader korea routes --date 2026-12-24  # in effect at a date (repeatable)
.venv/bin/aiploader thailand routes --all           # every edition listed
.venv/bin/aiploader uzbekistan routes               # PDF: the edition online
.venv/bin/aiploader japan build 20261224            # one SWIM folder (all by default)
.venv/bin/aiploader china build --date 2026-12-24
.venv/bin/aiploader france build --date 2026-12-24
```

`AIRAC_DATA` must be set. `--date` takes the edition in effect at that
date, else the earliest one.

Rebuilding: the eAIP command (`routes`) skips an edition whose archive
exists (`... exists` in the log); move the archive aside first to rebuild
it, and keep the old one to compare. `japan build`, `china build`,
`france build` and the PDF `routes` overwrite the archive.

Files downloaded by hand, for a new cycle:

- Japan: the SWIM file share has the edition in effect and the next one;
  put `shapefile_kml_<date>.zip` and `AD2_Combine/` in a new
  `swim/<YYYYMMDD>/` folder (see `docs/japan.md`).
- China: log in on eaipchina.cn, run the script in the console
  (`aiploader china script`), extract the tar in `china/eaip/<YYYY-MM-DD>/`,
  the effective date (16:00 UTC the day before the AIRAC date, so
  `2026-12-23` for AIRAC 2613); see `docs/china.md`.
- France: order the free product of the cycle in the shop of the SIA, put
  the zip as it is in `sia_france/<YYYYMMDD>/` (see `docs/france.md`).

These need the owner's accounts: ask, do not try to log in.

## Comparing with the previous edition

The counts of each table are in the manifest (`tables`). Compare two
editions of a country before trusting a new one:

```python
from pathlib import Path
from aiploader.dataset import read

def compare(old: Path, new: Path) -> None:
    a, b = read(old), read(new)
    print(a["manifest"]["tables"], "->", b["manifest"]["tables"])
    keys = {
        "points": lambda e: e["id"],
        "airports": lambda e: e["icao"],
        "routes": lambda e: e["designator"],
        "airspaces": lambda e: e["id"],
        "procedures": lambda e: (
            e["airport"], e["kind"], e["designator"],
            e.get("transition"), tuple(e.get("runways") or ()),
        ),
    }
    for table, key in keys.items():
        x = {key(e) for e in a.get(table, [])}
        y = {key(e) for e in b.get(table, [])}
        if x or y:
            print(table, len(x), "->", len(y),
                  "removed", sorted(map(str, x - y))[:20],
                  "added", sorted(map(str, y - x))[:20])
```

Run it from a folder without other Python files, with `.venv/bin/python`.
A few points, routes or airspaces added or removed from one cycle to the
next is normal (check one in the AIP); a table empty or halved is a reader
broken by a change of the source. The page of each country gives the
counts of a reference edition (`docs/<country>.md`, and the table of
`docs/format.md`): update them when they are meant to change.

For the eAIP of `apac` and Kazakhstan, the airspaces left out are not printed by the command
(they are for the European and Middle East states, `<country>, left out: ...`); to see them:

```python
from aiploader.formats import eaip
menu = ".../html/eAIP/KR-menu-en-GB.html"  # the menu of the edition
points, _ = eaip.points_of_menu(menu)
airspaces, problems, _ = eaip.airspaces_of_menu(menu, points)
```

(Thailand and Singapore pass their own reader as `parse`, see their
module.) China logs what it leaves out (`left out: ...`).

## When a site changes

Symptoms: `editions` lists nothing or fails, `routes` raises on an empty
list, a table is empty, the counts drop.

1. Find what changed: fetch the history page and the menu of the edition,
   compare with the patterns of the module (`EDITION` regexes, `Site.menu`,
   `history`, `language`; `FILE` and the page names for the PDF; the row
   classes `Table-row-type-1/2/3` of ENR 3 in `formats/eaip.py`).
2. Reproduce on a small sample in a test (the HTML rows or the
   `pdftotext -layout` lines of the new layout, written by hand), then fix
   the reader so that the old and the new layouts both pass.
3. Rebuild the edition (archive moved aside), compare with the previous
   one, update the page of the country.

A site that disappears or moves (Japan moved from aisjapan.mlit.go.jp to
the SWIM portal) is documented on the country page before the code changes.

## Checks

```sh
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
.venv/bin/pytest -q
```

`tests/test_private_data.py` builds France and China from `$AIRAC_DATA`
when the files are there, and is skipped otherwise. Then check that thrust
reads the archive, e.g. with traffic: `airspaces.source("aiploader_<country>")`,
`resolver.resolve(sid=..., airport=..., runway=...)` (see
`docs/thrust-traffic.md`).
