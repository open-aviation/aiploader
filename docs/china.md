# China

## Source

The Civil Aviation Administration of China (CAAC, through the Aeronautical
Information Service Center) publishes the eAIP of China at
https://www.eaipchina.cn, in Chinese and in English. The site needs an
account (registration with a mobile phone number, then a login with a
code); it serves the edition in effect and the next one. An edition is a
package (`EAIP2026-13.V3.1`: AIRAC 2026-13, version 3.1), effective at
16:00 UTC the day before the AIRAC date (00:00 in Beijing): the edition of
AIRAC 2613 (24 December 2026) is effective on `2026-12-23T16:00Z`.

The site is a tree: each entry has a PDF (`/Data/<package>/Terminal/ZBTJ/
<hash>.pdf`), and some a page drawn from a JavaScript file of structured
data (`var CTAAREA_AIP = {"list": [...]}`). The files are only served to a
logged-in browser: a script, run in the console of the browser, downloads
the national tables and the pages of the airports of your choice. Log in on
[eaipchina.cn](https://www.eaipchina.cn/), open the console of the developer
tools, paste the script (`aiploader china script | pbcopy` on macOS), and
run:

```js
await eaipchina({ airac: "2026-13", airports: ["ZBTJ", "ZBAA"] });
```

The browser saves `eaipchina_2026-13.tar`, to extract in the folder of the
edition, named after its effective date:

```sh
mkdir -p $AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23
tar -xf eaipchina_2026-13.tar -C $AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23
```

The script stops if the session expires (a PDF served as an error): log in
again and run it again. The folder of an edition:

```text
$AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23/index.json
$AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23/national/<hash>.js
$AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23/ZBAA/aoi.js
$AIRAC_DATA/aiploader/apac/china/eaip/2026-12-23/ZBAA/pdf/<hash>.pdf
```

`index.json` has `airac` (`2026-13`), `package`, the tree entries of each
aerodrome (`airports`: `{"ZBAA": [{name, pdf, aoi}]}`, `pdf` and `aoi`
from the folder of the edition) and the national tables (`national`:
`name` (`ENR 3.2.1 Air routes of Series A`), `template`, `file`). An
aerodrome saved with the first layout has its own `ZBTJ/index.json`
(`entries` with `pdf` from `ZBTJ/`, the national tables in `ZBTJ/data/`)
and its AD 2 JSON in `ZBTJ/eaipchina_ZBTJ_AOI.js`; a national file saved
twice (same name) is read once, the one of `national/` first, and a file
that is an error page of the site (`{"status":404…}`) is skipped. The
files of the site are not redistributed: the tests use hand-written
samples.

`aiploader china editions` lists the folders; `aiploader china build
[--date YYYY-MM-DD]` writes `$AIRAC_DATA/aiploader/apac/china/<date>.tar.zst` for
the edition in effect (the name of the folder: `2026-12-23`); `airac` is
the cycle of `index.json` (`2613`). The manifest lists every file read,
with its section or table and its SHA-256.

The JavaScript files are read as JSON, after the `var NAME =` prefix and
the byte order mark, never evaluated; the PDF with `pdftotext -layout`.

## Content (an example)

For example, the edition of 2026-12-23 downloaded for 7 aerodromes:
ZBAA (Beijing/Capital), ZBAD (Beijing/Daxing), ZBTJ (Tianjin/Binhai),
ZGGG (Guangzhou/Baiyun), ZGSZ (Shenzhen/Baoan), ZSPD (Shanghai/Pudong),
ZSSS (Shanghai/Hongqiao).

| Table      | Count | From                                                                                                                |
| ---------- | ----- | ------------------------------------------------------------------------------------------------------------------- |
| points     | 2569  | 2265 waypoints (ENR 4.4, ENR 3, waypoint lists), 239 VOR/DME and 58 NDB (ENR 4.1, AD 2.19, ENR 3), the 7 aerodromes |
| airports   | 7     | AD 2.1, 2.2, 2.12, 2.13 (JSON): 4 to 10 runway directions each                                                      |
| routes     | 648   | ENR 3.2 (series A, B, G, R, V, W) and 3.3 (RNAV): 3405 points                                                       |
| procedures | 983   | 498 SID, 221 STAR, 162 approaches, 102 holdings                                                                     |
| airspaces  | 735   | 8 FIR, 22 CTA, 47 TMA, 594 sectors (ENR 2.1); 46 R, 11 D, 1 P (ENR 5.1); 3 CTR, 3 fuel dumping areas, 1 R (AD 2.17) |

| Aerodrome | Runways | SID | STAR | Approaches | Holdings | AD 2.17                                |
| --------- | ------- | --- | ---- | ---------- | -------- | -------------------------------------- |
| ZBAA      | 6       | 66  | 14   | 21         | 18       | CTR (circle), fuel dumping             |
| ZBAD      | 8       | 67  | 10   | 21         | 11       | CTR (circle); fuel dumping of ZBAA     |
| ZBTJ      | 4       | 42  | 16   | 12         | 7        | CTR, fuel dumping                      |
| ZGGG      | 10      | 82  | 81   | 55         | 24       | none (fuel dumping on a chart)         |
| ZGSZ      | 6       | 63  | 66   | 17         | 7        | none (CTR: arc centred on a threshold) |
| ZSPD      | 8       | 128 | 16   | 24         | 23       | fuel dumping, R (CTR in words)         |
| ZSSS      | 4       | 50  | 18   | 12         | 12       | same as ZSPD (CTR in words)            |

### Points

- ENR 4.1 (`RADIONAVAID`): `designator`, `type` (`VOR/DME`, `NDB`) as
  `kind`, `N39°06.6′` (tenths of minutes), `nameEn`, `frequency` (`113.55
MHz`, `475 kHz`), `channel` (`CH 82Y`), `purpose` as `usage` (`ALL`,
  `ENROUTE`, `TERMINAL`). Two NDB share their identifier with another one
  far away (`CD@NDB#1`, `HG@NDB#1`);
- ENR 4.4 (`DESIGNATEDPOINT`): `designator`, `N36°00′02″`, the routes
  through the point (`routes`: `A593 W568`);
- the points of ENR 3 (`ROUTE`), `N43°11′00″ E085°58′25″`: the same point
  as one of ENR 4.1 or 4.4 with the same identifier and kind within 0.01°,
  else a new one (with `name` and `reporting`, `ON_REQUEST`, `COMPULSORY`);
- the waypoint lists of the aerodromes (`ZBAA-0W-1`), `AA111
N40°09'38.2"E116°30'48.3"` (the degree sign of these pages is read as
  `¡ã`), the same within 0.01° as a point of ENR 4.4;
- the navaids of AD 2.19 having coordinates, with `frequency` and
  `channel`. The ILS (localizer, glide path, DME) are given relative to
  the runways (`161° MAG/310m FM RWY16L end`): not read.

### Aerodromes

From the AD 2 JSON (`var AD_AIP = {"AD_2_1": …}`, `<ICAO>/aoi.js`), else
the text of the AD 2 PDF. AD 2.1 and 2.2: `icao`, `iata`, `name`
(`BEIJING/Capital`), the reference point (`N40°04.4′ E116°35.9′`),
`elevation` (`elevation_unit` `M`), `variation` (`7°30′W (2022)`), `type`
(`CIVIL`) and `reference_code` (`4E`, or by runway: `RWY01/19,
RWY18L/36R: 4F; RWY18R/36L: 4E`). `runways` (AD 2.12), one per direction:
`designator`, `length` and `width` (m), `true_bearing`,
`magnetic_bearing`, `surface` (`CONC/ASPH` when it changes along the
runway), `threshold_elevation`, `displaced_threshold_elevation`,
`touchdown_elevation` (m), and the declared distances of AD 2.13 (`tora`,
`toda`, `asda`, `lda`, m; the first row of each direction, the others
being from intersections). The coordinates of the thresholds are `null`
in the JSON of the 7 aerodromes (`Nil` in the PDF) and absent from the
charts: the runways have no position.

### Procedures

From the database coding tables (`ZBAA-0C-1` to `0C-21`, `ZBTJ-9Z01`…), a
table going on at the top of the next page. A title starts a table:
`RWY16L/16R/34L/34R SID BOTPU-2W`, `RWY16L/16R STAR OMDEK-3H(by ATC)`,
`RWY16L Approach Transition TJ919`, `RWY34L Approach Transition z NLG`,
`RWY16L Missed Approach RNAV ILS`, `RWY01 Missed Approach`, `RWY16L/16R
STAR Holding(Outbound Distance:10km)`, `Holding(Outbound Time:1.5min)`;
its parts are `RWY16L Runway Transition` (or `RWY02L/02R Runway
Transition (by ATC)`), `PIMOL Enroute Transition` and `Common`.

- SID and STAR: one per runway of the runway transitions and per enroute
  transition (`transition`): a SID is the runway transition, the common
  part, the enroute transition; a STAR the enroute transition, the common
  part, the runway transition (an `IF` dropped when it is the last fix of
  the part before). One for all the runways of the title without runway
  transitions. `name` as published (`BOTPU-2W`, `OMDEK-3H(by ATC)`),
  `designator` as filed (`BOTPU2W`). At ZBAA and ZBAD the coding tables
  give the six characters of the navigation databases (`IDKE5Y` for the
  `IDKEX-5Y` of the chart, whose table lists both): the designator is
  completed with the five-letter fix starting with the four letters (the
  last fix of the SID, the first of the STAR), `IDKEX5Y`, the published one
  kept in `database_designator` (85 SID and STAR, all matching the tables
  of the charts);
- approaches (`kind` `APPROACH`): one per runway and approach transition
  (`transition` `TJ919`), and one with the missed approach, its legs having
  `missed`; `designator` `RNAV ILS RWY16L` for both (the transitions of
  the variant `z` with the missed approach `… z`). Without a coded missed
  approach (Shenzhen), the runway and variant: `RWY15`, `RWY34L z`. The
  final approach segment is not coded;
- holdings (`kind` `HOLDING`, `designator` the fix): the `HM` leg, the
  outbound distance in `distance` (NM, as in Japan) and as published in
  `distance_published` (`10km`), or the outbound time in `time` (minutes).

The legs have the fields of Japan: `sequence`, `path` (ARINC 424), `fix`,
`fly_over` (`Y`), `course` (magnetic), `turn`, `altitude`, `speed`
(`MAX230` as `-230`, at or below; `AT260` as `260`), `navigation`
(`RNAV1`), `remarks` (`or by ATC`, `ALT by ATC`). A radius to fix leg
(`RF[RSZ41, 2.1]`) has `center` (the id of its centre) and `radius` (NM).
The altitudes are in metres as published, with `altitude_unit` `M` (in
feet, without it, on the pages headed `Altitude (ft)`); a single altitude
does not say whether it is a minimum, a maximum or exact (the charts draw
it as lines): no sign. A window is published on the lines above and below
the leg: the lower limit is the altitude (`+3600`, at or above), the upper
one `altitude_upper` (`4800`, at or below).

```json
{"airport": "ZBTJ", "kind": "SID", "designator": "BOTPU3T", "name": "BOTPU-3T", "runways": ["34L"],
 "legs": [
  {"sequence": 1, "path": "CA", "course": "341", "altitude": "130", "altitude_unit": "M", "speed": "-205", "navigation": "RNAV1", "fix": null},
  {"sequence": 2, "path": "DF", "fix": "TJ896", "turn": "R", "speed": "-230", "navigation": "RNAV1"},
  {"sequence": 3, "path": "TF", "fix": "TJ833", "navigation": "RNAV1"},
  …
  {"sequence": 11, "path": "TF", "fix": "BOTPU", "altitude": "4800", "altitude_unit": "M", "navigation": "RNAV1"}]}
```

```json
{"airport": "ZSSS", "kind": "STAR", "designator": "SASAN8", "transition": "PIMOL", "runways": ["36L", "36R"],
 "legs": [ …,
  {"sequence": 5, "path": "TF", "fix": "SS614", "altitude": "5100", "altitude_unit": "M", "speed": "260", "navigation": "RNAV1"},
  {"sequence": 6, "path": "TF", "fix": "SASAN", "navigation": "RNAV1", "altitude": "+3600", "altitude_upper": "4800", "altitude_unit": "M"}, …]}
```

Not read: the conventional approaches (no coding table, the chart only),
the final approach segments.

### Routes

ENR 3 (`ROUTE`, one file per series: 3.2.1 to 3.2.6, 3.3.1 RNAV routes):
a route has `designator` and `routePointSegment`, its points and segments
one after the other. A route has its `points` in the published order and
`segments` between them: `mea` (`minFlightAltitude`: metres, `mea_unit`
`M`, unless `2 000FT`), `forward` and `backward` (the directions of
flight, `directionForward`, `directionBackward`), `distance` (NM;
published in kilometres unless `63NM`), `controlling_unit`; `navigation`
(`RNAV2`, `RNP4`…) on the route when the same on every segment, else on
the segments (108 routes).

```json
{"designator": "W45", "navigation": "RNAV2", "points": ["OSUBA", "ASAVA", …, "LIN", "CD@NDB#1", …],
 "segments": [{"mea": 2135, "mea_unit": "M", "forward": true, "backward": true, "distance": 40.5, "controlling_unit": "Beijing ACC"}, …]}
```

### Airspaces

ENR 2.1, from the national tables:

- `FLIGHTAREA` (ENR 2.1.1): the FIR. `CTAAREA` and `APPAREA` repeat them:
  read from `FLIGHTAREA` only;
- `CTAAREA` (ENR 2.1.3): the CTA (`ZBAACTA`, Beijing Control Area) and
  their sectors (`AR01`…);
- `APPAREA` (ENR 2.1.5): the terminal and approach control areas, type
  `TMA` as in the source (`ZBTJAPP`, Tianjin Approach Control Area;
  `ZBAATMA`, Beijing Terminal Control Area), and their sectors (`AP01`…).

The id is the type and the location indicator (`TMA ZBTJAPP`, `SECTOR
ZBTJAP01N`): unique, no airspace is merged. A sector is named after its
area (`Tianjin Approach Control Area AP01`). The sectors of an area
published for each runway configuration have their own location indicator
(`ZBTJAP01N` and `ZBTJAP01S`, with `RWY34L/34R in use at ZBTJ` and
`RWY16L/16R in use at ZBTJ` in `remarks`). The English lines of `note` are
in `remarks` (`Exclude ZBTJAP01 and ZBTJAP02`: the exclusions are not
applied to the polygon).

The limits are in metres: `QNH 1 500 m` and `6 000 m` are altitudes
(`1500m AMSL`), `QNE 4 500 m` a standard pressure altitude (`4500m STD`,
`reference` `STD`, `unit` `M`), `GND` the surface; `(exclusive)` (or
`(不含)`) is kept in the text (`7800m AMSL (exclusive)`). Lateral limits:
points (`N452317 E1152115`), arcs (`a clockwised arc with radius of 30km
centered at N251217 E1101244`, sometimes over two entries), a circle
(`centered at Fuzhou VOR 'FOC'`: the navaid of ENR 4.1), `National
Boundaries` and `Hong Kong Boundaries` (borders without geometry: straight
lines, 53 airspaces `approximate`).

Limits by part of the area (49 of 50 areas: Beijing, Guangzhou, Chengdu,
Lijiang, Jieyang, Hangzhou, Nanjing and Shanghai APP, 8 CTA sectors): a
volume per part, cut from the polygon of the area (shapely, in degrees):

- `In area: <points> <upper> ——— <lower>`: the area within the points;
- `Other area: <upper> ——— <lower>`: the rest of the area (or its points);
- `West of <point>-<point>` / `East of …`: the area on each side of the
  line;
- parts one above the other (Chengdu: `GND`–`4500m`, `4500m (exclusive)`–
  `6000m`) may overlap; parts with the same limits may not, and the parts
  must cover the area (within 0.1 %).

`SECTOR ZBAAAP01N`: `SFC`–`1800m AMSL` in the 4 points, `SFC`–`2700m
AMSL` in the rest. The pieces have only points (`boundary` and `polygon`
the same).

ENR 5.1 (`WARNING`, 5.1.2 prohibited, 5.1.3 restricted, 5.1.4 danger):
type `P`, `R`, `D`, `designator` and `name` as published (`ZB(P)801`, id
`P ZB(P)801`), points (`N395645 E1161814`, `N310146.5 E1034000`) or a
circle (`A circle with radius of 17KM centered at N403132 E1150530.`;
the same in Chinese is left out). The limits have no unit (`20 000` /
`GND`): metres, as everywhere in this AIP (`30 000` m is `UNL`, as in the
other sources). `restrictiveClass` without its Chinese words in `remarks`
(`Daily: H24 Beijing prohibited area Aircraft are prohibited to enter.`).

AD 2.17 of each aerodrome (JSON: `designation`, `noteLateralLimit`,
`noteVerticalLimit`): `designator` the aerodrome, `name` as published, so
the id is `CTR ZBAA`, `FUEL DUMPING ZBTJ`, `R ZSPD`. Lateral limits:
`N390900E1171400-…`, `N4156E11546` (minutes), `N38 58.0E117 58.0`, `A
circle, radius 15km centered at AD ARP` (the reference point), `arc
centered at N223346E1135510, radius 10km` (without direction: the
shorter). Vertical limits: `600m and below`, `600m MSL(inclusive) and
below (…)`, `SFC-600m(QNH)`, `SFC-QNH1500m(exclusive)`, `Above 4000m`,
`3000m and ABV`. An area published by two aerodromes (the fuel dumping
areas of ZBAA and ZBAD, of ZSPD and ZSSS; the restricted area of ZSPD and
ZSSS) is read once, `Also AD 2.17 of ZSSS.` in its `remarks`.

Not read (edition 2026-12-23), and reported:

- `SECTOR ZBAAAP03S`: `West of` / `East of` a line and a third area
  without a header, overlapping them;
- 7 areas without limits (`————————` alone): the lower control areas
  (`ZBAALTA`, `ZGGGLTA`…), `ZSSSAR22`, `ZSAMAR07`;
- `ZPJHAPP` (an arc centred on `Xishuangbanna ARP`, an aerodrome not
  downloaded);
- polygons crossing themselves: FIR ZWUQ, CTA ZYHBCTA and ZWWWCTA, SECTOR
  ZWWWAR02 (along the national boundary as straight lines);
- FIR VHHK and RCAA (no lateral limits: see the AIP of Hong Kong);
- ENR 5.1: `ZP(R)201`, `ZP(R)417` (limits `by NOTAM`);
- AD 2.17: the CTR of ZGSZ (an arc centred on `THR15`, a threshold without
  coordinates), of ZSPD (`10km range beside landing path after RWY
aligned`) and of ZSSS (`Within 10km west of RCL and 7km east of RCL…`);
  the fuel dumping areas of ZGGG (`See Fuel Dumping Area Chart`); the
  `Prohibited Fly Over Area` of ZBAA, ZBAD, ZBTJ (a rule on manoeuvres
  around CB, without vertical limits); the altimeter setting regions.

ENR 5.3.1 (`DANGEROUSACTIVITY`, releases of meteorological balloons) is
not read: an upper limit without unit (`35 000`), often no radius.
