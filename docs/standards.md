# Standards

The aeronautical information is published after a few standards. aiploader
reads documents written after them, and writes its own format.

## AIP and eAIP

The Aeronautical Information Publication (AIP) of each state follows ICAO
[Annex 15](https://www.icao.int/aeronautical-information-management) and
the PANS-AIM (Doc 10066), which fix its parts and sections: GEN, ENR
(en-route), AD (aerodromes). The sections read by aiploader:

| Section | Content                                                                                                                                            |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| ENR 2.1 | FIR, UIR, TMA, CTA (and sectors, CTR, ATZ in some states)                                                                                          |
| ENR 3   | ATS routes                                                                                                                                         |
| ENR 4.1 | radio navigation aids, en-route                                                                                                                    |
| ENR 4.4 | significant points (name-code designators)                                                                                                         |
| ENR 5.1 | prohibited, restricted and danger areas                                                                                                            |
| AD 2.x  | each aerodrome: AD 2.12 runways, AD 2.13 declared distances, AD 2.17 ATS airspace, AD 2.19 radio navigation aids, AD 2.24 charts and coding tables |

The [EUROCONTROL eAIP specification](https://www.eurocontrol.int/publication/eurocontrol-specification-electronic-aeronautical-information-publication-eaip)
describes the AIP as XML, published as HTML pages: a history of the
editions, a menu per edition, a page per section, and tables whose rows and
cells have the same classes from one state to another. Many states use it,
in Europe (see [europe.md](europe.md)) and elsewhere (Korea, Kazakhstan,
Thailand, Malaysia, Singapore), see [eaip.md](eaip.md). The content of the cells (the
lateral limits of an airspace, for instance) remains free text.

## AIXM

The Aeronautical Information Exchange Model ([aixm.aero](https://aixm.aero/))
is the exchange format of the aeronautical data, in XML.

- [AIXM 4.5](https://aixm.aero/page/aixm-45): the export of the SIA (France)
  is in this version (`AIXM4.5_all_FR_OM_<date>.xml`), read by
  `aiploader.formats.aixm45`, see [france.md](france.md).
- [AIXM 5.1 and 5.1.1](https://aixm.aero/page/aixm-51-511): based on GML,
  with time slices. The AIRAC data set of EUROCONTROL, the AIP data sets of
  China (`CN_AIP-DS_*.zip`), Germany, the United Kingdom, Spain and Georgia,
  and the data of the FAA use it; thrust reads them directly (see
  [sources.md](sources.md#not-in-aiploader)).

## ARINC 424

ARINC 424 is the standard of the navigation databases of aircraft. The
procedures (SID, STAR, approaches) are coded as legs, each with a path
terminator: `IF` (initial fix), `TF` (track to a fix), `DF` (direct to a
fix), `CA` (course to an altitude), `VA` (heading to an altitude), `RF`
(radius to a fix, an arc around a centre), `HM` (holding)… The coding
tables of the AIP (Japan, China) are written in these terms, and
aiploader keeps them as `path` in the legs of `procedures.json` (see
[format.md](format.md)).

A procedure filed in a flight plan or stored in a navigation database has
a designator of six characters at most: the name of the point cut so that,
with its number and letter, the designator has six characters (`IDKEX5Y`
is `IDKE5Y`), or the identifier of a navaid (`OSHIMA1A` is `XAC1A`, after
the VORTAC `XAC`, as in ICAO Annex 11, Appendix 3). aiploader keeps the
published designator and, when the source gives the other one, the
`database_designator`.

## AIRAC cycles

The aeronautical data change on common dates, every 28 days: the AIRAC
cycles (Aeronautical Information Regulation And Control, ICAO Annex 15).
A cycle is named after its year and number (`2613`, effective on
24 December 2026). Some states also publish editions between two cycles
(Korea, Malaysia, Japan for its amendments): an archive of aiploader is
named after the effective date of its edition, and the cycle is in its
manifest (`airac`).

## Why another format

aiploader does not write AIXM. The documents it reads have none of what
AIXM 5.1 requires (identifiers of the features, time slices, references
between features), and writing it would mean inventing them. The data
extracted are simpler: a few tables (points, aerodromes, routes,
procedures, airspaces), with the values as published next to the values
read (`"text": "FL 245"` with `"value": 245, "unit": "FL"`), and the
trace of the edition (sources and their SHA-256). One JSON file per table
is easy to write, to compare between two editions and to read from Rust,
Python or JavaScript; thrust turns it into the same structures as the AIXM
data sets. See [format.md](format.md).
