"""ATS routes (ENR 3) of AIPs published as PDF with a text layer, in the
ICAO layout: a column of points (name, then coordinates on the next lines),
and between two points the track, the distance, the limits.

The text is read with ``pdftotext -layout``. A point is a block of lines
ending with its coordinates. Two consecutive points belong to the same route
when a distance (``40/22`` in Uzbekistan, ``69.8`` in Turkmenistan) is
printed between them, that is between the middles of their blocks: the
routes are cut where there is none. The designator of a route is the one
printed between the end of the previous route and the end of the route
(next to the first point, or in the middle of the route).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

#: N412818.0 E0601154.0 (Uzbekistan); 412036.31N 0594002.58E (Turkmenistan)
COORDINATES = [
    re.compile(
        r"(?P<ns>[NS])(?P<lat>\d{6}(?:\.\d+)?)\s*(?P<ew>[EW])(?P<lon>\d{7}(?:\.\d+)?)"
    ),
    re.compile(
        r"(?P<lat>\d{6}(?:\.\d+)?)(?P<ns>[NS])\s+(?P<lon>\d{7}(?:\.\d+)?)(?P<ew>[EW])"
    ),
]
DISTANCE = re.compile(r"(?<![\d.°/])(\d{1,4}/\d{1,4}|\d{1,4}\.\d)(?![\d.°/])")
# some designators are written with Cyrillic letters (А 87, В 359)
CYRILLIC = str.maketrans("АВЕКМНОРСТХ", "ABEKMHOPCTX")
DESIGNATOR = re.compile(r"^\s{0,3}(U?[A-Z]{1,2})\s?(\d{1,4}[A-Z]?)(?:\s{2,}|$)")
NAVAID = re.compile(r"\b(D?VOR\s?/?\s?DME|VORDME|VORTAC|VOR|DME|TACAN|NDB)\b")
KEYWORDS = re.compile(
    r"^(FIR|TMA|CTA|STATE|BOUNDARY|COP|FL\d|\d|For |see |ACC|FREQ)",
    re.IGNORECASE,
)
HEADER = re.compile(
    r"^\s*(AIP|ENR \d|AIRAC AMDT|«|\d{2} [A-Z]{3} \d{2}|[A-Z]+STAN\b|1\s+2\s+3)"
)
LEFT = 32  # the column of the points


def text(pdf: Path) -> str:
    return subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def degrees(value: str, side: str) -> float:
    digits, _, fraction = value.partition(".")
    width = 2 if len(digits) == 6 else 3
    d, m, s = digits[:width], digits[width : width + 2], digits[width + 2 :]
    result = int(d) + int(m) / 60 + float(f"{s}.{fraction or 0}") / 3600
    return -result if side in "SW" else result


def coordinates(line: str) -> None | re.Match[str]:
    for pattern in COORDINATES:
        if match := pattern.search(line[: LEFT + 10]):
            return match
    return None


def without_coordinates(line: str) -> str:
    for pattern in COORDINATES:
        line = pattern.sub(lambda m: " " * len(m[0]), line)
    return line


def point(block: list[str], match: re.Match[str]) -> dict[str, Any]:
    """A point from the left column of its block of lines."""
    # without the designator of the route printed in the margin
    left = [DESIGNATOR.sub("", line[:LEFT]).strip() for line in block]
    left = [x for x in left if x]
    names = [x for x in left[:-1] if not KEYWORDS.match(x)]
    label = " ".join(left[:-1])
    entry: dict[str, Any] = {}
    if navaid := NAVAID.search(label.upper()):
        ident = re.search(r"\(([A-Z0-9]{2,4})\)", label) or re.search(
            r"\b([A-Z]{2,3})\s*$", label
        )
        kind = re.sub(r"[\s/]", "", navaid[1]).removeprefix("D")
        entry["name"] = ident[1] if ident else names[0].split()[0]
        entry["kind"] = {"VORDME": "VOR/DME"}.get(kind, kind)
        entry["description"] = label
    else:
        entry["name"] = names[0].split()[0] if names else "?"
        entry["kind"] = "waypoint"
    entry["latitude"] = round(degrees(match["lat"], match["ns"]), 7)
    entry["longitude"] = round(degrees(match["lon"], match["ew"]), 7)
    return entry


def parse_routes(content: str) -> list[dict[str, Any]]:
    # without the symbols of the points (private use characters)
    content = re.sub("[\ue000-\uf8ff]", " ", content.translate(CYRILLIC))
    # without the headers and footers of the pages
    lines = [
        "" if HEADER.match(line) else line
        for line in content.replace("\f", "\n").splitlines()
    ]
    # the points: blocks of lines ending with coordinates
    points: list[tuple[int, int, dict[str, Any]]] = []  # first, last line
    previous = -1
    for i, line in enumerate(lines):
        if (match := coordinates(line)) is None:
            continue
        # the name: the topmost text of the left column since the previous
        # point (a few lines above), the lines between being FIR, TMA, etc.
        first = i
        for k in range(i - 1, max(previous, i - 7), -1):
            left = DESIGNATOR.sub("", lines[k][:LEFT]).strip()
            if left and not KEYWORDS.match(left):
                first = k
        points.append((first, i, point(lines[first : i + 1], match)))
        previous = i
    centres = [(a + b) / 2 for a, b, _ in points]
    distances = [
        i
        for i, line in enumerate(lines)
        if DISTANCE.search(without_coordinates(line)[LEFT - 8 : LEFT + 30])
    ]
    designators = [
        (i, f"{m[1]}{m[2]}")
        for i, line in enumerate(lines)
        if (m := DESIGNATOR.match(line))
    ]
    routes: list[list[int]] = []
    for k in range(len(points)):
        linked = k > 0 and any(
            centres[k - 1] < d < centres[k] for d in distances
        )
        if linked:
            routes[-1].append(k)
        else:
            routes.append([k])
    result = []
    end = -1
    for indices in routes:
        last = points[indices[-1]][1]
        names = [d for i, d in designators if end < i <= last + 1]
        end = last
        if len(indices) < 2 or not names:
            continue
        result.append(
            {
                "designator": names[0],
                "points": [points[k][2] for k in indices],
            }
        )
    return result
