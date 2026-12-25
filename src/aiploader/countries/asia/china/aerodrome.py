"""The text part of AD 2 of an aerodrome of the eAIP of China.

The PDF of an aerodrome (``ZBTJ AD 2.1`` to ``AD 2.24``, in Chinese and in
English, one table per section) is read with ``pdftotext -layout``:

- AD 2.1: ``ZBTJ/TSN-天津/滨海 TIANJIN/Binhai``, the ICAO and IATA codes
  and the name;
- AD 2.2: the reference point (``N39°07.4′ E117°20.7′``), the elevation
  (``1.8 m``), the magnetic variation, the type (``CIVIL/4E``);
- AD 2.12: a row per runway: designator, true and magnetic bearings
  (``154.45°GEO``, ``161°MAG``, on the lines around it), dimensions
  (``3200×45``), surface (``CONC``, ``ASPH``), threshold elevation (``THR
  1.3m``). The coordinates of the thresholds are ``Nil`` for ZBTJ: the
  runways have no position;
- AD 2.17: the ATS airspaces, a row each (blocks of lines separated by
  blank lines): the name on the left, the lateral limits next to it, cut at
  any character (``N390900E1171400-N39`` / ``1600E1171400…``), and the
  vertical limits (``600m and below``, ``Above 4000m``);
- AD 2.19: the navaids with coordinates (VOR/DME, NDB); the ILS are given
  relative to the runways only (``341°MAG/320m FM THR16L``) and are not
  read.
"""

from __future__ import annotations

import re
from typing import Any

from aiploader.formats import airspace, aixm45

from .national import LATITUDE, LONGITUDE, latitude, longitude, position

SECTION = re.compile(r"\b([A-Z]{4}) AD 2\.(\d{1,2})\b")
COORDINATE_CHUNK = re.compile(r"^[NSEW0-9 .\-]+$")


def section(text: str, number: int) -> str:
    """The text of section AD 2.<number> (from its title to the next one)."""
    titles = [
        (m.start(), int(m[2]))
        for m in SECTION.finditer(text)
        # a title, not a reference (see AD 2.17)
        if text[m.end() : m.end() + 3].strip()[:1] not in ("", ",")
    ]
    starts = [s for s, n in titles if n == number]
    if not starts:
        return ""
    after = [s for s, n in titles if n > number and s > starts[0]]
    return text[starts[0] : after[0] if after else len(text)]


def airport(text: str) -> None | dict[str, Any]:
    """The aerodrome of AD 2.1 and 2.2: ICAO and IATA codes, name, reference
    point, elevation (metres), magnetic variation, type."""
    head = section(text, 1)
    match = re.search(
        r"\b([A-Z]{4})(?:/([A-Z]{3}))?\s*-\S*\s+([A-Z][A-Za-z/ .'-]+)", head
    )
    data = section(text, 2)
    found = position(data)
    if match is None or found is None:
        return None
    result: dict[str, Any] = {
        "icao": match[1],
        "iata": match[2],
        "name": " ".join(match[3].split()),
        "latitude": found[0],
        "longitude": found[1],
    }
    # ELEV/Reference temperature/Mean low   1.8 m/32.1℃(JUL)/-7.3℃(JAN)
    elevation = re.search(r"ELEV[^\n]*?(-?\d+(?:\.\d+)?)\s?m\b", data)
    if elevation:
        result["elevation"] = float(elevation[1])
        result["elevation_unit"] = "M"
    if variation := re.search(r"\b(\d+(?:\.\d+)?°[EW])\s*\((\d{4})\)", data):
        result["variation"] = f"{variation[1]} ({variation[2]})"
    if kind := re.search(r"\b(CIVIL|MILITARY|JOINT[A-Z /-]*?)/(\w+)", data):
        result["type"] = kind[1]
        result["reference_code"] = kind[2]
    return result


ROW = re.compile(r"^\s*(\d{2}[LRC]?)\s{2,}(\d{3,5})\s?[×xX]\s?(\d{2,3})\b")


def runways(text: str) -> list[dict[str, Any]]:
    """The runways of AD 2.12: a row per runway direction (its designator
    and dimensions on one line), the other values on the lines around it
    (up to the middle of the next row)."""
    lines = section(text, 12).splitlines()
    rows = [i for i, line in enumerate(lines) if ROW.match(line)]
    found = []
    for k, i in enumerate(rows):
        start = (rows[k - 1] + i) // 2 + 1 if k else max(0, i - 3)
        end = (i + rows[k + 1]) // 2 + 1 if k + 1 < len(rows) else i + 12
        block = "\n".join(lines[start:end])
        match = ROW.match(lines[i])
        assert match is not None
        runway: dict[str, Any] = {
            "designator": match[1],
            "length": int(match[2]),
            "width": int(match[3]),
        }
        if true := re.search(r"(\d{1,3}(?:\.\d+)?)°GEO", block):
            runway["true_bearing"] = float(true[1])
        if magnetic := re.search(r"(\d{1,3}(?:\.\d+)?)°MAG", block):
            runway["magnetic_bearing"] = float(magnetic[1])
        surfaces = re.findall(r"\b(CONC|ASPH|GRASS|GRVL|BIT)\b", block)
        if surfaces:
            runway["surface"] = surfaces[-1]
        if threshold := re.search(r"\bTHR (-?\d+(?:\.\d+)?)\s?m\b", block):
            runway["threshold_elevation"] = float(threshold[1])
        if (where := position(block)) is not None:
            runway["latitude"], runway["longitude"] = where
        found.append(runway)
    return found


def _chunks(line: str) -> list[tuple[int, str]]:
    """The pieces of a line separated by two spaces or more, and their
    column."""
    return [(m.start(), m[0]) for m in re.finditer(r"\S+(?: \S+)*", line)]


def _blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = [[]]
    for line in lines:
        if line.strip():
            blocks[-1].append(line)
        elif blocks[-1]:
            blocks.append([])
    return [b for b in blocks if b]


def _coordinates(chunk: str) -> bool:
    """A piece of lateral limits: coordinates, maybe cut anywhere."""
    return bool(COORDINATE_CHUNK.match(chunk) and re.search(r"\d{2}", chunk))


def _vertical(text: str) -> None | tuple[dict, dict]:
    """``600m and below`` (from the surface), ``Above 4000m`` (to UNL),
    ``900m - 3000m``."""
    text = " ".join(text.split())
    unit = r"(\d+(?:\.\d+)?)\s?(m|ft|FT|M)\b"
    if m := re.fullmatch(rf"{unit} (?:and|or) below", text, re.IGNORECASE):
        upper = aixm45.limit("ALT", m[1], m[2].upper())
        return upper, aixm45.limit("HEI", "GND", None)
    if m := re.fullmatch(rf"Above {unit}", text, re.IGNORECASE):
        return {"text": "UNL", "reference": "UNL"}, aixm45.limit(
            "ALT", m[1], m[2].upper()
        )
    if m := re.fullmatch(rf"{unit}\s*[-–]\s*{unit}", text, re.IGNORECASE):
        a = aixm45.limit("ALT", m[1], m[2].upper())
        b = aixm45.limit("ALT", m[3], m[4].upper())
        return (b, a) if float(m[3]) > float(m[1]) else (a, b)
    return None


#: the types of the rows of AD 2.17, from their name
TYPES = {
    "tower control area": "CTR",
    "control zone": "CTR",
    "fuel dumping area": "FUEL DUMPING",
    "prohibited": "P",
    "restricted": "R",
    "danger": "D",
}


def ats_airspace(
    text: str, airport_name: None | str = None
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """The airspaces of AD 2.17 and the rows left out, with the reason. A
    row is a block of lines: the name is the text on the left, the lateral
    limits the pieces made of coordinates (put end to end: they are cut
    anywhere), the vertical limits the pieces after them; the remarks are
    on the right. The airspace is named after the city of the aerodrome
    (``TIANJIN``): the id is ``CTR TIANJIN``."""
    body = section(text, 17).splitlines()
    # the rows start after the line of the column numbers (1 2 3 … 7)
    numbers = [
        i
        for i, line in enumerate(body)
        if re.fullmatch(r"[\s\d]+", line) and re.search(r"\d", line)
    ]
    rows = body[numbers[0] + 1 :] if numbers else body
    city = (airport_name or "").split("/")[0].strip().upper() or None
    found: list[dict[str, Any]] = []
    skipped: list[tuple[str, str]] = []
    for block in _blocks(rows):
        pieces = [piece for line in block for piece in _chunks(line)]
        columns = [c for c, chunk in pieces if _coordinates(chunk)]
        if not columns:
            continue  # the altimeter setting region, a transition level…
        left = min(columns)
        name = [chunk for c, chunk in pieces if c < left]
        lateral = [
            chunk
            for c, chunk in pieces
            if c < left + 10 and _coordinates(chunk)
        ]
        vertical = [chunk for c, chunk in pieces if left + 10 <= c < left + 60]
        remarks = [chunk for c, chunk in pieces if c >= left + 60]
        label = " ".join(name)
        kind = next((t for k, t in TYPES.items() if k in label.lower()), None)
        if kind is None:
            continue
        boundary_text = "".join(lateral)
        points = [p.strip() for p in re.split(r"-(?=\s*[NS]\d)", boundary_text)]
        boundary = []
        for p in points:
            where = position(p)
            if where is None:
                boundary = []
                break
            boundary.append(
                {"kind": "point", "latitude": where[0], "longitude": where[1]}
            )
        limits = _vertical(" ".join(vertical))
        title = f"{kind} {city or label}"
        if len(boundary) < 3:
            skipped.append((title, f"lateral limits: {boundary_text[:80]}"))
            continue
        if limits is None:
            reason = " ".join(vertical) or "no vertical limits"
            skipped.append((title, f"vertical limits: {reason}"))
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
        if remarks:
            volume["remarks"] = " ".join(remarks)
        found.append({"type": kind, "name": city or label, "volumes": [volume]})
    return found, skipped


#: a navaid of AD 2.19: VOR/DME, VOR, DME, NDB, TACAN
KIND = re.compile(r"\b(VOR/DME|VORTAC|TACAN|VOR|DME|NDB)\b")
FREQUENCY = re.compile(r"\b(\d{2,4}(?:\.\d+)?) ?(MHz|kHz|KHZ|MHZ)\b")
CHANNEL = re.compile(r"\bCH ?(\d{1,3}[XY])\b")


def navaids(text: str) -> list[dict[str, Any]]:
    """The navaids of AD 2.19 having coordinates: a block of lines each
    (separated by blank lines), the identifier being the word of two to
    four capitals alone in its column."""
    found = []
    for block in _blocks(section(text, 19).splitlines()):
        joined = "\n".join(block)
        lat_match, lon_match = LATITUDE.search(joined), LONGITUDE.search(joined)
        kind = KIND.search(joined)
        if lat_match is None or lon_match is None or kind is None:
            continue
        lat = latitude(lat_match[0])
        lon = longitude(lon_match[0])
        words = [
            chunk
            for line in block
            for _, chunk in _chunks(line)
            if re.fullmatch(r"[A-Z]{2,4}", chunk)
            and chunk not in ("VOR", "DME", "NDB", "ILS", "CAT", "MHZ", "U/S")
        ]
        if not words or lat is None or lon is None:
            continue
        name = re.match(r"\s*([A-Z][a-z]+(?: [A-Z][a-z]+)*)", block[0])
        name = name or re.search(r"([A-Z][a-z]+(?: [A-Z][a-z]+)*)", joined)
        frequency = FREQUENCY.search(joined)
        channel = CHANNEL.search(joined)
        found.append(
            {
                "ident": words[0],
                "kind": kind[1],
                "latitude": lat,
                "longitude": lon,
                "name": name[1] if name else None,
                "frequency": f"{frequency[1]} {frequency[2]}"
                if frequency
                else None,
                "channel": f"CH {channel[1]}" if channel else None,
                "remarks": "U/S" if re.search(r"\bU/S\b", joined) else None,
            }
        )
    return found
