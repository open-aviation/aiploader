"""ATS routes, points and airspaces of the European states publishing their
AIP in PDF only, without registration: Austria, Denmark, North Macedonia and
Romania.

The tables are read by ``aiploader.formats.pdftables``, from the position of
the words. The points, the navaids and the routes have the same layout
everywhere; the tables of airspaces (ENR 2.1, ENR 5.1) do not, with one
function per state here, which gives them in the layout read by
``aiploader.formats.eaip.airspaces``. See docs/europe.md.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import tempfile
import urllib.parse
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from aiploader.formats import airspace, eaip, eaiprows, freetext, pdftables
from aiploader.formats.pdftables import Line, Word

_log = logging.getLogger("aiploader")

Info = dict[str, Any]
Row = list[list[str]]

WIDTH = 1000.0  # wider than any page: no limit on the right

# ----------------------------------------------------- points and routes

POINT = re.compile(r"^\W*([A-Z]{5}) (?=\d{6})")
LATITUDE = re.compile(r"^\d{6}(?:\.\d+)?[NS]$")
LONGITUDE = re.compile(r"^\d{7}(?:\.\d+)?[EW]$")


def _position(match: re.Match[str]) -> dict[str, float]:
    return {
        "latitude": eaip.degrees(*match.groups()[:4]),
        "longitude": eaip.degrees(*match.groups()[4:]),
    }


def points(found: list[Word]) -> list[Info]:
    """The points of ENR 4.4: the name then the coordinates on a line, or
    (North Macedonia) the name between the latitude and the longitude."""
    result = []
    group: dict[str, str] = {}
    for line in pdftables.lines(found, -1, WIDTH):
        position = eaip.COORDINATES.search(line.text)
        if (name := POINT.match(line.text)) and position:
            result.append(
                {"name": name[1], "kind": "waypoint", **_position(position)}
            )
            continue
        first = line.text.split()[0]
        if LATITUDE.match(first):
            group = {"latitude": first}
        elif re.fullmatch(r"[A-Z]{5}", first) and "latitude" in group:
            group.setdefault("name", first)
        elif LONGITUDE.match(first) and "name" in group:
            position = eaip.COORDINATES.search(f"{group['latitude']} {first}")
            if position:
                result.append(
                    {
                        "name": group["name"],
                        "kind": "waypoint",
                        **_position(position),
                    }
                )
            group = {}
    return result


LAT = re.compile(r"(?<!\d)(\d{2}) ?(\d{2}) ?(\d{2}(?:\.\d+)?)([NS])\b")
LON = re.compile(r"(?<!\d)(\d{3}) ?(\d{2}) ?(\d{2}(?:\.\d+)?)([EW])\b")
#: the frequency, else the channel
FREQUENCIES = (
    re.compile(r"\b\d{3,4}(?:\.\d+)? ?[KM]HZ", re.IGNORECASE),
    re.compile(r"\bCH ?\d+[XY]"),
)
NAVAID_KIND = re.compile(rf"(?<![A-Z]){eaip.KIND}(?![A-Z])")
NOT_IDENTIFIER = re.compile(rf"{eaip.KIND}|[MK]HZ|CH|FT|NM|FRA|SID|DOC")


def navaids(found: list[Word]) -> tuple[list[Info], list[str]]:
    """The navaids of ENR 4.1: the name, the identifier, the frequency and
    the latitude on a line, the type and the longitude on the next one, the
    declination below."""
    content = pdftables.lines(found, -1, WIDTH)
    marks = [i for i, line in enumerate(content) if LAT.search(line.text)]
    result: list[Info] = []
    problems: list[str] = []
    last = 0.0  # a VOR/DME has the coordinates of its DME below (Austria)
    name = ""
    for i in marks:
        here = content[i]
        near = sorted(
            (x for x in content if -13 < x.y - here.y < 14),
            key=lambda x: (x.y < here.y - 1, abs(x.y - here.y)),
        )
        latitude = LAT.search(here.text)
        assert latitude is not None
        longitude = next(
            (m for x in near if x.y >= here.y and (m := LON.search(x.text))),
            None,
        )
        kind = next(
            (m for x in near if (m := NAVAID_KIND.search(x.text))), None
        )
        frequency = next(
            (
                m
                for pattern in FREQUENCIES
                for x in near
                if (m := pattern.search(x.text))
            ),
            None,
        )
        identifiers = []
        # on this line or (Austria: VOR of an aerodrome) the one above
        for x in sorted(near, key=lambda x: abs(x.y - here.y)):
            # before the frequency: the remarks have abbreviations too
            before = re.split(r"\d", x.text)[0]
            words = [
                w
                for w in re.findall(r"\b[A-Z]{2,3}\b", before)
                if not NOT_IDENTIFIER.fullmatch(w)
            ]
            if words:
                identifiers.append((words[-1], x))
        if longitude is None or kind is None or not identifiers:
            if not (result and here.y - last < 40):
                problems.append(f"navaid {here.text[:60]}")
            continue
        identifier, line = identifiers[0]
        title = re.split(rf"\b{identifier}\b", line.text)[0].strip()
        title = NAVAID_KIND.sub("", title).strip()
        above = [
            m[1]
            for x in near
            if x.y < here.y and (m := re.match(r"([A-ZÀ-Ž]{4,})\b", x.text))
        ]
        name = title or (above[0] if above else name)
        short = kind[0].replace("/", "")
        entry: Info = {
            "name": identifier,
            "kind": eaip.KINDS.get(short, kind[0]),
            "description": f"{name} {kind[0]}",
            "latitude": eaip.degrees(*latitude.groups()),
            "longitude": eaip.degrees(*longitude.groups()),
        }
        if frequency is not None:
            entry["frequency"] = frequency[0]
        following = [
            x.text.replace("Dekl./Decl.:", "DECL")
            for x in content[i:]
            if x.y - here.y < 40
        ]
        after = [j for j, x in enumerate(following) if j > 0 and LAT.search(x)]
        value = eaip.declination(
            " ".join(following[: after[0]] if after else following)
        )
        if value is not None:
            entry["declination"] = value
        result.append(entry)
        last = here.y
    return result, problems


def routes(found: list[Word], right: float) -> tuple[list[Info], list[str]]:
    """The ATS routes of ENR 3, from the first column of their table (up to
    ``right``): the designator alone on a line, then the name and the
    coordinates of each point on two or three lines."""
    rows: list[Row] = []
    name: list[str] = []
    for line in pdftables.lines(found, -1, right):
        if re.fullmatch(r"[KUST]?[A-Z]\d{1,3}[A-Z]?", line.text):
            rows.append([[line.text]])
            name = []
        elif eaip.COORDINATES.search(line.text):
            # KORSA VOR/, DME (KOR) on two lines
            label = " ".join([*name, line.text]).replace("/ ", "/")
            rows.append([[label]])
            name = []
        elif line.text.startswith("("):
            rows.append([[line.text]])  # (RNAV 1)
            name = []
        else:
            text = eaiprows.SYMBOLS.sub(" ", line.text).strip()
            previous = name[-1] if name else ""
            name = [previous, text] if previous.endswith("/") else [text]
    return eaiprows.routes(rows)


# -------------------------------------------------------------- airspaces

#: the borders followed, as freetext reads them
BORDERS = (
    # then border of SOFIA FIR up to the point of coordinates (Romania)
    (re.compile(r"(?<!along )\bborder of\b"), "along the border of"),
    # …, ODESA FIR up to the point of coordinates (Romania)
    (
        re.compile(r"[-,] ?(?=[A-Z]+ FIR up to)"),
        " - along the border of ",
    ),
    # - Danish-Swedish border - (Denmark)
    (re.compile(r"- (?=[A-Z][a-z]+-[A-Z][a-z]+ border)"), "- along the "),
    (re.compile(r"- (?=FIR boundary)"), "- along the "),
    # a straight line between two points of a parallel (Denmark)
    (re.compile(r"along the latitude \d\d \d\d \d\d[NS] to"), ""),
)


def _row(
    name: str, lateral: str, limits: str, letter: str = "", remarks: str = ""
) -> Row:
    """An airspace, in the layout of ``eaip.airspaces``."""
    for pattern, replacement in BORDERS:
        lateral = pattern.sub(replacement, lateral)
    # 1000 ft GND: above the ground
    limits = re.sub(r"(\d) ?FT GND", r"\1 FT AGL", limits, flags=re.IGNORECASE)
    lines = [name, " ".join(lateral.split()), limits]
    if letter:
        lines.append(f"Class {letter}")
    return [lines, [], [remarks] if remarks else []]


LEVEL = r"(?:FL ?\d+|\d[\d ]* ?(?:FT|ft|M|m)(?: (?:AMSL|MSL|QNH|AGL|GND))?|UNL|GND|SFC|MSL)"
#: a circle cut by a border: limited by FIR boundary (Romania)
LIMITED = re.compile(r"\blimited by\b", re.IGNORECASE)
#: a line of lateral limits without coordinates
LATERAL = re.compile(
    r"\b(?:radius|centred|arc|border|boundary|circle|NM)\b", re.IGNORECASE
)
#: a vertical limit alone on a line, the upper one above the lower one
ALONE = re.compile(rf"^{LEVEL}$")
PAIR = re.compile(rf"(?P<limits>{LEVEL} ?/ ?{LEVEL})")


def _austria_airspaces(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 2.1: ``TMA LOWG 2``, its lateral limits, ``FL245 / 1000 FT AGL``,
    then the limits of each class, ``[C]: FL245 / FL195``."""
    start = re.compile(r"^(FIR|UTA|CTA|TMA|CTR) [A-Z]+( \d+)?$")
    rows: list[Row] = []
    problems: list[str] = []
    column = pdftables.lines(found, -1, 210)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name = re.sub(
            r"^(\w+) ([A-Z]+)(?: (\d+))?$", r"\2 \1 \3", content[0]
        ).strip()
        at = next(
            (
                i
                for i, x in enumerate(content)
                if i
                and " / " in x
                and re.match(rf"^(?:{LEVEL}|Upper State Boundary) / ", x)
            ),
            None,
        )
        if at is None:
            problems.append(f"{name}: no vertical limits")
            continue
        lateral = " ".join(content[1:at])
        # the FIR has no upper limit but the one of the State
        whole = content[at].replace("Upper State Boundary", "UNL")
        # 2500 FT AMSL jedoch mindestens/but at least 1000 FT AGL
        whole = re.sub(r" ?jedoch mindestens.*", "", whole)
        text = " ".join(content[at + 1 :])
        slices = [
            (m[1], re.sub(r" ?jedoch mindestens.*", "", m[2]).strip())
            for m in re.finditer(r"\[([A-G])\]: (.+?)(?=\[|$)", text)
        ]
        slices = [
            (letter, pair["limits"])
            for letter, limits in slices
            if (pair := PAIR.match(limits))
        ]
        ends = [x.strip() for x in whole.split("/")]
        if (
            slices
            and [
                slices[0][1].split("/")[0].strip(),
                slices[-1][1].split("/")[1].strip(),
            ]
            == ends
        ):
            for letter, limits in slices:
                rows.append(_row(name, lateral, limits, letter))
        else:
            letters = set(re.findall(r"\[([A-G])\]", text))
            letter = letters.pop() if len(letters) == 1 else ""
            rows.append(_row(name, lateral, whole, letter))
    return rows, problems


def _austria_areas(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 5.1: ``LOR1 SEIBERSDORF CIV``, the coordinates with the vertical
    limits at the end of a line, then the remarks."""
    start = re.compile(r"^(LO[PRD]\d+\w*) ([^a-z]*?) (?:CIV|MIL|CIV ?/ ?MIL)$")
    rows: list[Row] = []
    problems: list[str] = []
    column = pdftables.lines(found, -1, WIDTH)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name = start.sub(r"\1 \2", content[0])
        lateral, limits = [], []
        for line in content[1:]:
            pair = re.search(rf"{PAIR.pattern}$", line)
            if pair:
                limits.append(pair["limits"])
                line = line[: pair.start()].strip()
            if freetext.COORDINATES.search(line) or LATERAL.search(line):
                lateral.append(line)
            elif line and lateral:
                break  # the remarks
        if len(limits) != 1:
            problems.append(f"{name}: {len(limits)} vertical limits")
            continue
        rows.append(_row(name, " ".join(lateral), limits[0]))
    return rows, problems


def _denmark_airspaces(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 2.1: ``BILLUND TMA``, then ``A.``, its lateral limits, ``FL 105/FL
    75 C`` (a line per class), ``B.``…"""
    start = re.compile(r"^[A-ZÆØÅ]+ (FIR|CTA|TMA|CTR)$")
    limits = re.compile(rf"^({LEVEL} ?/ ?{LEVEL}) ([A-G])\b(.*)$")
    rows: list[Row] = []
    problems: list[str] = []
    fir = ""
    column = pdftables.lines(found, -1, 182)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name, part = content[0], ""
        lateral: list[str] = []
        closed = False
        for line in content[1:]:
            if match := re.match(r"^([A-Z])\.$", line):
                part, lateral, closed = match[1], [], False
            elif match := limits.match(line):
                closed = True
                text = " ".join(lateral)
                if text == "Lateral limits as for FIR." and fir:
                    text = fir
                label = f"{name} {part}".strip()
                if re.search(r"\bas for\b", text):
                    problems.append(f"{label}: {text[:60]}")
                    continue
                if name.endswith("FIR"):
                    fir = text
                rows.append(_row(label, text, match[1], match[2]))
            elif not closed and not line.startswith("("):
                lateral.append(line)
        if not closed:
            problems.append(f"{name}: no vertical limits")
    return rows, problems


def _denmark_areas(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 5.1 and ENR 5.2: the identifier above the name, the lateral
    limits, the upper limit above the lower one."""
    start = re.compile(r"^EK(?:[PRD]|TSA)[A-Z]{0,2}\d+[A-Z]*$")
    rows: list[Row] = []
    problems: list[str] = []
    columns = [
        pdftables.lines(found, left, right)
        for left, right in ((-1, 115), (115, 306), (306, 370))
    ]
    for names, lateral, limits in pdftables.records(
        columns, lambda line: bool(start.match(line.text))
    ):
        name = " ".join(names[:2])
        found_limits = [
            x.strip("- ") for x in limits if ALONE.match(x.strip("- "))
        ]
        # not the text of the pages before the next table
        text = []
        for line in lateral:
            if not (freetext.COORDINATES.search(line) or LATERAL.search(line)):
                break
            text.append(line)
        if len(found_limits) < 2 or not text:
            problems.append(f"{name}: not read")
            continue
        rows.append(_row(name, " ".join(text), " / ".join(found_limits[:2])))
    reserved, more = _denmark_reserved(found)
    return rows + reserved, problems + more


def _denmark_reserved(found: list[Word]) -> tuple[list[Row], list[str]]:
    """The TRA of ENR 5.2: the identifier, the name, the lateral limits and
    ``FL 195/FL 55`` in one column."""
    start = re.compile(r"^EKTRA[A-Z]{2}\d+$")
    rows: list[Row] = []
    problems: list[str] = []
    column = pdftables.lines(found, -1, 182)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name = " ".join(content[:2])
        at = next((i for i, x in enumerate(content) if PAIR.fullmatch(x)), 0)
        if at < 3:
            problems.append(f"{name}: not read")
            continue
        rows.append(_row(name, " ".join(content[2:at]), content[at]))
    return rows, problems


def _macedonia_airspaces(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 2.1: five airspaces, their names written in full."""
    names = {
        "Skopje FIR/UIR": "SKOPJE FIR",
        "Lower Control Area": "SKOPJE CTA",
        "UTA/H": "SKOPJE UTA H",
        "UTA/U": "SKOPJE UTA U",
        "UTA/T": "SKOPJE UTA T",
        "Terminal Control Area": "SKOPJE TMA",
    }
    start = re.compile(
        r"^(Skopje FIR/UIR|(?:Lower|Upper|Terminal) Control Area)"
    )
    rows: list[Row] = []
    problems: list[str] = []
    column = pdftables.lines(found, -1, 170)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        heading = " ".join(content[:2])
        name = next((v for k, v in names.items() if k in heading), "")
        limits = [i for i, x in enumerate(content) if ALONE.match(x)]
        first = next(
            (
                i
                for i, x in enumerate(content)
                if freetext.COORDINATES.search(x)
            ),
            None,
        )
        if not name or len(limits) < 2 or first is None:
            problems.append(f"{heading}: not read")
            continue
        lateral = " ".join(content[first : limits[0]])
        # 421830N 0221434E (RAXAD), 412016N 0212655E (PEP NDB/ DME)
        lateral = re.sub(r"\([^()]*\)", "", lateral)
        letters = re.findall(
            r"\b([A-G])\b",
            " ".join(content[limits[1] + 1 :]).partition("Class of airspace:")[
                2
            ][:25],
        )
        rows.append(
            _row(
                name,
                lateral,
                f"{content[limits[0]]} / {content[limits[1]]}",
                letters[0] if len(letters) == 1 else "",
            )
        )
    return rows, problems


def _macedonia_areas(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 5.1: two areas, in English on the left."""
    start = re.compile(r"^5\.1\.\d Restricted area - (LW R\d+)\b.*$")
    pair = re.compile(
        r"^(\d{2})[oº°](\d{2})(?:[,.](\d))?[’'](?:([\d.]+)'')?([NE])?"
        r"(\d{2,3})[oº°](\d{2})(?:[,.](\d))?[’'](?:([\d.]+)'')?([NE])?$"
    )
    rows: list[Row] = []
    problems: list[str] = []
    column = pdftables.lines(found, -1, WIDTH)
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name = start.sub(r"\1", content[0])
        lateral: list[str] = []
        limits = ""
        wrong = False
        for line in content[1:]:
            if match := pair.match(re.sub(r"\s", "", line)):
                d1, m1, t1, s1, h1, d2, m2, t2, s2, h2 = match.groups()
                if (h1, h2) != ("N", "E"):
                    wrong = True  # 41º57'46.71''E 021º20'38.33''N
                first = s1 or f"{int(t1 or 0) * 6:02d}"
                second = s2 or f"{int(t2 or 0) * 6:02d}"
                lateral.append(f"{d1}{m1}{first}N {int(d2):03d}{m2}{second}E")
            elif not limits and (match := PAIR.search(line)):
                limits = match["limits"]
        if wrong or not lateral or not limits:
            problems.append(f"{name}: coordinates without N and E in order")
            continue
        rows.append(_row(name, " - ".join(lateral), limits))
    return rows, problems


def _romania_airspaces(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 2.1: ``Sector MOPUG 1``, its lateral limits, the upper limit above
    the lower one, ``Class of airspace: C``."""
    start = re.compile(
        r"^(?:Sector [A-Z]+(?: \d+)?|[A-ZĂÂÎȘȚ]+ (?:FIR|CTA|TMA|CTR)(?: \d+)?"
        r"|[A-Z]+ [A-Z]+ SECTOR|DIRECTOR (?:EAST|WEST))$"
    )
    rows: list[Row] = []
    problems: list[str] = []
    column = [
        Line(x.y, x.x, x.text.replace("Ş", "Ș").replace("Ţ", "Ț"))
        for x in pdftables.lines(found, -1, 180)
    ]
    for (content,) in pdftables.records(
        [column], lambda line: bool(start.match(line.text))
    ):
        name = re.sub(r"^Sector ", "BUCUREȘTI ACC SECTOR ", content[0])
        limits = [i for i, x in enumerate(content) if ALONE.match(x)]
        first = next(
            (
                i
                for i, x in enumerate(content)
                if freetext.COORDINATES.search(x)
            ),
            None,
        )
        if first is None:
            continue  # a title: Sector MOPUG consists of…
        if len(limits) < 2 or limits[1] != limits[0] + 1:
            problems.append(f"{name}: no vertical limits")
            continue
        # without the unit, centred in the next column
        lateral = " ".join(
            re.sub(r" ?(?:BUCUREȘTI|CONSTANȚA)$", "", x)
            for x in content[first : limits[0]]
        )
        letters = re.findall(
            r"^Class of [aA]irspace: ([A-G])$", "\n".join(content), re.MULTILINE
        )
        rows.append(
            _row(
                name,
                lateral,
                f"{content[limits[0]]} / {content[limits[1]]}",
                letters[0] if len(letters) == 1 else "",
            )
        )
    return rows, problems


def _romania_areas(found: list[Word]) -> tuple[list[Row], list[str]]:
    """ENR 5.1: the identifier, the name and the lateral limits; the upper
    limit above the lower one."""
    start = re.compile(r"^LR[PRD]\d+\w*(?: (?!airspace|and )|$)")
    level = re.compile(rf"(?<![\w.]){LEVEL}")
    rows: list[Row] = []
    problems: list[str] = []
    columns = [
        pdftables.lines(found, left, right)
        for left, right in ((-1, 210), (210, 300))
    ]
    for content, vertical in pdftables.records(
        columns, lambda line: bool(start.match(line.text))
    ):
        first = next(
            (
                i
                for i, x in enumerate(content)
                if freetext.COORDINATES.search(x)
                or re.search(r"\b(?:circle|area|lines?)\b", x, re.IGNORECASE)
            ),
            None,
        )
        name = " ".join(content[:first])
        limits = [m[0] for x in vertical if (m := level.search(x))]
        if first is None or len(limits) < 2:
            problems.append(f"{name[:40]}: not read")
            continue
        lateral = []
        for line in content[first:]:
            if re.match(
                r"^(?:ROMATSA|AIRAC AIP|AIP|ENR 5|DANGER|RESTRICTED)", line
            ):
                break
            lateral.append(line)
        text = re.sub(r"-? ?(?:to )?point of origin", "", " ".join(lateral))
        rows.append(_row(name, text, " / ".join(limits[:2])))
    return rows, problems


# --------------------------------------------------------------- editions


def _links(url: str) -> list[str]:
    page = eaip.request(url).decode("utf-8", "replace")
    return re.findall(r'href="([^"]+)"', page)


def _austria() -> list[Info]:
    index = "https://eaip.austrocontrol.at/"
    result = []
    for link in _links(index):
        if match := re.fullmatch(r"\./lo/(\d{6})/index\.htm", link):
            day = datetime.strptime(match[1], "%y%m%d").date().isoformat()
            base = f"{index}lo/{match[1]}/PART_2/LO_ENR_"
            result.append(_edition(day, index, base, "_en.pdf"))
    return result


def _macedonia() -> list[Info]:
    index = "https://ais.m-nav.info/eAIP/"
    result = []
    for folder in ("current", "future"):
        url = f"{index}{folder}/en/top.htm"
        page = eaip.request(url).decode("utf-8", "replace")
        if match := re.search(r"valid from\s+(\d+ [A-Z]{3} \d{4})", page):
            day = datetime.strptime(match[1].title(), "%d %b %Y").date()
            base = f"{index}{folder}/pdf/enr/LW_ENR_"
            result.append(_edition(day.isoformat(), url, base, "_en.pdf"))
    return result


def _romania() -> list[Info]:
    index = "https://www.aisro.ro/aip/"
    result = []
    for link in _links(index):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}/", link):
            urls = {
                section: f"{index}{link}DOCS/AIP/ENR/ENR{section[4]}/LR_ENR_"
                f"{section[4]}_{section[6]}_en.pdf"
                for section in SECTIONS
            }
            result.append(
                {
                    "edition": link[:-1],
                    "effective_date": link[:-1],
                    "index": index,
                    "urls": urls,
                }
            )
    return result


def _denmark() -> list[Info]:
    """The AIP online: its site reads the tree of its files folder by
    folder. The edition is the one of the day; its date is the latest of the
    pages read."""
    index = "https://aim.naviair.dk/"
    api = f"{index}umbraco/api/naviairapi/getnodesforparent?parentId="

    def nodes(parent: str) -> list[Info]:
        return json.loads(eaip.request(f"{api}{parent}"))

    def child(parent: str, pattern: str) -> str:
        found = [
            n for n in nodes(parent) if re.search(pattern, n.get("title") or "")
        ]
        if len(found) != 1:
            raise ValueError(f"denmark: {len(found)} folders {pattern}")
        return str(found[0]["id"])

    part = child("", r"AIP Danmark$")
    part = child(part, r"^AIP PART 2\b")
    urls = {}
    for number in "2345":
        for node in nodes(child(part, rf"^ENR {number}\b")):
            title = node.get("title") or ""
            for section in (*SECTIONS, "ENR 5.2"):
                if title.startswith(f"{section} ") and node.get("href"):
                    urls[section] = urllib.parse.urljoin(index, node["href"])
    return [
        {
            "edition": "online",
            "effective_date": date.today().isoformat(),
            "index": index,
            "urls": urls,
            "dated": True,
        }
    ]


SECTIONS = ("ENR 2.1", "ENR 3.2", "ENR 4.1", "ENR 4.4", "ENR 5.1")


def _edition(day: str, index: str, base: str, end: str) -> Info:
    return {
        "edition": day,
        "effective_date": day,
        "index": index,
        "urls": {
            section: f"{base}{section[4]}_{section[6]}{end}"
            for section in SECTIONS
        },
    }


#: the date of a page: 26 NOV 26
PAGE_DATE = re.compile(
    r"\b(\d{2} (?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) \d{2})\b"
)

Reader = Callable[[list[Word]], tuple[list[Row], list[str]]]


@dataclass
class State:
    """The AIP of a state: the function listing its editions, the readers of
    its tables of airspaces, the width of the points in ENR 3 (None if its
    routes cannot be read)."""

    country: str
    catalogue: Callable[[], list[Info]]
    airspaces: Reader
    areas: Reader
    width: None | float

    def editions(self) -> list[Info]:
        return sorted(self.catalogue(), key=lambda e: e["effective_date"])

    def in_effect(self, when: None | str = None) -> Info:
        """The edition in effect at a date (today by default)."""
        day = when or date.today().isoformat()
        found = [e for e in self.editions() if e["effective_date"] <= day]
        if not found:
            raise ValueError(f"{self.country}: no edition in effect on {day}")
        return found[-1]

    def routes(self, edition: Info) -> Info:
        """The routes, points and airspaces of an edition."""
        urls = edition["urls"]
        if missing := [s for s in SECTIONS if s not in urls]:
            raise ValueError(f"{self.country}: no page {missing}")
        with ThreadPoolExecutor(4) as pool:
            files = dict(zip(urls, pool.map(eaip.request, urls.values())))
        content = {}
        with tempfile.TemporaryDirectory() as folder:
            for section, data in files.items():
                path = Path(folder) / f"{section}.pdf"
                path.write_bytes(data)
                content[section] = pdftables.words(path)
        result = self.read(content)
        result["sources"] = [
            {"url": urls[s], "sha256": hashlib.sha256(data).hexdigest()}
            for s, data in files.items()
        ]
        if edition.get("dated"):
            day = latest(content, edition["effective_date"])
            edition["effective_date"] = edition["edition"] = day
        return result

    def read(self, content: dict[str, list[Word]]) -> Info:
        """The tables of the pages, by section."""
        problems: list[str] = []
        found_routes: list[Info] = []
        if self.width is not None:
            found_routes, issues = routes(content["ENR 3.2"], self.width)
            problems += issues
        else:
            problems.append("ATS routes: ENR 3.2 has no text")
        found_points, issues = navaids(content["ENR 4.1"])
        problems += issues
        positions = eaip.navaid_positions(found_points)
        found_points += points(content["ENR 4.4"])
        found_routes, issues = _checked(found_routes, found_points)
        problems += issues
        found_airspaces = []
        for section, reader in (
            ("ENR 2.1", self.airspaces),
            ("ENR 5.1", self.areas),
            ("ENR 5.2", self.areas),
        ):
            if section not in content:
                continue
            rows, issues = reader(content[section])
            problems += issues
            kept = []
            for row in rows:
                name, lateral = row[0][0], row[0][1]
                if eaiprows.EXCLUDING.search(lateral) or LIMITED.search(
                    lateral
                ):
                    problems.append(f"{name}: excludes another airspace")
                else:
                    kept.append(row)
            found, issues = eaip.airspaces(kept, positions)
            found_airspaces += found
            problems += issues
        for problem in dict.fromkeys(problems):
            _log.info(f"{self.country}, left out: {problem}")
        return {
            "country": self.country,
            "points": found_points,
            "routes": sorted(
                found_routes,
                key=lambda r: (r["designator"], r["points"][0]["name"]),
            ),
            "airspaces": airspace.identify(found_airspaces),
        }


def _checked(
    found: list[Info], published: list[Info]
) -> tuple[list[Info], list[str]]:
    """The routes whose points are where ENR 4.4 puts them. The others have
    a misprint in one of the two pages (Denmark: GOLUM on L39 has the
    coordinates of VABOB) and are left out."""
    positions = {
        p["name"]: (p["latitude"], p["longitude"])
        for p in published
        if p["kind"] == "waypoint"
    }
    kept = []
    problems = []
    for route in found:
        wrong = [
            p["name"]
            for p in route["points"]
            if p["name"] in positions
            and (
                abs(p["latitude"] - positions[p["name"]][0]) > 0.02
                or abs(p["longitude"] - positions[p["name"]][1]) > 0.04
            )
        ]
        if wrong:
            problems.append(
                f"{route['designator']}: {', '.join(wrong)} not at the "
                "position of ENR 4.4"
            )
        else:
            kept.append(route)
    return kept, problems


def latest(content: dict[str, list[Word]], day: str) -> str:
    """The latest date of the pages, not after a day."""
    dates = {
        datetime.strptime(match, "%d %b %y").date().isoformat()
        for found in content.values()
        for line in pdftables.lines(found, -1, WIDTH, 0, 70)
        for match in PAGE_DATE.findall(line.text)
    }
    return max(d for d in dates if d <= day)


STATES = {
    s.country: s
    for s in (
        State("austria", _austria, _austria_airspaces, _austria_areas, 130),
        State("denmark", _denmark, _denmark_airspaces, _denmark_areas, 115),
        State(
            "north-macedonia",
            _macedonia,
            _macedonia_airspaces,
            _macedonia_areas,
            120,
        ),
        State("romania", _romania, _romania_airspaces, _romania_areas, None),
    )
}
