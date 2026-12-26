"""The AIXM data sets: the pages listing them, and their sorting."""

import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest

from aiploader.countries.europe import opendata
from aiploader.formats import aixm

ROOT = (
    '<{p}AIXMBasicMessage xmlns{m}="http://www.aixm.aero/schema/5.1/message" '
    'xmlns:aixm="http://www.aixm.aero/schema/5.1">'
)


def message(features: list[str], prefix: str = "message:") -> bytes:
    root = ROOT.format(p=prefix, m=":message" if prefix else "")
    members = "".join(
        f"<{prefix}hasMember>{f}</{prefix}hasMember>" for f in features
    )
    return f"{root}{members}</{prefix}AIXMBasicMessage>".encode()


def feature(name: str, identifier: str) -> str:
    return f"<aixm:{name}><id>{identifier}</id></aixm:{name}>"


ALL = [feature(name, "1") for name in aixm.REQUIRED]


def content(folder: Path, name: str) -> str:
    with zipfile.ZipFile(folder / f"{name}.BASELINE.zip") as archive:
        return archive.read(f"{name}.BASELINE").decode()


def test_sort(tmp_path: Path) -> None:
    # the second document has no prefix, and repeats a feature
    second = message([ALL[0], feature("Airspace", "2")], prefix="")
    counts = aixm.sort([message(ALL), second], tmp_path)
    assert counts == {
        "AirportHeliport": 1,
        "Airspace": 2,
        "DesignatedPoint": 1,
        "Navaid": 1,
        "Route": 1,
        "RouteSegment": 1,
    }
    text = content(tmp_path, "Airspace")
    assert text.count("<message:hasMember") == 2
    assert 'xmlns:aixm="http://www.aixm.aero/schema/5.1"' in text
    # the declarations of the second document are kept with its features
    assert (
        '<message:hasMember xmlns="http://www.aixm.aero/schema/5.1/message">'
        in text
    )


def test_sort_incomplete(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no Route"):
        aixm.sort([message([x for x in ALL if "Route" not in x])], tmp_path)
    with pytest.raises(ValueError, match="not an AIXM message"):
        aixm.sort([b"<html></html>"], tmp_path)


def test_archive() -> None:
    def archive(digest: str) -> bytes:
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr("XX_AIP_DS_FULL_20261224.xml", b"<full/>")
            z.writestr("XX_AIP_DS_DIFF_20261224.xml", b"<difference/>")
            z.writestr("XX_AIP_DS_FULL_20261224.sha256", digest)
        return data.getvalue()

    good = hashlib.sha256(b"<full/>").hexdigest()
    assert opendata.documents("a.zip", archive(good)) == [b"<full/>"]
    with pytest.raises(ValueError, match="SHA-256"):
        opendata.documents("a.zip", archive("0" * 64))


def test_germany() -> None:
    def leaf(name: str) -> dict:
        release = {
            "type": "AIXM 5.1",
            "effectiveDate": "2026-12-24",
            "filename": f"{name}.xml",
        }
        other = {**release, "type": "CSV", "filename": "x.csv"}
        return {"type": "leaf", "name": name, "releases": [release, other]}

    group = {
        "name": "AIP",
        "items": [
            *map(leaf, opendata.GERMANY[:3]),
            {"name": "more", "items": [*map(leaf, opendata.GERMANY[3:])]},
            leaf("ED Obstacles"),
        ],
    }
    page = {
        "Amdts": [
            {"Amdt": 0, "Metadata": {"datasets": [group]}},
            {"Amdt": 9999, "Metadata": None},
        ]
    }
    (edition,) = opendata._germany(json.dumps(page).encode(), "https://x/")
    assert edition["effective_date"] == "2026-12-24"
    assert len(edition["urls"]) == len(opendata.GERMANY)
    assert "https://x/0/ED Routes.xml" in edition["urls"]


def test_spain() -> None:
    page = b"""24-DEC-26 (Incorporados AIRAC 12/26 y AMDT 414/26)
    <a href="contenido_Datasets/LE_1_AIP_DS_FULL_EnRoute.xml">
    <a href="contenido_Datasets/LE_1_AIP_DS_FULL_EnRoute_Metadata.xml">
    <a href="contenido_Datasets/LE_1_AIP_DS_FULL_Obstacles.xml">"""
    assert opendata._spain(page, "https://x/AIP/index.html") == [
        {
            "effective_date": "2026-12-24",
            "urls": [
                "https://x/AIP/contenido_Datasets/LE_1_AIP_DS_FULL_EnRoute.xml"
            ],
        }
    ]
