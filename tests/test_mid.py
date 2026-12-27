"""The eAIP of Bahrain, Oman and the United Arab Emirates, on invented
pages."""

import pytest

from aiploader import cli, dataset
from aiploader.countries.mid import eaips
from aiploader.formats import eaip, eaiprows

SQUARE = (
    "200000N 0500000E<br>200000N 0510000E<br>210000N 0510000E<br>"
    "200000N 0500000E"
)
#: the same with the hemisphere first, cut by the end of the lines
FIRST = (
    "N200000 E0500000 – N200000<br>E0510000 – N210000 - E0510000 –<br>"
    "N200000 E0500000"
)
STATION = {
    "name": "ALF",
    "kind": "VOR/DME",
    "latitude": 20.5,
    "longitude": 50.5,
    "declination": 2.0,
}


def row(*cells: str) -> str:
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def page(*rows: str) -> bytes:
    # without its encoding, as the pages of Oman
    return f"<html><table><tbody>{''.join(rows)}</tbody></table>".encode()


def read(*rows: str, restricted: bool = False) -> tuple:
    return eaips.airspaces(page(*rows), [STATION], restricted)


def test_registered() -> None:
    for country in ("bahrain", "emirates", "oman"):
        assert country in cli.EAIP
        assert dataset.region(country) == "mid"


def test_editions_emirates() -> None:
    link = '<a href="AIRACs/2026-P{0}/html/index-en-GB.html">x</a>'
    content = page(
        row(link.format("01"), "x", "26 NOV 2026", "AIRAC AMDT 12/2026"),
        row(link.format("02"), "x", "10 DEC 2026", "SUP 40/2026"),
    )
    (one,) = eaips.emirates(content, "https://example.org/a/UAE.html")
    assert (one["effective_date"], one["airac"]) == ("2026-11-26", True)
    assert one["menu"] == (
        "https://example.org/a/AIRACs/2026-P01/html/eAIP/menu-en-GB.html"
    )


def test_editions_oman() -> None:
    script = """{effDate: "2026-11-26T00:00:00", link: "final/a/index.html",
    desc: "AIRAC AIP AMDT 4-26"}, {effDate: "2024-05-09T00:00:00",
    link: "final/b/index.html", desc: "Non-AIRAC AMDT 1-24"}"""
    one, two = eaips.oman(script, "https://example.org/history.html")
    assert (one["effective_date"], one["airac"]) == ("2026-11-26", True)
    assert one["index"] == "https://example.org/final/a/index.html"
    assert (two["effective_date"], two["airac"]) == ("2024-05-09", False)


def test_page_without_encoding() -> None:
    assert eaiprows.table_rows(page(row("1.0°E ↓"))) == [[["1.0°E ↓"]]]
    latin = "<table><tr><td>1.0°E</td></tr></table>".encode("latin-1")
    assert eaiprows.table_rows(latin) == [[["1.0°E"]]]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("ALFA DVOR/DME 1.5°E", 1.5), ("ALFA VOR 2.0°W", -2), ("ALFA VOR", None)],
)
def test_declination_without_brackets(
    name: str, expected: None | float
) -> None:
    content = page(
        row(name, "ALF", "110 MHz", "H24", "200000N 0500000E", "1", "")
    )
    (navaid,) = eaip.parse_points(content, True)
    assert navaid.get("declination") == expected


def test_names_of_points() -> None:
    content = page(
        *(
            row(n, "200000N 0500000E", "", "")
            for n in ("ABCDE", "AB123", "N1", "E")
        )
    )
    names = [p["name"] for p in eaip.parse_points(content, False, eaips.NAMES)]
    assert names == ["ABCDE", "AB123"]
    assert [p["name"] for p in eaip.parse_points(content, False)] == ["ABCDE"]


def test_layers() -> None:
    limits = (
        "FL 155 / 1,500 FT AMSL* Class : C<br>1,500 FT AMSL / GND<br>"
        "1,000 FT AMSL / GND for that part which lies within BRAVO<br>"
        "Class: G"
    )
    (found,), problems = read(
        row(
            f"ALFA CONTROL AREA (I) WEST<br>{SQUARE}<br>{limits}",
            "ALFA APPROACH",
            "See notes",
        ),
        row("Notes<br>* Lower limit 2,500 FT AMSL within DELTA", "x"),
    )
    assert problems == []
    assert (found["type"], found["name"]) == ("CTA", "ALFA")
    c, g = found["volumes"]
    assert (c["part"], c["class"], g["class"]) == ("(I) WEST", "C", "G")
    assert (c["lower"]["value"], c["upper"]["value"]) == (1500, 155)
    assert (g["lower"]["value"], g["upper"]["value"]) == (0, 1500)
    for note in ("lies within BRAVO", "within DELTA", "See notes"):
        assert note in c["remarks"]


def test_a_row_of_one_cell() -> None:
    (found,), problems = read(
        row(f"ALFA CTA<br>{SQUARE}<br>FL 100 / 2,000 FT AMSL<br>Class : C")
    )
    assert (problems, len(found["volumes"])) == ([], 1)


def test_hemisphere_first() -> None:
    limits = (
        "Upper limit: UNL<br>Lower limit: FL150<br>Class: A<br>Upper<br>"
        "limit: FL150<br>Lower limit: 7500 FT AMSL<br>Class: C"
    )
    (found,), problems = read(
        row(
            "ALFA UPPER CONTROL AREA (UTA)<br>ALFA UTA (B)<br>"
            f"{FIRST}<br>excluding Alfa TMA<br>{limits}",
            "ACC",
            "",
        )
    )
    assert problems == []
    assert (found["type"], found["name"]) == ("UTA", "ALFA")
    a, c = found["volumes"]
    assert (a["class"], a["upper"]["reference"]) == ("A", "UNL")
    assert (c["class"], c["lower"]["value"]) == ("C", 7500)
    assert len(a["polygon"]) == 4
    assert "excluding Alfa TMA" in a["remarks"]


def test_limits_in_the_remarks() -> None:
    found, problems = read(
        *(
            row(f"{name} SECTOR<br>{SQUARE}", "ACC", "", "", remark)
            for name, remark in (
                ("HIGH", "(Above FL295 to FL345)"),
                ("LOW", "(FL295 and Below)"),
                ("TOP", "(Above FL345)"),
            )
        )
    )
    assert problems == []
    limits = {
        a["name"]: (
            a["volumes"][0]["lower"]["text"],
            a["volumes"][0]["upper"]["text"],
        )
        for a in found
    }
    assert limits == {
        "HIGH": ("FL 295", "FL 345"),
        "LOW": ("SFC", "FL 295"),
        "TOP": ("FL 345", "UNL"),
    }


def test_between_two_radials() -> None:
    (found,), problems = read(
        row(
            "ALFA TMA B<br>Sector bounded by arcs of circle, between 10 NM "
            "and 50 NM radius, centered on Alfa DVOR/DME at N203000.00 "
            "E0503000.00 between radials 290° and 072°.<br>"
            "Upper limit: FL150<br>Lower limit: 2000 FT AMSL<br>Class: C",
            "APP",
            "",
        )
    )
    assert problems == []
    (volume,) = found["volumes"]
    (sector,) = volume["boundary"]
    assert (sector["navaid"], sector["declination"]) == ("ALF", 2.0)
    assert (sector["inner"], sector["outer"]) == (10, 50)
    assert sector["radials"] == [290, 72]
    assert (volume["part"], volume["class"]) == ("B", "C")
    assert volume["polygon"]


def test_two_closed_pieces() -> None:
    other = SQUARE.replace("N 05", "N 06")
    (found,), problems = read(
        row(
            f"ALFA CTA<br>{SQUARE}<br>And<br>{other}<br>"
            "Upper limit: FL 460<br>Lower limit: FL 150",
            "ACC",
            "",
        )
    )
    assert problems == []
    assert len(found["volumes"]) == 2


@pytest.mark.parametrize("known", [True, False])
def test_uir_as_the_fir(known: bool) -> None:
    fir = SQUARE if known else f"{SQUARE}. And 250000N 0500000E"
    limits = "Upper limit: UNL<br>Lower limit: FL 250"
    found, problems = read(
        row(f"ALFA CTA<br>{SQUARE}<br>{limits}", "ACC", ""),
        row(f"ALFA FIR<br>{fir}<br>{limits}", "ACC", ""),
        row(
            "ALFA UIR<br>THE BOUNDARY OF THE UIR IS THE SAME AS THAT OF THE "
            f"FIR<br>{limits}",
            "ACC",
            "",
        ),
    )
    types = {a["type"] for a in found}
    if known:
        assert (types, problems) == ({"CTA", "FIR", "UIR"}, [])
    else:  # not the limits of another airspace of the same name
        assert types == {"CTA"}
        assert "ALFA UIR: ALFA FIR left out" in problems


def test_areas() -> None:
    found, problems = read(
        row("PROHIBITED AREAS"),
        row(
            "XX P1<br>BRAVO.<br>Circle radius 2NM centred at N2030<br>E05030",
            "2000 FT AGL<br>/ SFC",
            "Permanent",
        ),
        row(
            "XXR2 CHARLIE<br>A circle, 5 NM radius, centred at "
            "203000.00N 0503000.00E",
            "1500 FT<br>GND",
            "",
        ),
        restricted=True,
    )
    assert problems == []
    assert {
        (
            a["type"],
            a["name"],
            a["designator"],
            a["volumes"][0]["lower"]["text"],
        )
        for a in found
    } == {("P", "BRAVO", "XX P1", "SFC"), ("R", "CHARLIE", "XXR2", "SFC")}


@pytest.mark.parametrize(
    ("lateral", "problem"),
    [
        ("Area encloses the territorial waters", "no coordinates"),
        (
            "Arc of a circle radius 2 NM centred at N203000 E0503000 "
            + "from 090° (True) clockwise to 270° (True)",
            "not understood",
        ),
        (
            "Area bounded by an ARC centre: N200000 E0500000 - (N203000 "
            + "E0503000 ARC CENTRE) - N210000 E0510000",
            "not understood",
        ),
    ],
)
def test_left_out(lateral: str, problem: str) -> None:
    found, (issue,) = read(
        row(f"XX R3<br>{lateral}", "2000 FT<br>/ SFC", ""), restricted=True
    )
    assert found == []
    assert problem in issue


def test_identifier_before_the_kind() -> None:
    label = eaiprows._label
    assert label("ALF DVOR/DME") == label("ALFA DVOR/DME ALF")
    assert label("ALFA DVOR/DME") is None
