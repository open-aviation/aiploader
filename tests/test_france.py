import zipfile
from pathlib import Path

from pitot.geodesy import distance

from aiploader.countries.europe import france
from aiploader.dataset import Edition, at, read
from aiploader.formats import aixm45
from aiploader.formats.airspace import polygon

# an excerpt of the AIXM 4.5 data set of the export of the SIA of 26
# November 2026 (TMA TOULOUSE 1.1 and 1.2, LFBOAE1, R 45 N3 along a part of
# FRANCE_LUXEMBOURG, TMA BIARRITZ 6 and 6.20, CTR BLAGNAC, an arc, a circle;
# LFBO, the VOR/DME TOU, the NDB TLF, the TACAN LDV, the VORTAC ELB, T258;
# the PJE 378, a single vertex)
AIXM = Path(__file__).parent / "data" / "france-aixm.xml"


def test_aixm_values() -> None:
    assert aixm45.coordinate("440650.00N") == round(44 + 6 / 60 + 50 / 3600, 7)
    assert aixm45.coordinate("0011814.00W") == round(
        -(1 + 18 / 60 + 14 / 3600), 7
    )
    assert aixm45.coordinate("47.46654728N") == 47.4665473
    assert aixm45.limit("STD", "065", "FL")["text"] == "FL 065"
    assert aixm45.limit("STD", "999", "FL") == {
        "text": "UNL",
        "reference": "UNL",
    }
    assert aixm45.limit("HEI", "0", "FT")["text"] == "SFC"
    assert aixm45.limit("HEI", "1500", "FT")["reference"] == "SFC"
    assert aixm45.limit("ALT", "2000", "FT")["text"] == "2000ft AMSL"


def test_export(tmp_path: Path) -> None:
    folder = tmp_path / "20261126"
    folder.mkdir()
    for version in ("v01", "v03"):
        path = folder / f"export_xml_bd_sia_2026-11-26-{version}.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.write(AIXM, "AIXM4.5_all_FR_OM_2026-11-26.xml")
    assert france.exports(tmp_path) == {"2026-11-26": path}  # the last one
    assert france.export_in_effect(tmp_path, "2026-12-01") == path
    assert france.export_in_effect(tmp_path, "2026-12-24") is None
    assert france.export_in_effect(tmp_path, "2026-11-25") is None

    edition = france.edition(path)
    assert edition.sources[0]["member"] == "AIXM4.5_all_FR_OM_2026-11-26.xml"
    assert edition.effective == "2026-11-26" and edition.airac == "2612"
    # the ids: the identifiers (mid) of the Ase, unique and stable
    ids = [a["id"] for a in edition.airspaces]
    assert len(set(ids)) == len(ids)
    airspaces = {f"{a['type']} {a['name']}": a for a in edition.airspaces}
    by_designator = {a["designator"]: a for a in edition.airspaces}
    tma = airspaces["TMA TOULOUSE"]
    assert tma["id"] == "1560649"
    assert tma["designator"] == "LFBO"
    assert [
        (v["part"], v["designator"], v["class"], v["lower"]["text"])
        for v in tma["volumes"]
    ] == [
        ("1.1", "LFBO1.1", "D", "2000ft AMSL"),
        ("1.2", "LFBO1.2", "D", "3000ft AMSL"),
    ]
    assert by_designator["LFBOAE1"]["type"] == "SECTOR"
    assert (
        airspaces["CTR BLAGNAC"]["volumes"][0]["upper"]["text"] == "2000ft AMSL"
    )

    # the border followed along its points, from the vertex before it to
    # the vertex after it
    (r45,) = airspaces["R 45 N3"]["volumes"]
    (border,) = [e for e in r45["boundary"] if e["kind"] == "border"]
    assert border["name"] == "FRANCE_LUXEMBOURG"
    assert len(border["path"]) == 11
    assert "approximate" not in r45
    assert len(r45["polygon"]) == 15 + 11
    assert r45["polygon"][0] == r45["polygon"][-1]

    # the same lateral limits: another layer, a volume of the same airspace
    six, twenty = airspaces["TMA BIARRITZ 6"]["volumes"]
    assert "TMA BIARRITZ 6.20" not in airspaces
    assert six["polygon"] == twenty["polygon"]
    assert (twenty["part"], twenty["designator"]) == (".20", "LFBZ6.20")
    assert (six["lower"]["text"], twenty["lower"]["text"]) == (
        "FL 065",
        "4500ft AMSL",
    )

    (circle,) = airspaces["AER 9880"]["volumes"]
    assert circle["boundary"][0]["kind"] == "circle"
    assert len(circle["polygon"]) == 73
    # a single vertex: a point, not a polygon
    (pje,) = airspaces["PJE 378"]["volumes"]
    assert "polygon" not in pje
    assert pje["point"] == [round(-(3 / 60 + 21 / 3600), 7), 44.5663889]
    assert pje["boundary"] == [
        {"kind": "point", "latitude": 44.5663889, "longitude": pje["point"][0]}
    ]
    assert pje["upper"]["text"] == "FL 135"
    (arc,) = airspaces["TMA SAINT-YAN 1.3"]["volumes"]
    assert [e["kind"] for e in arc["boundary"]].count("arc") == 1
    assert len(arc["polygon"]) > 30


def test_circle() -> None:
    center = {"latitude": 43.6, "longitude": 1.4}
    ring = polygon(
        [{"kind": "circle", "center": center, "radius": 5, "unit": "NM"}]
    )
    assert ring[0] == ring[-1] and len(ring) == 73
    for lon, lat in ring:
        assert abs(distance(43.6, 1.4, lat, lon) - 5 * 1852) < 1


def test_component_twice() -> None:
    # a component listed twice in an Adg (FPAE): one volume
    with AIXM.open("rb") as f:
        data = aixm45.read(f)
    (adg,) = [d for d in data["adg"] if d.get("AseUidComponent")]
    before = aixm45.airspaces(data, lambda a: a["type"])
    adg["AseUidComponent"] = adg["AseUidComponent"] * 2
    after = aixm45.airspaces(data, lambda a: a["type"])
    assert after == before


def test_missing(tmp_path: Path) -> None:
    message = france.missing(tmp_path, "2026-12-30")
    assert "AIRAC cycle 2613" in message
    assert france.SHOP in message
    assert str(tmp_path / "20261224") in message


def test_navigation() -> None:
    edition = Edition(country="france", effective="2026-11-26")
    aixm45.fill(edition, aixm45.read(AIXM))
    tables = edition.tables()
    assert tables["airports"] == [
        {
            "icao": "LFBO",
            "iata": "TLS",
            "name": "TOULOUSE BLAGNAC",
            "latitude": 43.6351278,
            "longitude": 1.3678556,
            "type": "AD",
        }
    ]
    points = {p["id"]: p for p in tables["points"]}
    assert points["TOU"] == {
        "id": "TOU",
        "ident": "TOU",
        "kind": "VOR/DME",  # the VOR and the DME referring to it
        "latitude": 43.6808333,
        "longitude": 1.3098,
        "name": "TOULOUSE",
        "frequency": "117.7 MHz",
        "channel": "124X",
    }
    assert points["ELB"]["kind"] == "VORTAC"
    assert points["LDV"]["kind"] == "TACAN"
    assert points["TLF"]["kind"] == "NDB"
    assert points["TLF"]["frequency"] == "332 kHz"
    assert points["RARAK"]["kind"] == "waypoint"
    assert points["RARAK"]["type"] == "ICAO"
    # three segments put end to end, with their vertical limits
    (route,) = tables["routes"]
    assert route["designator"] == "T258"
    assert route["navigation"] == "RNAV5"
    assert route["points"] == ["LACOU", "DEGUK", "RARAK", "USAKU"]
    assert len(route["segments"]) == 3
    assert route["segments"][0]["lower"]["text"] == "FL 115"
    assert route["segments"][0]["upper"]["text"] == "FL 195"
    # one way, from USAKU to LACOU (codeDir F from RARAK to DEGUK…)
    assert all(
        not segment["forward"] and segment["backward"]
        for segment in route["segments"]
    )


def test_archive(tmp_path: Path) -> None:
    path = tmp_path / "export_xml_bd_sia_2026-11-26-v03.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.write(AIXM, "AIXM4.5_all_FR_OM_2026-11-26.xml")
    edition = france.edition(path)
    content = read(edition.write(tmp_path))
    assert content["manifest"]["tables"] == {
        "points": 8,
        "airports": 1,
        "routes": 1,
        "airspaces": len(edition.airspaces),
    }
    ((_, _, tables),) = at(tmp_path, "2026-12-01")
    assert set(tables) == {"points", "airports", "routes", "airspaces"}
