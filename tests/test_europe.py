"""The eAIP of European states, on invented pages."""

import pytest
from shapely import Polygon

from aiploader.countries.europe import eaips, ireland
from aiploader.formats import arcs, eaip, eaiprows, freetext

SQUARE = (
    "500000N 0100000E - 500000N 0110000E - 510000N 0110000E - 500000N 0100000E"
)


def row(*cells: str) -> str:
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def table(*rows: str) -> list[eaiprows.Row]:
    page = f'<meta charset="utf-8"><table>{"".join(rows)}</table>'
    return eaiprows.table_rows(page.encode())


def test_nested_table_read_once() -> None:
    nested = f"<table>{row('ESR1 ALFA')}{row(SQUARE)}</table>"
    rows = table(row(nested, "FL 100<br>GND", "By day"))
    assert rows == [[["ESR1 ALFA", SQUARE], ["FL 100", "GND"], ["By day"]]]


def test_deleted_rows_skipped() -> None:
    rows = table('<tr class="AmdtDeleted"><td>OLD</td></tr>', row("NEW"))
    assert rows == [[["NEW"]]]


def test_routes() -> None:
    found, problems = eaiprows.routes(
        table(
            row("L999 (RNAV 5)"),
            row("▲", "ABCDE<br>(FIR BDRY)", "500000N 0100000E"),
            row("", "100°", "FL 660"),
            row("△", "ALFA VOR/DME (ALF)", "510000N 0110000E"),
            row("M999"),
            row("▲", "ABCDE", "500000N 0100000E"),
            row("▲", "ABCDE FGHIJ", "510000N 0110000E"),
            row("▲", "KLMNO", "520000N 0110000E"),
        )
    )
    (route,) = found
    assert route["designator"] == "L999"
    assert route["navigation"] == "RNAV5"
    assert [p["name"] for p in route["points"]] == ["ABCDE", "ALF"]
    assert route["points"][0]["fir_boundary"]
    assert route["points"][1]["kind"] == "VOR/DME"
    # a route with a point not understood is left out
    assert len(problems) == 1
    assert problems[0].startswith("M999")


def test_name_in_the_row_before() -> None:
    (route,), _ = eaiprows.routes(
        table(
            row("L999"),
            row("ABCDE"),
            row("500000N 0100000E"),
            row("FGHIJ"),
            row("510000N 0110000E"),
        )
    )
    assert [p["name"] for p in route["points"]] == ["ABCDE", "FGHIJ"]


def test_airspace_in_one_cell() -> None:
    cell = f"TMA ALFA<br>{SQUARE}<br>FL 125 / 1000 ft AGL<br>Class C"
    (found,), problems = eaiprows.airspaces(table(row(cell)))
    assert (found["id"], problems) == ("TMA ALFA", [])
    (volume,) = found["volumes"]
    assert volume["class"] == "C"
    assert volume["upper"]["text"] == "FL 125"
    assert volume["lower"]["text"] == "1000ft ASFC"


def test_airspace_in_successive_rows() -> None:
    (found,), problems = eaiprows.airspaces(
        table(
            row("ALFA TMA"), row(SQUARE), row("FL 195 / 3000 M (9900 FT) AMSL")
        )
    )
    assert (found["id"], problems) == ("TMA ALFA", [])
    assert found["volumes"][0]["lower"]["text"] == "3000m AMSL"


def test_arc_around_a_point() -> None:
    lateral = (
        "500000N 0100000E<br>circular arc CCW 5,5 NM around 500000N 0101000E"
        " to<br>500000N 0102000E<br>510000N 0110000E<br>500000N 0100000E"
    )
    cell = f"ALFA CTA<br>{lateral}<br>Vertical limits and class of airspace:"
    (found,), problems = eaiprows.airspaces(
        table(row(f"{cell}<br>FL 660 / 8 000 ft AMSL<br>Class of airspace:C"))
    )
    assert problems == []
    (volume,) = found["volumes"]
    assert volume["lower"]["value"] == 8000
    arc = volume["boundary"][1]
    assert (arc["kind"], arc["direction"]) == ("arc", "counterclockwise")
    assert (arc["radius"], arc["unit"]) == (5.5, "NM")


def test_navaids() -> None:
    coordinates = "500000N<br>0100000E"
    one, two = eaiprows.navaids(
        table(
            row("ALFA<br>(07°E/MAY 26)", "DVOR/DME", "ALF", "110 MHz")[:-5]
            + f"<td>{coordinates}</td></tr>",
            row("BRAVO<br>DME", "BRV", "CH 23 Y", "H24", coordinates),
        )
    )
    assert (one["name"], one["kind"], one["declination"]) == (
        "ALF",
        "VOR/DME",
        7,
    )
    assert (two["name"], two["kind"], two["description"]) == (
        "BRV",
        "DME",
        "BRAVO DME",
    )
    assert "declination" not in two


def test_parts_and_slices() -> None:
    limits = "FL095<br>5500 ft AMSL<br>[D]<br>FL135<br>FL095<br>[C]"
    found, problems = eaiprows.airspaces(
        table(
            row(f"SECTOR A<br>{SQUARE}", "FL095<br>2000 ft AMSL<br>[D]", "x"),
            row("TMA ALFA", "", "remark"),
            row(f"SECTOR A<br>{SQUARE}", "FL095<br>2000 ft AMSL<br>[D]", "x"),
            row("TMA BRAVO", "", "remark"),
            row(f"UTMA SECTOR A<br>{SQUARE}", limits, "x"),
        )
    )
    parts = {
        a["id"]: [(v["part"], v["class"]) for v in a["volumes"]] for a in found
    }
    assert parts == {
        "TMA ALFA": [("A", "D")],
        "TMA BRAVO": [("UPPER A", "D"), ("UPPER A", "C")],
    }
    # the first one has no TMA
    assert problems == ["SECTOR A: a part of an airspace not named"]


def test_areas_with_the_same_name() -> None:
    other = SQUARE.replace("0100000E", "0103000E")
    found, _ = eaiprows.airspaces(
        table(
            row(f"XXR1 FAUNA<br>{SQUARE}", "FL 100<br>GND", "a"),
            row(f"XXR2 FAUNA<br>{other}", "FL 100<br>GND", "b"),
        ),
        restricted=True,
    )
    assert [a["id"] for a in found] == ["R XXR1", "R XXR2"]


@pytest.mark.parametrize(
    ("cell", "limits", "problem"),
    [
        (f"ALFA TMA<br>{SQUARE} except BRAVO CTR", "FL 95 / GND", "excludes"),
        (f"ALFA TMA<br>{SQUARE}", "By NOTAM", "no vertical limits"),
        (SQUARE, "FL 95 / GND", "no name"),
        (
            f"ALFA TMA<br>500000N 0090000E along 500000N to {SQUARE}",
            "FL 95 / GND",
            "along a parallel",
        ),
    ],
)
def test_left_out(cell: str, limits: str, problem: str) -> None:
    found, problems = eaiprows.airspaces(table(row(cell, limits)))
    assert found == []
    assert len(problems) == 1
    assert problem in problems[0]


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("ALFA (5ºE/ 2022)", 5),
        ("ALFA (8° W 2025)", -8),
        ("ALFA (07°E/MAY 26)", 7),
        ("ALFA (10° E) (DECL 9°E)", 9),
        ("MAG: 5°E (2023) (VOR: 4°E)", 4),
        ("ALFA", None),
    ],
)
def test_declination(name: str, expected: None | float) -> None:
    assert eaip.declination(name) == expected


INDEX = rb"""
<a href="2026-11-26-AIRAC/html/index-en-GB.html">x</a>
<a href="AMDT 1-26_2026_12_24\index-v2.html">x</a>
<a href="AMDT 2-26_2027_01_21\index.html">x</a>"""


def test_editions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(eaip, "request", lambda url: INDEX)
    (one,) = eaips.eurocontrol("https://example.org/aip/", "XX-menu.html")
    assert one["effective_date"] == "2026-11-26"
    assert one["airac"]
    assert one["menu"] == (
        "https://example.org/aip/2026-11-26-AIRAC/html/eAIP/XX-menu.html"
    )
    v2, v1 = eaips.ids("https://example.org/aip/index.html")
    assert (v2["edition"], v2["effective_date"]) == ("AMDT 1-26", "2026-12-24")
    assert v2["menu"].endswith("_2026_12_24/v2/js/datasource.js")
    assert v1["menu"].endswith("_2027_01_21/eAIP/menu.html")
    state = eaips.State("X", lambda: [v1, v2])
    assert state.in_effect("2026-12-26") == v2
    with pytest.raises(ValueError, match="no edition"):
        state.in_effect("2020-01-01")


def test_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    menu = b"""{"href": "XX-ENR 4.1-en-GB.html"}, "XX-ENR 4.10-en-GB.html",
    'ENR 4.1.2-en-GB.html#a'"""
    monkeypatch.setattr(eaip, "request", lambda url: menu)
    assert eaips.pages("https://example.org/a/eAIP/menu.html", "ENR 4.1") == [
        "https://example.org/a/eAIP/XX-ENR 4.1-en-GB.html",
        "https://example.org/a/eAIP/ENR 4.1.2-en-GB.html",
    ]


CENTRE = "500000N 0100000E"
NORTH, EAST = "501000N 0100000E", "500000N 0101534E"
SOUTH, WEST = "495000N 0100000E", "500000N 0094426E"


@pytest.mark.parametrize(
    ("text", "ways"),
    [
        # without direction: the shorter one
        (f"{NORTH}, arc 10NM radius centre {CENTRE}, {EAST}", ["clockwise"]),
        (
            f"{EAST}, - arc 10NM radius of {CENTRE}, - {NORTH}",
            ["counterclockwise"],
        ),
        # the direction published, before or after "arc", even if longer
        (
            f"{NORTH}, arc anti-clockwise 10NM radius centre {CENTRE}, {EAST}",
            ["counterclockwise"],
        ),
        (
            (
                f"{NORTH} then a counter-clockwise arc 010NM radius centred on "
                f"{CENTRE} - {EAST}"
            ),
            ["counterclockwise"],
        ),
    ],
)
def test_arc_direction(text: str, ways: list[str]) -> None:
    start = text[:16]
    result, problem = arcs.directed(f"{text}, {CENTRE}, {start}", None)
    assert problem is None and result is not None
    boundary, problems = freetext.lateral(result)
    assert problems == []
    found = [e["direction"] for e in boundary if e["kind"] == "arc"]
    assert found == ways


def test_longer_arc_inside_the_fir() -> None:
    # three quarters of a circle, cut by the corner of the FIR: the shorter
    # arc would be in the quarter out of it
    fir = Polygon([(9, 49), (11, 49), (11, 50), (10, 50), (10, 51), (9, 51)])
    text = f"{NORTH}, arc 10NM radius centre {CENTRE}, {EAST}, {CENTRE}"
    result, _ = arcs.directed(text, fir)
    assert result is not None and " counterclockwise arc" in result


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (f"{NORTH}, arc 5NM radius centre {CENTRE}, {EAST}", "not on the 5"),
        (f"{NORTH}, circle 10NM radius centre {CENTRE}, {EAST}", "a circle"),
        (f"arc 10NM radius centre {CENTRE}, {EAST}", "without its two ends"),
    ],
)
def test_arc_not_understood(text: str, problem: str) -> None:
    result, found = arcs.directed(text, None)
    assert result is None and found is not None and problem in found


def test_ireland() -> None:
    links = [
        "https://example.org/AIRAC/26-07-09-AIRAC/html/index.html",
        "https://example.org/AIRAC/2026-11-26-AIRAC/html/index.html",
        "https://example.org/aip.html",
    ]
    old, new = ireland.editions(links)
    assert old["effective_date"] == "2026-07-09"
    assert new["edition"] == "2026-11-26-AIRAC"
    assert new["menu"].endswith("AIRAC/html/eAIP/EI-menu-en-IE.html")

    service = ("ATS", "Control", "120.000", "Class G at night")
    page = "".join(
        (
            row("Alfa UIR/UTA", *service),
            row(SQUARE.replace(" - ", ", ")),
            row("FL245/ FL 660 - Class C"),
            row("FL660/ UNL - Class G"),
            row("Alfa CTA (Bravo)", *service),
            row("Circle10NM radius centre 500000N 0100000E."),
            row("5000ft/FL075 – Class C"),
        )
    )
    found, problems = ireland.airspaces(
        f"<table>{page}</table>".encode(), [], False
    )
    assert problems == []
    cta, uir = sorted(found, key=lambda x: x["type"])
    assert (uir["type"], [v["class"] for v in uir["volumes"]]) == (
        "UIR",
        ["C", "G"],
    )
    (volume,) = cta["volumes"]
    assert (cta["name"], volume["part"]) == ("ALFA", "(BRAVO)")
    assert volume["remarks"] == "Class G at night"

    part = "EIR99 - Designated for charting reference as"
    page = row(
        f"{part} B.<br>Area contained by {SQUARE}", "FL240 / 1000ft", "By day"
    ) + row(f"{part} C.<br>Area contained by {SQUARE}", "FL240 / 2000ft")
    (area,), problems = ireland.airspaces(
        f"<table>{page}</table>".encode(), [], True
    )
    assert (area["designator"], problems) == ("EIR99", [])
    assert [v["part"] for v in area["volumes"]] == ["B", "C"]
    # the remarks of the first part are those of the whole area
    assert all("By day" in v["remarks"] for v in area["volumes"])
