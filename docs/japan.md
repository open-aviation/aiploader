# Japan

## Source

The AIS Japan (Civil Aviation Bureau) published the AIP of Japan as an eAIP
at https://aisjapan.mlit.go.jp, for registered users. This site no longer
exists (its domain no longer resolves, December 2026): the AIP has moved to
the SWIM portal of the Civil Aviation Bureau, https://top.swim.mlit.go.jp/swim/
(in Japanese; NOTAMs moved there on 4 March 2026). The en-route part (ENR 3,
ATS routes; ENR 4, navaids and points) is only there.

### SWIM portal

An account is created at https://top.swim.mlit.go.jp/swim/signup (e-mail
address, then personal details), free. Once logged in
(https://web.swim.mlit.go.jp/service/portal), each service of the list
(`サービス`) has a page (`/service/servicedetails/details/<number>`) and
must be started (`サービス利用開始`) before use; some need a review
(`サービス利用審査`):

| Service | Number | Access | Review |
| --- | --- | --- | --- |
| AIP file download (AIPファイルダウンロードサービス): the PDF files of the AIP | S2002 | browser | no |
| AIP browsing (AIP閲覧サービス) | | browser | |
| AIP data delivery, first time (AIPデータ配信サービス（初回）): AIP and obstacle data in AIXM (XML), all the data when the service starts | M2001 | message delivery (machine to machine) | yes |
| AIP data delivery, updates (AIPデータ配信サービス（更新）) | P2005 | message delivery | |
| Airspace profile (空域プロファイルサービス) | | browser | |

The AIXM data set (product specification version 1.3.0) would give the
en-route network of Japan as for China and EUROCONTROL, with nothing to
extract; it is delivered by messages to a system, after a review.

### AIP file download (S2002)

Once the service is started (personal details asked, then log out and in
again), it opens a file share (Nextcloud,
`https://web.swim.mlit.go.jp/f2afds/AIP.php/s/<token>`), with the edition in
effect and the next one only (20261126 and 20261224 in December 2026):

- `1_AIP(PDF)/<edition>/`: `ENR_<edition>.pdf` (the whole ENR, 776 pages),
  `GEN`, `AD1`, `SUP`, `AIC`, the charts `ENRC/`, and the aerodromes:
  `AD2_Combine/<ICAO>__<date>.pdf`, one PDF per aerodrome (134), the date
  being its last change; `AD2_Separate/`, the same split by page;
- `3_AIP(Shapefile, KML)/<edition>/`: shapefiles and KML (WGS 84), among
  which `RNAV_ROUTES` (1368 segments) and `ATS_ROUTES` (480), segments
  between two points with their designator, MEA, navigation specification,
  tracks and distance; `REP_WPT` (1292 points), `RADIO_NAVIGATION_AIDS`
  (135, with identifier, type, frequency), `AERODROME_REFERENCE_POINT`
  (127, ICAO and IATA codes), `Oceanic_Transition_routes`, `Direct_routes`,
  airspaces; `Documents/`, their description;
- `Initial data for AIP Data Distribution Service` (AIXM): for the users of
  the AIP data delivery service only.

The segments of the routes have no point names, but each end has exactly the
coordinates of a point, a navaid or an aerodrome of the same edition (all
the 2736 ends of RNAV_ROUTES and the 960 ends of ATS_ROUTES of 20261126,
never ambiguous): the routes are rebuilt from them (Y88: 13 segments from
KCC to SUGAL).

The PDF of an aerodrome in `AD2_Combine` gives the same content as the
mirror used before, https://nagodede.github.io/aip/japan/ (not updated since
1 March 2026): `RJTT__20261126.pdf` gave the same procedures and
waypoints as its last version. SWIM replaces it; the editions before
November 2026 are not kept.

The files are downloaded by hand from a browser (the share needs the session
of the portal), into a folder per edition:

```text
$AIRAC_DATA/aiploader/apac/japan/swim/20261126/shapefile_kml_20261126.zip
$AIRAC_DATA/aiploader/apac/japan/swim/20261126/AD2_Combine/RJTT__20261126.pdf
$AIRAC_DATA/aiploader/apac/japan/swim/20261126/ENR_20261126.pdf  (not read)
```

`AD2_Combine` may hold two PDF of an aerodrome (seven aerodromes on
20261126, with an amendment of 1 December): the latest one dated at or
before the edition is read, else the earliest.

`aiploader japan build` writes one archive per edition folder (see
[format.md](format.md)): points, navaids and aerodromes of the shapefiles,
the routes rebuilt from their segments, the procedures of each PDF in
`AD2_Combine`. A waypoint of a procedure is the point of the shapefiles with
the same identifier within 0.01°, or a new point. The shapefiles
give the fixes missing in the PDF of their aerodrome (en-route points, see
below): the 130 procedures of RJTT have no fix left without coordinates.
Elsewhere, 153 legs (110 procedures) name a fix whose coordinates were not
found: it is not in `points.json`.

## Extraction

The words of each page are extracted with their position (pdfplumber,
`extract_words`). `pdftotext -layout` was tried first: it compresses the
spaces of each line differently, and the headers of the tables (narrower
than their columns) no longer match the values.

### Coding tables

The RNAV procedures (AD 2.24, pages `RJTT AD2.24-SID-n` and
`RJTT AD2.24-STAR-n`) have a coding table per runway (or group of runways):

```text
RJTT/TOKYO INTL                                         RNAV SID
VAMOS FOUR DEPARTURE
RWY16R
Serial  Path       Waypoint   Fly  Course  Magnetic  Distance Turn      Altitude Speed  Vertical Navigation
Number  Descriptor Identifier Over °M(°T)  Variation (NM)     Direction (FT)     (KIAS) Angle    Specification
001                                158                                  +500
        VA         –          –    (150.0) -7.9      –        –                  –      –        RNAV1
002     DF         T6R11      –    –       -7.9      –        –         –        –      –        RNAV1
003                                207                                  +9000
        TF         VAMOS      –    (199.5) -7.9      14.5     –                  –      –        RNAV1
```

- the name of the procedure is alone on its line (names also appear in the
  labels of the charts, on other lines); the designator of the flight plans
  is built from it: `VAMOS FOUR DEPARTURE` → `VAMOS4`, `TIARA TWO A
  DEPARTURE` → `TIARA2A`; when the name of the point has more than five
  letters, the designator is kept as published (`OSHIMA 1A ARRIVAL` →
  `OSHIMA1A`) and, for the name of a navaid (`OSHIMA`, the VORTAC `XAC`,
  by the names of the shapefiles), the coded designator of ICAO (Annex
  11, Appendix 3), of the navigation databases and of the flight plans,
  which takes the identifier of the navaid, is the `database_designator`:
  `XAC1A`, `NIIGATA ONE DEPARTURE` → `GTC1`, `CHITOSE 1K ARRIVAL` → `CHE1K`
  (the VOR/DME, not the TACAN `ZYT`). The coded designator is not printed
  in the AIP; the names which are not navaids (`KURUME FIVE DEPARTURE`,
  whose variants end at `OMUTA`, `SGE` or `YAMEK`) have none (thrust
  derives `KURUM5` by the rule of ARINC 424); a name which is not a point
  with a number or a letter (`OSHIMA NIGHT ARRIVAL`, `CARDS NORTH
  ARRIVAL`) is kept as it is;
- the runways are on a line `RWY16R`, `RWY34L/RWY34R`, or after `RNAV STAR`
  (`RNAV STAR RWY34R/34L`); a table on the next page keeps the name of the
  procedure when it has one of its fixes. A table whose name is not found is
  left out, and the command prints it;
- a value belongs to the column whose header is the closest horizontally
  (values are centered under their header), and to the leg whose serial
  number is the closest vertically: the values of a leg are printed on one,
  two or three lines, above or below its serial number;
- an empty cell is a dash (`–`, or a glyph without a character on some
  pages, `(cid:20959)`);
- the course is the magnetic course and the true course in parentheses
  (`158 (150.0)`); altitudes are constraints (`+500`: at or above, `-7000`: at
  or below, `13000`: at); speeds in knots (`230`, `-250`: at or below);
- a procedure may have transitions, each with its own table under a line
  `MIYAKO TRANSITION`: the table has a `transition` and no runway;
- some header words are printed with glyphs and glued to the next one
  (`MagneticDistance`): the word is split in proportion to its characters;
- a table ends at a note (`CHANGE`, `Note`, a word starting with `*` such as
  `RWY16R *MUST be used for database coding.`), at a holding table (`Hold`,
  `Inbound`), at the title or header of the next table (`RWY..`,
  `.. TRANSITION`, `Serial`, `Coordinates`), or after a vertical gap of 40
  points.

### Glyphs

Some pages are printed with fonts without a character map: pdfplumber gives
the glyph numbers (`(cid:20)(cid:23)(cid:19)`). In these fonts, glyph n is
the character n + 29 (3 is a space, 20 is `1`, 36 is `A`) and glyph 219 is
the degree sign: `(cid:20)(cid:23)(cid:19)(cid:21)(cid:26)(cid:23)(cid:27)(cid:17)(cid:23)(cid:40)`
is `1402748.4E`. Other glyphs are kept (20959 is a dash). The words are
decoded before parsing; the cached words are not changed.

Conventional procedures have no coding table: they are not read.

### Waypoints

A latitude (`352108.8N`) is read with its longitude (`1394542.2E`) in three
layouts, by order of priority:

1. the waypoint tables (`Waypoint Identifier, Coordinates`): the longitude
   is on the right of the latitude (the slash between them is drawn), and
   the identifier is the closest word on its left, up to 4 points above or
   below;
2. the radio navigation aids (AD 2.19): the longitude is on the next line
   (`VOR CHE 116.9MHz H24 424159.65N/`, then `1414110.20E`), and the
   identifier further on the left (operating hours such as `H24` are not
   identifiers);
3. the labels of the charts: a stack of identifier, latitude and longitude.

### Results, edition of 26 November 2026

127 aerodromes, all with their PDF; procedures are read for 83 of them: 896
procedures (590 SID, 306 STAR). The tables without a name (31) are left out.
RJTT: 130 procedures; RJBB: 78; RJAA: 48. The archive also has 3723 points
and navaids and 391 routes.

Limits:

- conventional procedures are not read (no coding table);
- 13 procedures have neither runway nor transition (at RJDA, RJFO, RJNA, RJNT
  and RJOW: `SHINO` at RJNA): several may have the same name, and are told
  apart on the charts only.

## Airspaces

From the shapefiles of the SWIM zip (`aiploader.countries.apac.japan.
airspaces`): a polygon per record, its limits in `ALT_UPPER` and
`ALT_LOWER` (`12000FT`, `FL240`, `3000FT AGL`, `UNL`; empty: the surface),
no class. The types:

| Layer | Type | Name |
| --- | --- | --- |
| `Control_zone_and_Information_zone` | `CTR`, `INFORMATION ZONE`, `AIRPORT TRAFFIC AREA` (from the end of `NAME`) | `NARITA` |
| `Approach_control_area_CIVIL`, `_MIL` | `APP` | `Tokyo` (several volumes) |
| `ACC_Sector_below_FL335`, `_at_or_above_FL335` | `SECTOR` | `N55(375-)` (its designator) |
| `Civil_training_and_testing_areas` | `TRAINING` | `NAME1` |
| `JSDF_training_and_testing_areas_HIGH`, `_LOW` | `MILITARY TRAINING` | `NAME2` |
| `Restricted_area_Airspace_restrictions` | `R`, `W` (from `ID_NAME`) | `W-172 SOUTH RANGE` |
| `Corridors`, `Supersonic_flight_area` | `CORRIDOR`, `SUPERSONIC` | `NAME` |
| `FIR` (two lines, end to end) | `FIR` | `FUKUOKA`, `RJJJ` |

The sectors of the ACC have their limits in `REMARKS` (`At or above FL285,
Below FL415`), within their layer: a sector across FL335 is in both layers,
`SFC`–`FL 335` and `FL 335`–`FL 375` for `N55(375-)` (`Below FL375`). The
remarks (`RMKS`: `EXC 6000FT`, the upper limit excluded; `RMK_ALT`) and the
limits published otherwise than as a level (`2200-0730 FL260,0730-0930
FL240, Above : by NOTAM`) are in `remarks`; the holes of 7 training and
restricted areas are not represented (their remarks say so).

The 36 flight restrictions over nuclear facilities have no upper limit
(`ALT_UPPER` `-`): `SFC`–`UNL`. Not read: 3 volumes of the
approach control area of Iwakuni with the same upper and lower limits
(`FL150`/`FL150`, `6000FT`/`6000FT`, an error of the source), the ADIZ
(no limits), the QNH application area (lines) and the take-off flight
path areas.

Edition of 26 November 2026: 516 airspaces, 743 volumes, none approximate
(the polygons of the shapefiles follow the coasts and borders); CTR NARITA
is a circle of 5 NM around the aerodrome, `SFC`–`3000ft AMSL`.
