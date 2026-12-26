"""The eAIP of China (CAAC, https://www.eaipchina.cn), downloaded by hand.

The site needs an account (see docs/china.md): the files of an edition are
saved from a logged-in browser into a folder per effective date::

    <root>/asia/china/eaip/2026-12-23/index.json  the entries of the tree
    <root>/asia/china/eaip/2026-12-23/<ICAO>/pdf/<hash>.pdf  AD 2, charts
    <root>/asia/china/eaip/2026-12-23/<ICAO>/aoi.js  AD 2 as JSON
    <root>/asia/china/eaip/2026-12-23/national/<hash>.js  national tables

``index.json`` has the cycle (``airac``), the package (``package``,
``EAIP2026-13.V3.1``), the entries of each aerodrome (``airports``:
``{ICAO: [{name, pdf, aoi}]}``, ``ZBAA-0C-1:DATABASE CODING TABLE``…) and
the ``national`` tables (``name``, ``file``: ENR 2.1, 3, 4.1, 4.4, 5.1…).
An aerodrome may also have its own ``<ICAO>/index.json`` (the first
layout: ``entries`` with paths from the aerodrome folder, the national
tables in ``<ICAO>/data/``, the AD 2 JSON in
``<ICAO>/eaipchina_<ICAO>_AOI.js``).

Read: the aerodrome, its runways, navaids and ATS airspaces (the AD 2 JSON,
``aiploader.countries.asia.china.aoi``; else the AD 2 text,
``aiploader.countries.asia.china.aerodrome``), its waypoints and procedures
(waypoint list and database coding tables,
``aiploader.countries.asia.china.coding``), the navaids, significant
points, ATS routes, airspaces and prohibited, restricted and danger areas
of the national tables (``aiploader.countries.asia.china.national``).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

from pitot.airac import airac_cycle

from aiploader.dataset import Edition, country_folder, sha256
from aiploader.formats import airspace
from aiploader.formats.pdfroutes import text

from . import aerodrome, aoi, coding, national

_log = logging.getLogger(__name__)


def editions(root: Path) -> dict[str, Path]:
    """The editions downloaded, by effective date (YYYY-MM-DD)."""
    return {
        p.name: p
        for p in sorted(
            (country_folder(root, "china") / "eaip").glob("????-??-??")
        )
        if p.is_dir()
        and ((p / "index.json").exists() or any(p.glob("*/index.json")))
    }


def cycle(published: None | str, effective: str) -> str:
    """The AIRAC cycle as in the other countries (``2613``), from the one
    of index.json (``2026-13``): the effective time of the eAIP is 16:00
    UTC the day before the AIRAC date (00:00 in Beijing), so the cycle of
    the date of the folder (``2026-12-23``) is the previous one."""
    if published and (
        match := re.fullmatch(r"\d{2}(\d{2})-(\d{2})", published)
    ):
        return f"{match[1]}{match[2]}"
    return airac_cycle(effective)


@dataclass
class Aerodrome:
    icao: str
    #: the entries of the tree: name and PDF (from the edition folder)
    entries: list[tuple[str, str]] = field(default_factory=list)
    #: the AD 2 JSON (from the edition folder)
    aoi: None | str = None


@dataclass
class Layout:
    airac: None | str = None
    package: None | str = None
    aerodromes: dict[str, Aerodrome] = field(default_factory=dict)
    #: the national tables: name of the section, file (from the edition)
    national: list[tuple[str, str]] = field(default_factory=list)


def layout(folder: Path) -> Layout:
    """The files of an edition, from ``index.json`` and the
    ``<ICAO>/index.json`` of the first layout."""
    found = Layout()
    top = folder / "index.json"
    if top.exists():
        index = json.loads(top.read_text("utf-8"))
        found.airac, found.package = index.get("airac"), index.get("package")
        for icao, entries in (index.get("airports") or {}).items():
            item = found.aerodromes.setdefault(icao, Aerodrome(icao))
            for entry in entries:
                if entry.get("pdf"):
                    item.entries.append((entry.get("name") or "", entry["pdf"]))
                if entry.get("aoi") and item.aoi is None:
                    item.aoi = entry["aoi"]
        for entry in index.get("national") or []:
            found.national.append((entry.get("name") or "", entry["file"]))
    for own in sorted(folder.glob("*/index.json")):
        index = json.loads(own.read_text("utf-8"))
        icao = own.parent.name
        found.airac = found.airac or index.get("airac")
        found.package = found.package or index.get("package")
        item = found.aerodromes.setdefault(icao, Aerodrome(icao))
        if not item.entries:
            for entry in index.get("entries") or []:
                if entry.get("pdf"):
                    item.entries.append(
                        (entry.get("name") or "", f"{icao}/{entry['pdf']}")
                    )
        for name in (f"eaipchina_{icao}_AOI.js", "aoi.js"):
            if item.aoi is None and (own.parent / name).exists():
                item.aoi = f"{icao}/{name}"
        for entry in index.get("national") or []:
            found.national.append(
                (entry.get("name") or "", f"{icao}/{entry['file']}")
            )
    return found


def edition(folder: Path) -> Edition:
    """The edition of a folder ``<root>/asia/china/eaip/<YYYY-MM-DD>``."""
    files = layout(folder)
    if not files.aerodromes and not files.national:
        raise FileNotFoundError(f"{folder}: no index.json")
    result = Edition(
        country="china",
        effective=folder.name,
        airac=cycle(files.airac, folder.name),
        edition=files.package,
        extraction={
            "tool": f"aiploader {package_version('aiploader')}",
            "pdftotext": "pdftotext -layout",
        },
    )
    by_ident: dict[str, list[tuple]] = {}

    def add(point: dict[str, Any]) -> tuple:
        """A point, the same as one already added with the same
        identifier and kind within 0.01° (the precision of ENR 4.1)."""
        ident, kind = point["ident"], point["kind"]
        lat, lon = point["latitude"], point["longitude"]
        for key in by_ident.get(ident, []):
            if (
                key[1] == kind
                and abs(key[2] - lat) < 0.01
                and abs(key[3] - lon) < 0.01
            ):
                return key
        extra = {
            k: v
            for k, v in point.items()
            if k not in ("ident", "kind", "latitude", "longitude")
            and v is not None
        }
        key = result.point(ident, kind, lat, lon, **extra)
        by_ident.setdefault(ident, []).append(key)
        return key

    # the national tables: a file each (the same file, by its name, once:
    # the one of national/ first), several for some (ENR 3.2.1 to 3.3.1)
    tables: dict[str, list[Path]] = {}
    seen: set[str] = set()
    for section, file in sorted(
        files.national, key=lambda e: not e[1].startswith("national/")
    ):
        path = folder / file
        if Path(file).name in seen or not path.exists():
            continue
        seen.add(Path(file).name)
        variable = national.name(path)
        if variable is None:
            continue  # an error page saved instead of the file
        tables.setdefault(variable, []).append(path)
        result.sources.append(
            {
                "file": file,
                "name": section,
                "table": variable,
                "sha256": sha256(path),
            }
        )

    def content(variable: str) -> list[Any]:
        return [national.load(p) for p in tables.get(variable, [])]

    navaids = [
        p for c in content("RADIONAVAID_AIP") for p in national.navaids(c)
    ]
    for point in navaids:
        add(point)
    for c in content("DESIGNATEDPOINT_AIP"):
        for point in national.designated(c):
            add(point)
    centres = {p["ident"]: (p["latitude"], p["longitude"]) for p in navaids}
    found: list[dict[str, Any]] = []
    for variable in ("FLIGHTAREA_AIP", "CTAAREA_AIP", "APPAREA_AIP"):
        for c in content(variable):
            areas, skipped = national.airspaces(c, variable, centres)
            found.extend(areas)
            for name, reason in skipped:
                _log.info(f"{variable}: {name} left out: {reason}")
    for c in content("WARNING_AIP"):
        areas, skipped = national.warnings(c, centres)
        found.extend(areas)
        for name, reason in skipped:
            _log.info(f"WARNING_AIP: {name} left out: {reason}")
    for c in content("ROUTE_AIP"):
        for route in national.routes(c):
            keys = [add(p) for p in route["points"]]
            segments = route["segments"]
            specs = {s.get("navigation") for s in segments}
            entry: dict[str, Any] = {"designator": route["designator"]}
            if len(specs) == 1 and None not in specs:
                entry["navigation"] = specs.pop()
                segments = [
                    {k: v for k, v in s.items() if k != "navigation"}
                    for s in segments
                ]
            entry["points"] = keys
            entry["segments"] = segments
            result.routes.append(entry)

    # the airspaces of AD 2.17 published by several aerodromes (Shanghai),
    # once
    shapes: dict[tuple, dict[str, Any]] = {}
    for icao, item in sorted(files.aerodromes.items()):
        _aerodrome(folder, item, result, add, by_ident, found, shapes)
    result.airspaces = airspace.identify(found)
    return result


def _shape(area: dict[str, Any]) -> tuple:
    volume = area["volumes"][0]
    return (
        area["type"],
        frozenset((round(x, 4), round(y, 4)) for x, y in volume["polygon"]),
        volume["upper"].get("text"),
        volume["lower"].get("text"),
    )


def _aerodrome(
    folder: Path,
    item: Aerodrome,
    result: Edition,
    add: Any,
    by_ident: dict[str, list[tuple]],
    found: list[dict[str, Any]],
    shapes: dict[tuple, dict[str, Any]],
) -> None:
    icao = item.icao
    pdfs: dict[str, str] = {}
    for name, pdf in item.entries:
        pdfs.setdefault(pdf, name)
    for pdf, name in pdfs.items():
        if (folder / pdf).exists():
            result.sources.append(
                {"file": pdf, "name": name, "sha256": sha256(folder / pdf)}
            )
    if item.aoi and (folder / item.aoi).exists():
        result.sources.append(
            {
                "file": item.aoi,
                "table": "AD_AIP",
                "sha256": sha256(folder / item.aoi),
            }
        )
        data = national.load(folder / item.aoi)
        airport = aoi.airport(data)
        if airport is not None:
            airport["runways"] = aoi.runways(data)
            reference = (airport["latitude"], airport["longitude"])
            areas, skipped = aoi.ats_airspace(data, icao, reference)
        else:
            areas, skipped = [], []
        points = aoi.navaids(data)
    else:
        main = next(
            (p for n, p in item.entries if re.match(r"AD 2\.1\b", n)), None
        )
        if main is None or not (folder / main).exists():
            _log.warning(f"{icao}: no AD 2")
            airport, areas, skipped, points = None, [], [], []
        else:
            document = text(folder / main)
            airport = aerodrome.airport(document)
            if airport is not None:
                airport["runways"] = aerodrome.runways(document)
            points = aerodrome.navaids(document)
            areas, skipped = aerodrome.ats_airspace(
                document, airport.get("name") if airport else None
            )
            for area in areas:
                area["designator"] = icao
    if airport is not None:
        result.airports.append(airport)
        add(
            {
                "ident": airport["icao"],
                "kind": "airport",
                "latitude": airport["latitude"],
                "longitude": airport["longitude"],
                "name": airport.get("name"),
            }
        )
    for point in points:
        add(point)
    for area in areas:
        shape = _shape(area)
        if shape in shapes:
            first = shapes[shape]["volumes"][0]
            also = f"Also AD 2.17 of {icao}."
            first["remarks"] = " ".join(
                filter(None, [first.get("remarks"), also])
            )
            continue
        shapes[shape] = area
        found.append(area)
    for name, reason in skipped:
        _log.info(f"{icao} AD 2.17: {name} left out: {reason}")

    waypoints: dict[str, tuple] = {}
    for name, pdf in item.entries:
        if "WAYPOINT LIST" in name and (folder / pdf).exists():
            for ident, (lat, lon) in coding.waypoints(
                text(folder / pdf)
            ).items():
                waypoints[ident] = add(
                    {
                        "ident": ident,
                        "kind": "waypoint",
                        "latitude": lat,
                        "longitude": lon,
                    }
                )
    pages = [
        text(folder / pdf)
        for name, pdf in dict.fromkeys(item.entries)
        if "DATABASE CODING TABLE" in name and (folder / pdf).exists()
    ]

    def resolve(ident: str) -> None | tuple:
        key = waypoints.get(ident)
        if key is None:
            # a navaid of the aerodrome first, else of ENR 4.1
            near = by_ident.get(ident, [])
            if airport is not None and near:
                near = sorted(
                    near,
                    key=lambda k: (
                        (k[2] - airport["latitude"]) ** 2
                        + (k[3] - airport["longitude"]) ** 2
                    ),
                )
            key = next(iter(near), None)
        return key

    for procedure in coding.procedures(pages, icao):
        for leg in procedure["legs"]:
            for field_ in ("fix", "center"):
                ident = leg.get(field_)
                if ident is None:
                    continue
                key = resolve(ident)
                if key is None:
                    _log.warning(f"{icao}: {ident} without coordinates")
                leg[field_] = key or ident
        result.procedures.append(procedure)
