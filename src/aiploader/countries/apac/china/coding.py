"""The waypoint list and the database coding tables of an aerodrome of the
eAIP of China (charts ``ZBTJ-9Y01: WAYPOINT LIST`` and ``ZBTJ-9Z01`` to
``9Z15: DATABASE CODING TABLE``), read with ``pdftotext -layout``.

The waypoint list has three columns of ``TJ813  N38°55'29.1"E117°21'01.0"``
(the degree sign of these pages is read as ``¡ã``).

The coding tables follow each other over the pages (a table goes on at
the top of the next page), under the same header::

    Path        Waypoint  Fly   Magnetic    Turn       Altitude  IAS   VPA/TCH  Navigation
    Terminator  ID        over  Course(°)   Direction  (m)       (kt)           Specification

                            RWY16L/16R/34L/34R SID BOTPU-2W
    RWY16L Runway Transition
      CF        TJ931           161                    900                      RNAV1
      TF        TJ933                                            MAX230         RNAV1
    Common
      IF        TJ836                                  3600                     RNAV1

A title (``RWY.. SID|STAR <designator>``, ``RWY16L Approach Transition
TJ919``, ``RWY16L Missed Approach RNAV ILS``, ``RWY16L/16R STAR
Holding(Outbound Distance:10km)``) starts a table, ``RWY16L Runway
Transition`` and ``Common`` its parts. A leg is a line starting with an
ARINC 424 path terminator. Its values are told apart by their form (a
waypoint, ``Y`` for fly-over, ``L`` or ``R`` for the turn, ``MAX230`` for
the speed, ``RNAV1`` for the navigation specification), a number being
the magnetic course or the altitude after the column of its header closest
to it. The altitudes are in metres (in feet under ``Altitude (ft)``), as
published, without the kind of constraint (at, at or above…): the charts
draw it as lines, not text; a window has its limits alone on the lines
above (upper) and below (lower) the leg. Enroute transitions (``PIMOL
Enroute Transition``) are parts as the runway transitions; a radius to fix
leg has its centre and radius in the first column (``RF[RSZ41, 2.1]``).
"""

from __future__ import annotations

import re
from typing import Any

from .national import POSITION, position

PATHS = {
    "IF", "TF", "CF", "DF", "FA", "FC", "FD", "FM", "CA", "CD", "CI", "CR",
    "RF", "AF", "VA", "VD", "VI", "VM", "VR", "PI", "HA", "HF", "HM",
}  # fmt: skip
LEG = re.compile(rf"^\s*({'|'.join(sorted(PATHS))})(?:\s|\[|$)")
# a radius to fix leg: RF[RSZ41, 2.1] (centre, radius in NM)
ARC = re.compile(
    r"^(\s*RF)\[\s*(?P<centre>[A-Z0-9]+)\s*,\s*(?P<radius>[\d.]+)\s*\]"
)
TITLE = re.compile(
    r"^\s*(?P<runways>RWY\s?\d{2}[LRC]?(?:/\d{2}[LRC]?)*)\s+(?P<rest>.+?)\s*$"
)
RUNWAY_TRANSITION = re.compile(
    r"Runway Transition\s*(\(by ATC\))?", re.IGNORECASE
)
ENROUTE = re.compile(r"^\s*(?P<name>[A-Z0-9]{2,5})\s+Enroute Transition\s*$")
PROCEDURE = re.compile(r"^(?P<kind>SID|STAR)\s+(?P<name>[A-Z]{2,5}\s?-?\s?\w+)")
HOLDING = re.compile(r"\bHolding\b", re.IGNORECASE)
OUTBOUND = re.compile(
    r"Outbound Distance\s*:\s*(\d+(?:\.\d+)?)\s*(km|NM)", re.IGNORECASE
)
# RWY34L Approach Transition z NLG, RWY33 Approach TransitionPM101,
# RWY34R Approach Transition NLG(AR): the variant (z), the fix
APPROACH = re.compile(
    r"Approach Transition\s*(?:(?P<variant>[a-z])\s+)?(?P<fix>[A-Z0-9]+)"
)
# RWY16L Missed Approach RNAV ILS/DME z, RWY01 Missed Approach
MISSED = re.compile(
    r"Missed Approach\b(?P<name>.*?(?:\b(?P<variant>[a-z]))?)\s*$"
)
TIME = re.compile(r"Outbound Time\s*:\s*(\d+(?:\.\d+)?)\s*min", re.IGNORECASE)
NAVIGATION = re.compile(r"^(?:RNAV|RNP)[\w.-]*$")
SPEED = re.compile(r"^(MAX|MIN|AT)?(\d{2,3})(?:kt)?$", re.IGNORECASE)
FIX = re.compile(
    r"^(?:[A-Z]{2,3}\d{1,3}[A-Z]?|[A-Z]{5}|[A-Z]{2,3}|RW\d{2}[LRC]?)$"
)
# an altitude alone on its line: the upper limit of the leg below it, the
# lower limit of the leg above it (a window)
ALONE = re.compile(r"^\s*(\d{3,5})\s*$")


def waypoints(text: str) -> dict[str, tuple[float, float]]:
    """The waypoints of a waypoint list: identifier, then coordinates."""
    found: dict[str, tuple[float, float]] = {}
    pattern = re.compile(rf"\b([A-Z][A-Z0-9]{{2,5}})\s+({POSITION.pattern})")
    for match in pattern.finditer(text):
        where = position(match[2])
        if where is not None:
            found[match[1]] = where
    return found


def runways(text: str) -> list[str]:
    """RWY16L/16R/34L/34R -> [16L, 16R, 34L, 34R]."""
    return re.findall(r"\d{2}[LRC]?", text)


def designator(name: str) -> str:
    """The designator of flight plans: BOTPU-2W -> BOTPU2W."""
    return re.sub(r"[\s-]", "", re.sub(r"\(.*?\)", "", name))


def complete(designator_: str, fixes: list[str], sid: bool) -> str:
    """The designator of a SID or STAR named after a five-letter fix, cut
    to the six characters of the navigation databases in the coding tables
    (``IDKE5Y``, the chart's ``IDKEX-5Y``): the fix (the last one of the
    SID, the first one of the STAR, starting with the four letters), then
    the number and letter. Unchanged if no fix, or several, fit."""
    match = re.fullmatch(r"([A-Z]{4})(\d[A-Z]?)", designator_)
    if match is None:
        return designator_
    candidates = [
        f
        for f in fixes
        if len(f) == 5 and f.isalpha() and f.startswith(match[1])
    ]
    if not candidates:
        return designator_
    fix = candidates[-1] if sid else candidates[0]
    if len(set(candidates)) > 1 and fix != (fixes[-1] if sid else fixes[0]):
        return designator_
    return fix + match[2]


def _header(line: str) -> None | dict[str, float]:
    """The centres of the columns of a header line (``Path  Waypoint  Fly
    Magnetic  Turn  Altitude  IAS  Navigation``, ``PT[ARC CTR,  Waypoint``
    on pages with radius to fix legs)."""
    words = {m[0]: (m.start() + m.end()) / 2 for m in re.finditer(r"\S+", line)}
    if not {"Waypoint", "Altitude"} <= set(words):
        return None
    if "Path" not in words and not any(w.startswith("PT[") for w in words):
        return None
    return words


def _leg(line: str, header: dict[str, float], unit: str) -> dict[str, Any]:
    leg: dict[str, Any] = {}
    if arc := ARC.match(line):
        # keep the columns: blank the bracket out
        leg["center"] = arc["centre"]
        leg["radius"] = float(arc["radius"])
        line = arc[1] + " " * (arc.end() - len(arc[1])) + line[arc.end() :]
    tokens = [
        (m[0], (m.start() + m.end()) / 2) for m in re.finditer(r"\S+", line)
    ]
    leg = {"path": tokens[0][0], **leg}
    course_at = header.get("Magnetic", header.get("Course(°)", 0.0))
    altitude_at = header.get("Altitude", 0.0)
    # the waypoint column ends half way to the fly-over one
    fix_before = (
        (header["Waypoint"] + header["Fly"]) / 2
        if "Waypoint" in header and "Fly" in header
        else None
    )
    for value, centre in tokens[1:]:
        if (
            "fix" not in leg
            and fix_before is not None
            and centre < fix_before
            and re.fullmatch(r"[A-Z][A-Z0-9]{1,5}", value)
        ):
            leg["fix"] = value
        elif NAVIGATION.match(value):
            leg["navigation"] = value
        elif value == "Y":
            leg["fly_over"] = True
        elif value in ("L", "R"):
            leg["turn"] = value
        elif (speed := SPEED.match(value)) and speed[1]:
            # at or below (-), at or above (+), as in Japan
            sign = {"MAX": "-", "MIN": "+"}.get(speed[1].upper(), "")
            leg["speed"] = f"{sign}{speed[2]}"
        elif re.fullmatch(r"-?\d+(?:\.\d+)?", value):
            if abs(centre - course_at) < abs(centre - altitude_at):
                leg["course"] = value
            else:
                leg["altitude"] = value
                if unit != "FT":
                    leg["altitude_unit"] = unit
        elif "/" in value or "°" in value:
            leg["vertical_angle"] = value
        elif fix_before is None and "fix" not in leg and FIX.match(value):
            leg["fix"] = value
        else:
            leg.setdefault("remarks", []).append(value)
    if "remarks" in leg:
        leg["remarks"] = " ".join(leg["remarks"])
    return leg


def _window(
    leg: dict[str, Any], upper: None | str, lower: None | str, unit: str
) -> None:
    """An altitude window, its limits above and below the leg: the lower
    limit as the altitude (``+2400``: at or above), the upper one as
    ``altitude_upper`` (at or below)."""
    if lower is not None and "altitude" not in leg:
        leg["altitude"] = f"+{lower}"
    if upper is not None:
        leg["altitude_upper"] = upper
    if unit != "FT":
        leg["altitude_unit"] = unit


def _part(kind: str, **attrs: Any) -> dict[str, Any]:
    return {"kind": kind, **attrs, "legs": []}


def tables(pages: list[str]) -> list[dict[str, Any]]:
    """The tables of the coding pages, in order: ``title``, ``runways``,
    ``parts`` (``kind`` ``runway`` (a runway transition, with its
    ``runways``), ``enroute`` (an enroute transition, with its ``name``),
    ``common`` (the common part, or the whole table without parts), and
    their ``legs``)."""
    found: list[dict[str, Any]] = []
    for page in pages:
        header: None | dict[str, float] = None
        unit = "M"
        lines = page.splitlines()
        for number, line in enumerate(lines):
            if header is None:
                header = _header(line)
                unit = "M"
                continue
            if "(ft)" in line and not LEG.match(line):
                unit = "FT"
            if LEG.match(line):
                if not found:
                    continue
                parts = found[-1]["parts"]
                if not parts:
                    parts.append(_part("common"))
                leg = _leg(line, header, unit)
                above = lines[number - 1] if number else ""
                below = lines[number + 1] if number + 1 < len(lines) else ""
                upper = ALONE.match(above)
                lower = ALONE.match(below)
                if upper or lower:
                    _window(
                        leg,
                        upper[1] if upper else None,
                        lower[1] if lower else None,
                        unit,
                    )
                parts[-1]["legs"].append(leg)
                continue
            stripped = line.strip()
            if stripped == "Common":
                if found:
                    found[-1]["parts"].append(_part("common"))
            elif stripped.startswith("or by ATC"):
                if (
                    found
                    and found[-1]["parts"]
                    and found[-1]["parts"][-1]["legs"]
                ):
                    leg = found[-1]["parts"][-1]["legs"][-1]
                    leg["remarks"] = " ".join(
                        filter(None, [leg.get("remarks"), stripped])
                    )
            elif match := ENROUTE.match(line):
                if found:
                    found[-1]["parts"].append(
                        _part("enroute", name=match["name"])
                    )
            elif match := TITLE.match(line):
                rest = match["rest"]
                if RUNWAY_TRANSITION.fullmatch(rest):
                    if found:
                        found[-1]["parts"].append(
                            _part("runway", runways=runways(match["runways"]))
                        )
                else:
                    found.append(
                        {
                            "title": stripped,
                            "runways": runways(match["runways"]),
                            "rest": rest,
                            "parts": [],
                        }
                    )
            elif stripped.startswith(("Changes:", "Note")):
                header = None  # the end of the page: wait for the next one
    return found


def _sequence(legs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"sequence": i + 1, **leg} for i, leg in enumerate(legs)]


def _join(*parts: list[dict]) -> list[dict]:
    """Parts one after the other: the initial fix of a part that is the
    last fix of the one before, once."""
    joined: list[dict] = []
    for legs in parts:
        if (
            joined
            and legs
            and legs[0]["path"] == "IF"
            and legs[0].get("fix") == joined[-1].get("fix")
        ):
            legs = legs[1:]
        joined.extend(legs)
    return joined


def procedures(pages: list[str], airport: str) -> list[dict[str, Any]]:
    """The procedures of the coding tables of an aerodrome:

    - a SID or STAR per runway of its runway transitions and per enroute
      transition (``transition``): a SID is the runway transition, the
      common part then the enroute transition, a STAR the enroute
      transition, the common part then the runway transition; one for all
      its runways without runway transitions; ``name`` is as published
      (``BOTPU-2W``, ``BUMDU-3H(by ATC)``), ``designator`` as in flight
      plans;
    - an approach (``kind`` ``APPROACH``) per runway and approach
      transition (``RWY16L Approach Transition TJ919``: ``transition``
      ``TJ919``), and one with the missed approach (``RWY16L Missed
      Approach RNAV ILS``: ``designator`` ``RNAV ILS RWY16L``, its legs
      having ``missed``); the final approach segment is not coded;
    - the holdings (``kind`` ``HOLDING``, one per fix: ``RWY16L/16R STAR
      Holding(Outbound Distance:10km)``), the outbound distance as
      ``distance`` (NM, as in the other countries) with the published
      value, or the outbound time as ``time`` (minutes).
    """
    found: list[dict[str, Any]] = []
    for table in tables(pages):
        rest, runways_ = table["rest"], table["runways"]
        parts = table["parts"]
        commons = [p["legs"] for p in parts if p["kind"] == "common"]
        shared = commons[0] if commons else []
        by_runway = [p for p in parts if p["kind"] == "runway"]
        enroutes = [p for p in parts if p["kind"] == "enroute"]
        if HOLDING.search(rest):
            outbound = OUTBOUND.search(rest)
            time = TIME.search(rest)
            for leg in [leg for p in parts for leg in p["legs"]]:
                if outbound:
                    value, unit = float(outbound[1]), outbound[2].upper()
                    nm = value / 1.852 if unit == "KM" else value
                    leg = {
                        **leg,
                        "distance": round(nm, 1),
                        "distance_published": f"{outbound[1]}{outbound[2]}",
                    }
                elif time:
                    leg = {**leg, "time": float(time[1])}
                found.append(
                    {
                        "airport": airport,
                        "kind": "HOLDING",
                        "designator": leg.get("fix"),
                        "name": table["title"],
                        "runways": runways_,
                        "legs": _sequence([leg]),
                    }
                )
            continue
        if procedure := PROCEDURE.match(rest):
            name = procedure["name"].strip()
            full = rest[procedure.start("name") :].strip()
            entry = {
                "airport": airport,
                "kind": procedure["kind"],
                "designator": designator(name),
                "name": full,
            }
            sid = procedure["kind"] == "SID"
            starts = [
                ([runway], p["legs"])
                for p in by_runway
                for runway in p["runways"]
            ] or [(runways_, [])]
            for runways__, legs in starts:
                for enroute in enroutes or [None]:
                    extra = enroute["legs"] if enroute else []
                    order = (
                        (legs, shared, extra) if sid else (extra, shared, legs)
                    )
                    joined = _join(*order)
                    fixes = [leg["fix"] for leg in joined if leg.get("fix")]
                    filed = complete(entry["designator"], fixes, sid)
                    if filed != entry["designator"]:
                        cut = {
                            "designator": filed,
                            "database_designator": entry["designator"],
                        }
                    else:
                        cut = {}
                    found.append(
                        {
                            **entry,
                            **cut,
                            "runways": runways__,
                            **(
                                {"transition": enroute["name"]}
                                if enroute
                                else {}
                            ),
                            "legs": _sequence(joined),
                        }
                    )
            continue
        if match := APPROACH.match(rest):
            for runway in runways_:
                found.append(
                    {
                        "airport": airport,
                        "kind": "APPROACH",
                        "designator": None,
                        "name": table["title"],
                        "runways": [runway],
                        "transition": match["fix"],
                        "_variant": match["variant"],
                        "legs": _sequence(shared),
                    }
                )
            continue
        if match := MISSED.match(rest):
            approach = match["name"].strip()
            for runway in runways_:
                found.append(
                    {
                        "airport": airport,
                        "kind": "APPROACH",
                        "designator": f"{approach} RWY{runway}".strip(),
                        "_variant": match["variant"],
                        "name": table["title"],
                        "runways": [runway],
                        "legs": _sequence(
                            [{**leg, "missed": True} for leg in shared]
                        ),
                    }
                )
            continue
    # the approach transitions take the designator of the approach of their
    # runway (its missed approach)
    # (the same runway and variant: RWY34L Approach Transition z NLG and
    # RWY34L Missed Approach RNP z)
    approaches: dict[tuple, str] = {}
    for p in found:
        if p["kind"] == "APPROACH" and p.get("designator"):
            approaches.setdefault(
                (p["runways"][0], p["_variant"]), p["designator"]
            )
            approaches.setdefault((p["runways"][0], None), p["designator"])
    for p in found:
        if p["kind"] == "APPROACH":
            variant = p.pop("_variant")
            if p["designator"] is None:
                runway = p["runways"][0]
                p["designator"] = (
                    approaches.get((runway, variant))
                    or approaches.get((runway, None))
                    # no missed approach coded: the runway (and variant)
                    or f"RWY{runway}{f' {variant}' if variant else ''}"
                )
    return found
