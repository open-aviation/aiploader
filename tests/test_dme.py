import math

import pytest
import shapely
from pyproj import Geod

from aiploader.countries.asia import singapore
from aiploader.formats import dme, eaip, freetext
from aiploader.formats.airspace import point, polygon, simple

GEOD = Geod(ellps="WGS84")
NM = 1852.0
#: SJ, SINJON DVOR/DME (ENR 4.1 of Singapore), PU, PAPA UNIFORM
SJ = (1.2225, 103.8541667)
PU = (1.4233333, 103.9333333)


def area(ring: list[list[float]]) -> float:
    """The geodesic area of a ring of [longitude, latitude], in NM²."""
    lons, lats = zip(*ring)
    return abs(GEOD.polygon_area_perimeter(lons, lats)[0]) / NM**2


def test_fix_declination() -> None:
    station = dme.Station(0.0, 0.0, declination=0.0)
    lat, lon = station.fix(90, 60)
    assert abs(lat) < 1e-6 and abs(lon - 60 * NM / 111319.49) < 1e-3
    # the radial 090 of a station with 8° W of declination: true 082
    korea = dme.Station(37.0, 127.0, declination=-8.0, ident="SEL")
    lat, lon = korea.fix(90, 50)
    assert round(korea.azimuth(lat, lon), 3) == 82.0
    assert round(korea.distance(lat, lon) / NM, 3) == 50.0
    # 7 NM from the fix drawn without the declination
    error = GEOD.inv(lon, lat, *dme.Station(37.0, 127.0, 0.0).fix(90, 50)[::-1])
    assert 6.9 < error[2] / NM < 7.0
    with pytest.raises(ValueError, match="no declination"):
        dme.Station(*SJ).fix(90, 10)


def test_arc() -> None:
    station = dme.Station(*SJ)
    points = dme.arc(station, 50, 270, 300)
    assert len(points) == 7  # every 5° at most, both ends
    for lat, lon in points:
        assert abs(station.distance(lat, lon) / NM - 50) < 1e-5  # 2 cm
    assert round(station.azimuth(*points[0])) == 270
    assert round(station.azimuth(*points[-1])) == 300
    # the arc of less than 180°
    a = dme.arc(station, 50, 270, 270)[0]
    b = dme.arc(station, 50, 300, 300)[0]
    assert dme.shorter(SJ, a, b) == "clockwise"
    assert dme.shorter(SJ, b, a) == "counterclockwise"


def test_sector() -> None:
    station = dme.Station(*PU, declination=0.0)
    disc = dme.sector(station, 0, 30)
    assert not disc.interiors
    assert abs(area(dme.ring(disc)) / (math.pi * 30**2) - 1) < 0.005
    annulus = dme.sector(station, 30, 61)
    assert len(annulus.interiors) == 1
    quarter = dme.ring(dme.sector(station, 30, 61, (0, 90)))
    expected = math.pi * (61**2 - 30**2) / 4
    assert abs(area(quarter) / expected - 1) < 0.005
    # through north: from the radial 300 to the radial 030
    wrap = dme.ring(dme.sector(station, 0, 10, (300, 30)))
    assert abs(area(wrap) / (math.pi * 100 / 4) - 1) < 0.005
    # with the declination, the sector turns
    east = dme.Station(*PU, declination=10.0)
    turned = dme.ring(dme.sector(east, 30, 61, (0, 90)))
    first = shapely.Polygon(turned).centroid
    assert round(east.azimuth(first.y, first.x)) == 55


def test_clip() -> None:
    station = dme.Station(*SJ)
    # a square of 2° around SJ, east of it: half the annulus
    lat, lon = SJ
    square = [
        [lon, lat - 1],
        [lon + 1, lat - 1],
        [lon + 1, lat + 1],
        [lon, lat + 1],
        [lon, lat - 1],
    ]
    half = dme.clip(square, station, 35, 45)
    expected = math.pi * (45**2 - 35**2) / 2
    assert abs(area(half) / expected - 1) < 0.01
    assert half[0] == half[-1] and simple(half)
    # around the station: a hole, not one ring
    around = [[lon - 1, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1],
              [lon - 1, lat + 1], [lon - 1, lat - 1]]  # fmt: skip
    assert dme.clip(around, station, 35, 45) is None
    assert dme.clip(around, station, 0, 35) is not None
    # far from the band: nothing
    assert dme.clip(square, station, 100, 120) is None


def test_polygon_with_sector() -> None:
    lat, lon = SJ
    centre = {"latitude": lat, "longitude": lon}
    square = [
        {"kind": "point", "latitude": lat - 1, "longitude": lon},
        {"kind": "point", "latitude": lat - 1, "longitude": lon + 1},
        {"kind": "point", "latitude": lat + 1, "longitude": lon + 1},
        {"kind": "point", "latitude": lat + 1, "longitude": lon},
    ]
    band = {"kind": "sector", "center": centre, "navaid": "SJ",
            "inner": 35, "outer": 45, "unit": "NM"}  # fmt: skip
    ring = polygon([*square, band])
    assert abs(area(ring) / (math.pi * (45**2 - 35**2) / 2) - 1) < 0.01
    # a sector alone, between two radials
    alone = {**band, "radials": [0, 90], "declination": 0.0}
    assert abs(area(polygon([alone])) / (math.pi * 800 / 4) - 1) < 0.01
    # a whole annulus alone has a hole: no ring
    assert polygon([band]) == []


def test_point() -> None:
    p = {"kind": "point", "latitude": 44.5, "longitude": -0.05}
    assert point([p, dict(p)]) == [-0.05, 44.5]
    assert point([p, {**p, "latitude": 44.6}]) is None


#: Sector 1 of Singapore ACC (ENR 2.1, 24 December 2026)
SECTOR_1 = (
    "That airspace contained within coordinates 011300N 1033000E - 012203N "
    "1030209E thence along an arc radius 50 DME SJ to 014529N 1031305E - "
    "014225N 1031728E, thence along the Johor TMA western boundary to "
    "013022N 1033437E - 012600N 1034055E, thence along the Peninsular "
    "Malaysia and Singapore international boundary to 011700N 1033600E - "
    "011300N 1033000E. The airspace herein is designated as follows:"
)


def test_arc_without_direction() -> None:
    navaids = {"SJ": SJ}
    elements, problems = freetext.lateral(SECTOR_1, navaids)
    assert problems and "arc not understood" in problems[0]
    elements, problems = freetext.lateral(SECTOR_1, navaids, shorter=True)
    assert problems == []
    (arc,) = [e for e in elements if e["kind"] == "arc"]
    assert arc["direction"] == "clockwise" and arc["navaid"] == "SJ"
    assert arc["radius"] == 50 and arc["unit"] == "NM"
    # then clockwise along 25 NM from HHN DVOR/DME to (Thailand)
    text = (
        "124200N 1001200E then clockwise along 25 NM from HHN DVOR/DME to "
        "121316N 0995533E 122339N 0995332E"
    )
    elements, problems = freetext.lateral(text, {"HHN": (12.6344, 99.9511)})
    assert problems == [] and elements[1]["navaid"] == "HHN"


def test_singapore_sector() -> None:
    rows = [
        [["SECTOR 1:"], []],
        [
            [
                SECTOR_1,
                "AREA B (SJ DVOR/DME - 35 DME SJ)",
                "- 3 000ft to FL245",
                "AREA D (35 DME SJ - 45 DME SJ)",
                "- 5 500ft to FL245",
                "AREA F (45 DME SJ - 50 DME SJ)",
                "- 9 500ft to FL245",
            ],
            ["SINGAPORE ACC"],
        ],
    ]
    found, problems = singapore.enr21(rows, {"SJ": SJ})
    assert problems == []
    (sector,) = found
    assert sector["id"] == "SECTOR 1"
    volumes = sector["volumes"]
    assert [v["part"] for v in volumes] == ["AREA B", "AREA D", "AREA F"]
    assert volumes[1]["lower"]["text"] == "5500ft AMSL"
    assert volumes[1]["upper"]["text"] == "FL 245"
    band = volumes[1]["boundary"][-1]
    assert (band["kind"], band["inner"], band["outer"]) == ("sector", 35, 45)
    # the areas share the sector, between their distances of SJ (the
    # circles drawn every 5°: their chords 0.03 NM inside at 35 NM)
    station = dme.Station(*SJ)
    for v, (inner, outer) in zip(volumes, ((0, 35), (35, 45), (45, 50))):
        distances = [
            station.distance(lat, lon) / NM for lon, lat in v["polygon"]
        ]
        assert inner - 0.05 < min(distances) and max(distances) < outer + 0.01
    outline = polygon(volumes[0]["boundary"][:-1])
    total = sum(area(v["polygon"]) for v in volumes)
    assert abs(total / area(outline) - 1) < 0.001
    # far from the Johor TMA and the international boundary: exact
    assert [v.get("approximate", False) for v in volumes] == [True, True, False]


def test_declination() -> None:
    assert eaip.declination("ANYANG VORTAC(8° W)") == -8.0
    assert eaip.declination("AKTAUDVOR/DME (8E/2021)") == 8.0
    assert eaip.declination("SINJON DVOR/DME") is None
