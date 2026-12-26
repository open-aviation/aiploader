"""Editions built from the files that may not be redistributed: the export
of the SIA (France) and the pages of the eAIP of China saved for Tianjin
Binhai (ZBTJ). They are read from $AIRAC_DATA, filled in the CI from the
private repository traffic_data; the tests are skipped without them."""

import os
from pathlib import Path

import pytest

from aiploader.countries.asia.china import edition as china
from aiploader.countries.europe import france

AIRAC_DATA = Path(os.environ.get("AIRAC_DATA") or "/nonexistent").expanduser()
SIA_FRANCE = AIRAC_DATA / "sia_france"
CHINA = AIRAC_DATA / "aiploader"


@pytest.fixture(scope="module")
def france_tables() -> dict:
    export = france.export_in_effect(SIA_FRANCE, "2026-12-01")
    if export is None:
        pytest.skip(f"no export of the SIA in {SIA_FRANCE}")
    return france.edition(export).tables()


@pytest.fixture(scope="module")
def china_tables() -> dict:
    folder = china.editions(CHINA).get("2026-12-23")
    if folder is None or not (folder / "ZBTJ").exists():
        pytest.skip(f"no pages of the eAIP of China for ZBTJ in {CHINA}")
    return china.edition(folder).tables()


def test_france_export(france_tables: dict) -> None:
    counts = {k: len(v) for k, v in france_tables.items()}
    assert counts["airports"] > 800
    assert counts["points"] > 3000
    assert counts["routes"] > 400
    assert counts["airspaces"] > 4000
    (lfbo,) = [a for a in france_tables["airports"] if a["icao"] == "LFBO"]
    assert lfbo["iata"] == "TLS"
    toulouse = {
        a["type"]
        for a in france_tables["airspaces"]
        if a["designator"] == "LFBO"
    }
    assert {"TMA", "CTR"} <= toulouse


def test_china_zbtj(china_tables: dict) -> None:
    assert "ZBTJ" in {a["icao"] for a in china_tables["airports"]}
    botpu = [
        p for p in china_tables["procedures"] if p["designator"] == "BOTPU3T"
    ]
    assert sorted(r for p in botpu for r in p["runways"]) == ["34L", "34R"]
    first = botpu[0]["legs"][0]
    assert (first["path"], first["course"], first["altitude"]) == (
        "CA",
        "341",
        "130",
    )
    assert first["altitude_unit"] == "M"
    zbtj = {
        a["id"]
        for a in china_tables["airspaces"]
        if str(a["designator"]).startswith("ZBTJ")
    }
    assert {"CTR ZBTJ", "TMA ZBTJAPP", "SECTOR ZBTJAP03"} <= zbtj
