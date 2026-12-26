"""The tables of AIPs in PDF, on small tables with invented names."""

from aiploader.countries.europe import pdfs
from aiploader.formats import pdftables
from aiploader.formats.pdftables import Word


def page(text: str, margin: float = 30, number: int = 1) -> list[Word]:
    """The words of a page: 5 points per character, 10 per line."""
    result = []
    for i, line in enumerate(text.splitlines()):
        column = 0
        for part in line.split(" "):
            if part:
                result.append(
                    Word(number, margin + 5 * column, 100.0 + 10 * i, part)
                )
            column += len(part) + 1
    return result


def test_records_over_pages() -> None:
    # the margin of the second page is not the one of the first
    words = page("NAME1     a\n          b") + page(
        "x         c\nNAME2     d", 70, 2
    )
    columns = [pdftables.lines(words, -1, 45), pdftables.lines(words, 45, 90)]
    found = pdftables.records(columns, lambda x: x.text.startswith("NAME"))
    assert found == [[["NAME1", "x"], ["a", "b", "c"]], [["NAME2"], ["d"]]]
    assert pdftables.records(columns, lambda x: False) == []


def test_routes() -> None:
    words = page("""L999
ABCDE (FIR BDRY)
47 23 20.33N 010 43 00.61E
(RNAV 5)
TESTA VOR/
DME (TST)
465642N 0110031E""")
    (route,), problems = pdfs.routes(words, 200)
    assert problems == []
    assert route["designator"] == "L999"
    assert route["navigation"] == "RNAV5"
    assert [(p["name"], p["kind"]) for p in route["points"]] == [
        ("ABCDE", "waypoint"),
        ("TST", "VOR/DME"),
    ]
    assert route["points"][0]["fir_boundary"]


def test_misprint() -> None:
    def point(name: str, latitude: float) -> dict:
        return {
            "name": name,
            "kind": "waypoint",
            "latitude": latitude,
            "longitude": 5.0,
        }

    published = [point("ABCDE", 50.0), point("FGHIJ", 51.0)]
    good = {"designator": "L1", "points": published}
    wrong = {"designator": "L2", "points": [point("ABCDE", 52.0)]}
    kept, problems = pdfs._checked([good, wrong], published)
    assert kept == [good]
    assert problems == ["L2: ABCDE not at the position of ENR 4.4"]


def test_points() -> None:
    # on a line, or the name between the latitude and the longitude
    words = page("""ABCDE 470001N 0271959E T223
  405604N
FGHIJ
  0214142E""")
    assert [
        (p["name"], round(p["latitude"], 3)) for p in pdfs.points(words)
    ] == [
        ("ABCDE", 47.0),
        ("FGHIJ", 40.934),
    ]


def test_navaids() -> None:
    words = page("""TESTVILLE TST 116.700 MHZ H24 570613N
VOR (4 E 2022) 0095944E
(4°E 2022)

OTHER OTH CH 42X H24 48 25 54.41N
DME 014 07 47.39E""")
    (vor, dme), problems = pdfs.navaids(words)
    assert problems == []
    assert (vor["name"], vor["kind"]) == ("TST", "VOR")
    assert (vor["frequency"], vor["declination"]) == ("116.700 MHZ", 4.0)
    assert vor["description"] == "TESTVILLE VOR"
    assert (dme["name"], dme["kind"], dme["frequency"]) == (
        "OTH",
        "DME",
        "CH 42X",
    )
    assert "declination" not in dme


SQUARE = (
    "470000N 0150000E - 470000N 0160000E - 460000N 0160000E - 470000N 0150000E"
)


def test_austria_slices() -> None:
    words = page(f"""TMA TEST 2
{SQUARE[:38]}
{SQUARE[38:]}
FL245 / 1000 FT AGL
[C]: FL245 / FL195
[E]: FL195 / 1000 FT AGL""")
    # narrower than a real page: two pairs of coordinates per line
    words = [Word(w.page, 30 + (w.x - 30) / 2, w.y, w.text) for w in words]
    rows, problems = pdfs._austria_airspaces(words)
    assert problems == []
    assert [row[0][0] for row in rows] == ["TEST TMA 2"] * 2
    assert [row[0][2:] for row in rows] == [
        ["FL245 / FL195", "Class C"],
        ["FL195 / 1000 FT AGL", "Class E"],
    ]


def test_macedonia_swapped_letters() -> None:
    words = page("""5.1.1 Restricted area - LW R98
41 o 35’N 21 o 55,5’E
41 o 45’N 21 o 59’E
41 o 33’N 22 o 03’E
GND / 6000 m (20300 ft)
5.1.2 Restricted area - LW R99
42º01'45.46''N 021º20'32.91''E
41º57'46.71''E 021º20'38.33''N
GND / 4500 ft AMSL.""")
    rows, problems = pdfs._macedonia_areas(words)
    ((name, lateral, limits),) = (row[0] for row in rows)
    assert (name, limits) == ("LW R98", "GND / 6000 m")
    assert lateral.startswith("413500N 0215530E - 414500N 0215900E")
    assert problems == ["LW R99: coordinates without N and E in order"]
