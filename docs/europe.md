# European states

This page covers the states of the EUROCONTROL area. It lists what each one
publishes, as found in December 2026, and what aiploader does with it:

- an AIP data set in AIXM 5.1, open: aiploader downloads it and sorts it for
  thrust;
- an eAIP open to everyone: aiploader reads it;
- an open AIP in PDF: read for four states;
- a login or a site refusing automatic downloads: not read.

aiploader never logs in and never works around a refusal. France has its own
page, see [france.md](france.md).

The AIRAC data set of EUROCONTROL covers all these states, but it is for
authorised users (see [sources.md](sources.md#not-in-aiploader)).

## Open data sets in AIXM

Four states publish an AIP data set in AIXM 5.1 without registration.

`aiploader <country> editions` lists the cycles online, `aiploader <country>
download` takes the one in effect (`--date YYYY-MM-DD` for another date,
`--all` for every cycle listed).

| State | Command | Page | Files | aerodromes and heliports | points and navaids | airways | airspaces |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Germany (DFS) | `germany` | [aip.dfs.de/datasets](https://aip.dfs.de/datasets/) | a file per feature | 964 | 5367 | 385 | 2561 |
| United Kingdom (NATS) | `uk` | [digital datasets](https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/) | a zip per cycle | 242 | 1737 | 225 | 2563 |
| Spain (ENAIRE) | `spain` | [digital data](https://aip.enaire.es/AIP/DatosDigitales-es.html) | a file for the airspaces, one for the en-route data, one per aerodrome | 431 | 1305 | 160 | 596 |
| Georgia (Sakaeronavigatsia) | `georgia` | [AIP data set](https://ais.airnav.ge/en/aip-dataset) | a zip per cycle (AIXM 5.1.1) | 14 | 98 | 12 | 134 |

The counts are the records given by thrust for the cycle of 24 December 2026.
In the data sets of the United Kingdom and Georgia, an aerodrome gives two
records (121 and 7 aerodromes).

thrust reads a folder with a zip per feature, `<Feature>.BASELINE.zip`
(`AirportHeliport`, `Airspace`, `DesignatedPoint`, `Navaid`, `Route`,
`RouteSegment`…), as in the data set of EUROCONTROL. The files of these states
have several features in one XML. `aiploader.formats.aixm` sorts them: the
features are copied as they are, nothing is converted. The result is in
`$AIRAC_DATA/open_aixm/<country>/AIRAC_<cycle>/`, with a `manifest.json` (URL
and SHA-256 of the files). When the zip gives the SHA-256 of its content, it is
checked.

To know before using them:

- Germany: the DFS gives its data under CC BY 4.0, and the data of the
  aerodrome operators under CC BY-NC 4.0. The airspaces exist with the
  borders as references or as lines of points (`StrokedBorders`).
- United Kingdom: 78 navaids (ILS) have no position of their own; thrust gives
  them the position of their localizer.
- The frequencies, the channels and the magnetic variations are in the features
  of the equipment (`VOR`, `DME`, `NDB`, `TACAN`, `Localizer`), which thrust
  joins to the navaids (in a version after 0.4.0, as for the ILS above). Only
  the United Kingdom also gives the declination of its VOR, which may differ
  from the magnetic variation. The data set of EUROCONTROL has none of these: its navaids have a type and a position only.
- Spain: ENAIRE states that the AIP in PDF and HTML prevails over the AIXM
  files. The files of a cycle may have different amendment numbers.
- Georgia also has an open eAIP
  ([airnav.ge](https://airnav.ge/eaip/history-en-GB.html)); it is not read,
  the data set is complete.

## Open eAIP, read by aiploader

`aiploader <country> editions` lists the editions, `aiploader <country>
routes` reads the one in effect (see [eaip.md](eaip.md)).

| Country | Command | Editions listed | Menu |
| --- | --- | --- | --- |
| [Albania](https://www.albcontrol.al/aip/) | `albania` | in effect, next | EUROCONTROL |
| [Bosnia and Herzegovina](https://eaip.bhansa.gov.ba/) | `bosnia` | 67, in `updates.json` | EUROCONTROL |
| [Czechia](https://aim.rlp.cz/) | `czechia` | in effect only | EUROCONTROL |
| [Estonia](https://eaip.eans.ee/history-en-GB.html) | `estonia` | in effect, next | EUROCONTROL |
| [Finland](https://www.ais.fi/eaip/) | `finland` | 26, since December 2022 | IDS AirNav |
| [Hungary](https://ais.hungarocontrol.hu/aip/) | `hungary` | previous, in effect, next | EUROCONTROL |
| [Iceland](https://eaip.isavia.is/) | `iceland` | in effect, next | IDS AirNav |
| [Ireland](https://www.airnav.ie/air-traffic-management/aeronautical-information-management) | `ireland` | 9, from May 2026 to January 2027 | EUROCONTROL |
| [Kosovo](https://kans-ks.org/eAIP/default.html) | `kosovo` | 31, since October 2023 | IDS AirNav |
| [Latvia](https://ais.lgs.lv/aiseaip) | `latvia` | in effect, next | EUROCONTROL |
| [Norway](https://aim-prod.avinor.no/no/AIP/) | `norway` | in effect only | EUROCONTROL |
| [Poland](https://ais.pansa.pl/en/publications/aip-poland/) | `poland` | in effect only (IFR part) | IDS AirNav |
| [Serbia and Montenegro](https://smatsa.rs/upload/aip/published/start_page.html) | `serbia` | in effect only | EUROCONTROL |
| [Slovakia](https://aim.lps.sk/web/index.php?fn=200&lng=en) | `slovakia` | in effect, next | EUROCONTROL |
| [Sweden](https://aro.lfv.se/content/eaip/default_offline.html) | `sweden` | 5 | IDS AirNav |

- Czechia does not print the date of its edition: it is the last effective
  date of the amendments in GEN 0.2.
- Latvia may have two amendments effective on the same day, AIRAC and
  non-AIRAC: the second one is read, it is the current issue of the site.
- The certificate of the site of Latvia is not known by every system: the
  root certificates of `certifi` are added to those of the system.

Content of the editions in effect on 26 December 2026:

| Country | Edition | points | routes | airspaces | volumes | approximate |
| --- | --- | --- | --- | --- | --- | --- |
| Albania | 2026-11-26 | 35 | 17 | 8 | 8 | 2 |
| Bosnia and Herzegovina | 2026-11-26 | 112 | 25 | 40 | 40 | 0 |
| Czechia | 2026-12-24 | 168 | 33 | 53 | 81 | 17 |
| Estonia | 2026-12-24 | 124 | 10 | 95 | 96 | 4 |
| Finland | 2026-12-24 | 325 | 28 | 305 | 306 | 6 |
| Hungary | 2026-11-26 | 132 | 0 | 49 | 64 | 4 |
| Iceland | 2026-11-26 | 316 | 31 | 2 | 2 | 0 |
| Ireland | 2026-11-26 | 184 | 10 | 19 | 58 | 0 |
| Kosovo | 2026-12-24 | 6 | 0 | 23 | 27 | 1 |
| Latvia | 2026-11-26 | 94 | 53 | 140 | 140 | 40 |
| Norway | 2026-11-26 | 2373 | 150 | 164 | 164 | 8 |
| Poland | 2026-11-26 | 757 | 137 | 92 | 161 | 40 |
| Serbia and Montenegro | 2026-11-26 | 190 | 50 | 14 | 15 | 9 |
| Slovakia | 2026-12-24 | 124 | 38 | 43 | 54 | 19 |
| Sweden | 2026-11-26 | 375 | 123 | 271 | 313 | 1 |

The eAIP of Hungary and Kosovo give no ATS route in ENR 3. An `approximate`
volume follows a state border published by its name only, drawn as a straight
line.

Ireland gives most arcs with a radius and a centre, but without a
direction (`arc 10NM radius centre 532621N 0061508W`).
`aiploader.formats.arcs` finds it:

- a published direction is always kept;
- else the arc is the shorter one;
- the longer one is taken only if the shorter one gives a polygon crossing
  itself or out of the FIR. There are two: a part of the `DUBLIN
  CTA` (from 2500 ft) and the `SHANNON CTA (DONEGAL)`;
- an arc whose ends are not at its radius is left out with its volume.

### What is left out

What is not understood is left out, and the command prints it. On the
editions above:

- Norway, 132: most rows of ENR 2.1 give the parts of a TMA, a CTA or an ACC
  sector without repeating its name; 16 have no vertical limits, as the
  areas around Oslo whose limits are published by NOTAM.
- Serbia, 24: danger and restricted areas without published limits
  (`By NOTAM`).
- Poland, 14: the FIR and two parts of the TMA KRAKÓW (arcs whose direction or
  centre is not read), the CTA published with a number only, and the areas
  of delegated services.
- Iceland, 12: the FIR and the control areas following a parallel, the parts
  of the TMA without a name, the areas without limits. Its airspaces are
  mostly not read.
- Bosnia and Herzegovina, 7: the FIR, and the TMA defined as outside of
  their CTR. No airspace of ENR 2.1 is read.
- Czechia, 6, and Latvia, 6: airspaces excluding another one (the TMA of
  RIGA), or without a name or limits.
- Ireland, 2: two volumes of the `SHANNON CTA (SHANNON)`, from 2500 ft and
  from 3500 ft. The first one has a whole circle between two points, the
  second one an arc and its end in the wrong order.
- Slovakia, 4: arcs around an aerodrome reference point (`BRATISLAVA TMA 1`,
  `PIEŠŤANY TMA 1`), an area excluding another one, one crossing itself.
- Hungary, 2, Finland, 2, Estonia, 1, Kosovo, 1: polygons crossing
  themselves, or two shapes in one row.
- Albania and Sweden: nothing.

A route with a point not understood would be left out entirely; none is.

### Checks

The points and routes were compared with the AIRAC data set of EUROCONTROL
(cycle 2612). Of the 2690 segments between consecutive points, 2666 are
consecutive there too. The differences looked at in the pages
(Norway, Serbia) are in the publication itself: a point of the data set is not
in the eAIP, or the reverse. The airspaces were not compared one by one.

Ireland was compared with the cycle 2613:

- all the points are in the data set (184), and all the segments
  are consecutive there too (31);
- one position differs, the NDB `GMN` (0.3 NM);
- the danger areas are the same, within 4 % for `EID1`. So are the
  FIR and 8 volumes of the `SHANNON CTA`, within 1 %. No two volumes of the
  CTA overlap. The data set does not have the prohibited and restricted areas.

## Open AIP in PDF, read by aiploader

The commands are the same as for the eAIP. The tables are read from the
position of the words in the PDF, see [pdf.md](pdf.md#tables-read-by-position).

| Country | Command | Editions listed | Edition read | points | routes | airspaces | volumes | approximate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Austria](https://eaip.austrocontrol.at/) | `austria` | in effect, next | 2026-12-25 | 185 | 26 | 37 | 129 | 39 |
| [Denmark](https://aim.naviair.dk/en/) | `denmark` | the edition online only | 2026-11-26 | 268 | 89 | 141 | 155 | 6 |
| [North Macedonia](https://ais.m-nav.info/eAIP/Start.htm) | `north-macedonia` | in effect, next | 2026-12-15 | 30 | 35 | 5 | 7 | 5 |
| [Romania](https://www.aisro.ro/aip/aip.php) | `romania` | 7, from October 2026 to February 2027 | 2026-12-24 | 452 | – | 209 | 220 | 13 |

- **Romania has no routes**: the pages of ENR 3.2 are drawings without text.
- Denmark: the date of the edition is the latest date printed on the pages.
  The AIP of the Faroe Islands and Greenland are not read.

What is left out:

- Austria, 1: `RHEINDELTA`, which follows a dam.
- Denmark, 3: the route `L39`, where ENR 3.2 gives `GOLUM` the coordinates of
  another point, `VABOB` (ENR 4.4 has the right ones); `KØBENHAVN CTA B`,
  defined from the FIR; `SKAGEN NORD FBZ`, whose polygon crosses itself.
- North Macedonia, 1: `LW R03`, whose letters N and E are swapped.
- Romania, 26: areas excluding another one, circles cut by the border of the
  FIR, two areas without type, one polygon crossing itself, and ENR 3.2.

A route with a point more than about one mile from its position in ENR 4.4 is
left out: one of the two pages has a misprint.

Checks against the data set of EUROCONTROL (cycle 2612):

- no point in common is more than 0.5 NM away;
- the segments are consecutive there too: 65 of 65 for Austria, 54 of 56 for
  North Macedonia, all but 2 of about 290 for Denmark;
- the areas of the P, R, D, TSA and TRA with the same designator are the same
  within 3 % for the 11 of Austria. For Denmark, 32 of 109 differ, most of
  them buffer zones (`FBZ`): EUROCONTROL gives the ring around the area, cut
  in parts, the AIP and aiploader the whole outline. `VEJERS FBZ`, the most
  different, was checked against its page. For Romania, 16 of 80 differ: most
  by 3 to 5 %, and `LRD106A`, `LRD106B` and `LRR206` are another area in
  that data set (another name). `LRR3` is 2.4 times smaller here; its
  coordinates are those of the page.

## Not read

| State | What was found |
| --- | --- |
| Moldova | [application](https://aim.moldatsa.md/): the eAIP needs a login; the page of the data catalogue only has spreadsheets of requirements |
| Armenia | [open eAIP](https://armats.am/en/category/eaip/) in the EUROCONTROL format; the site stopped answering, to be tried again |
| Croatia | the AIP is behind a [login](https://ib.crocontrol.hr/aes/login.jsp) |
| Türkiye | the page of the AIP leads to a login |
| Ukraine | login |
| Bulgaria | application (B-FLIP); whether it needs an account was not checked |
| Belgium and Luxembourg, Netherlands, Lithuania, Cyprus, Greece, Slovenia | the site refuses automatic downloads (error 403) |
| Malta, Portugal | the site gave an error (403 or 404, 503) |
| Italy, Switzerland, Azerbaijan | no open AIP found |

An error may be temporary, and a site refusing a program may be open in a
browser.
