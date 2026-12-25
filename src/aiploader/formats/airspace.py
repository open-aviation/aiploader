"""Airspaces: vertical limits and lateral limits, as published in AIPs.

The lateral limits of an airspace are published as a sequence of elements,
which this module turns into a polygon:

- a point, ``{"kind": "point", "latitude", "longitude"}``, joined to the
  next element by a straight line; a fix published from a VOR/DME (``BKK
  R035/51.3D``) also has ``navaid``, ``radial`` (magnetic), ``distance``
  and ``unit``, its position computed with the declination of the navaid;
- an arc, ``{"kind": "arc", "direction": "clockwise" | "counterclockwise",
  "center": {"latitude", "longitude"}, "radius", "unit": "NM"}``, from the
  point before it to the point after it, around its centre (``navaid``:
  the identifier of a VOR/DME at the centre, a DME arc);
- a circle, ``{"kind": "circle", "center", "radius", "unit"}``, alone;
- a border, ``{"kind": "border", "name", "path"?}``, followed from the
  point before it to the point after it (a national border, a coast line):
  along the points of ``path`` ([longitude, latitude]), else by a straight
  line;
- a sector, ``{"kind": "sector", "center", "navaid"?, "inner", "outer",
  "unit", "radials"?: [from, to], "declination"?}``: the annulus between
  two DME distances (``inner`` 0: a disc), between two magnetic radials
  clockwise from ``from`` to ``to`` when given (``declination``: of the
  navaid, east positive, needed with radials). Alone, the sector itself;
  after other elements, the part of their polygon inside it (Singapore:
  ``AREA D (35 DME SJ - 45 DME SJ)`` of Sector 1), see
  ``aiploader.formats.dme``.

A boundary made of a single point (France: 2122 areas of model flying,
parachuting, winches… published as one vertex) is not a polygon: the
volume has a ``point`` instead, see ``point``.

The vertical limits are ``{"text", "value", "unit", "reference"}``
(``FL 115``, ``2000ft AMSL``, ``1500ft ASFC``, ``SFC``, ``UNL``): ``unit``
is ``FL``, ``FT`` or ``M``, ``reference`` is ``STD`` (flight level),
``MSL`` (altitude) or ``SFC`` (height above the surface, ``SFC`` itself
being 0 ft above the surface); ``UNL`` has no value.
"""

from __future__ import annotations

import math
from typing import Any

from pitot.geodesy import bearing, destination, distance

#: metres in a unit of the radius of an arc
UNITS = {"NM": 1852.0, "KM": 1000.0, "M": 1.0}
#: the largest angle between two points of an arc or a circle, in degrees
STEP = 5.0


def _arc(
    start: tuple[float, float],
    end: tuple[float, float],
    center: tuple[float, float],
    clockwise: bool,
) -> list[tuple[float, float]]:
    """The points between start and end (both excluded) of an arc around
    center, as (latitude, longitude). The distance to the centre goes from
    the one of start to the one of end, so that the arc meets both points
    even when they are not exactly at the published radius."""
    a1 = float(bearing(*center, *start))
    a2 = float(bearing(*center, *end))
    d1 = float(distance(*center, *start))
    d2 = float(distance(*center, *end))
    sweep = (a2 - a1) % 360 if clockwise else -((a1 - a2) % 360)
    if sweep == 0:  # the same point: a whole circle
        sweep = 360.0 if clockwise else -360.0
    n = max(1, math.ceil(abs(sweep) / STEP))
    points = []
    for i in range(1, n):
        lat, lon, _ = destination(
            *center, a1 + sweep * i / n, d1 + (d2 - d1) * i / n
        )
        points.append((round(float(lat), 6), round(float(lon), 6)))
    return points


def _circle(center: tuple[float, float], radius: float) -> list:
    n = math.ceil(360 / STEP)
    points = []
    for i in range(n):
        lat, lon, _ = destination(*center, 360 * i / n, radius)
        points.append((round(float(lat), 6), round(float(lon), 6)))
    return [*points, points[0]]


def _center(element: dict[str, Any]) -> tuple[float, float]:
    c = element["center"]
    return (c["latitude"], c["longitude"])


def point(boundary: list[dict[str, Any]]) -> None | list[float]:
    """The position, as [longitude, latitude], of lateral limits made of a
    single point (repeated or not), else None."""
    if any(e["kind"] != "point" for e in boundary):
        return None
    found = {(e["longitude"], e["latitude"]) for e in boundary}
    return list(found.pop()) if len(found) == 1 else None


def _station(element: dict[str, Any]) -> Any:
    from . import dme

    return dme.Station(
        *_center(element),
        declination=element.get("declination"),
        ident=element.get("navaid"),
    )


def _sector(element: dict[str, Any], ring: list[list[float]]) -> list:
    """The ring of a sector alone (none for a whole annulus, which has a
    hole), or the part of a ring inside it (none if not one piece)."""
    from . import dme

    station = _station(element)
    radials = tuple(element["radials"]) if element.get("radials") else None
    unit = element.get("unit", "NM")
    if not ring:
        found = dme.sector(
            station, element["inner"], element["outer"], radials, unit
        )
        return [] if found.interiors else dme.ring(found)
    clipped = dme.clip(
        ring, station, element["inner"], element["outer"], radials, unit
    )
    return clipped or []


def polygon(boundary: list[dict[str, Any]]) -> list[list[float]]:
    """The closed ring of the lateral limits, as [longitude, latitude]
    (the order of GeoJSON), the arcs and circles in points every 5° at
    most, the borders along their path, else as straight lines; the part
    of it within a sector (DME distances, radials) if one follows. Empty
    if there is no ring (a sector cutting the polygon in pieces)."""
    sectors = [e for e in boundary if e["kind"] == "sector"]
    if sectors:
        rest = [e for e in boundary if e["kind"] != "sector"]
        ring = polygon(rest) if rest else []
        for element in sectors:
            ring = _sector(element, ring)
            if not ring:
                return []
        return ring
    circles = [e for e in boundary if e["kind"] == "circle"]
    if circles:
        e = circles[0]
        radius = e["radius"] * UNITS[e.get("unit", "NM")]
        ring = _circle(_center(e), radius)
        return [[lon, lat] for lat, lon in ring]
    points = [
        (i, (e["latitude"], e["longitude"]))
        for i, e in enumerate(boundary)
        if e["kind"] == "point"
    ]
    ring: list[tuple[float, float]] = []
    for i, e in enumerate(boundary):
        if e["kind"] == "point":
            ring.append((e["latitude"], e["longitude"]))
        elif e["kind"] == "arc" and ring:
            after = next((p for j, p in points if j > i), points[0][1])
            ring.extend(
                _arc(ring[-1], after, _center(e), e["direction"] == "clockwise")
            )
        elif e["kind"] == "border" and e.get("path"):
            ring.extend((lat, lon) for lon, lat in e["path"])
    if ring and ring[0] != ring[-1]:
        ring.append(ring[0])
    return [[lon, lat] for lat, lon in ring]


def simple(ring: list[list[float]]) -> bool:
    """Whether a closed ring does not cross itself (two segments not next
    to each other do not intersect)."""

    def cross(a, b, c, d) -> bool:
        def side(p, q, r) -> float:
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

        return (side(a, b, c) * side(a, b, d) < 0) and (
            side(c, d, a) * side(c, d, b) < 0
        )

    n = len(ring) - 1
    if n < 3:
        return False
    segments = [(ring[i], ring[i + 1]) for i in range(n)]
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if cross(*segments[i], *segments[j]):
                return False
    return True


#: the keys of a volume giving its lateral limits: the other ones (limits,
#: class, hours, remarks, part…) must be the same for two volumes to merge
LATERAL = {"boundary", "polygon", "point", "approximate"}


def _union(a: dict[str, Any], b: dict[str, Any]) -> None | dict[str, Any]:
    """One volume for two pieces of an airspace sharing an edge (or
    overlapping) with the same limits and attributes, when their union is
    one polygon without holes, its ring simple; else None."""
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union

    if any(len(v.get("polygon") or []) < 4 for v in (a, b)):
        return None
    if {k: v for k, v in a.items() if k not in LATERAL} != {
        k: v for k, v in b.items() if k not in LATERAL
    }:
        return None
    p, q = Polygon(a["polygon"]), Polygon(b["polygon"])
    if not (p.is_valid and q.is_valid):
        return None
    matrix = p.relate(q)  # DE-9IM: interiors, then the two boundaries
    if matrix[0] != "2" and matrix[4] != "1":
        return None  # apart, or touching at a point
    union = unary_union([p, q])
    if union.geom_type != "Polygon" or union.interiors:
        return None
    # the orientation of the first piece
    clockwise = p.exterior.is_ccw is False
    union = orient(union, -1.0 if clockwise else 1.0)
    ring: list[list[float]] = []
    for x, y in union.exterior.coords[:-1]:
        point = [round(x, 7), round(y, 7)]
        if not ring or ring[-1] != point:
            ring.append(point)
    if ring[0] == ring[-1]:
        ring.pop()
    if a["polygon"][0] in ring:  # from the first point of the first piece
        i = ring.index(a["polygon"][0])
        ring = ring[i:] + ring[:i]
    ring.append(ring[0])
    if not simple(ring) or not Polygon(ring).is_valid:
        return None
    result: dict[str, Any] = {}
    for key, value in a.items():
        if key == "boundary":
            value = [
                {"kind": "point", "latitude": lat, "longitude": lon}
                for lon, lat in ring[:-1]
            ]
        elif key == "polygon":
            value = ring
        result[key] = value
    if a.get("approximate") or b.get("approximate"):
        result["approximate"] = True
    return result


def merge(volumes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The volumes of an airspace, the pieces published apart with the same
    limits and attributes (Japan: ``APP Iwakuni`` SFC–10000ft in four
    shapefile records side by side) joined into one volume, so that the
    edges they share are not drawn across it; the same volume published
    twice kept once. Pieces stay apart when they only meet at a point, when
    their union has a hole or is not a simple ring, or when anything but
    their lateral limits differs (the steps of a CTR, ``CTR KISARAZU``
    SFC–1000ft, –1500ft, –2000ft; the parts ``T 14`` and ``T 39`` of a
    TMA). A merged volume has its lateral limits as points."""
    result: list[dict[str, Any]] = []
    for volume in volumes:
        if volume in result:
            continue
        result.append(volume)
    changed = True
    while changed:
        changed = False
        for i in range(len(result)):
            for j in range(i + 1, len(result)):
                joined = _union(result[i], result[j])
                if joined is not None:
                    result[i] = joined
                    del result[j]
                    changed = True
                    break
            if changed:
                break
    return result


def _oldest(identifier: str) -> tuple[int, str]:
    return (int(identifier), "") if identifier.isdigit() else (0, identifier)


def components(result: list[dict[str, Any]]) -> tuple[list[dict], int]:
    """The airspaces of a source with identifiers (AIXM 4.5) sharing their
    type and designator, as one airspace each: they are the parts of one
    airspace published apart (France: the AER ``LFV8425MOD`` named
    ``8425-1``, ``8425-2``, ``8425-3``; the PJE ``LFV442PJE``). The airspace
    has the id of its oldest part (the smallest ``mid``: a part added later
    does not change it), the name shared by its parts (``8425``), and a
    volume per part, its ``part`` the name of the part (``8425-2``). The
    airspaces of different types sharing a designator (the CTR and the TMA
    ``LFRH``) stay apart. Also the number of airspaces made so."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for entry in result:
        if entry.get("designator"):
            key = (entry["type"], entry["designator"])
            groups.setdefault(key, []).append(entry)
    merged = 0
    found: list[dict[str, Any]] = []
    done: set[int] = set()
    for entry in result:
        if id(entry) in done:
            continue
        members = groups.get((entry["type"], entry.get("designator") or ""))
        if not entry.get("designator") or members is None or len(members) < 2:
            found.append(entry)
            continue
        merged += 1
        done.update(id(m) for m in members)
        members = sorted(members, key=lambda m: m["name"])
        names = [m["name"] for m in members]
        common = names[0]
        for name in names[1:]:
            while not name.startswith(common):
                common = common[:-1]
        common = common.rstrip(" -_/.") or names[0]
        volumes = []
        for m in members:
            for volume in m["volumes"]:
                part = volume.get("part")
                volumes.append(
                    {"part": f"{m['name']} {part}" if part else m["name"]}
                    | {k: v for k, v in volume.items() if k != "part"}
                )
        oldest = min((m["id"] for m in members), key=_oldest)
        found.append(
            {**members[0], "id": oldest, "name": common, "volumes": volumes}
        )
    return found, merged


def identify(result: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The id of each airspace of a source without identifiers (free text,
    shapefiles): its type and its designator, else its type and its name
    (``TMA ALMATY``, ``P UAP1``, ``SECTOR A1A``), stable across editions.
    The airspaces with the same id are one: their volumes are merged. An
    airspace having an id already (the ``mid`` of AIXM 4.5) keeps it. The
    pieces of a volume published apart are joined, see ``merge``."""
    merged: dict[str, dict[str, Any]] = {}
    for entry in result:
        key = entry.pop("id", None) or " ".join(
            x
            for x in (entry["type"], entry.get("designator") or entry["name"])
            if x
        )
        if key in merged:
            for volume in entry["volumes"]:
                if volume not in merged[key]["volumes"]:
                    merged[key]["volumes"].append(volume)
            continue
        merged[key] = {"id": key, **entry}  # id first
    for entry in merged.values():
        entry["volumes"] = merge(entry["volumes"])
    return sorted(merged.values(), key=lambda a: a["id"])
