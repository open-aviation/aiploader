"""Airspaces published as free text: vertical and lateral limits.

Most AIPs publish their airspaces (ENR 2.1, ENR 5.1, AD 2.17) as text:

- vertical limits: ``FL 245``, ``3 000 ft AMSL``, ``3000 FT ALT``, ``ALT
  5 000 ft``, ``1000 ft AGL``, ``900 M``, ``GND``, ``SFC``, ``UNL``, read
  by ``limit`` into the limits of ``aiploader.formats.airspace``, and two
  of them, ``FL 150 / 3000 FT ALT``, by ``limits``;
- lateral limits: coordinates (``435220N 0510352E``, ``3800N 12400E``,
  ``012359.0N 1034734.1E``) joined by straight lines, arcs (``then along
  the clockwise arc of 30 NM radius centred on PSL DVOR/DME (164613N
  1001729E) to``), circles (``A circle radius 35 NM centered on 435220N
  0510352E``) and borders (``along border KAZAKHSTAN_RUSSIA``, ``along the
  coast line``), read by ``lateral`` into the elements of
  ``aiploader.formats.airspace``. A border has no geometry here: it is a
  straight line, and the volume is approximate.

What is not understood is reported, not guessed: ``lateral`` gives the
problems found with the elements, and the readers of each country skip
the airspaces having one.
"""

from __future__ import annotations

import re
from typing import Any

from . import aixm45, dme

#: latitude and longitude: DDMMSS(.ss)N DDDMMSS(.ss)E, DDMMN DDDMME, or
#: DDMM.mN DDDMM.mE (Thailand)
COORDINATES = re.compile(
    r"(?<![\d.])(\d{2})(\d{2}(?:\.\d+)?)(\d{2}(?:[.,]\d+)?)?\s?([NS])"
    r"[\s,/-]{0,3}"
    r"(\d{3})(\d{2}(?:\.\d+)?)(\d{2}(?:[.,]\d+)?)?\s?([EW])(?![a-z])"
)
#: a radius: 35 NM, 2 KM, 150m, 3000FT, half NM
RADIUS = re.compile(
    r"(?P<value>\d+(?:[.,]\d+)?|half)\s*(?P<unit>NM|KM|M|FT|miles?|DME)\b"
    r"(?:\s*\(\d+\s*M\))?",
    re.IGNORECASE,
)
#: the centre of an arc or a circle, before its coordinates or a navaid
CENTRE = re.compile(
    r"cent(?:re|er)d?|cent(?:re|er) (?:on|at)|\bARP\b"
    # follow the circle radius 30NM from 005511N 1043134E (Singapore)
    r"|\bradius \d+(?:\.\d+)?\s?NM from",
    re.IGNORECASE,
)
ANTICLOCKWISE = re.compile(r"(?:anti|counter)[-\s]?clockwise", re.IGNORECASE)
CLOCKWISE = re.compile(r"clockwise", re.IGNORECASE)
#: an arc between two points: "along the clockwise arc", "clockwise along
#: a circle with a radius of 20NM centered at" (Uzbekistan)
ARC = re.compile(
    r"\barc\b|\b(?:along|follow(?:ing)?) (?:a |the )?circle"
    # then clockwise along 25 NM from HHN DVOR/DME (Thailand)
    r"|\bclockwise along \d+(?:\.\d+)?\s?NM\b",
    re.IGNORECASE,
)
BORDER = re.compile(
    r"\b(?:along|following)\b.*?\b(?:border|boundary|boundaries|coast|"
    r"coast-?line|line|limit)",
    re.IGNORECASE,
)
#: a unit of a radius, in the units of aiploader.formats.airspace
RADIUS_UNITS = {"MILE": "NM", "MILES": "NM", "DME": "NM"}


def number(value: str) -> float:
    return float(value.replace(",", "."))


def coordinates(match: re.Match) -> tuple[float, float]:
    d1, m1, s1, h1, d2, m2, s2, h2 = match.groups()
    lat = int(d1) + number(m1) / 60 + number(s1 or "0") / 3600
    lon = int(d2) + number(m2) / 60 + number(s2 or "0") / 3600
    return (
        round(-lat if h1 == "S" else lat, 7),
        round(-lon if h2 == "W" else lon, 7),
    )


def _thousands(text: str) -> str:
    """1 000 ft, 3,000ft, 1.500 ft: 1000 ft…"""
    return re.sub(r"(?<=\d)[\s,.](?=\d{3}(?!\d))", "", text)


LIMIT = re.compile(
    r"(?P<fl>\bFL\s*(?P<level>\d{2,3}))"
    r"|(?P<unl>\bUNL(?:IMITED|TD)?\b)"
    r"|(?:\b(?P<before>ALT|HGT|HEIGHT)\s*)?(?P<value>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>FT|FEET|M|')(?:\b|(?<=')|(?=GND|SFC|AMSL|AGL))\.?\s*(?P<after>AMSL|MSL|ALT|QNH|AGL|ASFC|AAL|"
    r"QFE|SFC|GND|HGT|ABOVE (?:GND|SFC|GROUND)|HEIGHT)?"
    r"|(?P<surface>\b(?:GND|SFC|SURFACE|GROUND|WATER)\b)"
    r"|(?P<msl>\bMSL\b)",
    re.IGNORECASE,
)


def limit(text: str) -> None | dict[str, Any]:
    """A vertical limit in a text, the first one found: ``FL 245``,
    ``3 000 ft AMSL`` (or ``ALT``, ``QNH``, or no reference: an altitude),
    ``1000 ft AGL`` (or ``ASFC``, ``HGT``: a height), ``GND``, ``SFC``,
    ``MSL``, ``UNL``."""
    match = LIMIT.search(_thousands(text))
    if match is None:
        return None
    if match["fl"]:
        return aixm45.limit("STD", match["level"], "FL")
    if match["unl"]:
        return {"text": "UNL", "reference": "UNL"}
    if match["surface"]:
        return aixm45.limit("HEI", "0", "FT")
    if match["msl"]:
        return {"text": "MSL", "value": 0, "unit": "FT", "reference": "MSL"}
    unit = "M" if match["unit"].upper() == "M" else "FT"
    reference = (match["after"] or match["before"] or "").upper()
    height = reference in (
        *("AGL", "ASFC", "AAL", "QFE", "SFC", "GND", "HGT", "HEIGHT"),
    )
    height = height or reference.startswith("ABOVE")
    value = match["value"]
    value = value.removesuffix(".0")
    return aixm45.limit("HEI" if height else "ALT", value, unit)


def _rank(value: dict[str, Any]) -> None | float:
    """A limit in feet, to compare two of a volume (heights as if the
    surface were at sea level); None for UNL."""
    if value.get("reference") == "UNL":
        return None
    factor = {"FL": 100.0, "FT": 1.0, "M": 3.28084}[value["unit"]]
    return value["value"] * factor


def limits(
    text: str, order: str = "upper/lower", feet: bool = False
) -> None | tuple:
    """The upper and lower limits of a text with both: ``UNL / GND``,
    ``FL 150 / 3000 FT ALT`` (``order`` ``upper/lower``, the order of
    ENR 2.1 and 5.1), or ``3500 FT ALT - FL 245`` (``lower-upper``); the
    two swapped if the upper one is below the other (``SFC - 4 000 ft
    AGL``). With ``feet``, a number without unit is in feet (Korea:
    ``2 500/GND`` under ``Upper limit/Lower limit (ft)``). None if there
    are not two limits."""
    found = []
    # two limits without a separator (Singapore): 750 FTGND, 800 FT ALTGND
    rest = re.sub(r"(FT|ALT|AMSL)(GND|SFC)", r"\1 / \2", _thousands(text))
    if feet:
        rest = re.sub(
            r"(?<![\w.])(\d{3,6})(?![\d.,]|\s*(?:FT|FEET|M|NM|KM)\b)",
            r"\1 FT",
            rest,
            flags=re.IGNORECASE,
        )
    while (match := LIMIT.search(rest)) is not None and len(found) < 2:
        value = limit(match.group(0))
        if value is not None:
            found.append(value)
        rest = rest[match.end() :]
    if len(found) != 2:
        return None
    upper, lower = found if order == "upper/lower" else found[::-1]
    a, b = _rank(upper), _rank(lower)
    if lower.get("reference") == "UNL" or (
        a is not None and b is not None and a < b
    ):
        upper, lower = lower, upper
    return upper, lower


def _radius(text: str) -> None | tuple[float, str]:
    match = RADIUS.search(_thousands(text))
    if match is None:
        return None
    value = 0.5 if match["value"].lower() == "half" else number(match["value"])
    unit = match["unit"].upper()
    if unit == "FT":
        return round(value * 0.3048, 1), "M"
    return value, RADIUS_UNITS.get(unit, unit)


def _navaid(text: str, navaids: dict[str, tuple[float, float]]) -> None | str:
    """The identifier of the navaid named in a text (``PSL DVOR/DME``,
    ``50 DME SJ``): among the words, one of ``navaids``."""
    for word in re.findall(r"\b[A-Z]{2,3}\b", text):
        if word in navaids and word not in ("DME", "VOR", "NDB", "NM", "KM"):
            return word
    return None


def lateral(
    text: str,
    navaids: None | dict[str, tuple[float, float]] = None,
    shorter: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """The lateral limits of a text, as the elements of
    ``aiploader.formats.airspace``, and the problems found (empty if all is
    understood): a circle (``circle``, a radius and a centre), else the
    points, the arcs between two of them and the borders followed. An arc
    centred on a navaid has its identifier (``navaid``). With ``shorter``,
    an arc published without direction (Singapore: ``thence along an arc
    radius 50 DME SJ to``) is the shorter one, of less than 180°."""
    navaids = navaids or {}
    text = " ".join(text.split())
    if re.search(r"\barea between\b", text, re.IGNORECASE):
        # between a line without coordinates and points (Korea: RK P518)
        return [], [f"limited by a line without coordinates: {text[:100]}"]
    matches = list(COORDINATES.finditer(text))
    # the coordinates of a centre: after "centred on", or between brackets
    # after the name of a navaid (PSL DVOR/DME (164613N 1001729E))
    centres = set()
    for i, m in enumerate(matches):
        before = text[matches[i - 1].end() if i else 0 : m.start()]
        keyword = list(CENTRE.finditer(before[-40:]))
        after = before[-40:][keyword[-1].end() :] if keyword else ""
        # not the end of an arc: centred on PSL DVOR/DME to 170000N…
        if (
            keyword
            and not re.search(r"\b(to|then|until)\b", after, re.IGNORECASE)
        ) or (
            before.rstrip().endswith("(")
            and re.search(r"(VOR|DME|NDB|TACAN)", before[-25:])
        ):
            centres.add(i)
    vertices = [m for i, m in enumerate(matches) if i not in centres]
    problems: list[str] = []

    def centre_of(segment: str, start: int, end: int) -> None | dict:
        inside = [
            matches[i] for i in centres if start <= matches[i].start() < end
        ]
        if inside:
            lat, lon = coordinates(inside[0])
            ident = _navaid(segment, navaids)
            if ident is not None and (
                abs(navaids[ident][0] - lat) > 0.01
                or abs(navaids[ident][1] - lon) > 0.01
            ):
                ident = None  # the coordinates of another centre
        elif (ident := _navaid(segment, navaids)) is not None:
            lat, lon = navaids[ident]
        else:
            return None
        found = {"latitude": lat, "longitude": lon}
        return {**found, "navaid": ident} if ident else found

    if (
        len(vertices) == 1
        and not centres
        and re.search(r"\bradius\b|\bwithin\b", text, re.IGNORECASE)
    ):
        # a circle around the only point: Area within 1.6KM radius of
        # 025459N 1014755E (Malaysia)
        centres.add(matches.index(vertices[0]))
        vertices = []
    if re.search(r"\bcircle\b|\bwithin\b|\bradius\b", text, re.IGNORECASE) and (
        len(vertices) == 0
    ):
        radius = _radius(text)
        centre = centre_of(text, 0, len(text))
        if (
            radius is None
            or centre is None
            or len([i for i in centres]) > 1
            or re.search(
                r"two circles|semi-?circle|racetrack", text, re.IGNORECASE
            )
        ):
            return [], [f"circle not understood: {text[:120]}"]
        centre.pop("navaid", None)
        return [
            {
                "kind": "circle",
                "center": centre,
                "radius": radius[0],
                "unit": radius[1],
            }
        ], []
    arcs = ARC.search(text)
    if len(vertices) < (2 if arcs else 3):
        return [], [f"too few points: {text[:120]}"]
    elements: list[dict[str, Any]] = []
    for i, m in enumerate(vertices):
        lat, lon = coordinates(m)
        elements.append({"kind": "point", "latitude": lat, "longitude": lon})
        start = m.end()
        end = vertices[i + 1].start() if i + 1 < len(vertices) else len(text)
        gap = text[start:end]
        if ARC.search(gap):
            radius = _radius(gap)
            centre = centre_of(gap, start, end)
            if ANTICLOCKWISE.search(gap):
                direction = "counterclockwise"
            elif CLOCKWISE.search(gap):
                direction = "clockwise"
            else:
                direction = None
            if direction is None and shorter and centre is not None:
                after = (
                    vertices[i + 1] if i + 1 < len(vertices) else vertices[0]
                )
                direction = dme.shorter(
                    (centre["latitude"], centre["longitude"]),
                    (lat, lon),
                    coordinates(after),
                )
            if radius is None or centre is None or direction is None:
                problems.append(f"arc not understood: {gap.strip()[:100]}")
                continue
            navaid = centre.pop("navaid", None)
            elements.append(
                {
                    "kind": "arc",
                    "direction": direction,
                    "center": centre,
                    "radius": radius[0],
                    "unit": radius[1],
                    **({"navaid": navaid} if navaid else {}),
                }
            )
        elif BORDER.search(gap) or re.search(
            r"\b(border|boundary|coast)", gap, re.IGNORECASE
        ):
            name = re.search(r"\b([A-Z]+(?:_[A-Z]+)+)\b", gap)
            elements.append(
                {
                    "kind": "border",
                    "name": name[1] if name else gap.strip(" -,.–")[:80],
                }
            )
        elif re.search(r"\b(circle|radius|DME|radial)\b", gap, re.IGNORECASE):
            problems.append(f"not understood: {gap.strip()[:100]}")
    return elements, problems


def approximate(boundary: list[dict[str, Any]]) -> bool:
    """Whether a border is a straight line in the polygon (no path)."""
    return any(e["kind"] == "border" and "path" not in e for e in boundary)


def hemisphere_first(text: str, east: bool = False) -> str:
    """Coordinates written N423000.0 E0635000.0 (Uzbekistan) as
    423000.0N 0635000.0E; with ``east``, a longitude without its E
    (N411900.0 0560000.0) is east."""
    letter = "E?" if east else "[EW]"
    return re.sub(
        rf"\b([NS])\s?(\d{{6}}(?:\.\d+)?)\s*({letter})\s?(\d{{7}}(?:\.\d+)?)",
        lambda m: f"{m[2]}{m[1]} {m[4]}{m[3] or 'E'}",
        text,
    )
