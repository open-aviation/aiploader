# Airspaces drawn from a VOR/DME

Some AIPs describe their airspaces from a VOR/DME rather than by
coordinates: DME distances (`AREA D (35 DME SJ - 45 DME SJ)`), arcs along a
DME distance (`thence along an arc radius 50 DME SJ to`), fixes on a radial
(`BKK R035/51.3D`), or segments `along the FIR boundary`. aiploader turns
them into polygons (`aiploader.formats.dme`, the `sector` element and the
`navaid` of arcs and points in [format.md](format.md)).

## Method

Each figure is computed in the azimuthal equidistant projection centred on
the station (PROJ `aeqd`, WGS 84 ellipsoid). There, distance and azimuth
from the centre are exact:

- a DME distance is a circle around the origin (drawn every 5°, as the
  other arcs of the archives);
- a radial is a half-line from the origin, at the radial plus the magnetic
  declination of the station (east positive);
- an area between two DME distances of a polygon (Singapore) is the
  intersection, computed with shapely, of the polygon (its straight sides
  densified every 5 km along the geodesic before projection) and the
  annulus, then projected back to latitudes and longitudes. An intersection
  in several pieces or with a hole is not one ring: the volume is left out.

The declination comes from ENR 4.1 when published next to the navaid
(Korea, Kazakhstan: `declination` in `points.json`). Without it, a radial
cannot be drawn: the error would be the distance times the declination in
radians, 0.6 NM at 50 NM in Thailand (about 0.7°), 7 NM in Korea (8° W). DME
distances need no declination: the Singapore sectors are exact without it.

An arc published without direction (`thence along an arc radius 50 DME SJ
to 014529N 1031305E`) is the shorter one, of less than 180°, in Singapore
and Thailand, and the polygon must still not cross itself.

A segment `along the FIR boundary` follows the points of the FIR between
the points before and after it (as the borders of France,
`aixm45.follow`) when the FIR is published with coordinates; else it is a
straight line and the volume is `approximate`.

## Singapore, Sector 1 and Sector 2 of Singapore ACC

ENR 2.1 of Singapore (edition of 24 December 2026), Sector 1, in the Kuala
Lumpur FIR, as published:

> That airspace contained within coordinates 011300N 1033000E - 012203N
> 1030209E thence along an arc radius 50 DME SJ to 014529N 1031305E -
> 014225N 1031728E, thence along the Johor TMA western boundary to 013022N
> 1033437E - 012600N 1034055E, thence along the Peninsular Malaysia and
> Singapore international boundary to 011700N 1033600E - 011300N 1033000E.
> The airspace herein is designated as follows:
>
> AREA B (SJ DVOR/DME - 35 DME SJ) - 3 000ft to FL245
> AREA D (35 DME SJ - 45 DME SJ) - 5 500ft to FL245
> AREA F (45 DME SJ - 50 DME SJ) - 9 500ft to FL245

SJ is SINJON DVOR/DME, 011321N 1035115E (ENR 4.1). Sector 2 is divided the
same way by distances of PU (PAPA UNIFORM DVOR/DME, 012524N 1035600E):
AREA C (30–61 DME PU), E (61–90), and H, beyond the 90 DME PU arc up to
the FIR boundary.

![Sectors 1 and 2 of Singapore ACC](dme-singapore.svg)

Drawn by [scripts/dme_figure.py](scripts/dme_figure.py) (`uv run python
docs/scripts/dme_figure.py`) from the text above, read by
`aiploader.countries.apac.singapore.enr21` as in the archive, each panel
in the projection of its station (north up). The arc of 50 DME SJ goes
from 280° to 310° (true) of SJ, clockwise; the three areas of Sector 1
share its outline exactly (their areas add up to the sector's within
0.001 %), and each one stays between its two distances of SJ.

In the archive, AREA D is:

```json
{"part": "AREA D",
 "lower": {"text": "5500ft AMSL", ...}, "upper": {"text": "FL 245", ...},
 "boundary": [
   {"kind": "point", "latitude": 1.2166667, "longitude": 103.5},
   {"kind": "point", "latitude": 1.3675, "longitude": 103.0358333},
   {"kind": "arc", "direction": "clockwise", "center": {...}, "radius": 50.0,
    "unit": "NM", "navaid": "SJ"},
   ...,
   {"kind": "sector", "center": {"latitude": 1.2225, "longitude": 103.8541667},
    "navaid": "SJ", "inner": 35.0, "outer": 45.0, "unit": "NM"}],
 "polygon": [[103.276033, 1.289459], [103.115174, 1.341725], ...],
 "approximate": true}
```

`approximate`: the Johor TMA western boundary and the international
boundary are published without coordinates (straight lines); AREA F, far
from them, is exact.

Not read: AREA A of Sector 2 (`PU DVOR/DME - 30 DME PU excluding the
northern portion of Changi CTR`: the CTR of Changi is not in ENR 2.1), and
the route corridors W401 (`Airspace between OMKOM and PU radial 324`).
