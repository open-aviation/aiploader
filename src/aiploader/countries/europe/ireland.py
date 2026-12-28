"""The editions and the airspaces of the eAIP of Ireland (AirNav Ireland).

The pages are in the EUROCONTROL format, read as those of the other European
states (``aiploader.countries.europe.eaips``), except the airspaces: ENR 2.1
gives most arcs without their direction (``arc 10NM radius centre 532621N
0061508W``). See ``aiploader.formats.arcs`` and
docs/europe.md.
"""

from __future__ import annotations

import re
from typing import Any

from shapely import Polygon

from aiploader.formats import airspace, arcs, eaip, eaiprows, freetext

INDEX = (
    "https://www.airnav.ie/air-traffic-management/"
    "aeronautical-information-management"
)
MENU = "EI-menu-en-IE.html"
#: the folder of an edition: 2026-11-26-AIRAC, 26-07-09-AIRAC
FOLDER = re.compile(
    r"(?P<base>https?://[^\"']+/(?:20)?(?P<date>\d\d-\d\d-\d\d)"
    r"(?P<airac>-AIRAC)?/html)/index\.html$"
)
CHART = re.compile(
    r"designated for charting reference as (\w)\.", re.IGNORECASE
)


def editions(links: list[str]) -> list[dict[str, Any]]:
    """The editions linked by the page: in effect, future and expired."""
    found = {}
    for link in links:
        if match := FOLDER.match(link):
            day = f"20{match['date']}"
            found[link] = {
                "edition": day + (match["airac"] or ""),
                "effective_date": day,
                "airac": match["airac"] is not None,
                "index": link,
                "menu": f"{match['base']}/eAIP/{MENU}",
            }
    return list(found.values())


def _records(rows: list[eaiprows.Row]) -> list[dict[str, Any]]:
    """The airspaces of a page: the name, the coordinates and the limits are
    in three rows, or in one cell."""
    records: list[dict[str, Any]] = []
    remarks: list[str] = []
    for cells in rows:
        if not cells or not cells[0]:
            continue
        text = " ".join(cells[0])
        start = re.search(
            r"(?:an? )?circle\s?(?:radius )?\d|area contained by|"
            + freetext.COORDINATES.pattern,
            text,
            re.IGNORECASE,
        )
        # ENR 5.1, or a row of its own in ENR 2.1
        area = eaip.AREA.match(text.upper())
        named = re.search(r"\b(?:FIR|UIR|CTA)\b", text) and len(cells) > 2
        if area or named:
            if len(cells) > 2:  # else the cell of the area before (EIR16)
                remarks = cells[-1]
            name = text[: start.start()] if start else text
            records.append({"name": name, "lateral": "", "limits": []})
            records[-1]["remarks"] = remarks
            if area and len(cells) > 1:
                records[-1]["limits"].append((" / ".join(cells[1]), ""))
        if not records:
            continue
        lines = cells[0]
        if start is not None:
            at = text[start.start() :]
            limits = re.search(r"\S+/\s?\S+ (?:- |– )?Class \w", at)
            records[-1]["lateral"] = at[: limits.start()] if limits else at
            lines = [limits[0]] if limits else []
        for line in lines:
            if match := re.match(
                r"(?P<a>.+?)(?: [-–])? Class (?P<class>[A-G](?:/[A-G])*)$",
                line,
            ):
                letter = match["class"] if len(match["class"]) == 1 else ""
                records[-1]["limits"].append((match["a"], letter))
    return records


def airspaces(
    content: bytes, points: list[dict[str, Any]], restricted: bool
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of a page of ENR 2.1 or ENR 5.1, and the problems."""
    fir: None | Polygon = None
    rows: list[eaiprows.Row] = []
    problems: list[str] = []
    for record in _records(eaiprows.table_rows(content)):
        chart = CHART.search(record["name"])
        name = CHART.sub("", record["name"]).strip(" -.,").upper()
        name = name.replace("UIR/UTA", "UIR")
        remarks = ([chart[0]] if chart else []) + record["remarks"]
        lateral, problem = arcs.directed(record["lateral"], fir)
        if problem or not lateral:
            problems.append(f"{name}: {problem or 'no lateral limits'}")
            continue
        if name.endswith(" FIR"):
            boundary, _ = freetext.lateral(lateral)
            fir = Polygon(airspace.polygon(boundary))
        if not record["limits"]:
            problems.append(f"{name}: no vertical limits")
        for text, letter in record["limits"]:
            pair = freetext.limits(text)
            if pair is None:
                problems.append(f"{name}: limits not understood: {text}")
                continue
            lines = [name, lateral, f"{pair[0]['text']} / {pair[1]['text']}"]
            rows.append(
                [lines + ([f"Class {letter}"] if letter else []), [], remarks]
            )
    found, more = eaip.airspaces(rows, eaip.navaid_positions(points), True)
    for entry in found:
        for volume in entry["volumes"]:
            if match := CHART.match(volume.get("remarks", "")):
                volume["part"] = match[1]
    return found, problems + more
