from pathlib import Path

from aiploader.countries.apac.japan.swim import chains
from aiploader.dataset import Edition, at, editions, read


def test_identifiers(tmp_path: Path) -> None:
    e = Edition(country="test", effective="2026-11-26")
    a = e.point("CUN", "VOR/DME", 36.6, 128.3)
    b = e.point("CUN", "waypoint", 10.0, 10.0)
    c = e.point("ABC", "waypoint", 1.0, 1.0)
    d = e.point("ABC", "waypoint", 2.0, 2.0)
    assert e.point("CUN", "VOR/DME", 36.6, 128.3) == a  # added once
    e.routes.append({"designator": "Y1", "points": [a, b, c, d]})
    path = e.write(tmp_path)
    content = read(path)
    assert content["manifest"]["tables"] == {"points": 4, "routes": 1}
    assert content["routes"][0]["points"] == [
        "CUN@VOR/DME",
        "CUN@waypoint",
        "ABC@waypoint#1",
        "ABC@waypoint#2",
    ]
    assert {p["id"] for p in content["points"]} == set(
        content["routes"][0]["points"]
    )


def test_at(tmp_path: Path) -> None:
    old = Edition(country="test", effective="2026-01-22")
    p = old.point("AAA", "waypoint", 1.0, 1.0)
    old.procedures.append({"airport": "XXXX", "legs": [{"fix": p}]})
    old.write(tmp_path)
    new = Edition(country="test", effective="2026-11-26")
    q = new.point("BBB", "waypoint", 2.0, 2.0)
    new.routes.append({"designator": "Y1", "points": [q, q]})
    new.write(tmp_path)
    (tmp_path / "eurocontrol" / "test" / "notes.txt").write_text("ignored")

    assert [d for d, _ in editions(tmp_path)["test"]] == [
        "2026-01-22",
        "2026-11-26",
    ]
    found = {
        effective: sorted(tables)
        for _, effective, tables in at(tmp_path, "2026-12-01")
    }
    # the procedures of the older edition, with its points
    assert found == {
        "2026-01-22": ["points", "procedures"],
        "2026-11-26": ["points", "routes"],
    }
    # before the first edition: the earliest one having each table
    found = {
        effective: sorted(tables)
        for _, effective, tables in at(tmp_path, "2025-01-01")
    }
    assert found == found | {"2026-01-22": ["points", "procedures"]}


def test_regions(tmp_path: Path) -> None:
    def write(country: str) -> Path:
        e = Edition(country=country, effective="2026-11-26")
        e.point("AAA", "waypoint", 1.0, 1.0)
        return e.write(tmp_path)

    apac = write("korea")
    europe = write("sweden")
    assert write("kazakhstan").parent.parent == tmp_path / "eur"
    assert write("oman").parent.parent == tmp_path / "mid"
    assert apac == tmp_path / "apac" / "korea" / "2026-11-26.tar.zst"
    assert europe.parent == tmp_path / "eurocontrol" / "sweden"
    # a link at the place of the former layout is not a second edition
    (tmp_path / "korea").symlink_to("apac/korea")
    # a country still in the former layout is read
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "2026-11-26.tar.zst").write_bytes(apac.read_bytes())
    found = editions(tmp_path)
    assert {k: len(v) for k, v in found.items()} == {
        "kazakhstan": 1,
        "korea": 1,
        "oman": 1,
        "sweden": 1,
        "test": 1,
    }


def test_chains() -> None:
    # segments in any order and direction
    parts = [("B", "C", {}), ("D", "C", {}), ("A", "B", {}), ("X", "Y", {})]
    result = [[p for p, _ in chain] for chain in chains(parts)]
    assert sorted(result) == [["A", "B", "C", "D"], ["X", "Y"]]
