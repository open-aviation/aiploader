# eAIP in the EUROCONTROL format

Many states publish their AIP as HTML pages generated after the EUROCONTROL
eAIP specification: an index per edition, a menu
(`html/eAIP/<prefix>-menu-<language>.html`) and one page per section. The
tables share the same structure, read by `aiploader.formats.eaip`.

ATS routes (ENR 3, every page of the section):

- a row per route (`Table-row-type-1`, or `ChoiceRouteRow` in Singapore):
  its designator (`Route-designator`, or the first cell) and its navigation
  specification, e.g. `(RNAV 5)`;
- a row per significant point (`Table-row-type-2`, or
  `ChoiceSegmentPointRow`): its name and its coordinates
  (`371000N 1240000E`); a navaid is named by its identifier
  (`BUSAN VORTAC (PSN)` gives `PSN`; the type repeated in a label,
  `YECHEON VOR/DME VORDME (CUN)`, is read once), a point on the boundary of
  the FIR is marked (`AGAVO(FIR BDRY)`);
- a row per segment (`Table-row-type-3`), not read.

Navaids (ENR 4.1: name and type, identifier, frequency, coordinates) and
significant points (ENR 4.4: name, coordinates) are read from the rows
having coordinates. A navaid named in full in ENR 3, without its identifier
(`BANGKOK DVOR` in Thailand), takes the identifier of the navaid of ENR 4.1
at the same position (`BKK`).

What an amendment removes is kept in the pages, marked `AmdtDeleted`: it is
skipped. Some editors add the data parameters of each value as hidden text
(`<span class="sdParams">TVOR;TXT_NAME;86</span>`, in Thailand, Malaysia and
Singapore): they are removed before reading.

`aiploader <country> routes` writes `<root>/<region>/<country>/<date>.tar.zst`
(see [format.md](format.md)): the edition (effective date, AIRAC cycle), the
pages read with their SHA-256, the navaids and points, and the routes with
their points in order. `--date` gives the edition in effect at a date (the
earliest one before the first), `--all` every edition listed;
`aiploader <country> editions` lists them.

| Country | Index of the editions | Menu |
| --- | --- | --- |
| Korea | <https://aim.koca.go.kr/eaipPub/Package/history-en-GB.html>: every edition since December 2021, AIRAC (`2026-11-25-AIRAC`) and between cycles (`2026-12-10`) | `KR-menu-en-GB.html` |
| Kazakhstan | <https://www.ans.kz/en/ais/eaip>: the edition in effect and the next one; each page of ENR 3 holds the whole ENR 3 | `UA-menu-en-GB.html` |
| Thailand | <https://aip.caat.or.th/>: every AIRAC edition since 2020 | `VT-menu-en-GB.html` |
| Malaysia | <https://aip.caam.gov.my/aip/eAIP/history-en-MS.html>: the editions since May 2026, AIRAC and between cycles | `WM-menu-en-MS.html` |
| Singapore | <https://aim-sg.caas.gov.sg/aip/>: the edition in effect only, `/aim-content/uploads/aip/10-DEC-2026/AIP-2/2026-10-29-000000/` (effective date, then the AIRAC date of its base edition) | `SG-menu-en-GB.html` |

The sites with an index of the same layout (`<date>[-AIRAC]/html/index-...`)
are described by an `eaip.Site` (Thailand, Malaysia); the others list their
editions in their own module.

## Other layouts

The eAIP of the European states have layouts of their own, and those made
with the editor of IDS AirNav (Finland, Iceland, Kosovo, Poland, Sweden) have
other classes, or none. `aiploader.formats.eaiprows` reads them by their
content: a route is a row starting with a designator, its points are the rows
having coordinates; the name, the lateral limits, the vertical limits and the
class of an airspace are lines of a cell, cells of a row or successive rows.
The menu of IDS AirNav is `eAIP/menu.html` or `v2/js/datasource.js`. See
[europe.md](europe.md).

## Airspaces

`aiploader <country> routes` also reads the airspaces of ENR 2.1 (FIR, CTA,
TMA, CTR, ATZ, sectors) and ENR 5.1 (prohibited, restricted and danger
areas) where they are precise enough (`aiploader.formats.eaip.airspaces`,
the text read by `aiploader.formats.freetext`): a row per airspace, its
name, its lateral limits (coordinates, arcs, circles, borders: straight
lines, the volume `approximate`), its vertical limits and class. What is
not understood (an arc without centre, or without direction except in
Singapore and Ireland, two circles, limits `By NOTAM`, a polygon crossing itself) is skipped, not guessed. See for
each country: [kazakhstan.md](kazakhstan.md), [korea.md](korea.md),
[thailand.md](thailand.md), [singapore.md](singapore.md),
[malaysia.md](malaysia.md) (not read), [mid.md](mid.md),
[europe.md](europe.md).
