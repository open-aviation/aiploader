"""The AIP of Japan from the SWIM portal of the Civil Aviation Bureau.

The files of an edition are downloaded by hand from the AIP file download
service (S2002) of https://top.swim.mlit.go.jp/swim/ (see docs/japan.md),
into a folder per edition, named after its effective date:

```text
<folder>/20261126/shapefile_kml_20261126.zip  the folder 3_AIP(Shapefile, KML)
<folder>/20261126/AD2_Combine/RJTT__20261126.pdf  one PDF per aerodrome
```

The shapefiles give the points, navaids, aerodromes and ATS routes; the PDF
of each aerodrome gives its SID and STAR (coding tables) and waypoints.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections import defaultdict
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

import shapefile  # pyshp

from aiploader.dataset import Edition, sha256

from .extract import words
from .parse import parse

ROUTES = ("RNAV_ROUTES", "ATS_ROUTES", "Oceanic_Transition_routes")
NAVAID = re.compile(r"^(VOR/DME|VORTAC|TACAN|DME|VOR|NDB)")


def layer(archive: zipfile.ZipFile, name: str) -> list[dict[str, Any]]:
    """The records of a shapefile of the archive, with their geometry."""
    members = {
        Path(n).suffix: n
        for n in archive.namelist()
        if "/Shapefile_" in n and Path(n).stem.startswith(f"{name}_EFF")
    }
    reader = shapefile.Reader(
        shp=io.BytesIO(archive.read(members[".shp"])),
        dbf=io.BytesIO(archive.read(members[".dbf"])),
        shx=io.BytesIO(archive.read(members[".shx"])),
        encoding="utf-8",
    )
    return [
        {**record.as_dict(), "points": shape.points}
        for shape, record in zip(reader.shapes(), reader.records())
    ]


def clean(value: Any) -> Any:
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def chains(segments: list[tuple[Any, Any, dict]]) -> list[list[tuple]]:
    """The segments of a route put end to end: a list of (point, segment
    attributes from the previous point) per continuous part."""
    neighbours: dict[Any, list[tuple[Any, dict]]] = defaultdict(list)
    for a, b, attributes in segments:
        neighbours[a].append((b, {**attributes, "reverse": False}))
        neighbours[b].append((a, {**attributes, "reverse": True}))
    seen: set[frozenset] = set()
    result = []
    # start from the ends (one neighbour), then from what is left (loops)
    starts = sorted(neighbours, key=lambda p: (len(neighbours[p]) != 1, p))
    for start in starts:
        if all(frozenset((start, n)) in seen for n, _ in neighbours[start]):
            continue
        chain: list[tuple] = [(start, None)]
        current = start
        while True:
            options = [
                (n, a)
                for n, a in neighbours[current]
                if frozenset((current, n)) not in seen
            ]
            if not options:
                break
            following, attributes = options[0]
            seen.add(frozenset((current, following)))
            chain.append((following, attributes))
            current = following
        if len(chain) > 1:
            result.append(chain)
    return result


def coded(procedure: dict[str, Any]) -> str:
    """The designator filed in flight plans: with a point of more than five
    letters (OSHIMA 1A ARRIVAL, OSHIMA1A), the identifier of its navaid,
    the first fix of a STAR or the last of a SID (XAC1A), as the coded
    designators of ICAO Annex 11, Appendix 3."""
    designator = procedure["designator"]
    point = (procedure.get("name") or "").split(" ")[0]
    if len(point) <= 5 or not designator.startswith(point):
        return designator
    fixes = [leg["fix"] for leg in procedure["legs"] if leg.get("fix")]
    if not fixes:
        return designator
    fix = fixes[0] if procedure["kind"] == "STAR" else fixes[-1]
    ident = fix if isinstance(fix, str) else fix[0]
    return ident + designator[len(point) :]


def edition(folder: Path, cache: Path) -> Edition:
    effective = folder.name
    result = Edition(
        country="japan",
        effective=f"{effective[:4]}-{effective[4:6]}-{effective[6:]}",
        edition=effective,
        extraction={
            "tool": f"aiploader {package_version('aiploader')}",
            "pyshp": package_version("pyshp"),
            "pdfplumber": package_version("pdfplumber"),
        },
    )
    at: dict[tuple[float, float], tuple] = {}  # position -> key
    by_ident: dict[str, list[tuple]] = defaultdict(list)

    def add(ident: str, kind: str, lon: float, lat: float, **extra) -> tuple:
        key = result.point(ident, kind, lat, lon, **extra)
        at[(round(lon, 5), round(lat, 5))] = key
        by_ident[ident].append(key)
        return key

    segments: dict[tuple[str, str], list] = defaultdict(list)
    for archive_path in sorted(folder.glob("shapefile_kml_*.zip")):
        result.sources.append(
            {"file": archive_path.name, "sha256": sha256(archive_path)}
        )
        with zipfile.ZipFile(archive_path) as archive:
            for r in layer(archive, "REP_WPT"):
                ((lon, lat),) = r["points"]
                add(r["NAME_CODE"], "waypoint", lon, lat, type=r["TYPE"])
            for r in layer(archive, "RADIO_NAVIGATION_AIDS"):
                ((lon, lat),) = r["points"]
                match = NAVAID.match(r["TYPE"])
                kind = match[1] if match else r["TYPE"]
                add(
                    r["ID"],
                    kind,
                    lon,
                    lat,
                    name=clean(r["NAME"]),
                    frequency=clean(r["FREQ"]),
                    channel=clean(r["CH"]),
                    compulsory="Compulsory" in r["TYPE"] or None,
                )
            for r in layer(archive, "AERODROME_REFERENCE_POINT"):
                ((lon, lat),) = r["points"]
                result.airports.append(
                    {
                        "icao": r["ICAO_ID"],
                        "iata": clean(r["IATA_ID"]),
                        "name": clean(r["NAME"]),
                        "latitude": round(lat, 7),
                        "longitude": round(lon, 7),
                        "type": clean(r["TYPE"]),
                    }
                )
                # the ends of some routes are aerodromes
                at.setdefault(
                    (round(lon, 5), round(lat, 5)),
                    result.point(r["ICAO_ID"], "airport", lat, lon),
                )
            for name in ROUTES:
                for r in layer(archive, name):
                    designator = clean(r["DESIGNATOR"])
                    first, last = r["points"][0], r["points"][-1]
                    a = at.get((round(first[0], 5), round(first[1], 5)))
                    b = at.get((round(last[0], 5), round(last[1], 5)))
                    if designator is None or a is None or b is None:
                        continue
                    attributes = {
                        "mea": clean(r["MEA"]),
                        "forward": clean(r["TRUE_TR"]) is not None
                        or clean(r["MAG_TR"]) is not None,
                        "backward": clean(r["R_TRUE_TR"]) is not None
                        or clean(r["R_MAG_TR"]) is not None,
                    }
                    rnp = clean(r["RNP_VALUE"])
                    navigation = f"{r['TYPE']}{rnp}" if rnp else None
                    segments[(designator, navigation or "")].append(
                        (a, b, attributes)
                    )
    for (designator, navigation), parts in sorted(segments.items()):
        for chain in chains(parts):
            entry: dict[str, Any] = {"designator": designator}
            if navigation:
                entry["navigation"] = navigation
            entry["points"] = [p for p, _ in chain]
            entry["segments"] = [
                {
                    "mea": a["mea"],
                    # the directions of flight, along the order of the points
                    "forward": a["backward"] if a["reverse"] else a["forward"],
                    "backward": a["forward"] if a["reverse"] else a["backward"],
                }
                for _, a in chain[1:]
            ]
            result.routes.append(entry)

    # one PDF per aerodrome (AD2_Combine/RJTT__20261126.pdf): the latest in
    # effect at the edition, else the earliest
    latest: dict[str, Path] = {}
    for pdf in sorted((folder / "AD2_Combine").glob("*.pdf")):
        airport, _, date = pdf.stem.partition("__")
        if airport not in latest or date <= folder.name:
            latest[airport] = pdf
    for airport, pdf in sorted(latest.items()):
        result.sources.append(
            {"file": f"AD2_Combine/{pdf.name}", "sha256": sha256(pdf)}
        )
        cache.mkdir(parents=True, exist_ok=True)
        content = parse(
            words(pdf, cache / f"{pdf.stem}.words.json.gz"), airport
        )
        keys = {}
        for name, (lat, lon) in content["waypoints"].items():
            # the same point as in the shapefiles, if close enough
            close = [
                k
                for k in by_ident.get(name, [])
                if abs(k[2] - lat) < 0.01 and abs(k[3] - lon) < 0.01
            ]
            keys[name] = close[0] if close else add(name, "waypoint", lon, lat)
        for procedure in content["procedures"]:
            for leg in procedure["legs"]:
                fix = leg.get("fix")
                if fix is not None:
                    leg["fix"] = keys.get(fix) or next(
                        iter(by_ident.get(fix, [])), fix
                    )
            result.procedures.append(
                {
                    "airport": airport,
                    **procedure,
                    "designator": coded(procedure),
                }
            )
    return result
