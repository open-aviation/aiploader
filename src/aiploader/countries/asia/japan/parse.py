"""Instrument procedures (SID, STAR) in the PDF of an aerodrome of the AIP
of Japan.

The words of each page are extracted with their position (pdfplumber). Two
kinds of tables are read:

- the coding tables of RNAV procedures (AD 2.24, "Serial Number, Path
  Descriptor, Waypoint Identifier, ..."), one per runway (or group of
  runways) and per procedure: a leg per serial number, with its ARINC 424
  path terminator (IF, TF, DF, VA, ...), its waypoint, course, distance,
  turn direction, altitude and speed constraints;
- the waypoint coordinates tables ("Waypoint Identifier, Coordinates"), in
  degrees, minutes and seconds (``352108.8N / 1394542.2E``).

A value belongs to the column whose header is the closest horizontally (the
values are centered under their header), and to the leg whose serial number
is the closest vertically: the values of a leg may be printed on two or
three lines, above or below its serial number.

Conventional procedures (not RNAV) have no coding table: they are only
described on the charts, and are not read.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from typing import Any, TypedDict

_log = logging.getLogger(__name__)


class Word(TypedDict):
    text: str
    x0: float
    x1: float
    top: float


NUMBERS = {
    "ONE": "1",
    "TWO": "2",
    "THREE": "3",
    "FOUR": "4",
    "FIVE": "5",
    "SIX": "6",
    "SEVEN": "7",
    "EIGHT": "8",
    "NINE": "9",
}

# ARINC 424 path terminators
PATHS = {
    "IF", "TF", "CF", "DF", "FA", "FC", "FD", "FM", "CA", "CD", "CI", "CR",
    "RF", "AF", "VA", "VD", "VI", "VM", "VR", "PI", "HA", "HF", "HM",
}  # fmt: skip

# the columns of a coding table, as in the first line of its header
COLUMNS = {
    "Serial": "sequence",
    "Path": "path",
    "Waypoint": "fix",
    "Fly": "fly_over",
    "Course": "course",
    "Magnetic": "magnetic_variation",
    "Distance": "distance",
    "Turn": "turn",
    "Altitude": "altitude",
    "Speed": "speed",
    "Vertical": "vertical_angle",
    "Navigation": "navigation",
}

# the name of a procedure, alone on its line on the pages of coding tables
# (names also appear in the labels of the charts): VAMOS FOUR DEPARTURE,
# TIARA TWO A DEPARTURE, OSHIMA 1A ARRIVAL, OSHIMA L ARRIVAL
NAME = re.compile(
    r"([A-Z]+)"
    r"(?: (ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|\d)([A-Z])?)?"
    r"(?: ([A-Z]))? (DEPARTURE|ARRIVAL)"
)
# the names printed anywhere on a page, maybe several on a line or followed
# by other words: CARDS SOUTH ARRIVAL / CHESS SOUTH ARRIVAL, KINKOH ARRIVAL
# RNAV 1 (the pages of coding tables do not always have the name alone on a
# line)
NAMES = re.compile(
    r"\b([A-Z]+)"
    r"(?: (?:NORTH|SOUTH|EAST|WEST|NIGHT))?"
    r"(?: (?:ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|\d)[A-Z]?)?"
    r"(?: [A-Z])? (?:DEPARTURE|ARRIVAL)\b"
)
# words of the headers of other tables, ending a coding table
STOP = {"Serial", "Identifier", "Direction", "Coordinates"}
# a transition of a procedure, alone on its line above its coding table
TRANSITION = re.compile(r"([A-Z][A-Z0-9]+) TRANSITION")
RUNWAY = re.compile(r"RWY ?\d{2}[LRC]?(?: ?/ ?(?:RWY ?)?\d{2}[LRC]?)*")
KIND = re.compile(r"RNAV (SID|STAR)")
PAGE = re.compile(r"\b([A-Z]{4}) AD ?2\.24-(SID|STAR)-(\d+)")
# the pages of the other charts (approaches IAC, ...), with coding tables
# too
OTHER_PAGE = re.compile(r"\b[A-Z]{4} AD ?2\.24-(?!SID|STAR)[A-Z]+-\d+")
EFFECTIVE = re.compile(r"\(EFF:(\d{1,2} [A-Z]{3} \d{4})\)")
SERIAL = re.compile(r"\d{3}")
DASHES = {"–", "-", "—"}
# the end of a coding table: a note, a holding table, the next page
END = re.compile(r"^(CHANGE|Note|Hold|Waypoint|Path|Civil Aviation|\*)")


@dataclass
class Leg:
    sequence: int
    path: str
    fix: None | str = None
    fly_over: bool = False
    course: None | str = None  # magnetic, and true in parentheses
    magnetic_variation: None | str = None
    distance: None | float = None  # nautical miles
    turn: None | str = None  # L or R
    altitude: None | str = None  # e.g. +5000, -9000, 13000, +FL150
    speed: None | str = None  # knots, e.g. 230, -250
    vertical_angle: None | str = None
    navigation: None | str = None  # e.g. RNAV1


@dataclass
class Procedure:
    designator: str  # as in flight plans, e.g. VAMOS4
    name: str  # as published, e.g. VAMOS FOUR DEPARTURE
    kind: str  # SID or STAR
    runways: list[str]
    transition: None | str = None  # e.g. MIYAKO, for MIYAKO TRANSITION
    page: None | str = None  # e.g. RJTT AD2.24-SID-14
    effective: None | str = None  # date of the page, e.g. 31 OCT 2024
    legs: list[Leg] = field(default_factory=list)


def designator(name: str) -> str:
    """The designator of a procedure in flight plans, from its name:
    VAMOS FOUR DEPARTURE -> VAMOS4, TIARA TWO A DEPARTURE -> TIARA2A,
    OSHIMA 1A ARRIVAL -> OSHIMA1A, OSHIMA L ARRIVAL -> OSHIMAL."""
    match = NAME.fullmatch(name)
    if match is None:
        return name
    point, number, suffix, letter, _ = match.groups()
    number = NUMBERS.get(number, number) if number else ""
    return point + number + (suffix or "") + (letter or "")


def runways(text: str) -> list[str]:
    """RWY34L/RWY34R -> [34L, 34R]; RWY34R/34L -> [34R, 34L]."""
    return re.findall(r"\d{2}[LRC]?", text)


def is_dash(word: str) -> bool:
    """A dash, for no value (some pages encode it with another glyph)."""
    return (
        word in DASHES
        or (len(word) == 1 and not word.isascii())
        or word.startswith("(cid:")  # a glyph without a character
    )


def center(word: Word) -> float:
    return (word["x0"] + word["x1"]) / 2


def lines(words: Iterable[Word], tolerance: float = 2) -> list[list[Word]]:
    """The words of a page grouped in lines (same top), from left to right."""
    result: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if result and abs(result[-1][0]["top"] - word["top"]) <= tolerance:
            result[-1].append(word)
        else:
            result.append([word])
    return [sorted(line, key=lambda w: w["x0"]) for line in result]


def text(line: list[Word]) -> str:
    return " ".join(w["text"] for w in line)


GLYPH = re.compile(r"\(cid:(\d+)\)")


def glyph(match: re.Match[str]) -> str:
    """A glyph without a character: in the fonts of the AIP of Japan, glyph
    n is the character n + 29 (3 is a space, 20 is 1, 36 is A), and 219 is
    the degree sign; other glyphs are kept (e.g. 20959 for a dash)."""
    n = int(match[1])
    if 3 <= n <= 93:
        return chr(n + 29)
    if n == 219:
        return "°"
    return match[0]


def decode(pages: list[list[Word]]) -> list[list[Word]]:
    """The words of the pages, with the glyphs decoded."""
    return [
        [
            {**w, "text": GLYPH.sub(glyph, w["text"])}
            if "(cid:" in w["text"]
            else w
            for w in words
        ]
        for words in pages
    ]


def header_columns(line: list[Word]) -> list[tuple[float, str]]:
    """The centers of the columns of a coding table, from the first line of
    its header.

    On some pages, a header word is printed with glyphs without characters
    and glued to the next one (``(cid:48)...(cid:70)Distance`` for
    ``Magnetic Distance``): the word is split in proportion to its glyphs.
    """
    result: list[tuple[float, str]] = []
    for word in line:
        if word["text"] in COLUMNS:
            result.append((center(word), COLUMNS[word["text"]]))
            continue
        glyphs = GLYPH.sub("?", word["text"])
        for name, key in COLUMNS.items():
            if not glyphs.endswith(name) or glyphs == name:
                continue
            prefix = glyphs[: -len(name)]
            width = (word["x1"] - word["x0"]) / len(glyphs)
            result.append((word["x1"] - width * len(name) / 2, key))
            if prefix in COLUMNS:  # MagneticDistance
                result.append(
                    (word["x0"] + width * len(prefix) / 2, COLUMNS[prefix])
                )
            # the prefix: a column with as many glyphs
            elif set(prefix) == {"?"}:
                found = [k for n, k in COLUMNS.items() if len(n) == len(prefix)]
                missing = [k for k in found if k not in (c for _, c in result)]
                if missing:
                    result.append(
                        (word["x0"] + width * len(prefix) / 2, missing[0])
                    )
            break
    # the first glued column may come after the next ones: sort by position
    return sorted(result)


def constraint(text: None | str) -> None | str:
    """An altitude or a speed as printed: the characters of a word printed
    twice, interleaved (`++66000000` is `+6000`), and the digits of a value
    split in two words (`-23 0` is `-230`) put together."""
    if text is None:
        return None
    # a sign printed twice: 1100 is a value, ++1100 is +10
    doubled = text[:2] in ("++", "--")
    if doubled and len(text) % 2 == 0 and text[::2] == text[1::2]:
        text = text[::2]
    if re.fullmatch(r"[+-]?\d+ \d+", text):
        text = text.replace(" ", "")
    return text


def legs(rows: list[list[Word]], header: list[Word]) -> list[Leg]:
    """The legs of a coding table, from the lines below its header."""
    columns = header_columns(header)
    serial_x = next(x for x, key in columns if key == "sequence")
    serials = [
        w
        for row in rows
        for w in row
        if SERIAL.fullmatch(w["text"]) and abs(center(w) - serial_x) < 12
    ]
    if not serials:
        return []
    values: dict[int, dict[str, list[str]]] = {
        id(s): {"sequence": [s["text"]]} for s in serials
    }
    for row in rows:
        for word in row:
            if any(word is s for s in serials) or is_dash(word["text"]):
                continue
            _, key = min(columns, key=lambda c: abs(c[0] - center(word)))
            if key == "sequence":
                continue
            serial = min(serials, key=lambda s: abs(s["top"] - word["top"]))
            values[id(serial)].setdefault(key, []).append(word["text"])

    result = []
    for serial in serials:
        v = values[id(serial)]

        def get(key: str, v: dict[str, list[str]] = v) -> None | str:
            return " ".join(v[key]) if key in v else None

        path = get("path")
        if path not in PATHS:
            continue
        distance = get("distance")
        try:
            nm = float(distance) if distance else None
        except ValueError:
            nm = None
        altitude = constraint(get("altitude"))
        speed = constraint(get("speed"))
        # an altitude printed under the column of the speeds (RJGG CHITA3:
        # +500), when the altitude column is empty
        match = re.fullmatch(r"[+-]?(\d+)", speed or "")
        if altitude is None and match and int(match[1]) > 400:
            altitude, speed = speed, None
        result.append(
            Leg(
                sequence=int(serial["text"]),
                path=path,
                fix=get("fix"),
                fly_over=get("fly_over") == "Y",
                course=get("course"),
                magnetic_variation=get("magnetic_variation"),
                distance=nm,
                turn=get("turn"),
                altitude=altitude,
                speed=speed,
                vertical_angle=get("vertical_angle"),
                navigation=get("navigation"),
            )
        )
    return result


def named(
    name: None | str,
    here: bool,
    candidates: list[str],
    kind: None | str,
    transition: None | str,
    fixes: list[str],
    known: dict[str, set[str]],
) -> None | str:
    """The name of a coding table, given the last name alone on its line
    (maybe on a previous page), the names printed on its page and the fixes
    of the tables already named:

    - the last name alone on its line, if on the same page;
    - else the name printed on the page with the first fix of a STAR or the
      last fix of a SID, else one with any of its fixes;
    - else the last name, if its point is a fix of the table;
    - else the only name printed on the page (OSHIMA NIGHT ARRIVAL from
      XAC, TOI ONE DEPARTURE: a navaid names the procedure);
    - else the last name, or the latest procedure, that the table joins (a
      table continued on the next page, transitions on their own page):
      the last fix of a SID or the first of its transitions, the first fix
      of a STAR or the last of its transitions, among their fixes.
    """

    def point(name: str) -> str:
        return name.split(" ")[0]

    if name is not None and here:
        return name
    if fixes:
        end = fixes[0] if kind == "STAR" else fixes[-1]
        for candidate in candidates:
            if point(candidate) == end:
                return candidate
    for candidate in candidates:
        if point(candidate) in fixes:
            return candidate
    if name is not None and point(name) in fixes:
        return name
    if len(set(candidates)) == 1:
        return candidates[0]
    if fixes:
        joins = (kind == "STAR") == (transition is None)
        anchor = fixes[0] if joins else fixes[-1]
        # the last name first, then the latest procedures
        for previous in ([name] if name else []) + list(reversed(known)):
            same_kind = previous.endswith("ARRIVAL") == (kind == "STAR")
            if same_kind and anchor in known.get(previous, set()):
                return previous
    return None


def coding_tables(pages: Iterable[list[Word]]) -> Iterator[Procedure]:
    """The coding tables of the RNAV procedures, in the order of the pages.

    A table takes the last name alone on its line, on its page or the
    previous ones, unless that name is on another page and none of its
    fixes: then the name printed elsewhere on its page with its fixes
    (some pages have no name alone on a line, and the last one is that of
    another procedure). A table with no name is left out."""
    name, kind, page, effective, runway = None, None, None, None, None
    transition: None | str = None
    here = False  # the name is on the current page
    candidates: list[str] = []
    known: dict[str, set[str]] = {}  # the fixes of the procedures so far
    for words in pages:
        page_lines = lines(words)
        here = False
        candidates = [
            m.group()
            for line in page_lines
            for m in NAMES.finditer(text(line))
            if m[1] != "STANDARD"  # STANDARD ARRIVAL CHART
        ]
        i = 0
        while i < len(page_lines):
            line = page_lines[i]
            content = text(line)
            if OTHER_PAGE.search(content):
                name, kind, page = None, None, None
                break
            if match := PAGE.search(content):
                if kind is not None and match[2] != kind:
                    name = None  # from SID to STAR pages
                page, kind = match.group(), match[2]
            if match := EFFECTIVE.search(content):
                effective = match[1]
            if match := KIND.search(content):
                kind = match[1]
            if NAME.fullmatch(content):
                name, transition, here = content, None, True
            # runways alone on their line (maybe with a note), or after
            # RNAV SID/STAR
            if (match := RUNWAY.search(content)) and (
                content.startswith("RWY") or KIND.search(content)
            ):
                runway, transition = match.group(), None
            if match := TRANSITION.fullmatch(content):
                runway, transition = None, match[1]
            header = line
            if len(header_columns(line)) < 8 or page is None:
                i += 1
                continue
            # the rows of the table: after the two lines of the header,
            # until a note, another table or a large vertical gap
            rows: list[list[Word]] = []
            last = header[0]["top"]
            i += 1
            while i < len(page_lines):
                row = page_lines[i]
                if row[0]["top"] - header[0]["top"] < 14 or (
                    not rows and any(w["text"] in STOP for w in row)
                ):
                    i += 1  # the second line of the header
                    continue
                if (
                    END.match(text(row))
                    # the header of a holding table
                    or any(w["text"] in ("Inbound", "Outbound") for w in row)
                    or len(header_columns(row)) >= 8
                    or row[0]["top"] - last > 40
                    # the title of the next table
                    or text(row).startswith("RWY")
                    or "TRANSITION" in (w["text"] for w in row)
                    # the header of another table
                    or any(w["text"] in STOP for w in row)
                    # a note (*MUST be used for database coding)
                    or any(w["text"].startswith("*") for w in row)
                ):
                    break
                rows.append(row)
                last = row[0]["top"]
                i += 1
            table = legs(rows, header)
            fixes = [leg.fix for leg in table if leg.fix]
            found = named(
                name,
                here,
                [
                    c
                    for c in candidates
                    if c.endswith("ARRIVAL") == (kind == "STAR")
                ],
                kind,
                transition,
                fixes,
                known,
            )
            if found is None:
                _log.warning(f"{page}: no name for the table of {fixes}")
                continue
            if found != name:  # for the tables continued on the next page
                name, here = found, False
            procedure = Procedure(
                designator=designator(name),
                name=name,
                kind=kind or ("SID" if "DEPARTURE" in name else "STAR"),
                runways=runways(runway or ""),
                transition=transition,
                page=page,
                effective=effective,
                legs=table,
            )
            if procedure.legs:
                known[name] = known.pop(name, set()) | set(fixes)
                yield procedure


LATITUDE = re.compile(r"(\d{2})(\d{2})(\d{2}(?:\.\d+)?)([NS])/?")
LONGITUDE = re.compile(r"(\d{3})(\d{2})(\d{2}(?:\.\d+)?)([EW])")
IDENTIFIER = re.compile(r"[A-Z][A-Z0-9]{1,5}")
# words of the tables which look like identifiers
NOT_IDENTIFIERS = re.compile(
    r"H\d+|HX|HO|HJ|HN|VOR|DME|NDB|TACAN|VORTAC|ILS|LOC|GP|MKR|RNAV\d*|RNP\d*"
    r"|RWY.*|THR|ARP|AD|FT|NM|MHZ|KHZ|NIL|SEE|AIP"
)


def identifier(word: Word) -> bool:
    return bool(
        IDENTIFIER.fullmatch(word["text"])
        and not NOT_IDENTIFIERS.fullmatch(word["text"])
    )


def waypoints(pages: Iterable[list[Word]]) -> dict[str, tuple[float, float]]:
    """The coordinates of the waypoints and navaids, in decimal degrees.

    A latitude (352108.8N) is read with its longitude (1394542.2E):

    - in the waypoint tables, the longitude is on the right of the latitude
      (the slash between them is drawn), and the identifier is the closest
      word on the left, a few points higher or lower;
    - in the table of radio navigation aids (AD 2.19), the longitude is on
      the next line (``VOR CHE 116.9MHz H24 424159.65N/``, ``1414110.15E``);
    - on the charts, the label of a waypoint is a stack: identifier,
      latitude, longitude.

    The waypoint tables have priority over the charts (rounded to 0.1").
    """
    result: dict[str, tuple[float, float]] = {}
    rank: dict[str, int] = {}
    for words in pages:
        for word in words:
            if not (lat := LATITUDE.fullmatch(word["text"])):
                continue

            # longitude: on the right, or below
            right = [
                w
                for w in words
                if abs(w["top"] - word["top"]) < 2
                and 0 < w["x0"] - word["x1"] < 30
                and LONGITUDE.fullmatch(w["text"])
            ]
            below = [
                w
                for w in words
                if abs(center(w) - center(word)) < 30
                and 0 < w["top"] - word["top"] < 14
                and LONGITUDE.fullmatch(w["text"])
            ]
            # identifier: on the left, or above
            left = [
                w
                for w in words
                if abs(w["top"] - word["top"]) < 4
                and 0 < word["x0"] - w["x1"] < 200
                and identifier(w)
            ]
            # in the waypoint tables, the identifier is close
            close = [w for w in left if word["x0"] - w["x1"] < 80]
            above = [
                w
                for w in words
                if abs(center(w) - center(word)) < 25
                and 0 < word["top"] - w["top"] < 12
                and identifier(w)
            ]
            if right and close:
                lon_word, name, level = (
                    right[0],
                    max(close, key=lambda w: w["x1"]),
                    0,
                )
            elif below and (close or (left and word["text"].endswith("/"))):
                # longitude on the next line (radio navigation aids, whose
                # identifier is further on the left)
                left = close or left
                lon_word, name, level = (
                    below[0],
                    max(left, key=lambda w: w["x1"]),
                    1,
                )
            elif below and above:  # labels of the charts
                name = min(above, key=lambda w: word["top"] - w["top"])
                lon_word, level = below[0], 2
            else:
                continue
            lon = LONGITUDE.fullmatch(lon_word["text"])
            assert lon is not None
            if rank.get(name["text"], 3) <= level:
                continue
            d, m, s, ns = lat.groups()
            D, M, S, ew = lon.groups()
            latitude = int(d) + int(m) / 60 + float(s) / 3600
            longitude = int(D) + int(M) / 60 + float(S) / 3600
            result[name["text"]] = (
                round(-latitude if ns == "S" else latitude, 6),
                round(-longitude if ew == "W" else longitude, 6),
            )
            rank[name["text"]] = level
    return result


def parse(pages: list[list[Word]], airport: str) -> dict[str, Any]:
    """The procedures and waypoints of an aerodrome."""
    pages = decode(pages)
    return {
        "airport": airport,
        "waypoints": {
            name: list(position)
            for name, position in sorted(waypoints(pages).items())
        },
        "procedures": [asdict(p) for p in coding_tables(pages)],
    }
