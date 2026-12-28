# Format

aiploader writes one archive per country and edition, read by thrust and
traffic without AIXM (see [thrust-traffic.md](thrust-traffic.md)):

```text
$AIRAC_DATA/aiploader/
  apac/japan/2026-11-26.tar.zst
  apac/korea/2026-12-10.tar.zst
  apac/thailand/2024-06-13.tar.zst
  apac/thailand/2026-11-26.tar.zst
  eur/kazakhstan/2026-11-26.tar.zst
  eurocontrol/sweden/2026-11-26.tar.zst
  mid/oman/2026-11-26.tar.zst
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
| `points.json` | `id`, `ident`, `kind` (`waypoint`, `VOR/DME`, `VORTAC`, `TACAN`, `DME`, `NDB`, `airport`…), `latitude`, `longitude`, and when known `name`, `frequency`, `channel`, `type`, `declination`… |
| `airports.json` | `icao`, `iata`, `name`, `latitude`, `longitude`, `type`, and when known `elevation` (with `elevation_unit`), `runways` (one per direction: `designator`, `length`, `width` (m), `true_bearing`, `magnetic_bearing`, `surface`, `threshold_elevation` (m), `displaced_threshold_elevation`, `touchdown_elevation` (m), `tora`, `toda`, `asda`, `lda` (m), `latitude`, `longitude` when published) |
| `routes.json` | `designator`, `navigation` (`RNAV5`…), `points` (ids, in order), `segments` (between consecutive points: `mea` (with `mea_unit` `M` or `FT` when given as a number), `forward`, `backward`, the directions of flight, `lower`, `upper`, vertical limits as in airspaces, `distance` (NM), `controlling_unit`, `navigation` when it differs along the route), when known |
| `procedures.json` | `airport`, `kind` (`SID`, `STAR`, `APPROACH`: an approach transition, with `transition`, or the missed approach; `HOLDING`: a holding, `designator` its fix), `designator`, `name`, `runways`, `transition`, `database_designator` (when the designator of the navigation databases differs: China, `IDKE5Y` for `IDKEX5Y`; Japan, `XAC1A` for `OSHIMA1A`), `legs` (`sequence`, `path`, `fix` (id), course, altitude (in feet, else `altitude_unit` `M`; `+3600` at or above, `-5000` at or below), `altitude_upper` (the upper limit of a window, at or below), speed…, `remarks`, `center` (id) and `radius` (NM) of a radius to fix leg, `missed` for the legs of a missed approach, `distance` (NM) with `distance_published` when converted (`10km`), `time` (minutes) of a holding) |
| `airspaces.json` | `id`, `type` (`CTR`, `TMA`, `CTA`, `SIV`, `SECTOR`…), `name`, `volumes` (see below), and when known `designator` |

Content in December 2026:

| Country | Editions | points | airports | routes | procedures | airspaces |
| --- | --- | --- | --- | --- | --- | --- |
| France | 2026-11-26 | 3796 | 876 | 440 | | 4088 (6467 volumes, 2122 of them points) |
| Japan | 2026-11-26 | 3723 | 127 | 391 | 896 (83 aerodromes) | 516 (743 volumes) |
| Korea | 2026-12-23 | 493 | | 52 | | 156 (192 volumes) |
| Kazakhstan | 2026-11-26 | 831 | | 135 | | 312 (321 volumes) |
| Uzbekistan | 2025-10-30 | 251 | | 68 | | 67 (72 volumes) |
| Turkmenistan | 2025-11-27 | 109 | | 43 | | 29 |
| Thailand | 2024-06-13, 2026-11-26, 2026-12-24 | 620, 358, 360 | | 123, 135, 136 | | 97 (103 volumes), 115 (118 volumes), 116 (119 volumes) |
| Malaysia | 2026-05-19, 2026-11-03 | 757 | | 131 | | not read |
| China | 2026-12-23 (7 aerodromes) | 2569 | 7 | 648 | 983 (498 SID, 221 STAR, 162 APPROACH, 102 HOLDING) | 735 (792 volumes) |
| Singapore | 2026-12-10, 2026-12-24 | 269 | | 66 | | 24 (28 volumes) |
| Bahrain | 2026-11-26 | 115 | | 30 | | 14 (15 volumes) |
| Oman | 2026-11-26 | 272 | | 71 | | 93 (108 volumes) |
| United Arab Emirates | 2026-11-26 | 746 | | 56 | | 78 (112 volumes) |
| Albania | 2026-11-26 | 35 | | 17 | | 8 |
| Bosnia and Herzegovina | 2026-11-26 | 112 | | 25 | | 40 |
| Czechia | 2026-12-24 | 168 | | 33 | | 53 (81 volumes) |
| Estonia | 2026-12-24 | 124 | | 10 | | 95 (96 volumes) |
| Finland | 2026-12-24 | 325 | | 28 | | 305 (306 volumes) |
| Hungary | 2026-11-26 | 132 | | – | | 49 (64 volumes) |
| Iceland | 2026-11-26 | 316 | | 31 | | 2 |
| Ireland | 2026-11-26 | 184 | | 10 | | 19 (58 volumes) |
| Kosovo | 2026-12-24 | 6 | | – | | 23 (27 volumes) |
| Latvia | 2026-11-26 | 94 | | 53 | | 140 |
| Norway | 2026-11-26 | 2373 | | 150 | | 164 |
| Poland | 2026-11-26 | 757 | | 137 | | 92 (161 volumes) |
| Serbia and Montenegro | 2026-11-26 | 190 | | 50 | | 14 (15 volumes) |
| Slovakia | 2026-12-24 | 124 | | 38 | | 43 (54 volumes) |
| Sweden | 2026-11-26 | 375 | | 123 | | 271 (313 volumes) |
| Austria | 2026-12-25 | 185 | | 26 | | 37 (129 volumes) |
| Denmark | 2026-11-26 | 268 | | 89 | | 141 (155 volumes) |
| North Macedonia | 2026-12-15 | 30 | | 35 | | 5 (7 volumes) |
| Romania | 2026-12-24 | 452 | | – | | 209 (220 volumes) |

## Airspaces

An airspace is a list of volumes: the parts of a TMA (`TMA TOULOUSE partie
1.1`, `partie 2`…), or its layers, each with its own class and limits.
`id` (required) is unique in the edition and stable across editions,
like the `gml:identifier` of AIXM 5.1: the identifier of the source when
it has one (France: the `mid` of the `Ase` in AIXM 4.5, `1560649` for
`TMA TOULOUSE`), else the type and the designator, or the type and the
name when there is no designator (`TMA ALMATY`, `P UAP1`, `CTR NARITA`):
the records of the source having the same type and designator (or name)
are the volumes of one airspace. Nothing is ever appended to make an id
unique.

Airspaces of the same type sharing a designator are the parts of one
airspace published apart, and are written as one airspace, a volume per
part. In France, 7 designators are shared so, without an `Adg` grouping
them in AIXM 4.5, by parts named `-1`, `-2`…: the AER `LFV8425MOD` (`8425-1`,
`8425-2`, `8425-3`, model flying), `LFV8553MOD`, `LFV9004MOD`, `LFV9006MOD`,
`LFV9633MOD`, the PJE `LFV442PJE` (`442-2` is active when `442-1` is not) and
`LFV334PJE`. The airspace has the `id` of its oldest part (the smallest
`mid`, so that a part added later does not change it), the name shared by
the parts (`8425`) and each part as `part` (`8425-2`) with its own `mid`.
Airspaces of different types sharing a designator (the CTR and the TMA
`LFRH`) are not merged. In the other countries, the id is the type and the
designator: the records with the same one are already one airspace.

`designator` is the published designator, as written (in AIXM, `codeId`);
it may be absent, and it is not unique: France has 4088 airspaces for 3965
designators (`LFRH` for the CTR and the TMA of Lorient, a FIR and its UIR); the type tells them apart.

```json
{
  "id": "1560649", "type": "TMA", "name": "TOULOUSE", "designator": "LFBO",
  "volumes": [{
    "part": "1.1", "designator": "LFBO1.1", "class": "D",
    "lower": {"text": "2000ft AMSL", "value": 2000, "unit": "FT", "reference": "MSL"},
    "upper": {"text": "3000ft AMSL", "value": 3000, "unit": "FT", "reference": "MSL"},
    "boundary": [{"kind": "point", "latitude": 43.9861111, "longitude": 1.4188889}, ...],
    "polygon": [[1.4188889, 43.9861111], ...],
    "hours": "H24", "remarks": "Except for a part of the LF-R 112 FONSORBES when active.",
    "mid": "7162803"
  }, ...]
}
```

- `lower`, `upper` (always present): the limit as published (`text`),
  and read: `value`, `unit` `FL`, `FT` or `M`; `reference` `STD` (flight
  level), `MSL` (altitude), `SFC` (height above the surface; `SFC` itself
  is 0 ft above it) or `UNL` (no value). The same everywhere: the
  surface, `GND`, `SFC`, `0 ft AGL`, a height of 0, and a lower limit not
  given by a structured source (AIXM 4.5, the shapefiles of Japan) are
  `{"text": "SFC", "value": 0, "unit": "FT", "reference": "SFC"}`;
  `UNL`, `UNLTD`, `unlimited`, `FL 999` (and above), `99999 ft`, and an
  upper limit not given by a structured source (empty or `-` in Japan: the
  flight restrictions over nuclear facilities) are `{"text": "UNL",
  "reference": "UNL"}`. `0ft AMSL` (sea level) stays an altitude. A
  standard pressure altitude in metres (China: `QNE 4 500 m`) is
  `{"text": "4500m STD", "value": 4500, "unit": "M", "reference": "STD"}`.
  In free
  text, a row without both limits is left out, not completed.
- `alternatives`: the other values published for the same limit (in AIXM
  4.5, `…DistVerMnm` for the lower limit, `…DistVerMax` for the upper one),
  read the same way. A lower limit with an alternative is the higher of the
  two (`FL 065` / `1000ft ASFC`, "Plancher : le plus haut des deux
  niveaux"). An upper limit with an alternative has no single meaning, see
  `remarks`: the higher of the two for some CTR ("Plafond : le plus haut
  des deux niveaux"), the same ceiling as an altitude and as a height
  (`AER`: `1400ft AMSL` / `1000ft ASFC`), or ceilings for different
  aircraft (`SUR`: `1000ft ASFC` for single piston engines and helicopters,
  `3300ft ASFC` for the other powered aircraft). `value` is the first
  published one.
- `boundary`: the lateral limits as published, in order: `point`
  (`latitude`, `longitude`), `arc` (`direction`: `clockwise` or
  `counterclockwise`, `center`, `radius`, `unit`, and `navaid`, the
  identifier of the VOR/DME at its centre, for a DME arc) from the point
  before it to the point after it, `circle` (`center`, `radius`, `unit`)
  alone, `border` (`name`, e.g. `FRANCE_SPAIN_WEST`, and `path`, its points
  as `[longitude, latitude]`) followed from the point before it to the
  point after it, and `sector` (see below). A point published as a fix of
  a VOR/DME (`BKK R035/51.3D`) may have `navaid`, `radial` (magnetic),
  `distance` and `unit`, its `latitude` and `longitude` computed with the
  declination of the navaid. An arc published without direction is the
  shorter one where the country page says so (Singapore, Thailand).
- `sector`: `{"kind": "sector", "center", "navaid", "inner", "outer",
  "unit", "radials": [from, to], "declination"}`, the annulus between two
  DME distances of a VOR/DME (`inner` 0: a disc), and, with `radials`,
  only between two magnetic radials, clockwise from `from` to `to`
  (`declination`, east positive, then needed). Alone, the lateral limits
  are the sector itself; after other elements, the part of their polygon
  inside the sector: Singapore publishes the sectors of its ACC as a
  polygon divided in areas by DME distances (`AREA D (35 DME SJ - 45 DME
  SJ)`), each area is the polygon of the sector then the `sector` 35–45
  NM of SJ. See [dme.md](dme.md).
- `polygon`: the closed ring, as `[longitude, latitude]` (the order of
  GeoJSON, `shapely.Polygon(polygon)`): the arcs and circles in points
  every 5° at most, from the distance to the centre of the point before to
  the one of the point after (the published radius for a circle), the
  borders along their `path`, the part inside a `sector` computed in the
  azimuthal equidistant projection of its VOR/DME; a border without `path`
  (a source without the geometry of the borders) is a straight line, and
  the volume has `"approximate": true` (absent otherwise; for an area cut
  by a `sector`, only if the straight line crosses the area).
- `point`, instead of `polygon`: lateral limits published as a single
  point (France: 2122 activity sites of model flying, parachuting,
  winches… with one vertex and no radius), as `[longitude, latitude]`
  (GeoJSON `Point`), with `radius` and `unit` when published (none so far);
  `boundary` is that one `point`. A volume has exactly one of `polygon`
  and `point`.
- when published: `part`, `designator` (of the part, `LFBO1.1`), `class`,
  `hours`, `remarks` (as published), `mid` (the identifier of the part in
  the AIXM data set).

Outside France and Japan, the airspaces are read from the free text of the
AIP (`aiploader.formats.freetext`: coordinates, circles, arcs, borders,
levels, DME distances: `aiploader.formats.dme`). A volume that is not
fully understood (an arc without centre, or without direction where the
shorter arc is not the rule, an ellipse, two circles, limits `By NOTAM`,
an area `excluding` another, a polygon crossing itself) is left out, never
guessed; each country's page says what is left out, and a country whose
text is not precise enough has no airspaces (Malaysia).

## Navaids

`declination` is the magnetic declination (variation) of a navaid, in
degrees, east positive, as published with it in ENR 4.1 (`ANYANG
VORTAC(8° W)`: -8 in Korea, `AKTAUDVOR/DME (8E/2021)`: 8 in Kazakhstan),
absent when not published (Thailand, Singapore, Malaysia: the column
`VOR/VAR` is empty; China, France, Japan, and some European states). A
radial is magnetic: its true bearing is the radial plus the declination. A radial drawn without it is
off by the distance times the declination in radians: 0.6 NM at 50 NM
with 0.7° (Thailand), 7 NM with 8° (Korea).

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

for country, effective, tables in at("~/Documents/data/airac/aiploader", "2026-12-01"):
    print(country, effective, {k: len(v) for k, v in tables.items()})
```
