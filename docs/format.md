# Format

aiploader writes one archive per country and edition, read by thrust, then
traffic and Travel, without AIXM:

```text
$AIPLOADER_DATA/
  japan/2026-11-26.tar.zst
  korea/2026-12-10.tar.zst
  thailand/2024-06-13.tar.zst
  thailand/2026-11-26.tar.zst
  …
```

The archive is named after the effective date of the edition (Korea and
Japan also publish editions between AIRAC dates; the cycle is in the
manifest). The editions available are listed from the file names, without
opening them. It is a tar archive compressed with Zstandard (Python 3.14
`tarfile`, or the `zstandard` package), with one JSON file per table, each
optional:

| File | Content |
| --- | --- |
| `manifest.json` | `format` (1), `country`, `effective`, `airac`, `edition`, `sources` (URL or file, SHA-256), `extraction` (tool and versions), `tables` (number of entries of each table) |
| `points.json` | `id`, `ident`, `kind` (`waypoint`, `VOR/DME`, `VORTAC`, `TACAN`, `DME`, `NDB`, `airport`…), `latitude`, `longitude`, and when known `name`, `frequency`, `channel`, `type`… |
| `airports.json` | `icao`, `iata`, `name`, `latitude`, `longitude`, `type` |
| `routes.json` | `designator`, `navigation` (`RNAV5`…), `points` (ids, in order), `segments` (between consecutive points: `mea`, `forward`, `backward`, the directions of flight), when known |
| `procedures.json` | `airport`, `kind` (`SID`, `STAR`), `designator`, `name`, `runways`, `legs` (`sequence`, `path`, `fix` (id), course, altitude, speed…) |

Content in December 2026:

| Country | Editions | points | airports | routes | procedures |
| --- | --- | --- | --- | --- | --- |
| Japan | 2026-11-26 | 3723 | 127 | 391 | 1000 (80 aerodromes) |
| Korea | 2026-12-10 | 493 | | 52 | |
| Kazakhstan | 2026-11-26 | 831 | | 135 | |
| Uzbekistan | 2025-10-02 | 251 | | 68 | |
| Turkmenistan | 2025-11-27 | 109 | | 43 | |
| Thailand | 2024-06-13, 2026-11-26 | 620, 358 | | 123, 135 | |
| Malaysia | 2026-05-19, 2026-11-03 | 757 | | 131 | |
| Singapore | 2026-12-10 | 269 | | 66 | |

## Identifiers

The same identifier may designate several points (a navaid and a waypoint,
or points far apart), as in the AIXM data sets. `ident` is the published
identifier; `id` is unique in the archive, and is what routes and
procedures refer to: the identifier when it is unique, `IDENT@KIND`
otherwise, and `IDENT@KIND#1`, `IDENT@KIND#2` for points of the same kind.

## Reading a folder

`aiploader.dataset.at(root, when)` gives the tables to use at a date: for
each country and table, the latest edition in effect having this table (or
the earliest edition, before the first one). Routes and procedures refer to
the points of their own edition, and come with them: the ids are resolved
within an edition. A folder may thus mix the routes of a recent edition and
the procedures of an older one, or have countries with routes only.

```python
from aiploader.dataset import at

for country, effective, tables in at("~/.local/share/aiploader", "2026-12-01"):
    print(country, effective, {k: len(v) for k, v in tables.items()})
```
