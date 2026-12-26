# European states

This page covers the states of the EUROCONTROL area. It lists what each one
publishes, as found in December 2026, and what aiploader does with it:

- an AIP data set in AIXM 5.1, open: nothing to extract, thrust reads it;
- an eAIP open to everyone: aiploader reads it;
- a PDF, a login or a site refusing automatic downloads: not read.

aiploader never logs in and never works around a refusal. France has its own
page, see [france.md](france.md).

The AIRAC data set of EUROCONTROL covers all these states, but it is for
authorised users (see [sources.md](sources.md#not-in-aiploader)).

## Open data sets in AIXM

Four states publish an AIP data set in AIXM 5.1 without registration.

| State | Page | Files | aerodromes and heliports | points and navaids | airways | airspaces |
| --- | --- | --- | --- | --- | --- | --- |
| Germany (DFS) | [aip.dfs.de/datasets](https://aip.dfs.de/datasets/) | a file per feature; the list is on [/datasets/rest/](https://aip.dfs.de/datasets/rest/), the files on `/datasets/rest/<amendment>/<filename>` | 964 | 5369 | 385 | 2561 |
| United Kingdom (NATS) | [digital datasets](https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/) | a zip per cycle, `EG_AIP_DS_<YYYYMMDD>_XML.zip` | 242 | 1737 | 225 | 2563 |
| Spain (ENAIRE) | [digital data](https://aip.enaire.es/AIP/DatosDigitales-es.html) | a file for the airspaces, one for the en-route data, one per aerodrome | 319 | 1305 | 160 | 596 |
| Georgia (Sakaeronavigatsia) | [AIP data set](https://ais.airnav.ge/en/aip-dataset) | a zip per cycle, `UG_AIP_DS_<YYYYMMDD>_AIRAC.zip` (AIXM 5.1.1) | 14 | 98 | 12 | 134 |

The counts are the records given by thrust. In the data sets of the United
Kingdom and Georgia, an aerodrome gives two records (121 and 7 aerodromes).

**These files need one step before thrust.** thrust reads a folder with a zip
per feature, `<Feature>.BASELINE.zip` (`AirportHeliport`, `Airspace`,
`DesignatedPoint`, `Navaid`, `Route`, `RouteSegment`…), as in the data set of
EUROCONTROL. The files of these states have several features in one XML: the
members must be sorted by feature first. aiploader and thrust have no command
for it. The counts above were obtained after sorting them so.

To know before using them:

- Germany: the DFS gives its data under CC BY 4.0, and the data of the
  aerodrome operators under CC BY-NC 4.0. The airspaces exist with the
  borders as references or as lines of points (`StrokedBorders`).
- United Kingdom: 78 navaids (ILS) have no position in the data set; thrust
  gives them at 0° N, 0° E.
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
| Kosovo | 2026-12-24 | 6 | 0 | 23 | 27 | 1 |
| Latvia | 2026-11-26 | 94 | 53 | 140 | 140 | 40 |
| Norway | 2026-11-26 | 2373 | 150 | 164 | 164 | 8 |
| Poland | 2026-11-26 | 757 | 137 | 92 | 161 | 40 |
| Serbia and Montenegro | 2026-11-26 | 190 | 50 | 14 | 15 | 9 |
| Slovakia | 2026-12-24 | 124 | 38 | 43 | 54 | 19 |
| Sweden | 2026-11-26 | 375 | 123 | 271 | 313 | 1 |

The eAIP of Hungary and Kosovo give no ATS route in ENR 3. An `approximate` volume follows a state border published by
its name only, drawn as a straight line.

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

## Not read

| State | What was found |
| --- | --- |
| Austria | [open](https://eaip.austrocontrol.at/), in PDF, a file per section |
| North Macedonia | [open](https://ais.m-nav.info/eAIP/Start.htm), in PDF |
| Romania | [open pages](https://www.aisro.ro/aip/aip.php) in frames of its own; the sections were not examined |
| Denmark | [open site](https://aim.naviair.dk/en/), the documents are listed by a script; not examined |
| Ireland | [open page](https://www.airnav.ie/air-traffic-management/aeronautical-information-management/aip-package); no eAIP in HTML found |
| Moldova | [application](https://aim.moldatsa.md/) in JavaScript; not examined |
| Armenia | [armats.am](https://armats.am/); its eAIP page gives an error |
| Croatia | the AIP is behind a [login](https://ib.crocontrol.hr/aes/login.jsp) |
| Türkiye | the page of the AIP leads to a login |
| Ukraine | login |
| Bulgaria | application (B-FLIP); whether it needs an account was not checked |
| Belgium and Luxembourg, Netherlands, Lithuania, Cyprus, Greece, Slovenia | the site refuses automatic downloads (error 403) |
| Malta, Portugal | the site gave an error (403 or 404, 503) |
| Italy, Switzerland, Azerbaijan | no open AIP found |

An error may be temporary, and a site refusing a program may be open in a
browser. An AIP in PDF may be added with the reader of
[pdf.md](pdf.md).
