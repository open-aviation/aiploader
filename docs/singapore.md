# Singapore

aiploader reads the ATS routes, navaids and points of the eAIP of Singapore
(see [eaip.md](eaip.md)), the prohibited, restricted and danger areas of
ENR 5.1, and the FIR, the sectors of the ACC and a TMA of ENR 2.1. The
column `VOR/VAR` of ENR 4.1 is empty: no `declination`.

## ENR 5.1: prohibited, restricted and danger areas

Read by `aiploader.formats.eaip.airspaces` (see [format.md](format.md)):
circles and polygons with their limits (`750 FT` above `GND`, on two
lines). Not read, and reported: WSP24 (two circles and the lines tangent
to them), R NORTH-KLUANG and R WEST-KLUANG (an arc without direction), D
SOUTHERN ISLAND LIVE FIRING RANGE (its points, joined in the published
order, cross each other). WSR6 follows `the boundaries of Sembawang ATZ,
WSD35, WSP3` (straight lines, `approximate`). WSR10 is a circle of `06NM`
as published (6 NM).

## ENR 2.1: FIR, sectors of Singapore ACC, TMA Tanjungpinang

Read by `aiploader.countries.apac.singapore.enr21` (the name of each
airspace is in a row alone, its limits on the lines of the lateral
limits):

- FIR SINGAPORE (`SFC`–`UNL`), `approximate`: `thence east along the
  national boundary of Singapore/Malaysia` is a straight line;
- SECTOR 1 and SECTOR 2 of Singapore ACC, in the Kuala Lumpur FIR: a
  polygon divided in areas by DME distances of SJ or PU, a volume per
  area: B (0–35 DME SJ, `3000ft AMSL`–`FL 245`), D (35–45), F (45–50), C
  (30–61 DME PU), E (61–90), H (beyond the 90 DME PU arc). Each area is the
  polygon of the sector and a `sector` element (the band of distances),
  see [dme.md](dme.md). The arcs `along an arc radius 50 DME SJ` and
  `along the 90 DME PU arc` have no direction: the shorter one. The
  outlines follow `the Johor TMA western boundary` and `the Peninsular
  Malaysia and Singapore international boundary` without coordinates
  (straight lines): the areas crossed by them are `approximate` (B, D);
- TMA TANJUNGPINANG (`3000ft AMSL`–`10000ft AMSL`, arcs `follow the
  circle radius 30NM from 005511N 1043134E anti-clockwise`).

Not read, and reported: AREA A of Sector 2 (`excluding the northern
portion of Changi CTR`, a CTR not in ENR 2.1), the areas of the Jakarta
FIR delegated to Singapore and the Singapore/Johor airspace complex (no
type of airspace), the routes W401 and G579, the CTR TANJUNGPINANG NORTH
and SOUTH (arcs around BTM VOR/DME, an Indonesian navaid not in ENR 4.1).

Edition of 24 December 2026: 24 airspaces, 28 volumes (18 airspaces, 20
volumes, before ENR 2.1 was read).
