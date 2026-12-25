"""ATS routes and airspaces (ENR 2.1, ENR 5.1) of the AIP of Singapore.

The Civil Aviation Authority of Singapore publishes the eAIP (EUROCONTROL
eAIP format) on https://aim-sg.caas.gov.sg/aip/, without registration: the
edition in effect only, linked as
/aim-content/uploads/aip/10-DEC-2026/AIP-2/2026-10-29-000000/html/index-en-GB.html
(effective date, then the AIRAC date of the base edition).

ENR 2.1 is read by ``enr21``: the FIR, the sectors of Singapore ACC in the
Kuala Lumpur FIR, made of areas between DME distances of SJ or PU (``AREA
D (35 DME SJ - 45 DME SJ) - 5 500ft to FL245``), and the TMA of
Tanjungpinang; see docs/singapore.md and docs/dme.md.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from aiploader.formats import airspace, eaip, freetext

HOST = "https://aim-sg.caas.gov.sg"
CATALOGUE = f"{HOST}/aip/"
EDITION = re.compile(
    r'href="(?P<path>/aim-content/uploads/aip/(?P<date>\d{2}-[A-Z]{3}-\d{4})'
    r'/[^"]*?)/html/index-en-GB\.html"'
)


def editions() -> list[dict[str, Any]]:
    page = eaip.request(CATALOGUE).decode("utf-8", errors="replace")
    found = {}
    for m in EDITION.finditer(page):
        date = datetime.strptime(m["date"], "%d-%b-%Y").strftime("%Y-%m-%d")
        found[m["path"]] = {
            "edition": m["path"].split("/aip/", 1)[1],
            "effective_date": date,
            "airac": False,
            "index": f"{HOST}{m['path']}/html/index-en-GB.html",
        }
    return sorted(found.values(), key=lambda e: e["effective_date"])


def in_effect(when: None | str = None) -> dict[str, Any]:
    day = when or datetime.now().strftime("%Y-%m-%d")
    found = editions()
    candidates = [e for e in found if e["effective_date"] <= day]
    return (candidates or found)[-1]


#: an area of a sector: AREA D (35 DME SJ - 45 DME SJ) - 5 500ft to FL245
AREA = re.compile(r"\bAREA (?P<name>[A-Z])\s*\(")
#: a band of DME distances: SJ DVOR/DME - 35 DME SJ, 35 DME SJ - 45 DME SJ
BAND = re.compile(
    r"^(?:(?P<station>[A-Z]{2,3}) D?VOR/DME|(?P<inner>\d+) DME (?P<s1>[A-Z]{2,3}))"
    r"\s*-\s*(?P<outer>\d+) DME (?P<s2>[A-Z]{2,3})$"
)
DESIGNATED = re.compile(r"The airspace herein is designated as follows:?")


def _areas(text: str) -> list[tuple[str, str, str]]:
    """The areas of a sector: name, description (between the brackets,
    which may hold others) and limits (what follows)."""
    found = []
    starts = list(AREA.finditer(text))
    for n, m in enumerate(starts):
        depth, i = 1, m.end()
        while i < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        end = starts[n + 1].start() if n + 1 < len(starts) else len(text)
        found.append((f"AREA {m['name']}", text[m.end() : i - 1], text[i:end]))
    return found


def _volume(
    boundary: list[dict[str, Any]], limits: tuple, part: None | str = None
) -> None | dict[str, Any]:
    upper, lower = limits
    ring = airspace.polygon(boundary)
    if not airspace.simple(ring):
        return None
    volume: dict[str, Any] = {"part": part} if part else {}
    volume |= {"lower": lower, "upper": upper, "boundary": boundary}
    volume["polygon"] = ring
    if freetext.approximate(boundary) and _touches(boundary, ring):
        volume["approximate"] = True
    return volume


def _touches(boundary: list[dict[str, Any]], ring: list) -> bool:
    """Whether a border drawn as a straight line (from the point before it
    to the point after it) is in the polygon: an area of a sector far from
    the border of the sector is exact."""
    import shapely

    if not any(e["kind"] == "sector" for e in boundary):
        return True
    points = [e for e in boundary if e["kind"] != "sector"]
    area = shapely.Polygon(ring).buffer(1e-6)
    for i, e in enumerate(points):
        if e["kind"] != "border" or "path" in e:
            continue
        before = next(p for p in points[i::-1] if p["kind"] == "point")
        after = next((p for p in points[i:] if p["kind"] == "point"), points[0])
        line = shapely.LineString(
            [
                (before["longitude"], before["latitude"]),
                (after["longitude"], after["latitude"]),
            ]
        )
        if line.intersects(area):
            return True
    return False


def enr21(
    rows: list[list[list[str]]], navaids: dict[str, tuple[float, float]]
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of ENR 2.1: a heading in a row alone (``SINGAPORE
    FIR``, ``SECTOR 1:``, ``TANJUNGPINANG TMA``), then the lateral limits
    and the limits on the lines of the first cell. A sector is a polygon
    whose areas are bands of DME distances of a VOR/DME: an area is the
    polygon of the sector and the ``sector`` of the band. Also the
    problems found."""
    found: list[dict[str, Any]] = []
    problems: list[str] = []
    heading = ""
    for cells in rows:
        first = cells[0] if cells else []
        if not first:
            continue
        text = " ".join(first)
        if len(first) == 1 and not freetext.COORDINATES.search(text):
            heading = first[0].rstrip(":").strip()
            continue
        if not freetext.COORDINATES.search(text):
            continue
        if first[0].endswith("TMA") and len(first[0].split()) <= 3:
            heading, first = first[0], first[1:]  # TANJUNGPINANG TMA | …
            text = " ".join(first)
        if m := re.fullmatch(r"SECTOR (\d+)", heading):
            parts = DESIGNATED.split(text, 1)
            outline, rest = parts[0], parts[1] if len(parts) > 1 else ""
            boundary, issues = freetext.lateral(outline, navaids, shorter=True)
            if issues or not boundary:
                problems += [f"SECTOR {m[1]}: {i}" for i in issues]
                continue
            volumes = []
            for name, description, limits_text in _areas(rest):
                label = f"SECTOR {m[1]} {name}"
                limits = freetext.limits(
                    limits_text.replace(" to ", " - "), order="lower-upper"
                )
                if limits is None:
                    problems.append(f"{label}: no vertical limits")
                    continue
                band = BAND.match(description.strip())
                if band:
                    ident = band["station"] or band["s1"]
                    if ident != band["s2"] or ident not in navaids:
                        problems.append(f"{label}: {description}")
                        continue
                    lat, lon = navaids[ident]
                    element = {
                        "kind": "sector",
                        "center": {"latitude": lat, "longitude": lon},
                        "navaid": ident,
                        "inner": float(band["inner"] or 0),
                        "outer": float(band["outer"]),
                        "unit": "NM",
                    }
                    volume = _volume([*boundary, element], limits, name)
                elif description.startswith("from "):
                    # AREA H (from 025432N 1034341E thence along the 90 DME
                    # PU arc to the FIR boundary (024712N 1043337E) …)
                    own, issues = freetext.lateral(
                        description, navaids, shorter=True
                    )
                    if issues or not own:
                        problems += [f"{label}: {i}" for i in issues]
                        continue
                    volume = _volume(own, limits, name)
                else:  # excluding the northern portion of Changi CTR
                    problems.append(f"{label}: not understood: {description}")
                    continue
                if volume is None:
                    problems.append(f"{label}: no polygon")
                    continue
                volumes.append(volume)
            if volumes:
                found.append(
                    {
                        "type": "SECTOR",
                        "name": "SINGAPORE ACC",
                        "designator": m[1],
                        "volumes": volumes,
                    }
                )
            continue
        # TANJUNGPINANG NORTH CONTROL ZONE (CTR); not the AREAS WITHIN
        # JAKARTA FIR WHERE PROVISION OF ATS IS DELEGATED TO SINGAPORE
        named = eaip.name_of([re.sub(r"\s*\((CTR|TMA)\)$", "", heading)])
        if named["type"] not in ("FIR", "TMA", "CTR") or "WITHIN" in heading:
            problems.append(f"{heading}: no type")
            continue
        lateral = [line for line in first if freetext.COORDINATES.search(line)]
        others = [line for line in first if line not in lateral]
        limits = freetext.limits(" / ".join(others))
        label = f"{named['type']} {named['name']}"
        if limits is None:
            problems.append(f"{label}: no vertical limits")
            continue
        boundary, issues = freetext.lateral(" ".join(lateral), navaids)
        if issues or not boundary:
            problems += [f"{label}: {i}" for i in issues]
            continue
        volume = _volume(boundary, limits)
        if volume is None:
            problems.append(f"{label}: crosses itself")
            continue
        entry = {"type": named["type"], "name": named["name"]}
        if named.get("designator"):
            entry["designator"] = named["designator"]
        found.append({**entry, "volumes": [volume]})
    return airspace.identify(found), problems


def airspaces(
    rows: list, navaids: dict, restricted: bool
) -> tuple[list[dict[str, Any]], list[str]]:
    """ENR 5.1 as in the other eAIP, ENR 2.1 by ``enr21``."""
    if restricted:
        return eaip.airspaces(rows, navaids, restricted)
    return enr21(rows, navaids)


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    menu = edition["index"].replace(
        "index-en-GB.html", "eAIP/SG-menu-en-GB.html"
    )
    return eaip.routes_of_menu(
        "Singapore", edition, menu, ("ENR-2.1", "ENR-5.1"), airspaces
    )
