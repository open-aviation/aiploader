import json
from pathlib import Path

from pitot.airac import airac_cycle

from aiploader.countries.asia.japan.parse import constraint, designator, parse
from aiploader.countries.asia.japan.swim import coded

PAGES = json.loads(
    (Path(__file__).parent / "data" / "rjtt-pages.json").read_text()
)


def test_designator() -> None:
    assert designator("VAMOS FOUR DEPARTURE") == "VAMOS4"
    assert designator("TIARA TWO A DEPARTURE") == "TIARA2A"
    assert designator("OSHIMA 1A ARRIVAL") == "OSHIMA1A"
    assert designator("OSHIMA L ARRIVAL") == "OSHIMAL"


def test_coded() -> None:
    def procedure(name: str) -> dict:
        return {"name": name, "designator": designator(name)}

    navaids = {"OSHIMA": "XAC", "NIIGATA": "GTC"}
    # named after a navaid: its identifier
    assert coded(procedure("OSHIMA 1A ARRIVAL"), navaids) == "XAC1A"
    assert coded(procedure("OSHIMA L ARRIVAL"), navaids) == "XACL"
    assert coded(procedure("NIIGATA ONE DEPARTURE"), navaids) == "GTC1"
    # five letters or less, not a navaid, not a number or a letter: none
    assert coded(procedure("VAMOS FOUR DEPARTURE"), navaids) == "VAMOS4"
    assert coded(procedure("KURUME FIVE DEPARTURE"), navaids) == "KURUME5"
    night = procedure("OSHIMA NIGHT ARRIVAL")
    assert coded(night, navaids) == "OSHIMA NIGHT ARRIVAL"


def test_constraint() -> None:
    # RJTT BEKLA3A: a word printed twice; RJFK SIMAZ EAST: digits apart
    assert constraint("++66000000") == "+6000"
    assert constraint("-23 0") == "-230"
    assert constraint("+FL150") == "+FL150"
    assert constraint("13000") == "13000"
    assert constraint("1100") == "1100"
    assert constraint(None) is None


def test_airac() -> None:
    # effective and publication dates of the AIP of Japan in March 2026
    assert airac_cycle("2026-02-19") == "2602"
    assert airac_cycle("2026-03-19") == "2603"


def test_sid() -> None:
    result = parse(PAGES, "RJTT")
    vamos = [p for p in result["procedures"] if p["designator"] == "VAMOS4"]
    rwy16r = next(p for p in vamos if p["runways"] == ["16R"])
    legs = [(leg["path"], leg["fix"]) for leg in rwy16r["legs"]]
    assert legs == [("VA", None), ("DF", "T6R11"), ("TF", "VAMOS")]
    va, _, tf = rwy16r["legs"]
    assert va["course"] == "158 (150.0)" and va["altitude"] == "+500"
    assert tf["distance"] == 14.5 and tf["altitude"] == "+9000"
    # a leg with a fly-over waypoint and a turn (RWY05)
    rwy05 = next(p for p in vamos if p["runways"] == ["05"])
    tt501, tt502 = rwy05["legs"][1:3]
    assert tt501["fix"] == "TT501" and tt501["fly_over"]
    assert tt502["turn"] == "R"


def test_star() -> None:
    result = parse(PAGES, "RJTT")
    oshima = next(
        p for p in result["procedures"] if p["designator"] == "OSHIMAL"
    )
    assert oshima["kind"] == "STAR"
    assert oshima["runways"] == ["16L", "16R"]
    assert oshima["page"] == "RJTT AD2.24-STAR-102"
    fixes = [leg["fix"] for leg in oshima["legs"]]
    assert fixes[:3] == ["XAC", "ANZAC", "SOLAR"] and fixes[-1] == "SANDY"
    solar = oshima["legs"][2]
    assert (solar["altitude"], solar["speed"]) == ("13000", "230")
    # values printed above the serial number
    shaft = oshima["legs"][8]
    assert shaft["course"] == "330 (322.4)" and shaft["altitude"] == "9000"


def test_waypoints() -> None:
    result = parse(PAGES, "RJTT")
    lat, lon = result["waypoints"]["BASSA"]  # 352108.8N / 1394542.2E
    assert abs(lat - (35 + 21 / 60 + 8.8 / 3600)) < 1e-6
    assert abs(lon - (139 + 45 / 60 + 42.2 / 3600)) < 1e-6


CASES = json.loads(
    (Path(__file__).parent / "data" / "japan-cases.json").read_text()
)


def test_transition() -> None:
    # RORT: GAHRA THREE DEPARTURE, RWY18, RWY36, then MIYAKO TRANSITION
    procedures = parse(CASES["RORT"], "RORT")["procedures"]
    assert [(p["runways"], p["transition"]) for p in procedures] == [
        (["18"], None),
        (["36"], None),
        ([], "MIYAKO"),
    ]
    assert [leg["fix"] for leg in procedures[2]["legs"]] == ["GAHRA", "MJC"]


def test_glued_header() -> None:
    # RJBB: "Magnetic" printed with glyphs and glued to "Distance"
    procedures = parse(CASES["RJBB"], "RJBB")["procedures"]
    upral = next(p for p in procedures if p["transition"] == "UPRAL")
    leg = upral["legs"][1]
    assert leg["fix"] == "UPRAL"
    assert leg["distance"] == 18.4 and leg["turn"] is None
    assert leg["magnetic_variation"] == "-8.1"


def test_note_ends_table() -> None:
    # RJAA: "RWY16R *MUST be used for database coding." after a table
    procedures = parse(CASES["RJAA"], "RJAA")["procedures"]
    assert all(
        leg["fix"] is None or leg["fix"].isalnum()
        for p in procedures
        for leg in p["legs"]
    )


def test_chart_labels_and_navaids() -> None:
    waypoints = parse(CASES["RJCC"], "RJCC")["waypoints"]
    # a label of a chart: C9R53 / 425351.4N / 1415251.2E
    lat, lon = waypoints["C9R53"]
    assert abs(lat - (42 + 53 / 60 + 51.4 / 3600)) < 1e-6
    assert abs(lon - (141 + 52 / 60 + 51.2 / 3600)) < 1e-6
    # a radio navigation aid: VOR CHE 116.9MHz H24 424159.65N/ 1414110.20E
    lat, lon = waypoints["CHE"]
    assert abs(lat - (42 + 41 / 60 + 59.65 / 3600)) < 1e-6


def names(case: str) -> list[tuple[str, str, str]]:
    return [
        (p["page"].split("-", 1)[1], p["name"], p["legs"][0]["fix"] or "")
        for p in parse(CASES[case], case[:4])["procedures"]
    ]


def test_star_page_without_name_alone() -> None:
    # RJGG: the STAR tables follow the last SID page with no name alone on
    # a line: CARDS SOUTH ARRIVAL / CHESS SOUTH ARRIVAL, not the name of the
    # last SID (TOYOTA THREE DEPARTURE)
    assert names("RJGG") == [
        ("STAR-4", "CARDS SOUTH ARRIVAL", "CARDS"),
        ("STAR-4", "CHESS SOUTH ARRIVAL", "CHESS"),
    ]


def test_name_on_the_page_first() -> None:
    # RJFK: SIMAZ EAST, NORTH and SOUTH ARRIVAL, each on its own page
    assert [name for _, name, _ in names("RJFK")] == [
        "SIMAZ EAST ARRIVAL",
        "SIMAZ NORTH ARRIVAL",
        "SIMAZ SOUTH ARRIVAL",
    ]


def test_only_name_on_the_page() -> None:
    # RJTT: OSHIMA NIGHT ARRIVAL, from XAC (the navaid of OSHIMA)
    assert names("RJTT-NIGHT") == [("STAR-152", "OSHIMA NIGHT ARRIVAL", "XAC")]


def test_table_continued_on_the_next_page() -> None:
    # RJAA: TETRA EIGHT DEPARTURE, RWY16 on SID-13 and RWY34 on SID-14
    assert {(page, name) for page, name, _ in names("RJAA-CONTINUED")} == {
        ("SID-13", "TETRA EIGHT DEPARTURE"),
        ("SID-14", "TETRA EIGHT DEPARTURE"),
    }
