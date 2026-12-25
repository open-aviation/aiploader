"""The structured AD 2 of an aerodrome of the eAIP of China.

The site of the eAIP shows AD 2 from a JavaScript file per aerodrome
holding one JSON object, ``var AD_AIP = {"AD_2_1": …, "AD_2_24": …}``
(``<ICAO>/aoi.js``, ``ZBTJ/eaipchina_ZBTJ_AOI.js``), read as the national
tables (``national.load``: the prefix stripped, never evaluated):

- ``AD_2_1``: ``locationIndicatorIcao``, ``designatorIata``, ``nameEn``;
- ``AD_2_2``: ``coordinate`` (``N39°07.4′ E117°20.7′``),
  ``fieldElevation`` (``1.8 m``), ``magneticVariation`` (``7°30′W(2022)``),
  ``controlType`` (``CIVIL``), ``airportClass`` (``4E``, or by runway);
- ``AD_2_12.runwayDirectionCharacter``: a runway direction each:
  ``designator``, ``trueBearing`` (``154.45° GEO``), ``magneticBearing``,
  ``nominalLenWid`` (``3200×45``), ``runWaySurface`` (the surfaces, by
  part), ``elevation`` (``THR 1.3m``), ``coordinate`` (null in every
  aerodrome read: the thresholds have no position);
- ``AD_2_13.declaredDistance``: TORA, TODA, ASDA, LDA by runway direction
  (the first row of each, the others being from intersections);
- ``AD_2_17``: the ATS airspaces, ``designation``, ``noteLateralLimit``
  (``N390900E1171400-N391600E1171400-…``, ``A circle, radius 15km centered
  at AD ARP``, ``arc centered at N223346E1135510, radius 10km``),
  ``noteVerticalLimit`` (``600m and below``, ``SFC-QNH300m (inclusive)``,
  ``Above 4000m``);
- ``AD_2_19``: the navaids, ``type``, ``designator``, ``frequency``,
  ``channel``, ``latitude``, ``longitude`` (none for the ILS, given from
  the runways: not read).
"""

from __future__ import annotations

import re
from typing import Any

from aiploader.formats import airspace, aixm45, dme

from .aerodrome import TYPES
from .national import POSITION, latitude, longitude, position


def _text(value: Any) -> None | str:
    if not isinstance(value, str):
        return None
    return " ".join(value.split()) or None


def _number(text: None | str) -> None | float:
    match = re.search(r"-?\d+(?:\.\d+)?", text or "")
    if match is None:
        return None
    value = float(match[0])
    return int(value) if value.is_integer() else value


def airport(content: dict[str, Any]) -> None | dict[str, Any]:
    """The aerodrome of AD 2.1 and 2.2: ICAO and IATA codes, name, reference
    point, elevation (metres), magnetic variation, type, reference code."""
    head = content.get("AD_2_1") or {}
    data = content.get("AD_2_2") or {}
    icao = _text(head.get("locationIndicatorIcao"))
    where = position(data.get("coordinate") or "")
    if icao is None or where is None:
        return None
    result: dict[str, Any] = {
        "icao": icao,
        "iata": _text(head.get("designatorIata")),
        "name": _text(head.get("nameEn")),
        "latitude": where[0],
        "longitude": where[1],
    }
    if (elevation := _number(data.get("fieldElevation"))) is not None:
        result["elevation"] = elevation
        result["elevation_unit"] = "M"
    if variation := _text(data.get("magneticVariation")):
        result["variation"] = re.sub(r"\s*\(", " (", variation)
    if kind := _text(data.get("controlType")):
        result["type"] = kind
    if code := _text(data.get("airportClass")):
        result["reference_code"] = code
    return result


def runways(content: dict[str, Any]) -> list[dict[str, Any]]:
    """The runway directions of AD 2.12, with the declared distances of AD
    2.13 (metres)."""
    declared: dict[str, dict[str, int]] = {}
    rows = ((content.get("AD_2_13") or {}).get("declaredDistance") or {}).get(
        "list"
    ) or []
    for row in rows:
        designator = _text(row.get("designator"))
        if designator is None or designator in declared:
            continue
        distances = {
            key: int(value)
            for key in ("tora", "toda", "asda", "lda")
            if (value := _number(row.get(key))) is not None
        }
        if distances:
            declared[designator] = distances
    found = []
    table = (content.get("AD_2_12") or {}).get("runwayDirectionCharacter") or {}
    for row in table.get("list") or []:
        designator = _text(row.get("designator"))
        if designator is None:
            continue
        runway: dict[str, Any] = {"designator": designator}
        if size := re.match(
            r"\s*(\d+(?:\.\d+)?)\s*[×xX]\s*(\d+(?:\.\d+)?)",
            row.get("nominalLenWid") or "",
        ):
            runway["length"] = _number(size[1])
            runway["width"] = _number(size[2])
        if (true := _number(row.get("trueBearing"))) is not None:
            runway["true_bearing"] = true
        if (magnetic := _number(row.get("magneticBearing"))) is not None:
            runway["magnetic_bearing"] = magnetic
        surfaces = [
            s["composition"].strip()
            for s in (row.get("runWaySurface") or {}).get("list") or []
            if isinstance(s.get("composition"), str)
            and s["composition"].strip()
        ]
        if surfaces:
            runway["surface"] = "/".join(dict.fromkeys(surfaces))
        for key, field in (
            ("threshold_elevation", "elevation"),
            ("displaced_threshold_elevation", "elevationDTHR"),
            ("touchdown_elevation", "elevationTDZ"),
        ):
            if (value := _number(row.get(field))) is not None:
                runway[key] = value
        if (where := position(row.get("coordinate") or "")) is not None:
            runway["latitude"], runway["longitude"] = where
        runway.update(declared.get(designator, {}))
        found.append(runway)
    return found


def navaids(content: dict[str, Any]) -> list[dict[str, Any]]:
    """The navaids of AD 2.19 with coordinates (VOR/DME, NDB): ident,
    kind, position, name, frequency, channel, usage."""
    found = []
    for row in (content.get("AD_2_19") or {}).get("list") or []:
        ident = _text(row.get("designator"))
        lat = latitude(row.get("latitude") or "")
        lon = longitude(row.get("longitude") or "")
        if ident is None or lat is None or lon is None:
            continue
        found.append(
            {
                "ident": ident,
                "kind": _text(row.get("type")) or "navaid",
                "latitude": lat,
                "longitude": lon,
                "name": _text(row.get("nameEn")),
                "frequency": _text(row.get("frequency")),
                "channel": _text(row.get("channel")),
                "usage": _text(row.get("purpose")),
            }
        )
    return found


_HEIGHT = r"(?:QNH\s*)?(\d+(?:\.\d+)?)\s?m\b(?:\s*\((?:QNH|inclusive)\))?"


def _upper(value: str, exclusive: bool) -> dict[str, Any]:
    limit = aixm45.limit("ALT", value, "M")
    if exclusive:
        limit = {**limit, "text": f"{limit['text']} (exclusive)"}
    return limit


def vertical(text: None | str) -> None | tuple[dict, dict]:
    """The upper and lower limits of AD 2.17: ``600m and below``, ``600m
    MSL(inclusive) and below (include the Airport Maneuvering Area)``,
    ``SFC-600m(QNH)``, ``SFC-QNH1500m(exclusive)`` (from the surface),
    ``Above 4000m``, ``3000m and ABV`` (to UNL)."""
    text = " ".join((text or "").split())
    exclusive = bool(re.search(r"\(exclusive\)", text, re.IGNORECASE))
    surface = aixm45.limit("HEI", "GND", None)
    if m := re.match(
        rf"^{_HEIGHT}(?:\s*MSL)?(?:\s*\((?:in|ex)clusive\))?\s*(?:and|or) below\b",
        text,
        re.IGNORECASE,
    ):
        return _upper(m[1], exclusive), surface
    if m := re.match(
        rf"^(?:SFC|GND)\s*[-–]\s*{_HEIGHT}(?:\s*\((?:in|ex)clusive\))?\s*$",
        text,
        re.IGNORECASE,
    ):
        return _upper(m[1], exclusive), surface
    if m := re.match(
        r"^(?:Above\s+(\d+(?:\.\d+)?)\s?m|(\d+(?:\.\d+)?)\s?m\s+and\s+(?:ABV|above))\s*$",
        text,
        re.IGNORECASE,
    ):
        lower = aixm45.limit("ALT", m[1] or m[2], "M")
        return {"text": "UNL", "reference": "UNL"}, lower
    return None


ARC = re.compile(
    r"^arc cent(?:er|re)(?:e?d)? (?:at|on)\s+(?P<centre>.+?),\s*radius\s*"
    r"(?P<radius>\d+(?:\.\d+)?)\s*(?P<unit>km|NM)\s*$",
    re.IGNORECASE,
)
CIRCLE = re.compile(
    r"^A circle,?\s*(?:with\s+)?radius(?: of)?\s*(?P<radius>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>km|NM)\s*,?\s*cent(?:er|re)(?:e?d)? (?:at|on)\s+(?P<centre>.+?)\.?$",
    re.IGNORECASE,
)


def lateral(
    text: None | str, reference: tuple[float, float]
) -> tuple[list[dict[str, Any]], None | str]:
    """The elements of a noteLateralLimit, or the problem: points, arcs
    (``arc centered at N223346E1135510, radius 10km``, without direction:
    the shorter one), a circle around the reference point of the aerodrome
    (``centered at AD ARP``)."""
    text = " ".join((text or "").split())
    if not text:
        return [], "no lateral limits"
    if circle := CIRCLE.match(text):
        centre = (
            reference
            if re.search(r"\bARP\b", circle["centre"])
            else position(circle["centre"])
        )
        if centre is None:
            return [], f"circle not understood: {text[:80]}"
        return [
            {
                "kind": "circle",
                "center": {"latitude": centre[0], "longitude": centre[1]},
                "radius": float(circle["radius"]),
                "unit": circle["unit"].upper(),
            }
        ], None
    pieces = [p.strip() for p in re.split(r"\s*-\s*(?=[NS]\s?\d|arc\b)", text)]
    elements: list[dict[str, Any]] = []
    arcs: list[int] = []
    for piece in pieces:
        if POSITION.fullmatch(piece) and (where := position(piece)):
            elements.append(
                {"kind": "point", "latitude": where[0], "longitude": where[1]}
            )
        elif arc := ARC.match(piece):
            centre = position(arc["centre"])
            if centre is None or not POSITION.fullmatch(arc["centre"].strip()):
                return [], f"arc not understood: {piece[:80]}"
            arcs.append(len(elements))
            elements.append(
                {
                    "kind": "arc",
                    "center": {"latitude": centre[0], "longitude": centre[1]},
                    "radius": float(arc["radius"]),
                    "unit": arc["unit"].upper(),
                }
            )
        else:
            return [], f"not understood: {piece[:80]}"
    for i in arcs:
        before, after = elements[i - 1], elements[(i + 1) % len(elements)]
        if before["kind"] != "point" or after["kind"] != "point":
            return [], "an arc not between two points"
        centre = elements[i]["center"]
        elements[i]["direction"] = dme.shorter(
            (centre["latitude"], centre["longitude"]),
            (before["latitude"], before["longitude"]),
            (after["latitude"], after["longitude"]),
        )
    if sum(e["kind"] == "point" for e in elements) < 3:
        return [], "too few points"
    return elements, None


def ats_airspace(
    content: dict[str, Any], icao: str, reference: tuple[float, float]
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """The airspaces of AD 2.17 (control zones, fuel dumping, restricted
    areas…), and the rows left out with the reason. The designator is the
    aerodrome (id ``CTR ZBTJ``), the name as published (``Tianjin tower
    control area``)."""
    found: list[dict[str, Any]] = []
    skipped: list[tuple[str, str]] = []
    for row in (content.get("AD_2_17") or {}).get("list") or []:
        label = _text(row.get("designation")) or ""
        kind = next((t for k, t in TYPES.items() if k in label.lower()), None)
        if kind is None:
            continue  # the altimeter setting region…
        title = f"{kind} {icao} ({label})"
        if "fly over" in label.lower():
            skipped.append((title, "a restriction on manoeuvres, no limits"))
            continue
        boundary, problem = lateral(row.get("noteLateralLimit"), reference)
        if problem:
            skipped.append((title, f"lateral limits: {problem}"))
            continue
        limits = vertical(row.get("noteVerticalLimit"))
        if limits is None:
            text = _text(row.get("noteVerticalLimit")) or "none"
            skipped.append((title, f"vertical limits: {text}"))
            continue
        ring = airspace.polygon(boundary)
        if not airspace.simple(ring):
            skipped.append((title, "the polygon crosses itself"))
            continue
        volume: dict[str, Any] = {
            "lower": limits[1],
            "upper": limits[0],
            "boundary": boundary,
            "polygon": ring,
        }
        if note := _text(row.get("note")):
            volume["remarks"] = note
        found.append(
            {
                "type": kind,
                "designator": icao,
                "name": label,
                "volumes": [volume],
            }
        )
    return found, skipped
