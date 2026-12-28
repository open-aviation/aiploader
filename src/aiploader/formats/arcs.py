"""Arcs published without their direction.

Some states (Ireland) describe an arc by its radius and its centre
only: ``arc 10NM radius centre 532621N 0061508W``. ``directed`` finds the
direction, and writes the arcs as ``aiploader.formats.freetext`` reads them.
"""

from __future__ import annotations

import itertools
import re

from shapely import Polygon

from . import airspace, dme, freetext

#: an arc or a whole circle between two points, with its centre
ARC = re.compile(
    r"(?:(?P<first>(?:counter|anti)?[- ]?clockwise) )?(?P<kind>arc|circle)\s*"
    r"(?P<way>(?:counter|anti)?[- ]?clockwise)?\s*"
    r"(?P<radius>\d+(?:\.\d+)?)\s?NM radius "
    r"(?:of|cent(?:ered on|red on|red at|re))"
    rf"[\s,]*(?P<centre>{freetext.COORDINATES.pattern})",
    re.IGNORECASE,
)
#: the ends of an arc are published to the second: how far, in NM, they may
#: be from its radius
TOLERANCE = 0.5
#: the part of an airspace which may be out of the FIR, whose limits are
#: published to the minute
OUTSIDE = 0.02


def _nm(a: tuple[float, float], b: tuple[float, float]) -> float:
    return float(airspace.distance(*a, *b)) / airspace.UNITS["NM"]


def directed(
    lateral: str, fir: None | Polygon
) -> tuple[None | str, None | str]:
    """The lateral limits with the direction of every arc, or why they are
    not understood.

    An arc without direction is the shorter one, unless the airspace is then
    out of the FIR (``Shannon CTA (Donegal)``: most of a circle, cut by the
    border of the FIR). An arc whose ends are not at its radius is a mistake
    in the publication, or in the order of the points."""
    text = " ".join(lateral.split())
    arcs = list(ARC.finditer(text))
    if not arcs:
        return text, None
    centres = {m.start("centre") for m in arcs}
    points = [
        m
        for m in freetext.COORDINATES.finditer(text)
        if m.start() not in centres
    ]
    if not points:
        return text, None  # a circle alone
    choices: list[tuple[str, ...]] = []
    for arc in arcs:
        if arc["kind"].lower() == "circle":
            return None, "a circle and other points"
        before = [m for m in points if m.end() <= arc.start()]
        after = [m for m in points if m.start() >= arc.end()]
        if not before or not after:
            return None, "an arc without its two ends"
        ends = (
            freetext.coordinates(before[-1]),
            freetext.coordinates(after[0]),
        )
        position = freetext.COORDINATES.match(arc["centre"])
        assert position is not None
        centre = freetext.coordinates(position)
        for end in ends:
            if abs(_nm(centre, end) - float(arc["radius"])) > TOLERANCE:
                return None, f"an end is not on the {arc['radius']} NM arc"
        if way := arc["first"] or arc["way"]:
            anti = way.lower().startswith(("anti", "counter"))
            choices.append(("counterclockwise" if anti else "clockwise",))
        else:
            first = dme.shorter(centre, *ends)
            other = {
                "clockwise": "counterclockwise",
                "counterclockwise": "clockwise",
            }[first]
            choices.append((first, other))

    def write(ways: tuple[str, ...]) -> str:
        result, last = "", 0
        for arc, way in zip(arcs, ways, strict=True):
            result += (
                f"{text[last : arc.start()]} {way} arc {arc['radius']} NM "
                f"radius centred on {arc['centre']} to "
            )
            last = arc.end()
        return result + text[last:].lstrip(" ,-")

    # the fewest long arcs first
    candidates = sorted(
        itertools.product(*choices),
        key=lambda ways: sum(
            w != c[0] for w, c in zip(ways, choices, strict=True)
        ),
    )
    for ways in candidates:
        result = write(ways)
        boundary, problems = freetext.lateral(result)
        if problems:
            return None, problems[0]
        ring = airspace.polygon(boundary)
        if not airspace.simple(ring):
            continue
        area = Polygon(ring)
        if fir is None or area.difference(fir).area < OUTSIDE * area.area:
            return result, None
    return None, "no direction of the arcs gives a polygon in the FIR"
