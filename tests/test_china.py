"""The eAIP of China, on small hand-written samples (the files of the eAIP
may not be redistributed): the layout of pdftotext and of the JSON tables,
with invented names and coordinates."""

import json
from pathlib import Path

from aiploader.countries.apac.china import (
    aerodrome,
    aoi,
    coding,
    edition,
    national,
)
from aiploader.dataset import read

AD2 = """\
AIP CHINA                                                     ZZZZ AD 2-1

  ZZZZ AD 2.1 机场地名代码和名称 Aerodrome location indicator(ICAO / IATA) and name

                                 ZZZZ/XYZ-某地 SOMEWHERE/Field

     ZZZZ AD 2.2 机场地理位置和管理资料 Aerodrome geographical and administrative data
       ARP coordinates and site at AD        N30°07.5′ E110°20.0′
       ELEV/Reference temperature/Mean low   12.5 m/30.1℃(JUL)/-2.0℃(JAN)
       VAR(Year)/Annual change               4°W(2020)/2′
       Military or civil airport/Reference code   CIVIL/4D

                 ZZZZ AD 2.12 跑道物理特征 Runway physical characteristics
      1                 2                 3                   4

                   100.50°GEO                       PCR 800/R/A/W/T
     10                                2800×45                                    Nil            THR 12.0m
                   104°MAG                                CONC/-

                   280.50°GEO                       PCR 800/R/A/W/T
     28                                2800×45                                    Nil            THR 12.4m
                   284°MAG                                CONC/-

                   ZZZZ AD 2.13 公布距离 Declared distances

                       ZZZZ AD 2.17 空中交通服务空域 ATS airspace
     1                       2                        3                       4

               N300000E1100000-N30
 Somewhere     1000E1100000-N30100
   tower       0E1101000-N300000E1        600m and below
control area   101000-N300000E1100000

               N29 50.0E110 50.0-
   Fuel        N29 40.0E111 00.0-
 dumping       N29 30.0E110 50.0-         Above 4000m
    area       N29 50.0E110 50.0

               N300500E1100500-N30                                                    No aircraft
 Prohibited    0600E1100500-N300600                                                   is permitted
   Area        E1100600-N300500E1100500

                   ZZZZ AD 2.18 空中交通服务通信设施 ATS communication facilities

                   ZZZZ AD 2.19 无线电导航和着陆设施 Radio navigation and landing aids
           1                   2          3                4                       5

                                                                     N30°06.6′
        Somewhere                     112.3 MHz                      E110°21.5′
                              SMW                         H24
     VOR/DME                           CH 70X                        200m E of RCL

      LOC 10                                                        104°MAG/310m FM
                              IZZ     109.9 MHz
     ILS CAT I                                                       RWY10 end

                   ZBTJ AD 2.20 本场规定 Local aerodrome regulations
"""

WAYPOINTS = """\
WAYPOINT LIST                                                     SOMEWHERE/Field
WAYPOINT ID           COORDINATES           WAYPOINT ID          COORDINATES

   ZZ001      N30¡ã10'00.0"E110¡ã00'00.0"     ABCDE       N30¡ã30'00"E110¡ã30'00"
   ZZ002      N30¡ã20'00.0"E110¡ã10'00.0"
"""

HEADER = """\
DATABASE CODING TABLE                                             SOMEWHERE/Field
     Path          Waypoint   Fly      Magnetic       Turn      Altitude    IAS                Navigation
                                                                                    VPA/TCH
  Terminator          ID      over     Course(¡ã    Direction     (m)       (kt)              Specification
"""

CODING = [
    HEADER
    + """
                                     RWY10/28 SID ABCDE-1A

 RWY10 Runway Transition

      CF            ZZ001                 104                     900                            RNAV1

      TF            ZZ002                                                  MAX230                RNAV1

 RWY28 Runway Transition

     CA                                   284                     150      MAX205                RNAV1

      DF            ZZ002                                 R                                      RNAV1

 Common

      IF            ZZ002                                        3000                            RNAV1

Changes: Coding.

2026-1-1 EFF2601011600                  中国民用航空局 CAAC              ZZZZ AD2.24-9Z01
""",
    HEADER
    + """
      TF            ABCDE                                        4800                            RNAV1

                                     RWY10 STAR ABCDE-2B(by ATC)

      IF            ABCDE                                        2700                            RNAV1

      TF            ZZ001                                        900       MAX205                RNAV1

                                     RWY10 Approach Transition ZZ002

      IF            ZZ002                                        900       MAX205                RNAV1

      TF            ZZ001                                        600                             RNAV1

                                     RWY10 Missed Approach RNAV ILS

     VA                                        104                    260                        RNAV1

      DF            ZZ002                                   L          600                       RNAV1

                         RWY10 Missed Approach Holding(Outbound Distance:10km)

     HM             ZZ002           Y          101          R         1200      MAX230           RNAV1

Changes: Coding.
""",
]


# a page in feet, with a radius to fix leg (its centre and radius in the
# first column)
HEADER_FT = """\
DATABASE CODING TABLE                                             SOMEWHERE/Field
  PT[ARC CTR,      Waypoint   Fly      Magnetic       Turn      Altitude    IAS                Navigation
                                                                                    VPA/TCH
  Radius NM]          ID      over     Course(¡ã    Direction     (ft)       (kt)              Specification
"""

FEET = (
    HEADER_FT
    + """
                                     RWY10/28 STAR FGHIJ-3C

 FGHIJ Enroute Transition

      IF            FGHIJ                                                                        RNAV1

                                                                 5000
      TF            ZZ001                                                                        RNAV1
                                                                 3000

 RWY10/28 Runway Transition (by ATC)

      TF            ZZ002                                        2000      AT200                 RNAV1

                                     RWY10 Approach Transition z ZZ001

      IF            ZZ001                                        2000                            RNP0.3

 RF[ZZ003, 2.1]     ZZ002                                 L      1500      MAX180                RNP0.3

                                     RWY10 Missed Approach z

      CA                                   104                   1000                            RNP0.3

                         RWY10 Missed Approach Holding(Outbound Time:1.5min)

     HM             ZZ002           Y          101          R              MAX230                RNAV1

Changes: Coding.
"""
)


def table(entries: list[dict]) -> dict:
    return {"list": entries, "listIsRev": False}


def area(kind, name, indicator, values, vertical, children=(), note=None):
    return {
        "type": kind,
        "nameEn": name,
        "locationIndicator": indicator,
        "lateralLimit": {"list": [{"value": v} for v in values]},
        "noteVerticalLimit": vertical,
        "note": note,
        "airspace": {"list": list(children)},
    }


SQUARE = [
    "N300000 E1100000",
    "N310000 E1100000",
    "N310000 E1110000",
    "N300000 E1110000",
    "N300000 E1100000",
]
APP = table(
    [
        area(
            "FIR",
            "Somewhere FIR",
            "ZZZZ",
            SQUARE,
            "12 500 m\r\n————————\r\nGND",
            [
                area(
                    "TMA",
                    "Somewhere Approach Control Area",
                    "ZZZZAPP",
                    SQUARE,
                    "QNE 4 500 m\r\n————————\r\nQNH 1 800 m(exclusive)",
                    [
                        area(
                            "SECTOR",
                            "AP01",
                            "ZZZZAP01N",
                            ["RWY10 in use at ZZZZ:", *SQUARE],
                            "QNH 1 500 m\r\n————————\r\nGND",
                            note="不包括\r\nExclude  ZZZZAP02",
                        ),
                        area(
                            "SECTOR",
                            "AP02",
                            "ZZZZAP02",
                            [
                                "N300000 E1100000",
                                "N310000 E1100000",
                                "a clockwised arc with radius",
                                "of 30km centered at N303000E1103000",
                                "N300000 E1110000",
                                "N300000 E1100000",
                            ],
                            "6 000 m\r\n————————\r\nGND",
                        ),
                        area(
                            "SECTOR",
                            "AP03",
                            "ZZZZAP03",
                            [
                                "A circle with radius of 20km centered at VOR 'SMW'."
                            ],
                            "3 000 m\r\n————————\r\nGND",
                        ),
                        area(
                            "SECTOR",
                            "AP04",
                            "ZZZZAP04",
                            SQUARE,
                            # the western half, then the rest
                            "In area:\r\nN300000 E1100000\r\nN310000 E1100000"
                            "\r\nN310000 E1103000\r\nN300000 E1103000\r\n"
                            "N300000 E1100000\r\nQNH 1 800m\r\n— — —\r\nGND"
                            "\r\nOther area:\r\n6 000m\r\n— — —\r\nGND",
                        ),
                        area(
                            "SECTOR",
                            "AP05",
                            "ZZZZAP05",
                            SQUARE,
                            "In area:\r\nN300000 E1100000\r\nQNH 1 800m\r\n"
                            "— — —\r\nGND\r\nOther area:\r\n6 000m",
                        ),
                    ],
                )
            ],
        )
    ]
)


def test_position() -> None:
    assert national.position("N39°07.4′ E117°20.7′") == (39.1233333, 117.345)
    assert national.position("N36°00′02″ E117°22′04″") == (
        36.0005556,
        117.3677778,
    )
    assert national.position("N390900E1171400") == (39.15, 117.2333333)
    assert national.position("N38 58.0E117 58.0") == (38.9666667, 117.9666667)
    assert national.position("N38¡ã55'29.1\"E117¡ã21'01.0\"") == (
        38.92475,
        117.3502778,
    )


def test_load(tmp_path: Path) -> None:
    path = tmp_path / "x.js"
    path.write_text("﻿var RADIONAVAID_AIP = " + json.dumps(table([])), "utf-8")
    assert national.name(path) == "RADIONAVAID_AIP"
    assert national.load(path) == table([])


def test_national_airspaces() -> None:
    found, skipped = national.airspaces(
        APP, "APPAREA_AIP", {"SMW": (30.1, 110.35)}
    )
    by = {a["designator"]: a for a in found}
    assert set(by) == {
        "ZZZZAPP",
        "ZZZZAP01N",
        "ZZZZAP02",
        "ZZZZAP03",
        "ZZZZAP04",
    }
    assert skipped == [("SECTOR ZZZZAP05", "an area of fewer than 3 points")]
    west, rest = by["ZZZZAP04"]["volumes"]
    assert west["upper"]["text"] == "1800m AMSL"
    assert rest["upper"]["text"] == "6000m AMSL"
    assert {lon for lon, _ in west["polygon"]} == {110.0, 110.5}
    assert {lon for lon, _ in rest["polygon"]} == {110.5, 111.0}
    tma = by["ZZZZAPP"]["volumes"][0]
    assert tma["upper"] == {
        "text": "4500m STD",
        "value": 4500,
        "unit": "M",
        "reference": "STD",
    }
    assert tma["lower"]["text"] == "1800m AMSL (exclusive)"
    sector = by["ZZZZAP01N"]
    assert sector["name"] == "Somewhere Approach Control Area AP01"
    assert sector["volumes"][0]["lower"]["text"] == "SFC"
    assert (
        sector["volumes"][0]["remarks"]
        == "RWY10 in use at ZZZZ Exclude ZZZZAP02"
    )
    arc = by["ZZZZAP02"]["volumes"][0]["boundary"][2]
    assert arc["kind"] == "arc" and arc["direction"] == "clockwise"
    assert (arc["radius"], arc["unit"]) == (30.0, "KM")
    (circle,) = by["ZZZZAP03"]["volumes"][0]["boundary"]
    assert circle["center"] == {"latitude": 30.1, "longitude": 110.35}
    fir, _ = national.airspaces(APP, "FLIGHTAREA_AIP")
    assert [a["type"] for a in fir] == ["FIR"]


def test_border() -> None:
    boundary, _, problems = national.lateral(
        [*SQUARE[:3], "National Boundaries", *SQUARE[3:]]
    )
    assert problems == [] and boundary[3] == {
        "kind": "border",
        "name": "National Boundaries",
    }
    boundary, _, problems = national.lateral(
        [
            *SQUARE[:2],
            "an anticlockwised arc with radius of 30km centered at SMW",
            *SQUARE[2:],
        ],
        {"SMW": (30.1, 110.35)},
    )
    assert problems == [] and boundary[2]["direction"] == "counterclockwise"
    assert boundary[2]["center"] == {"latitude": 30.1, "longitude": 110.35}


def test_aerodrome() -> None:
    airport = aerodrome.airport(AD2)
    assert airport == {
        "icao": "ZZZZ",
        "iata": "XYZ",
        "name": "SOMEWHERE/Field",
        "latitude": 30.125,
        "longitude": 110.3333333,
        "elevation": 12.5,
        "elevation_unit": "M",
        "variation": "4°W (2020)",
        "type": "CIVIL",
        "reference_code": "4D",
    }
    assert aerodrome.runways(AD2) == [
        {
            "designator": "10",
            "length": 2800,
            "width": 45,
            "true_bearing": 100.5,
            "magnetic_bearing": 104.0,
            "surface": "CONC",
            "threshold_elevation": 12.0,
        },
        {
            "designator": "28",
            "length": 2800,
            "width": 45,
            "true_bearing": 280.5,
            "magnetic_bearing": 284.0,
            "surface": "CONC",
            "threshold_elevation": 12.4,
        },
    ]
    found, skipped = aerodrome.ats_airspace(AD2, airport["name"])
    ctr, dumping = found
    assert (ctr["type"], ctr["name"]) == ("CTR", "SOMEWHERE")
    assert [
        (p["latitude"], p["longitude"]) for p in ctr["volumes"][0]["boundary"]
    ] == [
        (30.0, 110.0),
        (30.1666667, 110.0),
        (30.1666667, 110.1666667),
        (30.0, 110.1666667),
        (30.0, 110.0),
    ]
    assert ctr["volumes"][0]["upper"]["text"] == "600m AMSL"
    assert ctr["volumes"][0]["lower"]["text"] == "SFC"
    assert dumping["type"] == "FUEL DUMPING"
    assert dumping["volumes"][0]["upper"]["reference"] == "UNL"
    assert skipped == [("P SOMEWHERE", "vertical limits: no vertical limits")]
    (vor,) = aerodrome.navaids(AD2)
    assert vor == {
        "ident": "SMW",
        "kind": "VOR/DME",
        "latitude": 30.11,
        "longitude": 110.3583333,
        "name": "Somewhere",
        "frequency": "112.3 MHz",
        "channel": "CH 70X",
        "remarks": None,
    }


def test_waypoints() -> None:
    assert coding.waypoints(WAYPOINTS) == {
        "ZZ001": (30.1666667, 110.0),
        "ABCDE": (30.5, 110.5),
        "ZZ002": (30.3333333, 110.1666667),
    }


def test_procedures() -> None:
    found = coding.procedures(CODING, "ZZZZ")
    kinds = [(p["kind"], p["designator"], p["runways"]) for p in found]
    assert kinds == [
        ("SID", "ABCDE1A", ["10"]),
        ("SID", "ABCDE1A", ["28"]),
        ("STAR", "ABCDE2B", ["10"]),
        ("APPROACH", "RNAV ILS RWY10", ["10"]),
        ("APPROACH", "RNAV ILS RWY10", ["10"]),
        ("HOLDING", "ZZ002", ["10"]),
    ]
    sid = found[0]
    # the common part goes on on the next page; its IF is the last fix of
    # the runway transition
    assert [(leg["path"], leg.get("fix")) for leg in sid["legs"]] == [
        ("CF", "ZZ001"),
        ("TF", "ZZ002"),
        ("TF", "ABCDE"),
    ]
    assert sid["legs"][0] == {
        "sequence": 1,
        "path": "CF",
        "fix": "ZZ001",
        "course": "104",
        "altitude": "900",
        "altitude_unit": "M",
        "navigation": "RNAV1",
    }
    assert sid["legs"][1]["speed"] == "-230"
    ca, df, *_ = found[1]["legs"]
    assert (ca["course"], ca["altitude"], ca["speed"]) == ("284", "150", "-205")
    assert (df["fix"], df["turn"]) == ("ZZ002", "R")
    assert found[2]["name"] == "ABCDE-2B(by ATC)"
    assert found[3]["transition"] == "ZZ002"
    missed = found[4]
    assert all(leg["missed"] for leg in missed["legs"])
    assert missed["legs"][0]["course"] == "104"
    assert missed["legs"][0]["altitude"] == "260"
    (hold,) = found[5]["legs"]
    assert hold["fly_over"] and hold["turn"] == "R"
    assert (hold["distance"], hold["distance_published"]) == (5.4, "10km")


def test_edition(tmp_path: Path) -> None:
    folder = tmp_path / "apac" / "china" / "eaip" / "2026-12-23"
    (folder / "ZZZZ" / "data").mkdir(parents=True)
    navaids = table(
        [
            {
                "designator": "SMW",
                "type": "VOR/DME",
                "latitude": "N30°06.6′",
                "longitude": "E110°21.5′",
                "nameEn": "Somewhere",
                "frequency": "112.3 MHz",
            }
        ]
    )
    files = {
        "a.js": ("APPAREA_AIP", APP),
        "b.js": ("FLIGHTAREA_AIP", APP),
        "c.js": ("RADIONAVAID_AIP", navaids),
    }
    for name, (variable, content) in files.items():
        (folder / "ZZZZ" / "data" / name).write_text(
            f"var {variable} = {json.dumps(content)}", "utf-8"
        )
    index = {
        "airac": "2026-13",
        "package": "EAIP2026-13.V3.1",
        "entries": [],
        "national": [{"name": n, "file": f"data/{n}"} for n in files],
    }
    (folder / "ZZZZ" / "index.json").write_text(json.dumps(index), "utf-8")
    assert list(edition.editions(tmp_path)) == ["2026-12-23"]
    # the eAIP is effective at 16:00 UTC the day before the AIRAC date
    assert edition.cycle("2026-13", "2026-12-23") == "2613"
    result = edition.edition(folder)
    path = result.write(tmp_path)
    content = read(path)
    assert content["manifest"]["edition"] == "EAIP2026-13.V3.1"
    assert [p["id"] for p in content["points"]] == ["SMW"]
    assert [a["id"] for a in content["airspaces"]] == [
        "FIR ZZZZ",
        "SECTOR ZZZZAP01N",
        "SECTOR ZZZZAP02",
        "SECTOR ZZZZAP03",
        "SECTOR ZZZZAP04",
        "TMA ZZZZAPP",
    ]


def test_procedures_feet() -> None:
    found = coding.procedures([FEET], "ZZZZ")
    kinds = [
        (p["kind"], p["designator"], p["runways"], p.get("transition"))
        for p in found
    ]
    assert kinds == [
        ("STAR", "FGHIJ3C", ["10"], "FGHIJ"),
        ("STAR", "FGHIJ3C", ["28"], "FGHIJ"),
        ("APPROACH", "z RWY10", ["10"], "ZZ001"),
        ("APPROACH", "z RWY10", ["10"], None),
        ("HOLDING", "ZZ002", ["10"], None),
    ]
    star = found[0]["legs"]
    assert [leg["fix"] for leg in star] == ["FGHIJ", "ZZ001", "ZZ002"]
    # a window: at or above 3000 ft, at or below 5000 ft (feet: no unit)
    assert star[1] == {
        "sequence": 2,
        "path": "TF",
        "fix": "ZZ001",
        "navigation": "RNAV1",
        "altitude": "+3000",
        "altitude_upper": "5000",
    }
    assert star[2]["speed"] == "200"
    rf = found[2]["legs"][1]
    assert (rf["path"], rf["center"], rf["radius"], rf["fix"]) == (
        "RF",
        "ZZ003",
        2.1,
        "ZZ002",
    )
    assert (rf["turn"], rf["altitude"], rf["speed"]) == ("L", "1500", "-180")
    assert "altitude_unit" not in rf
    (hold,) = found[4]["legs"]
    assert hold["time"] == 1.5


def test_by_area_line() -> None:
    note = (
        "In area:\r\nWest of\r\nN300000 E1103000-\r\nN310000 E1103000\r\n"
        "QNH 2 700m\r\n— — —\r\nGND\r\nEast of\r\nN300000 E1103000-\r\n"
        "N310000 E1103000\r\nQNH 2 100m\r\n— — —\r\nGND"
    )
    entry = area("SECTOR", "AP06", "ZZZZAP06", SQUARE, note)
    volumes, problems = national.volume(entry)
    assert problems == []
    west, east = volumes
    assert west["upper"]["text"] == "2700m AMSL"
    assert max(lon for lon, _ in west["polygon"]) == 110.5
    assert min(lon for lon, _ in east["polygon"]) == 110.5


WARNING = table(
    [
        {
            "nameCn": "ZZ(P)001",
            "type": "P",
            "lateralLimit": {"list": [{"value": v} for v in SQUARE]},
            "noteVerticalLimit": "UNL\r\n————\r\nGND",
            "restrictiveClass": "每日 Daily: H24\r\n禁止\r\nNo entry.\r\n-",
        },
        {
            "nameCn": "ZZ(R)002",
            "type": "R",
            "lateralLimit": {
                "list": [
                    {"value": "以N300000 E1100000为圆心，半径5KM 的圆形区域。"},
                    {
                        "value": "A circle with radius of 5KM centered at "
                        "N300000 E1100000."
                    },
                ]
            },
            "noteVerticalLimit": "1 500\r\n————\r\nGND",
        },
        {
            "nameCn": "ZZ(D)003",
            "type": "D",
            "lateralLimit": {"list": [{"value": v} for v in SQUARE]},
            "noteVerticalLimit": "by NOTAM",
        },
    ]
)


def test_warnings() -> None:
    found, skipped = national.warnings(WARNING)
    prohibited, restricted = found
    assert prohibited["designator"] == "ZZ(P)001"
    volume = prohibited["volumes"][0]
    assert volume["upper"]["reference"] == "UNL"
    assert volume["remarks"] == "Daily: H24 No entry."
    (circle,) = restricted["volumes"][0]["boundary"]
    assert (circle["kind"], circle["radius"], circle["unit"]) == (
        "circle",
        5.0,
        "KM",
    )
    # no unit: metres
    assert restricted["volumes"][0]["upper"]["text"] == "1500m AMSL"
    assert skipped == [
        ("D ZZ(D)003", "vertical limits not understood: 'by NOTAM'")
    ]


ROUTE = table(
    [
        {
            "designator": "Z1",
            "routePointSegment": {
                "list": [
                    {
                        "type": "0",
                        "coordinate": "N30°00′00″ E110°00′00″",
                        "sigDesignator": "ABCDE",
                        "pointNameEn": "ABCDE",
                    },
                    {
                        "type": "1",
                        "directionForward": "1",
                        "directionBackward": "0",
                        "distance": "100",
                        "minFlightAltitude": "4 800",
                        "navigationSpecificaiton": "RNAV2",
                    },
                    {
                        "type": "0",
                        "coordinate": "N30°06.6′ E110°21.5′",
                        "sigDesignator": "SMW",
                        "pointType": "VOR/DME",
                        "pointDesignator": "SMW",
                        "pointNameEn": "Somewhere",
                    },
                    {
                        "type": "1",
                        "directionForward": "1",
                        "directionBackward": "1",
                        "distance": "50NM",
                        "minFlightAltitude": "2 000FT",
                        "navigationSpecificaiton": "RNAV2",
                    },
                    {
                        "type": "0",
                        "coordinate": "N30°30′00″ E110°30′00″",
                        "sigDesignator": "FGHIJ",
                    },
                ]
            },
        }
    ]
)


def test_routes() -> None:
    (route,) = national.routes(ROUTE)
    assert [(p["ident"], p["kind"]) for p in route["points"]] == [
        ("ABCDE", "waypoint"),
        ("SMW", "VOR/DME"),
        ("FGHIJ", "waypoint"),
    ]
    first, second = route["segments"]
    assert first == {
        "navigation": "RNAV2",
        "mea": 4800,
        "mea_unit": "M",
        "forward": True,
        "backward": False,
        "distance": 54.0,
    }
    assert (second["mea"], second["mea_unit"], second["distance"]) == (
        2000,
        "FT",
        50.0,
    )


AOI = {
    "AD_2_1": {
        "locationIndicatorIcao": "YYYY",
        "designatorIata": "YYY",
        "nameEn": "ELSEWHERE/Field",
    },
    "AD_2_2": {
        "coordinate": "N30°30.0′ E110°30.0′",
        "fieldElevation": "20.5 m",
        "magneticVariation": "4°30′W(2020)",
        "controlType": "CIVIL",
        "airportClass": "4E",
    },
    "AD_2_12": {
        "runwayDirectionCharacter": {
            "list": [
                {
                    "designator": "18",
                    "trueBearing": "175.5° GEO",
                    "magneticBearing": "180° MAG",
                    "nominalLenWid": "3000×45",
                    "runWaySurface": {
                        "list": [
                            {"composition": "CONC", "length": "(0-100m)"},
                            {"composition": "ASPH", "length": "(100-3000m)"},
                        ]
                    },
                    "elevation": "THR 20.1m",
                    "elevationTDZ": "TDZ 20.3m",
                    "coordinate": None,
                }
            ]
        }
    },
    "AD_2_13": {
        "declaredDistance": {
            "list": [
                {
                    "designator": "18",
                    "tora": "3000",
                    "toda": "3060",
                    "asda": "3000",
                    "lda": "3000",
                },
                {"designator": "18", "tora": "2800", "lda": "-"},
            ]
        }
    },
    "AD_2_17": {
        "list": [
            {
                "designation": "Elsewhere Control Zone",
                "noteLateralLimit": "A circle, radius 15km centered at AD ARP",
                "noteVerticalLimit": "600m MSL(inclusive) and below",
            },
            {
                "designation": "Elsewhere tower control area",
                "noteLateralLimit": "N303000E1103000-N304000E1103000-"
                "arc centered at N303500E1103500, radius 10km-"
                "N303000E1104000-N303000E1103000",
                "noteVerticalLimit": "SFC-QNH900m (inclusive)",
            },
            {
                "designation": "Restricted Area",
                "noteLateralLimit": "N3030E11030-N3040E11030-N3040E11040-"
                "N3030E11030",
                "noteVerticalLimit": "SFC-QNH1500m(exclusive)",
            },
            {
                "designation": "Fuel Dumping Area",
                "noteLateralLimit": "N29 50.0E110 50.0-\r\nN29 40.0E111 00.0-"
                "\r\nN29 30.0E110 50.0-\r\nN29 50.0E110 50.0",
                "noteVerticalLimit": "3000m and ABV",
            },
            {
                "designation": "Altimeter setting region and TL/TA",
                "noteLateralLimit": "Same as Elsewhere TMA",
            },
        ]
    },
    "AD_2_19": {
        "list": [
            {
                "type": "VOR/DME",
                "designator": "ELW",
                "nameEn": "Elsewhere",
                "frequency": "113.55 MHz",
                "channel": "CH 82Y",
                "latitude": "N30°31.0′",
                "longitude": "E110°31.0′",
                "purpose": "ALL",
            },
            {"type": None, "designator": "IYY", "frequency": "109.9 MHz"},
        ]
    },
}


def test_aoi() -> None:
    airport = aoi.airport(AOI)
    assert airport == {
        "icao": "YYYY",
        "iata": "YYY",
        "name": "ELSEWHERE/Field",
        "latitude": 30.5,
        "longitude": 110.5,
        "elevation": 20.5,
        "elevation_unit": "M",
        "variation": "4°30′W (2020)",
        "type": "CIVIL",
        "reference_code": "4E",
    }
    assert aoi.runways(AOI) == [
        {
            "designator": "18",
            "length": 3000,
            "width": 45,
            "true_bearing": 175.5,
            "magnetic_bearing": 180,
            "surface": "CONC/ASPH",
            "threshold_elevation": 20.1,
            "touchdown_elevation": 20.3,
            "tora": 3000,
            "toda": 3060,
            "asda": 3000,
            "lda": 3000,
        }
    ]
    (vor,) = aoi.navaids(AOI)
    assert (vor["ident"], vor["frequency"], vor["channel"]) == (
        "ELW",
        "113.55 MHz",
        "CH 82Y",
    )
    found, skipped = aoi.ats_airspace(AOI, "YYYY", (30.5, 110.5))
    assert skipped == []
    zone, tower, restricted, dumping = found
    assert (zone["type"], zone["designator"], zone["name"]) == (
        "CTR",
        "YYYY",
        "Elsewhere Control Zone",
    )
    (circle,) = zone["volumes"][0]["boundary"]
    assert circle["center"] == {"latitude": 30.5, "longitude": 110.5}
    assert zone["volumes"][0]["upper"]["text"] == "600m AMSL"
    arc = tower["volumes"][0]["boundary"][2]
    assert (arc["kind"], arc["direction"]) == ("arc", "clockwise")
    assert tower["volumes"][0]["upper"]["text"] == "900m AMSL"
    assert restricted["type"] == "R"
    assert restricted["volumes"][0]["upper"]["text"] == "1500m AMSL (exclusive)"
    assert dumping["volumes"][0]["upper"]["reference"] == "UNL"
    assert dumping["volumes"][0]["lower"]["text"] == "3000m AMSL"


def test_edition_national(tmp_path: Path) -> None:
    """The layout of index.json at the top: aerodromes with their AD 2
    JSON, the national tables in national/."""
    folder = tmp_path / "apac" / "china" / "eaip" / "2026-12-23"
    (folder / "national").mkdir(parents=True)
    (folder / "YYYY").mkdir()
    (folder / "YYYY" / "aoi.js").write_text(
        f"var AD_AIP = {json.dumps(AOI)}", "utf-8"
    )
    files = {"w.js": ("WARNING_AIP", WARNING), "r.js": ("ROUTE_AIP", ROUTE)}
    for name, (variable, content) in files.items():
        (folder / "national" / name).write_text(
            f"var {variable} = {json.dumps(content)}", "utf-8"
        )
    index = {
        "airac": "2026-13",
        "package": "EAIP2026-13.V3.1",
        "airports": {
            "YYYY": [{"name": "YYYY-ELSEWHERE/Field", "aoi": "YYYY/aoi.js"}]
        },
        "national": [{"name": n, "file": f"national/{n}"} for n in files],
    }
    (folder / "index.json").write_text(json.dumps(index), "utf-8")
    assert list(edition.editions(tmp_path)) == ["2026-12-23"]
    content = read(edition.edition(folder).write(tmp_path))
    assert [a["icao"] for a in content["airports"]] == ["YYYY"]
    assert [a["id"] for a in content["airspaces"]] == [
        "CTR YYYY",
        "FUEL DUMPING YYYY",
        "P ZZ(P)001",
        "R YYYY",
        "R ZZ(R)002",
    ]
    (route,) = content["routes"]
    assert route["navigation"] == "RNAV2"
    assert route["points"] == ["ABCDE", "SMW", "FGHIJ"]
    assert "navigation" not in route["segments"][0]
    points = {p["id"]: p for p in content["points"]}
    assert points["ELW"]["channel"] == "CH 82Y"


def test_cut_designator() -> None:
    """The coding tables cut the names after a five-letter fix to six
    characters (IDKE5Y for the chart's IDKEX-5Y): the fix completes it."""
    page = (
        HEADER
        + """
                                     RWY36L SID FGHI5Y

      CF            ZZ001                 360                     900                            RNAV1

      TF            FGHIJ                                                                        RNAV1

                                     RWY36L STAR ABCD2A

      IF            ABCDE                                        2700                            RNAV1

      TF            ZZ001                                        900                             RNAV1

Changes: Coding.
"""
    )
    sid, star = coding.procedures([page], "ZZZZ")
    assert (sid["designator"], sid["database_designator"]) == (
        "FGHIJ5Y",
        "FGHI5Y",
    )
    assert (star["designator"], star["database_designator"]) == (
        "ABCDE2A",
        "ABCD2A",
    )
    assert coding.complete("SMW9", ["ZZ001", "SMW"], sid=True) == "SMW9"
    assert coding.complete("ABCD5Y", ["ZZ001"], sid=True) == "ABCD5Y"
