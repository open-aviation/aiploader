"""The tables of the European eAIP, read from their content.

The eAIP of European states follow the EUROCONTROL specification with
layouts of their own, and the editor of IDS AirNav (Finland, Iceland,
Kosovo, Poland, Sweden) has other classes, or none: the rows are told apart
by what they hold, not by their class.

- ``routes``: a row starting with the designator of a route, then the rows
  having coordinates, its points;
- ``airspaces``: the name, the lateral limits, the vertical limits and the
  class of an airspace are lines of one cell (Czechia), cells of a row
  (Norway), or successive rows with or without labels (Estonia, Serbia).
  ``gathered`` puts them in one row per volume, the layout read by
  ``eaip.airspaces``.

What is not understood is left out and reported.
"""

from __future__ import annotations

import re
from typing import Any

import lxml.html

from . import eaip, freetext

Row = list[list[str]]


def table_rows(html: bytes) -> list[Row]:
    """The rows of the tables of a page, as ``eaip.table_rows``, each text
    once: the editor of IDS AirNav nests tables in the cells. A row holding
    the tables of its cells (a line of text per nested row) is read as one
    row; a row holding a whole table is left for the rows of that table."""
    root = eaip.without_parameters(eaip.parse(html))
    for element in root.xpath(
        '//*[contains(@class, "AmdtDeleted")] | //del | //script | //style'
    ):
        element.drop_tree()
    for element in root.iter("p", "div", "li", "br", "tr"):
        element.tail = "\n" + (element.tail or "")
        if element.tag != "br":
            element.insert(0, lxml.html.fromstring("<span>\n</span>"))
    rows: list[Row] = []
    inside: set[Any] = set()
    for tr in root.xpath("//tr"):
        if tr in inside:
            continue
        nested = tr.xpath(".//tr")
        if any(
            sum(1 for c in x.xpath("./td|./th") if c.text_content().strip()) > 2
            for x in nested
        ) or (sum(1 for x in nested if START.search(x.text_content())) > 1):
            continue
        inside.update(nested)
        cells = []
        for td in tr.xpath("./td|./th"):
            lines = [" ".join(t.split()) for t in td.text_content().split("\n")]
            cells.append([line for line in lines if line])
        rows.append(cells)
    return rows


#: the start of coordinates, possibly cut by the end of a line
START = re.compile(r"\d{4}(?:\d{2})?(?:\.\d+)?\s?[NS](?![A-Za-z])")

# ---------------------------------------------------------------- routes

#: the designator of an ATS route, alone or before its navigation
#: specification: L132, KY901 (RNAV), L59 (RNAV 5)
ROUTE = re.compile(r"^([KUST]?[A-Z]\d{1,3}[A-Z]?)(?=$|\s|\()")
#: a specification: RNAV 5, RNAV1, RNP 4
SPECIFICATION = re.compile(r"\b(RNAV|RNP)\s*(\d+(?:\.\d+)?)\b")
#: the symbols of the reporting points
SYMBOLS = re.compile(r"[^\w\s()/.°º,:;*+-]")
#: a note under the route, which may give the coordinates of a holding
REMARKS = re.compile(r"^(?:Route|Point/Segment) Remarks\b", re.IGNORECASE)
FIR_BOUNDARY = re.compile(
    r"\bFIR(?:/UIR)?\s+(?:BDRY|BOUNDARY)\b", re.IGNORECASE
)


def _label(text: str) -> None | tuple[str, str]:
    """The identifier and the kind of a point, from the text before its
    coordinates: ``AGNAV``, ``FIR BDRY(VAGVO)``, ``Rygge TACAN RYG``,
    ``BRNO VOR/DME (BNO)``. None if it has not exactly one."""
    text = FIR_BOUNDARY.sub(" ", SYMBOLS.sub(" ", text))
    kind = re.search(rf"(?<![A-Z])(?:{eaip.KIND})(?![A-Z])", text)
    if kind is not None:
        after = re.findall(r"\b[A-Z]{2,3}\b", text[kind.end() :])
        after = [w for w in after if not re.fullmatch(f"{eaip.KIND}|MKR", w)]
        # or before it, alone: MCT DVOR/DME (Oman)
        if not after and re.fullmatch(
            r"[A-Z]{3}", before := text[: kind.start()].strip()
        ):
            after = [before]
        if len(set(after)) != 1:
            return None
        name = kind[0].replace("/", "")
        return after[0], eaip.KINDS.get(name, kind[0])
    words = set(re.findall(r"\b[A-Z]{5}\b", text))
    if not words:
        words = set(re.findall(r"\b[A-Z]{2,3}\b", text))
    return (words.pop(), "waypoint") if len(words) == 1 else None


def routes(rows: list[Row]) -> tuple[list[dict[str, Any]], list[str]]:
    """The ATS routes of the rows of a page (``eaip.table_rows``), and the
    problems found: a route with a point not understood is left out, not
    published without it."""
    found: list[dict[str, Any]] = []
    problems: list[str] = []
    current: None | dict[str, Any] = None
    previous = ""  # the row before: the name of a point alone (Poland)
    for cells in rows:
        texts = [" ".join(cell) for cell in cells]
        line = " ".join(t for t in texts if t)
        position = eaip.COORDINATES.search(line)
        if position is None:
            first = next((t for t in texts if t), "")
            if match := ROUTE.match(first):
                current = {
                    "designator": match[1],
                    "points": [],
                    "specifications": set(),
                    "issues": [],
                }
                found.append(current)
            previous = line
            if current is not None:
                current["specifications"] |= {
                    "".join(m) for m in SPECIFICATION.findall(line)
                }
            continue
        if current is None or REMARKS.match(line):
            continue
        before = SYMBOLS.sub("", line[: position.start()]).strip()
        label = _label(before or previous)
        boundary = FIR_BOUNDARY.search(line if before else previous)
        previous = ""
        if label is None:
            current["issues"].append(line[:80])
            continue
        point: dict[str, Any] = {
            "name": label[0],
            "kind": label[1],
            "latitude": eaip.degrees(*position.groups()[:4]),
            "longitude": eaip.degrees(*position.groups()[4:]),
        }
        if boundary:
            point["fir_boundary"] = True
        # a point repeated at the top of the next page of the table
        points = current["points"]
        if not points or points[-1]["name"] != point["name"]:
            points.append(point)
    result = []
    for route in found:
        issues = route.pop("issues")
        specifications = route.pop("specifications")
        if issues:
            problems.append(f"{route['designator']}: point {issues[0]}")
            continue
        if len(route["points"]) < 2:
            continue
        if len(specifications) == 1:
            route["navigation"] = specifications.pop()
        result.append(route)
    return result, problems


# ------------------------------------------------------------- airspaces

#: a label or a sentence before the lateral limits
LABEL = re.compile(
    r"^\W*(?:(?:lateral|vertical) limits?\s*:?|(?:FIR|CTA|UIR|TMA)\s*:|and|"
    r"(?:an? )?area bounded by.*|(?:the )?lines? joining.*|"
    r"(?:the )?following (?:points|coordinates).*|"
    r"lateral limits are available in the AIP data ?set.*|"
    r"standardised presentation of.*|.*\bis the airspace defined by.*|"
    r"(?:an? )?area represented by.*|linia łącząca.*|"
    r"(?:the )?line joining.*|(?:is|are) defined by.*)$",
    re.IGNORECASE,
)
#: the sentences saying that the polygon is not the whole story
EXCLUDING = re.compile(
    r"\b(?:except(?:ing)?|excluding|excluded|outside of|with the exception)\b",
    re.IGNORECASE,
)
CLASS = re.compile(
    r"\b(?:class(?:ification)?(?: of airspace)?|airspace class)\b"
    r"(?:\s*:?\s*class)?\s*:?\s*(?P<classes>.*)$",
    re.IGNORECASE,
)
SAME = re.compile(
    r"lateral limits as for (?:the )?(?P<name>[\w ]+?(?:FIR|CTA|TMA|CTR))\b",
    re.IGNORECASE,
)
TYPE = r"FIR|UIR|CTA|UTA|MTMA|MCTR|TMA|CTR|ATZ|FIZ|TIZ|TIA|RMZ|TMZ|SECTOR"
AREA_ID = re.compile(r"^[A-Z]{2}\s?-?(?:TRA|TSA|[PRD])\s?-?\d+\w*$")


#: the parts of a TMA, named after a row with the name of the TMA alone
#: (Poland): SECTOR A, LTMA SECTOR A (the lower one), UTMA SECTOR A
PART = re.compile(
    r"^(?:SECTOR (?P<alone>[A-Z]\d?)"
    r"|(?P<level>[LUM])TMA SECTOR (?P<part>[A-Z]\d?|[A-Z]{4}))$"
)
LEVELS = {"L": "LOWER ", "U": "UPPER "}


def _heading(lines: list[str]) -> str:
    """The name of an airspace as ``eaip.name_of`` reads it: ``FIR PRAHA``
    is ``PRAHA FIR``, ``Tallinn ACC sector E1 (EETTE1)`` is ``TALLINN ACC
    SECTOR EETTE1``."""
    lines = [x for x in lines if not LABEL.match(x)]
    name = " ".join(" ".join(lines).upper().split()).strip(" :*-–,.")
    name = re.sub(r"\bSECT\b", "SECTOR", name).replace("TIA/RMZ", "TIA")
    # LHD14 / HAJDUHADHAZ
    name = re.sub(r"^([A-Z]{2}[PRD]\d+\w*)\s*/\s*", r"\1 ", name)
    # the ICAO identifier between brackets, instead of the short one
    if match := re.match(
        r"^(?P<before>.*\bSECTOR)\s.*\((?P<id>[A-Z]{4}\w+)\)$", name
    ):
        name = f"{match['before']} {match['id']}"
    name = re.sub(r"\s*\((?:[A-Z]{4}[ \w]*)\)$", "", name)
    if PART.match(name):
        return name
    if match := re.match(r"^([LU])TMA (.+)$", name):  # UTMA GDAŃSK
        return f"{match[2]} TMA {LEVELS[match[1]]}".strip()
    if match := re.match(
        rf"^(?P<type>{TYPE})\s+(?:(?P<part>\d+|[IVX]+)\s+)?(?P<name>\D.*)$",
        name,
    ):
        if match["type"] == "SECTOR":
            return f"{match['name']} SECTOR"
        name = f"{match['name']} {match['type']} {match['part'] or ''}"
    return name.strip()


def _limits(text: str) -> None | str:
    """The vertical limits of a text, as ``upper / lower``."""
    text = re.sub(
        r"vertical limits and class[\w ]*:", " ", text, flags=re.IGNORECASE
    )
    # the class comes after them, with the levels of each class
    text = re.split(r"\b(?:airspace )?class", text, flags=re.IGNORECASE)[0]
    # the same value in another unit: 3000 M (9900 FT) AMSL (Serbia)
    text = re.sub(r"\([^()]*\d\s*(?:FT|M)\b[^()]*\)", " ", text)
    found = freetext.limits(text)
    if found is None:
        return None
    return f"{found[0]['text']} / {found[1]['text']}"


def _part(name: str, group: str) -> None | str:
    """The name of a part with the one of its TMA: ``SECTOR A`` after ``TMA
    GDAŃSK`` is ``GDAŃSK TMA A``. None if the TMA is not known."""
    match = PART.match(name)
    if match is None:
        return name
    if not group:
        return None
    level = LEVELS.get(match["level"], "")
    return f"{group} {level}{match['alone'] or match['part']}"


def _slices(cell: list[str]) -> list[tuple[str, str]]:
    """The limits and the class of the slices of an airspace, one above the
    other, each closed by its class between brackets (Poland): ``FL095``,
    ``5500 ft AMSL``, ``[D]``, ``FL135``, ``FL095``, ``[C]``."""
    result = []
    lines: list[str] = []
    for line in cell:
        if match := re.fullmatch(r"\[([A-G])\]", line):
            limits = _limits(" / ".join(lines))
            if limits is None:
                return []
            result.append((limits, match[1]))
            lines = []
        else:
            lines.append(line)
    return result if not lines else []


def _class(text: str) -> str:
    """The class of an airspace, when it has one only."""
    match = CLASS.search(text)
    if match is None:
        return ""
    letters = re.findall(r"(?<![A-Za-z])[A-G](?![A-Za-z])", match["classes"])
    return letters[0] if len(set(letters)) == 1 else ""


def _arcs(text: str) -> str:
    """The arcs as ``freetext`` reads them: ``CWA with radius 35 NM``
    (Czechia), ``circular arc CCW 7 NM around 482411N 0170707E to``
    (Slovakia)."""
    text = re.sub(
        r"\barc (C?CW) (\d+(?:[.,]\d+)?) ?NM around (?=\d)",
        lambda m: (
            f"{'clockwise' if m[1] == 'CW' else 'counterclockwise'} arc "
            f"radius {m[2].replace(',', '.')} NM centred on "
        ),
        text,
    )
    text = re.sub(r"\bCCW?A\b", "counterclockwise arc", text)
    return re.sub(r"\bCWA\b", "clockwise arc", text)


def gathered(rows: list[Row]) -> tuple[list[Row], list[str]]:
    """The rows of a page of ENR 2.1 or 5.1 as one row per volume: its
    name, lateral limits, vertical limits and class, then its remarks. Also
    the problems found."""
    records: list[dict[str, Any]] = []
    problems: list[str] = []
    heading: list[str] = []
    group = ""  # the TMA whose parts are in the next rows
    current: None | dict[str, Any] = None
    for cells in rows:
        if not any(cells):
            continue
        cells = [list(cell) for cell in cells]
        # the identifier in a column of its own: ENR102 || Oslo Sentrum …
        if (
            len(cells) > 2
            and AREA_ID.match(" ".join(cells[0]))
            and START.search(" ".join(cells[1]))
        ):
            cells = [cells[0] + cells[1], *cells[2:]]
        first = cells[0]
        text = " ".join(first)
        at = START.search(text)
        same = SAME.search(text)
        if at is None and same is None:
            others = any(cells[1:])
            if (
                current is not None
                and "limits" not in current
                and (found := _limits(text))
            ):
                current["limits"] = found
                current["class"] = _class(text)
                continue
            if (
                current is not None
                and not others
                and (letter := _class(text))
                and not current["class"]
            ):
                current["class"] = letter
                continue
            if first and not LABEL.match(text) and _limits(text) is None:
                # a name, or something else: the limits after it are not
                # those of the airspace before
                named = re.search(rf"\b(?:{TYPE})\b", text, re.IGNORECASE)
                area = eaip.AREA.match(text.upper())
                short = len(text.split()) <= 10
                heading = first if (named or area) and short else []
                if heading:
                    current = None
                    name = _heading(heading)
                    if not any(cells[1:2]):  # there may be remarks
                        group = name if re.search(r"TMA$", name) else ""
            continue
        if same is not None and (at is None or same.start() < at.start()):
            start, lateral = same.start(), f"within the {same[0]}"
            lateral = f"Within the lateral limits of {same['name'].upper()}"
            end = same.end()
        else:
            spots = list(freetext.COORDINATES.finditer(text))
            if not spots:
                problems.append(f"{text[:60]}: coordinates not understood")
                continue
            # a circle or an arc may be described before the coordinates
            start = spots[0].start()
            circle = re.search(
                r"(?:an?\s+)?circle\b|\barea within\b"
                r"|\d+\s?NM radius at\b|\bradius \d+(?:\.\d+)?\s?NM,? cent",
                text[:start],
                re.IGNORECASE,
            )
            begin = circle.start() if circle else start
            end = spots[-1].end()
            # … with radius 1.0 NM, after the centre
            tail = re.match(
                r"[\s,-]*(?:an? )?(?:circle )?(?:with )?(?:an? )?radius "
                r"(?:of )?\d+(?:[.,]\d+)?\s?(?:NM|KM|M)\b",
                text[end:],
                re.IGNORECASE,
            )
            if tail is not None:
                end += tail.end()
            lateral = text[begin:end]
            start = begin
        before: list[str] = []
        length = 0
        for line in first:  # the lines of the name, before the limits
            if length >= start:
                break
            before.append(line[: start - length].strip())
            length += len(line) + 1
        named_lines = [x for x in before if x and not LABEL.match(x)]
        name = _heading(named_lines) or _heading(heading)
        if re.match(r"^AREA \d", name):  # a part of the area named before
            name = _heading(heading)
        whole = _part(name, group)
        if whole is None:
            problems.append(f"{name}: a part of an airspace not named")
            current = None
            continue
        if whole == name:
            group = name if re.search(r"TMA$", name) else ""
        name = whole
        after = text[end:]
        found = _limits(after)
        if found is None:
            for cell in cells[1:2]:
                found = _limits(" ".join(cell)) or _limits(" / ".join(cell))
        if EXCLUDING.search(" ".join(before)) or EXCLUDING.search(
            re.split(r"\bclass", after, flags=re.IGNORECASE)[0]
        ):
            problems.append(f"{name}: excludes another airspace")
            current = None
            continue
        if re.search(
            r"\b(?:FL ?\d|upper|lower|limits?\b|class\b)",
            text[start:end] if same is None else "",
            re.IGNORECASE,
        ):
            problems.append(f"{name}: several airspaces in a cell")
            current = None
            continue
        if re.search(r"\balong \d{4,6}[NS]\b", lateral, re.IGNORECASE):
            problems.append(f"{name}: along a parallel")
            current = None
            continue
        if not name:
            problems.append(f"{text[:60]}: no name")
            current = None
            continue
        current = {
            "name": name,
            "lateral": _arcs(lateral),
            "class": _class(after),
            "remarks": cells[-1] if len(cells) > 2 else [],
        }
        if slices := _slices(cells[1]) if len(cells) > 1 else []:
            for limits, letter in slices:
                current = {**current, "limits": limits, "class": letter}
                records.append(current)
            continue
        if found is not None:
            current["limits"] = found
        records.append(current)
    result = []
    for record in records:
        if "limits" not in record:
            problems.append(f"{record['name']}: no vertical limits")
            continue
        lines = [record["name"], record["lateral"], record["limits"]]
        if record["class"]:
            lines.append(f"Class {record['class']}")
        result.append([lines, [], record["remarks"]])
    return result, problems


def airspaces(
    rows: list[Row],
    navaids: None | dict[str, tuple[float, float]] = None,
    restricted: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of a page of ENR 2.1 or ENR 5.1 (``restricted``), as
    ``eaip.airspaces``, and the problems found."""
    records, problems = gathered(rows)
    found, more = eaip.airspaces(records, navaids, restricted)
    return found, problems + more


# ----------------------------------------------------------------- points


def navaids(rows: list[Row]) -> list[dict[str, Any]]:
    """The navaids of the rows of ENR 4.1 with the name, the type and the
    identifier in a cell each (Poland), or the type under the name
    (Slovakia)."""
    found = []
    for cells in rows:
        texts = [" ".join(cell) for cell in cells]
        position = next(
            (m for t in texts if (m := eaip.COORDINATES.search(t))), None
        )
        if position is None or len(texts) < 4:
            continue
        if len(cells[0]) > 1 and re.fullmatch(eaip.KIND, cells[0][1]):
            name, *others = cells[0]
            texts = [" ".join([name, *others[1:]]), others[0], *texts[1:]]
        kind = re.fullmatch(eaip.KIND, texts[1])
        if kind is None or not re.fullmatch(r"[A-Z]{2,3}", texts[2]):
            continue
        entry: dict[str, Any] = {
            "name": texts[2],
            "kind": eaip.KINDS.get(kind[0].replace("/", ""), kind[0]),
            "description": f"{texts[0]} {texts[1]}",
            "frequency": texts[3],
            "latitude": round(eaip.degrees(*position.groups()[:4]), 7),
            "longitude": round(eaip.degrees(*position.groups()[4:]), 7),
        }
        if (value := eaip.declination(texts[0])) is not None:
            entry["declination"] = value
        found.append(entry)
    return found
