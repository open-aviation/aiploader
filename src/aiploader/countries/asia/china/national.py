"""The national tables of the eAIP of China, as structured data.

The site of the eAIP (https://www.eaipchina.cn, see docs/china.md) shows
some parts of ENR from JavaScript files holding one JSON object each,
``var CTAAREA_AIP = {"list": [...]}``: they are read by stripping the
``var NAME =`` prefix (and the byte order mark) and loading the JSON, never
evaluated.

- ``FLIGHTAREA`` (ENR 2.1.1): the FIR;
- ``CTAAREA`` (ENR 2.1.3): the FIR, each with its CTA, each CTA with its
  sectors (``AR01``…);
- ``APPAREA`` (ENR 2.1.5): the FIR, each with its terminal and approach
  control areas (type ``TMA``), each with its sectors (``AP01``…);
- ``RADIONAVAID`` (ENR 4.1): the VOR/DME and NDB en route;
- ``DESIGNATEDPOINT`` (ENR 4.4): the significant points;
- ``DANGEROUSACTIVITYMODEL`` (ENR 5.3.1): the releases of meteorological
  balloons (not read: an upper limit without unit, often no radius).

An area has ``lateralLimit.list``, its points (``N452317 E1152115``) and
text (``National Boundaries``, ``a clockwised arc with radius of 94KM
centered at N363631 E1020202``, ``RWY16L/16R in use at ZBTJ:``), and
``noteVerticalLimit``, its upper and lower limits on two lines separated by
a line of dashes (``QNH 1 500 m`` / ``GND``), in metres.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from aiploader.formats import airspace, freetext

#: N39°07.4′, N36°00′02″, N452317, N38 58.0, N38¡ã55'29.1" (the degree
#: sign of the waypoint lists read as Latin-1): degrees, minutes,
#: seconds
_PART = (
    r"(\d{{{0}}})(?:[^\d\s.'\"NSEW-]{{1,3}}|\s)?(\d{{2}}(?:\.\d+)?)[′']?"
    r"(?:(\d{{2}}(?:\.\d+)?)[″\"]?)?"
)
POSITION = re.compile(
    rf"([NS])\s?{_PART.format(2)}\s*[,/-]?\s*([EW])\s?{_PART.format(3)}"
)
LATITUDE = re.compile(rf"([NS])\s?{_PART.format(2)}")
LONGITUDE = re.compile(rf"([EW])\s?{_PART.format(3)}")
#: the line between the upper and the lower limit
SEPARATOR = re.compile(r"^[\s—–─\-_]+$")
#: a condition before the points of a sector
CONDITION = re.compile(r"\bin use at [A-Z]{4}\b|:\s*$")
ARC = re.compile(
    r"\b(?P<anti>anti|counter)?[-\s]?clockwised? arc with (?:a )?radius of "
    r"(?P<radius>\d+(?:\.\d+)?)\s*(?P<unit>KM|NM|M)\b.*?\bcent(?:er|re)(?:e?d)? "
    r"(?:at|on)\b(?P<centre>.*)$",
    re.IGNORECASE,
)
CIRCLE = re.compile(
    r"\bcircle with (?:a )?radius of (?P<radius>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>KM|NM|M)\b.*?\bcent(?:er|re)(?:e?d)? (?:at|on)\b(?P<centre>.*)$",
    re.IGNORECASE,
)
BORDER = re.compile(r"\bboundar(?:y|ies)\b", re.IGNORECASE)
CJK = re.compile(r"[　-鿿＀-￯]")


def load(path: Path) -> Any:
    """The object of a ``var NAME = {...}`` file, as JSON (not evaluated)."""
    text = path.read_text(encoding="utf-8-sig").strip()
    match = re.match(r"^var\s+(\w+)\s*=\s*", text)
    if match is None:
        raise ValueError(f"{path}: not a 'var NAME = ...' file")
    return json.loads(text[match.end() :].rstrip().rstrip(";"))


def name(path: Path) -> None | str:
    """The name of the variable of a file (``APPAREA_AIP``), else None."""
    with path.open(encoding="utf-8-sig") as f:
        match = re.match(r"^\s*var\s+(\w+)\s*=", f.read(200))
    return match[1] if match else None


def _degrees(d: str, m: str, s: None | str, side: str) -> float:
    value = int(d) + float(m) / 60 + float(s or 0) / 3600
    return round(-value if side in "SW" else value, 7)


def position(text: str) -> None | tuple[float, float]:
    """The latitude and longitude of a text (the first found)."""
    match = POSITION.search(text)
    if match is None:
        return None
    h1, d1, m1, s1, h2, d2, m2, s2 = match.groups()
    return _degrees(d1, m1, s1, h1), _degrees(d2, m2, s2, h2)


def latitude(text: str) -> None | float:
    match = LATITUDE.search(text)
    return _degrees(match[2], match[3], match[4], match[1]) if match else None


def longitude(text: str) -> None | float:
    match = LONGITUDE.search(text)
    return _degrees(match[2], match[3], match[4], match[1]) if match else None


def english(note: None | str) -> None | str:
    """The lines of a note without Chinese characters (the notes are in
    Chinese, then in English)."""
    lines = [
        " ".join(line.split())
        for line in (note or "").splitlines()
        if line.strip() and not CJK.search(line)
    ]
    return " ".join(lines) or None


# -- points ------------------------------------------------------------------


def navaids(content: Any) -> list[dict[str, Any]]:
    """The navaids of RADIONAVAID: ident, kind (``VOR/DME``, ``NDB``),
    position, name, frequency, channel."""
    found = []
    for e in content["list"]:
        lat, lon = (
            latitude(e.get("latitude") or ""),
            longitude(e.get("longitude") or ""),
        )
        if not e.get("designator") or lat is None or lon is None:
            continue
        found.append(
            {
                "ident": e["designator"].strip(),
                "kind": (e.get("type") or "navaid").strip(),
                "latitude": lat,
                "longitude": lon,
                "name": (e.get("nameEn") or "").strip() or None,
                "frequency": (e.get("frequency") or "").strip() or None,
                "channel": (e.get("channel") or "").strip() or None,
                "usage": (e.get("purpose") or "").strip() or None,
            }
        )
    return found


def designated(content: Any) -> list[dict[str, Any]]:
    """The significant points of DESIGNATEDPOINT: ident, position, routes."""
    found = []
    for e in content["list"]:
        lat, lon = (
            latitude(e.get("latitude") or ""),
            longitude(e.get("longitude") or ""),
        )
        if not e.get("designator") or lat is None or lon is None:
            continue
        found.append(
            {
                "ident": e["designator"].strip(),
                "kind": "waypoint",
                "latitude": lat,
                "longitude": lon,
                "routes": (e.get("routeName") or "").strip() or None,
            }
        )
    return found


# -- airspaces ---------------------------------------------------------------


def _limit(text: str) -> None | dict[str, Any]:
    """A limit of noteVerticalLimit: ``6 000 m``, ``QNH 2 700 m`` (an
    altitude), ``QNE 4 500 m`` (a standard pressure altitude, in metres:
    reference ``STD``), ``GND``; ``(exclusive)`` is kept in the text."""
    text = " ".join(text.split()).rstrip(",")
    found = freetext.limit(text)
    if found is None:
        return None
    exclusive = re.search(r"\((?:exclusive|不含)\)", text, re.IGNORECASE)
    if re.match(r"^QNE\b", text) and found.get("unit") == "M":
        found = {**found, "text": f"{found['value']}m STD", "reference": "STD"}
    if exclusive:
        found = {**found, "text": f"{found['text']} (exclusive)"}
    return found


def vertical(note: None | str) -> tuple[None | tuple, None | str]:
    """The upper and lower limits of a noteVerticalLimit, or the problem.
    Limits depending on the area (``In area: … Other area: …``) are not
    read."""
    if not note:
        return None, "no vertical limits"
    if re.search(r"\bIn area\b|\bOther area\b", note, re.IGNORECASE):
        return None, "vertical limits by area"
    lines = [line.strip() for line in note.splitlines() if line.strip()]
    separators = [i for i, line in enumerate(lines) if SEPARATOR.match(line)]
    if len(separators) != 1:
        return None, f"vertical limits not understood: {note[:60]!r}"
    i = separators[0]
    upper = _limit(" ".join(lines[:i])) if lines[:i] else None
    lower = _limit(" ".join(lines[i + 1 :])) if lines[i + 1 :] else None
    if upper is None or lower is None:
        return None, f"vertical limits not understood: {note[:60]!r}"
    return (upper, lower), None


def _centre(
    text: str, navaids: dict[str, tuple[float, float]]
) -> None | tuple[float, float]:
    """The centre of an arc or a circle: its coordinates, else the navaid
    named (``Fuzhou VOR 'FOC'``)."""
    if (found := position(text)) is not None:
        return found
    for word in re.findall(r"\b[A-Z]{2,3}\b", text):
        if word in navaids and word not in ("VOR", "DME", "NDB", "ARP"):
            return navaids[word]
    return None


def lateral(
    values: list[str], navaids: None | dict[str, tuple[float, float]] = None
) -> tuple[list[dict], list[str], list[str]]:
    """The elements of a lateralLimit (``aiploader.formats.airspace``), the
    conditions written before the points (``RWY16L/16R in use at ZBTJ:``)
    and the problems found. An arc published over two entries (``an
    anticlockwised arc with radius`` / ``of 30km centered at …``) is read
    as one. A circle (``A circle with radius of 74km centered at Fuzhou
    VOR 'FOC'``) is alone; a centre may be a navaid of ``navaids``."""
    navaids = navaids or {}
    elements: list[dict[str, Any]] = []
    conditions: list[str] = []
    problems: list[str] = []
    pending = ""
    for raw in values:
        value = " ".join((raw or "").split())
        if not value:
            continue
        if pending:
            value, pending = f"{pending} {value}", ""
        point = position(value) if POSITION.fullmatch(value) else None
        if point is not None:
            elements.append(
                {"kind": "point", "latitude": point[0], "longitude": point[1]}
            )
        elif CONDITION.search(value) and not elements:
            conditions.append(value.rstrip(":").strip())
        elif BORDER.search(value):
            elements.append({"kind": "border", "name": value})
        elif (circle := CIRCLE.search(value)) is not None:
            centre = _centre(circle["centre"], navaids)
            if centre is None:
                problems.append(f"circle not understood: {value[:100]}")
                continue
            elements.append(
                {
                    "kind": "circle",
                    "center": {"latitude": centre[0], "longitude": centre[1]},
                    "radius": float(circle["radius"]),
                    "unit": circle["unit"].upper(),
                }
            )
        elif re.search(r"\barc\b", value, re.IGNORECASE):
            match = ARC.search(value)
            if match is None and not POSITION.search(value):
                pending = value  # the rest of the arc in the next entry
                continue
            centre = _centre(match["centre"], navaids) if match else None
            if match is None or centre is None:
                problems.append(f"arc not understood: {value[:100]}")
                continue
            unit = match["unit"].upper()
            elements.append(
                {
                    "kind": "arc",
                    "direction": "counterclockwise"
                    if match["anti"]
                    else "clockwise",
                    "center": {"latitude": centre[0], "longitude": centre[1]},
                    "radius": float(match["radius"]),
                    "unit": unit,
                }
            )
        else:
            problems.append(f"not understood: {value[:100]}")
    if pending:
        problems.append(f"arc not understood: {pending[:100]}")
    circles = [e for e in elements if e["kind"] == "circle"]
    if circles and len(elements) > 1:
        problems.append("a circle with other elements")
    elif not circles and sum(e["kind"] == "point" for e in elements) < 3:
        problems.append("too few points")
    return elements, conditions, problems


def volume(
    entry: dict[str, Any],
    navaids: None | dict[str, tuple[float, float]] = None,
) -> tuple[Any, list[str]]:
    """The volume of an area of the tables (the volumes, a list, for
    limits by area), or the problems found."""
    values = [
        x.get("value") or ""
        for x in (entry.get("lateralLimit") or {}).get("list") or []
    ]
    boundary, conditions, problems = lateral(values, navaids)
    note = entry.get("noteVerticalLimit")
    areas = None
    if note and AREA.search(note):
        areas, problem = by_area(note)
        limits = None
    else:
        limits, problem = vertical(note)
    if problem:
        problems.append(problem)
    if problems or (limits is None and areas is None):
        return None, problems
    ring = airspace.polygon(boundary)
    if not airspace.simple(ring):
        return None, ["the polygon crosses itself"]
    remarks = [*conditions]
    if note := english(entry.get("note")):
        remarks.append(note)
    if areas is not None:
        pieces, problem = split(ring, areas)
        if problem:
            return None, [problem]
        volumes = []
        for piece_ring, (upper, lower) in pieces:
            piece: dict[str, Any] = {
                "lower": lower,
                "upper": upper,
                "boundary": [
                    {"kind": "point", "latitude": lat, "longitude": lon}
                    for lon, lat in piece_ring[:-1]
                ],
                "polygon": piece_ring,
            }
            if freetext.approximate(boundary):
                piece["approximate"] = True
            if remarks:
                piece["remarks"] = " ".join(remarks)
            volumes.append(piece)
        return volumes, []
    assert limits is not None
    upper, lower = limits
    found: dict[str, Any] = {
        "lower": lower,
        "upper": upper,
        "boundary": boundary,
        "polygon": ring,
    }
    if freetext.approximate(boundary):
        found["approximate"] = True
    if remarks:
        found["remarks"] = " ".join(remarks)
    return found, []


#: an area of the vertical limits of a sector: ``In area:`` (its points
#: follow), ``Other area:`` (the rest of the sector, or points), ``West
#: of`` a line (its two points follow)
AREA = re.compile(
    r"^\s*(In|Other) area\s*[:：]?\s*(.*)$", re.IGNORECASE | re.MULTILINE
)
SIDE = re.compile(r"^\s*(West|East|North|South) of\s*(.*)$", re.IGNORECASE)


def by_area(note: str) -> tuple[None | list[tuple], None | str]:
    """The areas of a noteVerticalLimit ``In area: <points> <upper> ———
    <lower> Other area: <upper> ——— <lower>``, or ``In area: West of
    <point>-<point> <upper> ——— <lower> East of …``: ``(side, points,
    (upper, lower))`` each (``side`` None, ``west``…, points None for the
    other area), or the problem."""
    chunks: list[tuple[None | str, str, list[str]]] = []
    for line in note.splitlines():
        line = line.strip()
        if match := AREA.match(line):
            line = match[2].strip()
            chunks.append((None, match[1].lower(), []))
        if match := SIDE.match(line):
            if chunks and chunks[-1][0] is None and not chunks[-1][2]:
                chunks.pop()  # In area: / West of
            chunks.append((match[1].lower(), "in", []))
            line = match[2].strip()
        if line and chunks:
            chunks[-1][2].append(line)
        elif line:
            return None, f"vertical limits not understood: {line[:60]!r}"
    found: list[tuple] = []
    for side, kind, lines in chunks:
        separators = [
            i for i, line in enumerate(lines) if SEPARATOR.match(line)
        ]
        if len(separators) != 1 or separators[0] < 1:
            return None, f"vertical limits by area not understood: {kind}"
        i = separators[0]
        upper = _limit(lines[i - 1])
        lower = _limit(" ".join(lines[i + 1 :]))
        if upper is None or lower is None:
            return (
                None,
                f"vertical limits by area not understood: {lines[i - 1]!r}",
            )
        points = []
        for value in re.split(r"-(?=\s*[NS]\d)|\n", "\n".join(lines[: i - 1])):
            value = value.strip().rstrip("-").strip()
            if not value:
                continue
            if (where := position(value)) is None or not POSITION.fullmatch(
                value
            ):
                return None, f"area not understood: {value[:60]!r}"
            points.append(where)
        if side is not None and len(points) != 2:
            return None, f"a line of {len(points)} points"
        if side is None and points and len(points) < 3:
            return None, "an area of fewer than 3 points"
        if not points and kind == "in":
            return None, "an area without points"
        found.append((side, points or None, (upper, lower)))
    if not found:
        return None, "vertical limits by area not understood"
    return found, None


def _half(side: str, points: list[tuple[float, float]]) -> Any:
    """The half plane on a side (west…) of the line through two points
    (latitude, longitude), as a large polygon (degrees, longitude first)."""
    from shapely.geometry import Polygon

    (y1, x1), (y2, x2) = points
    dx, dy = x2 - x1, y2 - y1
    norm = (dx * dx + dy * dy) ** 0.5
    dx, dy = dx / norm, dy / norm
    far = 20.0
    a = (x1 - dx * far, y1 - dy * far)
    b = (x2 + dx * far, y2 + dy * far)
    nx, ny = -dy, dx  # perpendicular
    wanted = {
        "west": (-1, 0),
        "east": (1, 0),
        "south": (0, -1),
        "north": (0, 1),
    }
    if nx * wanted[side][0] + ny * wanted[side][1] < 0:
        nx, ny = -nx, -ny
    return Polygon(
        [
            a,
            b,
            (b[0] + nx * far, b[1] + ny * far),
            (a[0] + nx * far, a[1] + ny * far),
        ]
    )


def split(
    ring: list[list[float]], areas: list[tuple]
) -> tuple[list[tuple[list[list[float]], tuple]], None | str]:
    """The pieces of a sector (its ring, [longitude, latitude]) by area:
    the sector within each area with points (or on a side of a line), the
    rest of the sector for the area without points (``Other area``), each
    with its limits; or the problem: areas with the same limits
    overlapping, a part of the sector without limits, a piece with a
    hole."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    sector = Polygon(ring).buffer(0)
    shapes = [
        None
        if points is None
        else _half(side, points)
        if side
        else Polygon([(lon, lat) for lat, lon in points]).buffer(0)
        for side, points, _ in areas
    ]
    given = [s for s in shapes if s is not None]
    covered = unary_union(given) if given else Polygon()
    pieces: list[tuple] = []
    tolerance = 0.001 * sector.area
    for k, (shape, (_, _, limits)) in enumerate(
        zip(shapes, areas, strict=True)
    ):
        if shape is None:
            piece = sector.difference(covered)
        else:
            piece = sector.intersection(shape)
            # areas overlapping one above the other (Chengdu: GND-4 500 m,
            # 4 500-6 000 m) are fine, with the same limits they are not
            for other, (_, _, others) in zip(
                shapes[k + 1 :], areas[k + 1 :], strict=True
            ):
                if (
                    other is not None
                    and others == limits
                    and piece.intersection(other).area > tolerance
                ):
                    return [], "areas of the vertical limits overlapping"
        if piece.area < tolerance:
            continue
        # a polygon, or several (with lines, points: a collection)
        parts = getattr(piece, "geoms", [piece])
        for part in parts:
            if not isinstance(part, Polygon) or part.area < tolerance:
                continue
            if any(Polygon(h).area > tolerance for h in part.interiors):
                return [], "a piece of the sector with a hole"
            exterior = [
                [round(x, 6), round(y, 6)] for x, y in part.exterior.coords
            ]
            pieces.append((exterior, limits))
    if all(s is not None for s in shapes):
        rest = sector.difference(covered)
        if rest.area > tolerance:
            return [], "a part of the sector without vertical limits"
    if not pieces:
        return [], "no piece of the sector in the areas"
    return pieces, None


#: the types of the tables kept, by file: the FIR of FLIGHTAREA only (they
#: are repeated in the other files)
KEEP = {
    "FLIGHTAREA_AIP": {"FIR"},
    "CTAAREA_AIP": {"CTA", "SECTOR"},
    "APPAREA_AIP": {"TMA", "SECTOR"},
}


def airspaces(
    content: Any,
    variable: str,
    navaids: None | dict[str, tuple[float, float]] = None,
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """The airspaces of FLIGHTAREA, CTAAREA or APPAREA, and the areas left
    out with the reason. The id is the type and the location indicator
    (``TMA ZBTJAPP``, ``SECTOR ZBTJAP01N``): unique and stable. A sector is
    named after its area (``Tianjin Approach Control Area AP01``); the
    sectors of an area for each runway configuration have their own
    location indicator (``ZBTJAP01N``, ``ZBTJAP01S``), the configuration in
    ``remarks``. An area with limits by area (``In area: … Other area:
    …``) has a volume per area."""
    kept = KEEP.get(variable, set())
    found: list[dict[str, Any]] = []
    skipped: list[tuple[str, str]] = []

    def walk(entry: dict[str, Any], parent: None | str) -> None:
        kind = (entry.get("type") or "").strip()
        designator = (entry.get("locationIndicator") or "").strip() or None
        label = " ".join((entry.get("nameEn") or "").split())
        title = f"{parent} {label}" if kind == "SECTOR" and parent else label
        if kind in kept:
            result, problems = volume(entry, navaids)
            if result is None:
                skipped.append(
                    (f"{kind} {designator or title}", "; ".join(problems))
                )
            else:
                item: dict[str, Any] = {"type": kind, "name": title}
                if designator:
                    item["designator"] = designator
                item["volumes"] = (
                    result if isinstance(result, list) else [result]
                )
                found.append(item)
        for child in (entry.get("airspace") or {}).get("list") or []:
            walk(child, label if kind != "FIR" else None)

    for entry in content.get("list") or []:
        walk(entry, None)
    return found, skipped


def _without_chinese(text: None | str) -> None | str:
    """A text without its Chinese characters (``每日 Daily: H24`` ->
    ``Daily: H24``), its lines joined, ``-`` lines dropped."""
    lines = [
        " ".join(CJK.sub(" ", line).split())
        for line in (text or "").splitlines()
    ]
    return " ".join(line for line in lines if line and line != "-") or None


def warnings(
    content: Any, navaids: None | dict[str, tuple[float, float]] = None
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """The prohibited, restricted and danger areas of WARNING (ENR 5.1),
    and those left out with the reason. Type ``P``, ``R`` or ``D``, the
    designator as published (``ZB(P)801``); the limits (``20 000`` /
    ``GND``) have no unit: metres, as everywhere in the AIP of China. The
    circles are given in Chinese then in English: the Chinese one is
    left out."""
    found: list[dict[str, Any]] = []
    skipped: list[tuple[str, str]] = []
    for entry in content.get("list") or []:
        kind = (entry.get("type") or "").strip()
        designator = " ".join(
            (entry.get("nameEn") or entry.get("nameCn") or "").split()
        )
        title = f"{kind} {designator}"
        values = [
            x.get("value") or ""
            for x in (entry.get("lateralLimit") or {}).get("list") or []
            if not CJK.search(x.get("value") or "")
        ]
        boundary, _, problems = lateral(values, navaids)
        note = entry.get("noteVerticalLimit") or ""
        # a number without unit: metres
        note = re.sub(
            r"(?<![\w.])(\d[\d ]*\d|\d)(?=\s*(?:\(|$))",
            r"\1 m",
            note,
            flags=re.MULTILINE,
        )
        limits, problem = vertical(note)
        if problem:
            problems.append(problem)
        if problems or limits is None:
            skipped.append((title, "; ".join(problems)))
            continue
        ring = airspace.polygon(boundary)
        if not airspace.simple(ring):
            skipped.append((title, "the polygon crosses itself"))
            continue
        upper, lower = limits
        volume: dict[str, Any] = {
            "lower": lower,
            "upper": upper,
            "boundary": boundary,
            "polygon": ring,
        }
        if remarks := _without_chinese(entry.get("restrictiveClass")):
            volume["remarks"] = remarks
        found.append(
            {
                "type": kind,
                "designator": designator,
                "name": designator,
                "volumes": [volume],
            }
        )
    return found, skipped


# -- routes ------------------------------------------------------------------


def _metres_or_feet(text: None | str) -> None | tuple[int, str]:
    """``5 890`` (metres), ``2 000FT``: the value and its unit."""
    match = re.fullmatch(
        r"\s*(\d[\d ]*)\s*(FT|M)?\s*", text or "", re.IGNORECASE
    )
    if match is None:
        return None
    return int(match[1].replace(" ", "")), (match[2] or "M").upper()


def routes(content: Any) -> list[dict[str, Any]]:
    """The ATS routes of ROUTE (ENR 3): ``designator``, ``points`` (in
    order: ``ident``, ``kind`` (``VOR/DME``, ``NDB``, else ``waypoint``),
    ``latitude``, ``longitude``, ``name``, ``reporting``) and ``segments``
    (between consecutive points: ``navigation`` (``RNAV2``…), ``mea``
    (the minimum flight altitude, metres unless ``mea_unit`` ``FT``),
    ``forward``, ``backward`` (the directions of flight), ``distance``
    (NM; published in kilometres unless ``NM``), ``controlling_unit``).
    ``routePointSegment.list`` alternates points (``type`` 0) and
    segments (``type`` 1)."""
    found = []
    for entry in content.get("list") or []:
        designator = " ".join((entry.get("designator") or "").split())
        items = (entry.get("routePointSegment") or {}).get("list") or []
        points: list[dict[str, Any]] = []
        segments: list[dict[str, Any]] = []
        for item in items:
            if item.get("type") == "0":
                where = position(item.get("coordinate") or "")
                ident = (item.get("sigDesignator") or "").strip()
                if where is None or not ident:
                    points = []
                    break
                kind = (item.get("pointType") or "").strip() or "waypoint"
                points.append(
                    {
                        "ident": ident,
                        "kind": kind,
                        "latitude": where[0],
                        "longitude": where[1],
                        "name": (item.get("pointNameEn") or "").strip() or None,
                        "reporting": (item.get("reporting") or "").strip()
                        or None,
                    }
                )
            else:
                segment: dict[str, Any] = {}
                if spec := (item.get("navigationSpecificaiton") or "").strip():
                    segment["navigation"] = spec
                if mea := _metres_or_feet(item.get("minFlightAltitude")):
                    segment["mea"] = mea[0]
                    segment["mea_unit"] = mea[1]
                segment["forward"] = item.get("directionForward") == "1"
                segment["backward"] = item.get("directionBackward") == "1"
                if distance := re.fullmatch(
                    r"\s*(\d+(?:\.\d+)?)\s*(NM|KM)?\s*",
                    item.get("distance") or "",
                    re.IGNORECASE,
                ):
                    value = float(distance[1])
                    if (distance[2] or "KM").upper() == "KM":
                        value /= 1.852
                    segment["distance"] = round(value, 1)
                if unit := (item.get("controllingUnit") or "").strip():
                    segment["controlling_unit"] = unit
                segments.append(segment)
        if (
            not designator
            or len(points) < 2
            or len(segments) != len(points) - 1
        ):
            continue
        found.append(
            {"designator": designator, "points": points, "segments": segments}
        )
    return found
