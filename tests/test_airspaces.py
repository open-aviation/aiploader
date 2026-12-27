import io
import zipfile

import shapefile

from aiploader.countries.apac.japan import swim
from aiploader.countries.apac.japan.airspaces import airspaces as japan
from aiploader.formats import airspace, eaip, freetext, pdfairspaces


def test_limit() -> None:
    assert freetext.limit("FL 150")["text"] == "FL 150"
    assert freetext.limit("ALT 5 000 ft")["text"] == "5000ft AMSL"
    assert freetext.limit("1 000 ft AGL1)")["reference"] == "SFC"
    assert freetext.limit("1300 FT QFE")["text"] == "1300ft ASFC"
    assert freetext.limit("8000'")["text"] == "8000ft AMSL"
    assert freetext.limit("GND")["text"] == "SFC"
    assert freetext.limit("UNL") == {"text": "UNL", "reference": "UNL"}
    upper, lower = freetext.limits("FL 150 / 3000 FT ALT")
    assert (upper["text"], lower["text"]) == ("FL 150", "3000ft AMSL")
    # lower - upper, swapped
    upper, lower = freetext.limits("SFC - 4 000 ft AGL")
    assert (upper["text"], lower["text"]) == ("4000ft ASFC", "SFC")
    # without separator (Singapore), in feet without unit (Korea)
    assert freetext.limits("750 FTGND")[1]["text"] == "SFC"
    assert freetext.limits("2 500/GND", feet=True)[0]["text"] == "2500ft AMSL"
    assert freetext.limits("2 500/GND") is None


def test_lateral() -> None:
    (circle,), problems = freetext.lateral(
        "A circle radius 35 NM centered on 435220N 0510352E"
    )
    assert problems == [] and circle["kind"] == "circle"
    assert circle["center"] == {"latitude": 43.8722222, "longitude": 51.0644444}
    boundary, problems = freetext.lateral(
        "505530N 0574500E - 504530N 0580418E - 504842N 0583936E along border "
        "KAZAKHSTAN_RUSSIA - 505530N 0574500E"
    )
    assert [e["kind"] for e in boundary] == [
        *["point"] * 3,
        "border",
        "point",
    ]
    assert boundary[3]["name"] == "KAZAKHSTAN_RUSSIA"
    assert freetext.approximate(boundary)
    # an arc around a navaid named by its identifier
    boundary, problems = freetext.lateral(
        "162000N 1000000E then along the clockwise arc of 30 NM radius "
        "centred on PSL DVOR/DME to 170000N 1010000E - 150000N 1000000E"
    )
    assert problems == [
        (
            "arc not understood: then along the clockwise arc of "
            "30 NM radius centred on PSL DVOR/DME to"
        )
    ]
    boundary, problems = freetext.lateral(
        "162000N 1000000E then along the clockwise arc of 30 NM radius "
        "centred on PSL DVOR/DME to 170000N 1010000E - 150000N 1000000E",
        {"PSL": (16.7702778, 100.2913889)},
    )
    assert problems == [] and boundary[1]["kind"] == "arc"
    assert boundary[1]["direction"] == "clockwise"
    # an arc without direction is not guessed
    _, problems = freetext.lateral(
        "011300N 1033000E - 012203N 1030209E thence along an arc radius 50 "
        "DME SJ to 014529N 1031305E - 014225N 1031728E",
        {"SJ": (1.2, 103.8)},
    )
    assert problems
    # coordinates N423000.0 E0635000.0 (Uzbekistan), DDMM.mN (Thailand)
    text = freetext.hemisphere_first(
        "N423000.0 E0635000.0 - N411900.0 0560000.0", True
    )
    assert text == "423000.0N 0635000.0E - 411900.0N 0560000.0E"
    match = freetext.COORDINATES.search("1203.1N 10214.6E")
    assert freetext.coordinates(match) == (12.0516667, 102.2433333)


def test_simple() -> None:
    assert airspace.simple([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]])
    assert not airspace.simple([[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]])


# ENR 2.1 and ENR 5.1 of Kazakhstan (2026-11-26) and Korea (2026-12-10)
ENR = b"""<html><body><table><tbody>
<tr><td><p><strong>AKTAU TMA2</strong></p>
<p>A circle radius 35 NM centered on 435220N 0510352E, Excluding the CTR</p>
<p> </p><p>6000 FT ALT / 3000 FT ALT</p><p>Class of airspace: C</p></td>
<td><p>AKTAU TWR</p></td></tr>
<tr><td><p>UAAA FIR</p><p>ALMATY FIR</p>
<p>480000N 0714900E - 480759N 0741658E - 485000N 0761100E along border
KAZAKHSTAN_RUSSIA - 480000N 0714900E</p></td><td><p>ALMATY ACC</p></td></tr>
<tr><td><p>UNL / GND</p><p>Class of airspace:</p>
<p>Class C - BTN FL 510 and FL 120</p><p>Class G - 10000 FT and below</p></td>
</tr>
<tr><td><p>ALMATY CTA</p><p>Within the lateral limits of UAAA FIR</p>
<p>FL 510 / FL 120</p><p>Class of airspace: C</p></td></tr>
<tr><td><p>Seoul Terminal Control Area</p><p>T 01</p>
<p>372110N 1253253E - 373910N 1260953E - 371619N 1273952E - 372110N
1253253E</p><p>FL 185 / 1 000 ft AGL</p><p>Class B, D, E</p></td></tr>
<tr><td><p>T 02</p><p>375810N 1273952E - 380010N 1275452E - 371010N 1275452E
- 375810N 1273952E</p><p>FL 185 / FL 175</p><p>Class D</p></td></tr>
</tbody></table>
<table><tbody>
<tr><th>Upper limit/Lower limit (ft)</th></tr>
<tr><td><p>RK R35 MAESANRI</p><p>A circle radius 2 NM centered on 372138N
1271523E</p></td><td><p>2 500/GND</p></td><td><p>PARA DROP</p></td></tr>
<tr><td><p>RK R14 PYEONGDONG</p><p>350900N 1264200E - 350900N 1264400E -
350806N 1264056E - to the beginning</p></td><td><p>By NOTAM</p></td>
<td><p>Ground to ground firing</p></td></tr>
</tbody></table></body></html>"""


def test_eaip() -> None:
    found, problems = eaip.airspaces(eaip.table_rows(ENR), remarks=True)
    by_id = {a["id"]: a for a in found}
    assert set(by_id) == {
        "TMA AKTAU",
        "FIR UAAA",
        "CTA ALMATY",
        "TMA SEOUL",
        "R RK R35",
    }
    (tma,) = by_id["TMA AKTAU"]["volumes"]
    assert tma["part"] == "2" and tma["class"] == "C"
    assert (tma["lower"]["text"], tma["upper"]["text"]) == (
        "3000ft AMSL",
        "6000ft AMSL",
    )
    (fir,) = by_id["FIR UAAA"]["volumes"]
    assert by_id["FIR UAAA"]["name"] == "ALMATY"
    assert fir["approximate"] is True and "class" not in fir  # by levels
    # the lateral limits of the FIR
    assert by_id["CTA ALMATY"]["volumes"][0]["boundary"] == fir["boundary"]
    seoul = by_id["TMA SEOUL"]["volumes"]
    assert [(v["part"], v["class"]) for v in seoul] == [
        ("T 01", "B,D,E"),
        ("T 02", "D"),
    ]
    assert seoul[0]["lower"]["text"] == "1000ft ASFC"
    r35 = by_id["R RK R35"]
    assert r35["designator"] == "RK R35"  # as published
    assert r35["volumes"][0]["upper"]["text"] == "2500ft AMSL"
    assert r35["volumes"][0]["remarks"] == "PARA DROP"
    # not the limits of the remarks (Ground to ground)
    assert problems == ["R PYEONGDONG: no vertical limits"]


# ENR 5.1 of Turkmenistan (pdftotext -layout, 27 NOV 25), shortened
PDF = """
UTP1
Круг радиусом 2 км с центром 380206.01с 0582032.70в             3300FT                             H24
A circle radius of 2 KM centred on 380206.01N 0582032.70E        GND

UTR209
391654.98N 0552056.40E – 391523.99N 0552914.41E – 390044.97N 0552556.42E –   FL330       NOTAM
390044.96N 0551514.41E – 391654.98N 0552056.40E                               GND

UTD204
Эллипс. Координаты центра а 403400.32с 0611856.77в.          UNL          Падение частей ракет
Размеры осей 60х40 км. Азимут большой оси 197°.              GND         Rocket fragments dropping
Ellipse. Centre coordinates 403400.32N 0611856.77E.                               NOTAM
Dimensions of axes 60x40 KM. Azimuth of major axis 197°.
"""


def test_pdf() -> None:
    import re

    found, problems = pdfairspaces.airspaces(
        PDF, re.compile(r"^UT[PRD]\d+$"), 60, 85
    )
    by_id = {a["id"]: a for a in found}
    assert set(by_id) == {"P UTP1", "R UTR209"}
    (p1,) = by_id["P UTP1"]["volumes"]
    assert p1["boundary"][0]["kind"] == "circle"
    assert p1["boundary"][0]["radius"] == 2.0
    assert p1["upper"]["text"] == "3300ft AMSL"
    (r209,) = by_id["R UTR209"]["volumes"]
    assert r209["upper"]["text"] == "FL 330" and len(r209["boundary"]) == 5
    assert len(problems) == 1 and problems[0].startswith("UTD204")  # ellipse


def _shapefiles(tmp_path) -> zipfile.ZipFile:
    """Two layers of the SWIM zip of Japan, written with pyshp."""
    path = tmp_path / "shapefile_kml_20261126.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, fields, records in (
            (
                "Control_zone_and_Information_zone",
                ["NAME", "ALT_UPPER", "ALT_LOWER", "RMKS"],
                [("NARITA CTR", "3000FT", "", "")],
            ),
            (
                "Restricted_area_Airspace_restrictions",
                ["ID_NAME", "ALT_UPPER", "ALT_LOWER", "RMKS"],
                [("TOMARI", "-", "SFC", "")],
            ),
            (
                "ACC_Sector_below_FL335",
                ["NAME", "REMARKS", "CS", "FREQ"],
                [("N55(375-)", "Below FL375", "Kobe Control", "132.35MHz")],
            ),
            (
                "ACC_Sector_at_or_above_FL335",
                ["NAME", "REMARKS", "CS", "FREQ"],
                [("N55(375-)", "Below FL375", "Kobe Control", "132.35MHz")],
            ),
        ):
            shp, shx, dbf = io.BytesIO(), io.BytesIO(), io.BytesIO()
            with shapefile.Writer(shp=shp, shx=shx, dbf=dbf) as writer:
                for field in fields:
                    writer.field(field, "C")
                for record in records:
                    # clockwise: an outer ring
                    writer.poly(
                        [
                            [
                                [140, 35],
                                [140, 36],
                                [141, 36],
                                [141, 35],
                                [140, 35],
                            ]
                        ]
                    )
                    writer.record(*record)
            for suffix, data in ((".shp", shp), (".shx", shx), (".dbf", dbf)):
                archive.writestr(
                    f"20261126/Shapefile_20261126/{name}_EFF20261126{suffix}",
                    data.getvalue(),
                )
    return zipfile.ZipFile(path)


def test_japan(tmp_path) -> None:
    found, skipped = japan(_shapefiles(tmp_path), swim.layer)
    by_id = {a["id"]: a for a in found}
    assert set(by_id) == {"CTR NARITA", "SECTOR N55(375-)", "R TOMARI"}
    # no upper limit (over a nuclear facility): unlimited
    assert by_id["R TOMARI"]["volumes"][0]["upper"]["text"] == "UNL"
    (ctr,) = by_id["CTR NARITA"]["volumes"]
    assert (ctr["lower"]["text"], ctr["upper"]["text"]) == (
        "SFC",
        "3000ft AMSL",
    )
    # a sector across FL335: in both layers, within each
    sector = by_id["SECTOR N55(375-)"]["volumes"]
    assert [(v["lower"]["text"], v["upper"]["text"]) for v in sector] == [
        ("SFC", "FL 335"),
        ("FL 335", "FL 375"),
    ]
    assert skipped == {}


# ENR 2.1 and ENR 5.1 of Thailand (2026-11-26), shortened
THAILAND = b"""<html><body><table><tbody>
<tr><td><p>BURI RAM CONTROLLED AIRSPACES</p><p>A. BURI RAM CONTROL ZONE</p>
<p>The airspace within a circle of 10 NM radius centred on BRM DVOR/DME
(151422N1031532E) up to but not including</p><p>2000 ft AGL / GND</p>
<p>Class of airspace: C</p><p>B. BURI RAM TERMINAL CONTROL AREA</p>
<p>The airspace enclosed by the following boundaries beginning at a point</p>
<p>152840N 1033030E - 145000N 1033030E - 145000N 1024000E - 152840N
1033030E</p><p>11 000 ft MSL / 2000 ft AGL</p><p>Class of airspace: C</p></td>
<td><p>Group of Provincial Approach Air Traffic Control</p></td></tr>
</tbody></table><table><tbody>
<tr><td><p>VTD59 SURAT THANI</p><p>Area 1</p><p>Area bounded by lines joining
successively the following points:</p><p>1058.0N 09906.0E - 1030.0N 09930.0E
- 1000.0N 09900.0E - 1058.0N 09906.0E</p></td><td><p>UNL / GND</p></td>
<td><p>RTAF Flying Training</p></td></tr>
<tr><td><p>Area 2</p><p>Beginning at</p><p>0929.0N 09736.0E - 0836.0N
09812.0E - 0900.0N 09700.0E - 0929.0N 09736.0E</p></td>
<td><p>ALT</p><p>12 000 ft / GND</p></td></tr>
</tbody></table></body></html>"""


def test_thailand() -> None:
    found, problems = eaip.airspaces(eaip.table_rows(THAILAND))
    by_id = {a["id"]: a for a in found}
    assert set(by_id) == {"CTR BURI RAM", "TMA BURI RAM", "D VTD59"}
    (ctr,) = by_id["CTR BURI RAM"]["volumes"]
    assert ctr["boundary"][0]["kind"] == "circle"
    assert ctr["upper"]["text"] == "2000ft ASFC"
    (tma,) = by_id["TMA BURI RAM"]["volumes"]
    assert (tma["lower"]["text"], tma["upper"]["text"]) == (
        "2000ft ASFC",
        "11000ft AMSL",
    )
    d59 = by_id["D VTD59"]["volumes"]
    assert [v.get("part") for v in d59] == [None, "Area 2"]
    assert d59[1]["upper"]["text"] == "12000ft AMSL"
    assert problems == []


def test_components() -> None:
    def aer(mid: str, name: str, designator: str = "LFV8425MOD") -> dict:
        return {
            "id": mid,
            "type": "AER",
            "name": name,
            "designator": designator,
            "volumes": [{"mid": mid}],
        }

    found, merged = airspace.components(
        [
            aer("46895558", "8425-2"),
            aer("46895552", "8425-1"),
            aer("1000", "LORIENT", "LFRH") | {"type": "CTR"},
            aer("1001", "LORIENT", "LFRH") | {"type": "TMA"},
        ]
    )
    assert merged == 1
    (group,) = [a for a in found if a["type"] == "AER"]
    assert group["id"] == "46895552" and group["name"] == "8425"
    assert [v["part"] for v in group["volumes"]] == ["8425-1", "8425-2"]
    # different types sharing a designator stay apart
    assert len(found) == 3


def test_limits() -> None:
    from aiploader.formats import aixm45

    unl = {"text": "UNL", "reference": "UNL"}
    for value in ("FL 999", "UNLTD", "99 999 ft AMSL", "unlimited"):
        assert freetext.limit(value) == unl
    assert aixm45.limit("STD", "999", "FL") == unl
    assert aixm45.limit("ALT", "99999", "FT") == unl
    assert aixm45.limit("HEI", "0", "FT")["text"] == "SFC"
    assert freetext.limit("GND") == aixm45.limit("HEI", "0", "FT")


def test_merge() -> None:
    sfc, low, high = (freetext.limit(t) for t in ("SFC", "1000FT", "2000FT"))

    def piece(ring: list, upper: dict = low, **extra) -> dict:
        boundary = [
            {"kind": "point", "latitude": lat, "longitude": lon}
            for lon, lat in ring
        ]
        return {
            **extra,
            "lower": sfc,
            "upper": upper,
            "boundary": boundary,
            "polygon": airspace.polygon(boundary),
        }

    west = [[140, 35], [140, 36], [141, 36], [141, 35]]
    east = [[141, 35], [141, 36], [142, 36], [142, 35]]
    # two pieces side by side, the same limits: one volume, one ring
    (volume,) = airspace.merge([piece(west), piece(east)])
    assert sorted(map(tuple, volume["polygon"][:-1])) == [
        (140, 35),
        (140, 36),
        (141, 35),
        (141, 36),
        (142, 35),
        (142, 36),
    ]
    assert volume["polygon"][0] == [140, 35]  # the first point kept
    assert len(volume["boundary"]) == 6 and airspace.simple(volume["polygon"])
    # the same volume twice: once
    assert airspace.merge([piece(west), piece(west)]) == [piece(west)]
    # the steps of a CTR, a part, a remark: apart
    assert len(airspace.merge([piece(west), piece(east, high)])) == 2
    assert len(airspace.merge([piece(west, part="T 14"), piece(east)])) == 2
    assert len(airspace.merge([piece(west), piece(east, remarks="x")])) == 2
    # meeting at a corner only: apart
    corner = [[141, 36], [141, 37], [142, 37], [142, 36]]
    assert len(airspace.merge([piece(west), piece(corner)])) == 2
    # around a hole: apart
    ring = [
        piece([[0, 0], [0, 3], [1, 3], [1, 0]]),
        piece([[1, 2], [1, 3], [3, 3], [3, 2]]),
        piece([[2, 0], [2, 2], [3, 2], [3, 0]]),
        piece([[1, 0], [1, 1], [2, 1], [2, 0]]),
    ]
    assert len(airspace.merge(ring)) == 2  # three joined, not the fourth
    # pieces of a source without identifiers: one volume through identify
    (found,) = airspace.identify(
        [
            {"type": "APP", "name": "Iwakuni", "volumes": [piece(west)]},
            {"type": "APP", "name": "Iwakuni", "volumes": [piece(east)]},
        ]
    )
    assert len(found["volumes"]) == 1
