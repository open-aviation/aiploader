"""Lateral limits drawn from a VOR/DME: radials, DME distances, arcs.

Many AIPs describe airspaces from a station rather than by coordinates:

- a fix on a radial at a DME distance (``BKK R035/51.3D``: 51.3 NM on the
  radial 035 of BKK);
- an arc along a DME distance between two radials or two points (``thence
  along an arc radius 50 DME SJ``);
- an annulus sector, between two DME distances and possibly two radials
  (``AREA D (35 DME SJ - 45 DME SJ)``, the part of Sector 1 between 35 and
  45 NM of SJ);
- a segment along the boundary of the FIR, between two points.

The geometry is computed in an azimuthal equidistant projection centred on
the station (PROJ ``aeqd`` on the WGS 84 ellipsoid): there, the distance
and the azimuth from the centre are exact, so that a DME distance is a
circle and a radial is a half-line from the origin. The intersections
(the part of a polygon between two DME distances) are computed there with
shapely, then projected back to latitudes and longitudes.

A radial is magnetic: its true bearing is the radial plus the declination
of the station (east positive), published with the navaid (ENR 4.1,
``ANYANG VORTAC(8° W)``: -8). A radial cannot be drawn without it: the
error would be the distance times the declination in radians (0.6 NM at
50 NM with 0.7°, 7 NM with 8°). DME distances alone need no declination.

The rings are lists of ``[longitude, latitude]`` (GeoJSON order), closed,
counterclockwise or not as computed: ``shapely.Polygon(ring)`` reads them.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from functools import cached_property
from typing import Any

import shapely
from pyproj import Geod, Proj

#: metres in a unit of distance
UNITS = {"NM": 1852.0, "KM": 1000.0, "M": 1.0}
#: the largest angle between two points of an arc, in degrees
STEP = 5.0
#: the longest segment of a polygon before it is projected, in metres (the
#: straight lines between two points are geodesics, curved in the plane)
DENSIFY = 5000.0
GEOD = Geod(ellps="WGS84")


@dataclass(frozen=True)
class Station:
    """A VOR/DME (or a DME, or the centre of an arc): its position and,
    when known, its magnetic declination in degrees (east positive)."""

    latitude: float
    longitude: float
    declination: None | float = None
    ident: None | str = None

    @cached_property
    def projection(self) -> Proj:
        return Proj(
            proj="aeqd",
            lat_0=self.latitude,
            lon_0=self.longitude,
            ellps="WGS84",
        )

    def true(self, radial: float) -> float:
        """The true bearing of a (magnetic) radial."""
        if self.declination is None:
            raise ValueError(f"{self.ident or 'station'}: no declination")
        return (radial + self.declination) % 360

    def xy(self, latitude: float, longitude: float) -> tuple[float, float]:
        x, y = self.projection(longitude, latitude)
        return float(x), float(y)

    def position(self, x: float, y: float) -> tuple[float, float]:
        """The latitude and longitude of a point of the plane."""
        lon, lat = self.projection(x, y, inverse=True)
        return round(float(lat), 7), round(float(lon), 7)

    def polar(self, bearing: float, distance: float) -> tuple[float, float]:
        """The point of the plane at a true bearing and a distance (m)."""
        angle = math.radians(bearing)
        return distance * math.sin(angle), distance * math.cos(angle)

    def fix(
        self, radial: float, distance: float, unit: str = "NM"
    ) -> tuple[float, float]:
        """The latitude and longitude of a fix on a radial at a DME
        distance (the geodesic distance from the station, the slant range
        being neglected)."""
        lon, lat, _ = GEOD.fwd(
            self.longitude,
            self.latitude,
            self.true(radial),
            distance * UNITS[unit],
        )
        return round(lat, 7), round(lon, 7)

    def azimuth(self, latitude: float, longitude: float) -> float:
        """The true bearing from the station to a point, in degrees."""
        x, y = self.xy(latitude, longitude)
        return math.degrees(math.atan2(x, y)) % 360

    def distance(self, latitude: float, longitude: float) -> float:
        """The distance from the station to a point, in metres."""
        return math.hypot(*self.xy(latitude, longitude))


def _sweep(start: float, end: float, clockwise: bool) -> float:
    """The angle from start to end (degrees) turning one way, a whole turn
    when they are the same."""
    sweep = (end - start) % 360 if clockwise else -((start - end) % 360)
    return sweep or (360.0 if clockwise else -360.0)


def arc(
    station: Station,
    distance: float,
    start: float,
    end: float,
    clockwise: bool = True,
    unit: str = "NM",
) -> list[tuple[float, float]]:
    """The points (latitude, longitude) of an arc along a DME distance,
    from a true bearing to another (both included), every 5° at most."""
    radius = distance * UNITS[unit]
    sweep = _sweep(start, end, clockwise)
    n = max(1, math.ceil(abs(sweep) / STEP))
    return [
        station.position(*station.polar(start + sweep * i / n, radius))
        for i in range(n + 1)
    ]


def shorter(
    center: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> str:
    """The direction of the arc of less than 180° from start to end around
    a centre (latitudes and longitudes): ``clockwise`` or
    ``counterclockwise``, for an arc published without direction."""
    station = Station(*center)
    a1, a2 = station.azimuth(*start), station.azimuth(*end)
    return "clockwise" if (a2 - a1) % 360 <= 180 else "counterclockwise"


def _plane_sector(
    station: Station,
    inner: float,
    outer: float,
    bearings: None | tuple[float, float],
) -> shapely.Polygon:
    """The annulus (sector) in the plane of the station, distances in
    metres, bearings true, clockwise from the first to the second."""

    def circle(radius: float, start: float, sweep: float) -> list:
        n = max(1, math.ceil(abs(sweep) / STEP))
        return [
            station.polar(start + sweep * i / n, radius) for i in range(n + 1)
        ]

    if bearings is None:
        outside = circle(outer, 0, 360)[:-1]
        inside = [circle(inner, 0, 360)[:-1]] if inner > 0 else []
        return shapely.Polygon(outside, inside)
    start, end = bearings
    sweep = _sweep(start, end, True)
    ring = circle(outer, start, sweep)
    if inner > 0:
        ring += circle(inner, end, -sweep)
    else:
        ring.append((0.0, 0.0))
    return shapely.Polygon(ring)


def sector(
    station: Station,
    inner: float,
    outer: float,
    radials: None | tuple[float, float] = None,
    unit: str = "NM",
) -> shapely.Polygon:
    """The annulus between two DME distances (``inner`` 0: a disc), or its
    sector between two magnetic radials, clockwise from the first to the
    second, as a polygon of longitudes and latitudes (with a hole for a
    whole annulus)."""
    bearings = None
    if radials is not None:
        bearings = (station.true(radials[0]), station.true(radials[1]))
    plane = _plane_sector(
        station, inner * UNITS[unit], outer * UNITS[unit], bearings
    )
    return _to_geographic(station, plane)


def _densify(ring: list[list[float]]) -> list[tuple[float, float]]:
    """The points of a ring of [longitude, latitude], with points added
    along its geodesic segments every 5 km at most."""
    result: list[tuple[float, float]] = []
    for (lon1, lat1), (lon2, lat2) in itertools.pairwise(ring):
        result.append((lon1, lat1))
        length = GEOD.inv(lon1, lat1, lon2, lat2)[2]
        n = int(length // DENSIFY)
        if n > 0:
            result.extend(GEOD.npts(lon1, lat1, lon2, lat2, n))
    result.append(tuple(ring[-1]))
    return result


def _to_plane(station: Station, ring: list[list[float]]) -> shapely.Polygon:
    points = _densify(ring)
    xs, ys = station.projection([p[0] for p in points], [p[1] for p in points])
    return shapely.Polygon(list(zip(xs, ys)))


def _to_geographic(station: Station, plane: Any) -> Any:
    def back(coordinates: Any) -> list[tuple[float, float]]:
        result = []
        for x, y in coordinates:
            lat, lon = station.position(x, y)
            result.append((round(lon, 6), round(lat, 6)))
        return result

    return shapely.Polygon(
        back(plane.exterior.coords),
        [back(hole.coords) for hole in plane.interiors],
    )


def clip(
    ring: list[list[float]],
    station: Station,
    inner: float,
    outer: float,
    radials: None | tuple[float, float] = None,
    unit: str = "NM",
) -> None | list[list[float]]:
    """The part of a polygon (a closed ring of [longitude, latitude])
    between two DME distances of a station (and two magnetic radials), as
    a closed ring; None if that part is empty, made of several pieces or
    has a hole (it is not one ring)."""
    bearings = None
    if radials is not None:
        bearings = (station.true(radials[0]), station.true(radials[1]))
    plane = _to_plane(station, ring)
    if not plane.is_valid:
        return None
    band = _plane_sector(
        station, inner * UNITS[unit], outer * UNITS[unit], bearings
    )
    found = plane.intersection(band)
    if not isinstance(found, shapely.Polygon) or found.is_empty:
        return None
    if found.interiors:
        return None
    found = shapely.Polygon(found.exterior).simplify(0.5)  # 0.5 m
    result = _to_geographic(station, found)
    return [list(p) for p in result.exterior.coords]


def ring(polygon: shapely.Polygon) -> list[list[float]]:
    """The exterior ring of a polygon, as [longitude, latitude]."""
    return [[x, y] for x, y in polygon.exterior.coords]
