"""ATS routes of an eAIP following the EUROCONTROL eAIP specification.

Many states publish their AIP as HTML pages generated after the EUROCONTROL
eAIP specification: an index per edition (`html/index-en-GB.html`), a menu
(`html/eAIP/<prefix>-menu-en-GB.html`) and one page per section
(`html/eAIP/<prefix>-ENR-3.1-en-GB.html`). The tables of ATS routes (ENR 3)
share the same structure:

- a row `Table-row-type-1` per route, with its designator
  (`Route-designator`) and its navigation specification, e.g. `(RNAV 5)`;
- a row `Table-row-type-2` per significant point: its name, e.g. `AGAVO (FIR
  BDRY)` or `BUSAN VORTAC (PSN)`, and its coordinates, `371000N 1240000E`;
- a row `Table-row-type-3` per segment (tracks, distance, limits), between
  two points.

Some states (Korea) leave in the pages what the amendment removes, marked
`AmdtDeleted`: it is skipped.
"""

from __future__ import annotations

import hashlib
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from typing import Any

import certifi
import lxml.html

COORDINATES = re.compile(
    r"(\d{2})(\d{2})(\d{2}(?:\.\d+)?)\s*([NS])\W*"
    r"(\d{3})(\d{2})(\d{2}(?:\.\d+)?)\s*([EW])"
)
# the identifier of a navaid, after its name and its type (sometimes
# repeated): BUSAN VORTAC (PSN), YECHEON VOR/DME VORDME (CUN)
KIND = r"D?VOR/?DME|VORTAC|VOR|DME|TACAN|NDB/?DME|NDB"
NAVAID = re.compile(
    rf"^(?P<name>.*?)\s*(?P<kind>{KIND})(?:\s+(?:{KIND}))*"
    r"\s*\((?P<ident>[A-Z0-9]{1,4})\)"
)
KINDS = {"DVORDME": "VOR/DME", "VORDME": "VOR/DME", "NDBDME": "NDB/DME"}
DESIGNATOR = re.compile(r"^[A-Z]{1,2}\d{1,4}[A-Z]?$")


@cache
def certificates() -> ssl.SSLContext:
    """The root certificates of the system and those of certifi: the ones
    of the system may be older (the site of Latvia)."""
    context = ssl.create_default_context()
    context.load_verify_locations(certifi.where())
    return context


def request(url: str) -> bytes:
    quoted = urllib.parse.quote(url, safe=":/?=&%#")
    headers = {"User-Agent": "aiploader"}
    with urllib.request.urlopen(
        urllib.request.Request(quoted, headers=headers),
        timeout=300,
        context=certificates(),
    ) as response:
        return response.read()


def degrees(d: str, m: str, s: str, hemisphere: str) -> float:
    value = int(d) + int(m) / 60 + float(s) / 3600
    return round(-value if hemisphere in "SW" else value, 7)


def parse(html: bytes) -> Any:
    """The tree of a page. A page without its encoding is in UTF-8 when it
    may be (Oman), not in Latin-1."""
    if b"charset" not in html[:4096].lower():
        try:
            html.decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            parser = lxml.html.HTMLParser(encoding="utf-8")
            return lxml.html.fromstring(html, parser=parser)
    return lxml.html.fromstring(html)


def text(element: Any) -> str:
    return " ".join(element.text_content().split())


def without_parameters(root: Any) -> Any:
    """The page without the hidden data parameters of the eAIP editor
    (Thailand, Malaysia, Singapore: <span class="sdParams">TVOR;TXT_NAME;86
    </span> after each value)."""
    for span in root.xpath('//*[contains(@class, "sdParams")]'):
        span.drop_tree()
    return root


def deleted(element: Any) -> bool:
    return "AmdtDeleted" in (element.get("class") or "")


def point(cells: list[Any]) -> None | dict[str, Any]:
    """A significant point from the cells of its row."""
    if len(cells) < 3:
        return None
    for cell in cells:  # the parts removed by the amendment
        for child in [c for c in cell.iter() if c is not cell and deleted(c)]:
            child.drop_tree()
    label = text(cells[1])
    match = COORDINATES.search(" ".join(text(c) for c in cells[2:]))
    if not label or match is None:
        return None
    entry: dict[str, Any] = {}
    if navaid := NAVAID.match(label):
        entry["name"] = navaid["ident"]
        kind = navaid["kind"]
        entry["kind"] = KINDS.get(kind.replace("/", ""), kind)
        entry["description"] = navaid["name"]
    else:
        entry["name"] = re.split(r"[\s(]", label, maxsplit=1)[0]
        entry["kind"] = "waypoint"
    if "FIR BDRY" in label.upper():
        entry["fir_boundary"] = True
    entry["latitude"] = degrees(*match.groups()[:4])
    entry["longitude"] = degrees(*match.groups()[4:])
    return entry


def parse_routes(html: bytes) -> list[dict[str, Any]]:
    """The ATS routes of a page of ENR 3, in the order of their points."""
    root = without_parameters(lxml.html.fromstring(html))
    routes: list[dict[str, Any]] = []
    current: None | dict[str, Any] = None
    for row in root.iter("tr"):
        classes = row.get("class") or ""
        # the classes of the eAIP editors: Table-row-type-1 (route) and -2
        # (point), or ChoiceRouteRow and ChoiceSegmentPointRow (Singapore)
        classes = classes.replace("ChoiceRouteRow", "Table-row-type-1")
        classes = classes.replace("ChoiceSegmentPointRow", "Table-row-type-2")
        if "Table-row-type" not in classes or row.getparent().tag == "thead":
            continue
        if deleted(row):
            continue
        cells = row.findall("td")
        if "Table-row-type-1" in classes:
            found = row.xpath('.//*[contains(@class, "Route-designator")]')
            designator = text(found[0] if found else cells[0]) if cells else ""
            designator = designator.replace(" ", "")
            if not DESIGNATOR.match(designator):
                current = None
                continue
            specification = re.search(r"\((RNAV|RNP)\s*([\d.]+)\)", text(row))
            current = {"designator": designator, "points": []}
            if specification:
                current["navigation"] = "".join(specification.groups())
            routes.append(current)
        elif "Table-row-type-2" in classes and current is not None:
            entry = point(cells)
            if entry is not None:
                current["points"].append(entry)
    return [route for route in routes if len(route["points"]) > 1]


def table_rows(html: bytes) -> list[list[list[str]]]:
    """The rows of the tables of a page, without the hidden parameters and
    what the amendment removes: per row, its cells, per cell its lines
    (paragraphs, blocks, line breaks), for the airspaces of ENR 2.1 and
    ENR 5.1."""
    root = without_parameters(lxml.html.fromstring(html))
    for element in root.xpath('//*[contains(@class, "AmdtDeleted")]'):
        element.drop_tree()
    for element in root.iter("p", "div", "li", "br", "tr"):
        element.tail = "\n" + (element.tail or "")
        if element.tag != "br":
            element.insert(0, lxml.html.fromstring("<span>\n</span>"))
    rows = []
    for tr in root.xpath("//tr"):
        cells = []
        for td in tr.xpath("./td|./th"):
            lines = [" ".join(t.split()) for t in td.text_content().split("\n")]
            cells.append([line for line in lines if line])
        rows.append(cells)
    return rows


def menu_pages(menu_url: str, section: str = "ENR-3") -> list[str]:
    """The pages of a section, from the menu of an edition."""
    root = lxml.html.fromstring(request(menu_url))
    pages = []
    for href in root.xpath("//a/@href"):
        url = urllib.parse.urljoin(menu_url, href.split("#")[0].split("?")[0])
        # UK-ENR-3.1-en-GB.html, or without a prefix (Oman)
        if re.search(rf"[-/]{re.escape(section)}", url) and url not in pages:
            pages.append(url)
    return pages


def routes_of_pages(pages: list[str]) -> tuple[list[dict[str, Any]], list]:
    """The routes of several pages, once each (some states repeat the whole
    ENR 3 on each page), and the trace of the pages."""
    routes: list[dict[str, Any]] = []
    seen: set[str] = set()
    sources = []
    for url in pages:
        try:
            content = request(url)
        except urllib.error.HTTPError as error:
            sources.append({"url": url, "error": error.code})
            continue
        sources.append(
            {"url": url, "sha256": hashlib.sha256(content).hexdigest()}
        )
        for route in parse_routes(content):
            key = repr(route)
            if key not in seen:
                seen.add(key)
                routes.append(route)
    routes.sort(key=lambda r: (r["designator"], r["points"][0]["name"]))
    return routes, sources


#: the magnetic variation of a navaid, after its name in ENR 4.1 (``Name of
#: station (VOR/VAR)``): ANYANG VORTAC(8° W) (Korea), AKTAUDVOR/DME
#: (8E/2021) (Kazakhstan), (5ºE/ 2022) (Albania), (8° E 2025) (Sweden),
#: (07°E/MAY 26) (Poland), (10° E) (DECL 10°E) (Finland),
#: (VOR: 5°E) (Czechia)
VARIATION = re.compile(
    r"\(\s*(?P<decl>(?:DECL|VOR:)\s*)?(?P<value>\d+(?:[.,]\d+)?)\s*[°º]?\s*"
    r"(?P<side>[EW])\s*(?:/?\s*(?:[A-Z]{3} )?\d{2,4}\s*)?\)"
)


def declination(name: str) -> None | float:
    """The magnetic declination of a navaid published with its name, in
    degrees, east positive; None if not published (Thailand, Singapore:
    the column is empty)."""
    # without brackets, at the end: HAIMA DVOR/DME 1.0°E (Oman)
    found = list(VARIATION.finditer(name)) or list(
        re.finditer(
            r"(?P<decl>)\b(?P<value>\d+(?:\.\d+)?)\s?[°º]\s?(?P<side>[EW])$",
            name,
        )
    )
    if not found:
        return None
    # the declination of the VOR before the variation of the place
    match = next((m for m in found if m["decl"]), found[0])
    value = float(match["value"].replace(",", "."))
    return -value if match["side"] == "W" else value


def parse_points(
    html: bytes, navaids: bool, names: str = r"[A-Z]{2,5}"
) -> list[dict[str, Any]]:
    """The navaids (ENR 4.1: name and type, identifier, frequency,
    coordinates) or significant points (ENR 4.4: name, coordinates) of a
    page, from the rows having coordinates. ``names``: the names of the
    points read."""
    root = without_parameters(parse(html))
    result = []
    for row in root.xpath("//tbody/tr"):
        if deleted(row):
            continue
        cells = [text(td) for td in row.findall("td")]
        position = next(
            (m for c in cells if (m := COORDINATES.search(c))), None
        )
        if position is None or not cells:
            continue
        entry: dict[str, Any] = {
            "latitude": round(degrees(*position.groups()[:4]), 7),
            "longitude": round(degrees(*position.groups()[4:]), 7),
        }
        if navaids:
            kind = re.search(KIND, cells[0].replace(" ", ""))
            ident = cells[1].split()[0] if len(cells) > 1 and cells[1] else ""
            if kind is None or not re.fullmatch(r"[A-Z0-9]{1,4}", ident):
                continue
            entry |= {
                "name": ident,
                "kind": KINDS.get(kind[0].replace("/", ""), kind[0]),
                "description": cells[0],
            }
            if len(cells) > 2:
                entry["frequency"] = cells[2]
            if (value := declination(cells[0])) is not None:
                entry["declination"] = value
        else:
            name = cells[0].split()[0] if cells[0] else ""
            if not re.fullmatch(names, name) or re.fullmatch(KIND, name):
                continue
            entry |= {"name": name, "kind": "waypoint"}
        result.append(entry)
    return result


def points_of_menu(menu_url: str) -> tuple[list[dict[str, Any]], list]:
    """The navaids (ENR 4.1) and significant points (ENR 4.4) of an
    edition, and the trace of the pages."""
    points: list[dict[str, Any]] = []
    sources = []
    for section, navaids in (("ENR-4.1", True), ("ENR-4.4", False)):
        for url in menu_pages(menu_url, section):
            try:
                content = request(url)
            except urllib.error.HTTPError as error:
                sources.append({"url": url, "error": error.code})
                continue
            sources.append(
                {"url": url, "sha256": hashlib.sha256(content).hexdigest()}
            )
            points.extend(parse_points(content, navaids))
    return points, sources


def edition(country: str, info: dict[str, Any], content: dict[str, Any]) -> Any:
    """The routes of an eAIP as an edition of the aiploader format."""
    from aiploader.dataset import Edition

    result = Edition(
        country=country,
        effective=info["effective_date"],
        edition=info["edition"],
        sources=[{"index": info["index"]}, *content["sources"]],
    )
    for p in content.get("points", []):
        attributes = {
            k: p[k]
            for k in ("description", "frequency", "declination")
            if k in p
        }
        result.point(
            p["name"], p["kind"], p["latitude"], p["longitude"], **attributes
        )
    navaids = [p for p in content.get("points", []) if p["kind"] != "waypoint"]
    for route in content["routes"]:
        keys = []
        for p in route["points"]:
            # a navaid named in full in ENR 3 (BANGKOK DVOR, Thailand): its
            # identifier from ENR 4.1, at the same position
            if p["kind"] == "waypoint" and not re.fullmatch(
                r"[A-Z]{5}", p["name"]
            ):
                close = [
                    n
                    for n in navaids
                    if abs(n["latitude"] - p["latitude"]) < 0.005
                    and abs(n["longitude"] - p["longitude"]) < 0.005
                ]
                if close:
                    p = {
                        **p,
                        "name": close[0]["name"],
                        "kind": close[0]["kind"],
                    }
            attributes = {
                k: p[k] for k in ("description", "fir_boundary") if k in p
            }
            keys.append(
                result.point(
                    p["name"],
                    p["kind"],
                    p["latitude"],
                    p["longitude"],
                    **attributes,
                )
            )
        entry: dict[str, Any] = {"designator": route["designator"]}
        if "navigation" in route:
            entry["navigation"] = route["navigation"]
        result.routes.append({**entry, "points": keys})
    result.airspaces = content.get("airspaces", [])
    return result


def navaid_positions(points: list[dict[str, Any]]) -> dict[str, tuple]:
    """The positions of the navaids (ENR 4.1) by identifier, for the
    centres of arcs named after them (``arc radius 50 DME SJ``)."""
    return {
        p["name"]: (p["latitude"], p["longitude"])
        for p in points
        if p["kind"] != "waypoint"
    }


def airspaces_of_menu(
    menu_url: str,
    points: list[dict[str, Any]],
    parse: Any = None,
    sections: tuple[str, ...] = ("ENR-2.1", "ENR-5.1"),
) -> tuple[list[dict[str, Any]], list[str], list]:
    """The airspaces of ENR 2.1 and ENR 5.1 of an edition (``parse``:
    ``airspaces`` by default, or the reader of a country, taking the rows
    of a page, the navaids and whether the page is ENR 5.1), the problems
    found and the trace of the pages."""
    navaids = navaid_positions(points)
    found: list[dict[str, Any]] = []
    problems: list[str] = []
    sources = []
    for section in sections:
        for url in menu_pages(menu_url, section):
            try:
                content = request(url)
            except urllib.error.HTTPError as error:
                sources.append({"url": url, "error": error.code})
                continue
            sources.append(
                {"url": url, "sha256": hashlib.sha256(content).hexdigest()}
            )
            rows = table_rows(content)
            if parse is None:
                more, issues = airspaces(rows, navaids, section == "ENR-5.1")
            else:
                more, issues = parse(rows, navaids, section == "ENR-5.1")
            found.extend(more)
            problems.extend(issues)
    from aiploader.formats.airspace import identify

    return identify(found), problems, sources


def routes_of_menu(
    country: str,
    edition: dict[str, Any],
    menu: str,
    sections: tuple[str, ...] = ("ENR-2.1", "ENR-5.1"),
    parse: Any = None,
) -> dict[str, Any]:
    """The routes (ENR 3), navaids (ENR 4.1), points (ENR 4.4) and
    airspaces (``sections``, none if empty) of an edition, from its
    menu."""
    found, sources = routes_of_pages(menu_pages(menu))
    points, more = points_of_menu(menu)
    sources += more
    airspaces: list[dict[str, Any]] = []
    if sections:
        airspaces, _, more = airspaces_of_menu(menu, points, parse, sections)
        sources += more
    return {
        "country": country,
        **edition,
        "sources": sources,
        "points": points,
        "routes": found,
        "airspaces": airspaces,
    }


@dataclass
class Site:
    """An eAIP site whose history page links each edition as
    <date>[-AIRAC]/html/index-<language>.html."""

    country: str
    history: str
    base: str
    menu: str
    language: str
    #: the sections of the airspaces read (none by default)
    sections: tuple[str, ...] = ()
    #: the reader of the rows of the airspaces, if not ``airspaces``
    parse: Any = None

    def editions(self) -> list[dict[str, Any]]:
        page = request(self.history).decode("utf-8", errors="replace")
        pattern = re.compile(
            r'href="(?:[^"]*/)?(?P<path>(?P<date>\d{4}-\d{2}-\d{2})'
            rf'(?P<airac>-AIRAC)?)/html/index-{self.language}\.html"'
        )
        found = {
            m["path"]: {
                "edition": m["path"],
                "effective_date": m["date"],
                "airac": m["airac"] is not None,
                "index": f"{self.base}/{m['path']}/html/index-{self.language}.html",
            }
            for m in pattern.finditer(page)
        }
        return sorted(found.values(), key=lambda e: e["effective_date"])

    def in_effect(self, when: None | str = None) -> dict[str, Any]:
        """The edition in effect at a date (today by default), else the
        earliest."""
        day = when or datetime.now().strftime("%Y-%m-%d")
        found = self.editions()
        candidates = [e for e in found if e["effective_date"] <= day]
        return candidates[-1] if candidates else found[0]

    def routes(self, edition: dict[str, Any]) -> dict[str, Any]:
        menu = f"{self.base}/{edition['edition']}/html/eAIP/{self.menu}"
        return routes_of_menu(
            self.country, edition, menu, self.sections, self.parse
        )


#: the types of airspace in a name (ALMATY TMA 1, UAAA FIR SECTOR A1A)
AIRSPACE_TYPES = re.compile(
    r"\b(FIR|UIR|CTA|UTA|OCA|TMA|TCA|CTR|CTZ|ATZ|FIZ|MATZ|TIZ|SECTOR|"
    r"MTMA|MCTR|TIA|RMZ|TMZ|"
    r"CORRIDOR|AREA)(?=\b|\d)"
)
#: the types of airspace written in full (Korea)
PHRASES = {
    "TERMINAL CONTROL AREA": "TMA",
    "CONTROL ZONE": "CTR",
    "CONTROL AREA": "CTA",
    "FLIGHT INFORMATION REGION": "FIR",
    "AERODROME TRAFFIC ZONE": "ATZ",
}
#: Cyrillic letters in Latin names (ARKALYK ТМА)
CYRILLIC = str.maketrans("АВСЕНКМОРТХ", "ABCEHKMOPTX")
#: a prohibited, restricted or danger area: UAP1, RK P73 SEOUL, VTR1
#: BANGKOK CITY, WMP220 - PUSPATI
AREA = re.compile(
    r"^(?P<designator>(?P<prefix>[A-Z]{2})\s?(?P<type>TRA|TSA(?=[A-Z]{2}\d)|[PRD])\s?"
    r"(?P<number>(?:(?<=TSA|TRA)[A-Z]{2})?\d+[A-Z0-9()/-]*))\b\s*[-–]?\s*(?P<name>.*)$"
)
CLASS = re.compile(
    r"\bClass(?: of airspace)?\s*:?\s*([A-G](?:\s*,\s*[A-G])*)\b"
)
REFERENCE = re.compile(
    r"(?:within|inside) the lateral limits of (?:the )?(?P<name>.+?)\s*[.,]?$",
    re.IGNORECASE,
)


def name_of(lines: list[str]) -> dict[str, Any]:
    """The type, name, part and designator of an airspace, from the lines of
    its name: ``ALMATY TMA 1`` (TMA, ALMATY, part 1), ``UAAA FIR`` and
    ``ALMATY FIR`` (FIR, ALMATY, UAAA), ``UAP1`` (P, UAP1), ``RK P73
    SEOUL`` (P, SEOUL, RK P73)."""
    lines = [line.translate(CYRILLIC).upper() for line in lines]
    for phrase, short in PHRASES.items():
        lines = [re.sub(rf"\b{phrase}\b", short, line) for line in lines]
    text = " ".join(lines)
    if match := AREA.match(text):
        return {
            "type": match["type"],
            "name": match["name"].strip() or match["designator"],
            "designator": match["designator"],  # as published: RK P73
        }
    result: dict[str, Any] = {}
    for line in lines:
        if m := re.match(r"^([A-Z]{4})\s+(FIR|UIR)$", line):
            result["designator"] = m[1]
            lines = [x for x in lines if x != line] or lines
            break
    text = " ".join(lines)
    found = list(AIRSPACE_TYPES.finditer(text))
    if not found:
        return {**result, "type": "", "name": text}
    last = found[-1]
    name = text[: last.start()].strip(" -,")
    part = text[last.end() :].strip(" -,")
    if part.startswith(")"):  # in a name: S1(… PROTECTED AREA)
        return {**result, "type": "", "name": text}
    if last[1] == "SECTOR":
        result["designator"] = part or name
        return {"type": "SECTOR", "name": name, **result, "part": part}
    return {"type": last[1], "name": name, "part": part, **result}


#: the name of an airspace alone on a line, possibly numbered: A. BURI RAM
#: CONTROL ZONE, B. CHIANG RAI TERMINAL CONTROL AREA (Thailand)
NAME_LINE = re.compile(
    r"^(?:[A-Z]\.\s*)?(?P<name>[A-Z][A-Z .'’/–-]+?\s(?:CONTROL ZONE|TERMINAL "
    r"CONTROL AREA|AERODROME TRAFFIC ZONE|TMA|CTR|ATZ))$"
)


def _split(rows: list[list[list[str]]]) -> list[list[list[str]]]:
    """The rows with several airspaces in their first cell (Thailand: a
    CTR then a TMA) cut in one row per airspace, without the heading of
    the group (BURI RAM CONTROLLED AIRSPACES) and the numbering (A.)."""
    result = []
    for cells in rows:
        first = cells[0] if cells else []
        starts = [i for i, line in enumerate(first) if NAME_LINE.match(line)]
        if not starts:
            result.append(cells)
            continue
        for n, start in enumerate(starts):
            end = starts[n + 1] if n + 1 < len(starts) else len(first)
            lines = [
                NAME_LINE.match(first[start])["name"],
                *first[start + 1 : end],
            ]
            result.append([lines, *(cells[1:] if n == 0 else [])])
    return result


def airspaces(
    rows: list[list[list[str]]],
    navaids: None | dict[str, tuple[float, float]] = None,
    remarks: bool = False,
    shorter: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of the tables of ENR 2.1 and ENR 5.1 of an eAIP (rows
    of ``table_rows``), a row per airspace: its name, its lateral limits
    (lines with coordinates, a circle, or ``Within the lateral limits of``
    another airspace), its vertical limits (``FL 150 / 3000 FT ALT``, in
    this cell or the next ones, or alone in the next row) and its class;
    with ``remarks``, the last cell as remarks (ENR 5.1); with ``shorter``,
    an arc without direction is the shorter one (``freetext.lateral``).
    Also the problems found: the airspaces not understood are skipped."""
    from aiploader.formats import airspace, freetext

    entries: list[dict[str, Any]] = []
    problems: list[str] = []
    previous: None | dict[str, Any] = None
    rows = _split(rows)
    feet = False  # the limits in feet without unit: Korea
    for cells in rows:
        if any("(ft)" in line for cell in cells for line in cell):
            feet = True
        if not cells or not cells[0]:
            continue
        first = cells[0]
        lateral_at = next(
            (
                i
                for i, line in enumerate(first)
                if i > 0
                and (
                    freetext.COORDINATES.search(line)
                    or re.search(r"\bcircle\b|\bradius\b", line, re.IGNORECASE)
                    or REFERENCE.search(line)
                )
            ),
            None,
        )
        if lateral_at is None:
            # the vertical limits of the previous airspace, in a row alone
            if (
                previous is not None
                and "limits" not in previous
                and (found := freetext.limits(first[0], feet=feet)) is not None
            ):
                previous["limits"] = found
                classes = CLASS.findall(" ".join(first))
                if len(classes) == 1:
                    previous["class"] = classes[0].replace(" ", "")
            continue
        # the name: the first lines, short; a description of the lateral
        # limits may follow (RK P518: The area between Demarcation and…)
        heading = 1
        while (
            heading < lateral_at
            and len(first[heading].split()) <= 5
            and not re.match(
                r"(an? )?(area|circle)\b", first[heading], re.IGNORECASE
            )
        ):
            heading += 1
        lines = [line for cell in cells[:2] for line in cell]
        lateral: list[str] = list(first[heading:lateral_at])
        vertical = None
        for line in first[lateral_at:]:
            if (
                lateral
                and freetext.COORDINATES.search(" ".join(lateral))
                and re.fullmatch(r"[A-Z][A-Z ]{3,}", line)
            ):
                break  # another description: CIVIL CORRIDOR (Korea)
            if vertical is None and not freetext.COORDINATES.search(line):
                vertical = freetext.limits(line, feet=feet)
                if vertical is not None:
                    continue
            if vertical is None and not CLASS.search(line):
                lateral.append(line)
                # the limits after the lateral ones: … 064718N 1010853E up
                # to but not including 2000 ft AGL / GND (Thailand)
                last = list(freetext.COORDINATES.finditer(line))
                if last and vertical is None:
                    vertical = freetext.limits(
                        line[last[-1].end() :], feet=feet
                    )
        if vertical is None:
            # in the next cell (not the remarks: Ground to ground firing)
            for cell in cells[1:2]:
                # or on two lines: 400 FT ALT, GND (Singapore); 2000, FT ALT /
                # GND (Malaysia)
                for line in [*cell, " / ".join(cell), " ".join(cell)]:
                    if (
                        vertical := freetext.limits(line, feet=feet)
                    ) is not None:
                        break
                if vertical is not None:
                    break
        named = name_of(first[:heading])
        alone = not named["type"] and len(named["name"]) <= 8
        # Thailand: Area 2 after VTD59 SURAT THANI (Area 1)
        area = named["type"] == "AREA" and not named["name"]
        if (alone or area) and previous is not None and previous["type"]:
            # a part of the previous airspace (Korea: T 02 after the Seoul
            # Terminal Control Area T 01)
            named = {
                **{
                    k: previous[k]
                    for k in ("type", "name", "designator")
                    if k in previous
                },
                "part": named["name"]
                if alone
                else f"Area {named['part'].split()[0]}",
            }
        entry = {
            **named,
            "lateral": " ".join(lateral),
            "remarks": " ".join(cells[-1])
            if remarks and len(cells) > 2
            else "",
        }
        if vertical is not None:
            entry["limits"] = vertical
        classes = CLASS.findall(" ".join(lines))
        if len(classes) == 1:  # not several classes by levels (FIR)
            entry["class"] = classes[0].replace(" ", "")
        entries.append(entry)
        previous = entry
    found: dict[tuple[str, str], dict[str, Any]] = {}
    by_reference: dict[str, list] = {}
    pending = []
    for entry in entries:
        label = (
            f"{entry['type']} {entry['name']} {entry.get('part', '')}".strip()
        )
        if "limits" not in entry:
            problems.append(f"{label}: no vertical limits")
            continue
        if not entry["type"] or not entry["name"]:
            # S1(INCHEON … PROTECTED AREA), a table of parts without name
            problems.append(f"{label}: no type or name")
            entry.pop("limits")
            continue
        if REFERENCE.search(entry["lateral"]):
            pending.append(entry)
            continue
        boundary, issues = freetext.lateral(entry["lateral"], navaids, shorter)
        if issues or not boundary:
            problems.extend(f"{label}: {issue}" for issue in issues)
            continue
        entry["boundary"] = boundary
        for key in (entry.get("designator"), entry["name"]):
            if key:
                by_reference.setdefault(key, boundary)
    for entry in pending:
        target = REFERENCE.search(entry["lateral"])["name"]
        words = target.split()
        boundary = by_reference.get(words[0]) or by_reference.get(target)
        if boundary is None:
            problems.append(f"{entry['name']}: {target} not found")
            continue
        entry["boundary"] = boundary
    for entry in entries:
        if "boundary" not in entry:
            continue
        upper, lower = entry["limits"]
        volume: dict[str, Any] = {}
        if entry.get("part"):
            volume["part"] = entry["part"]
        if entry.get("class"):
            volume["class"] = entry["class"]
        volume["lower"], volume["upper"] = lower, upper
        if entry["remarks"]:
            volume["remarks"] = entry["remarks"]
        volume["boundary"] = entry["boundary"]
        volume["polygon"] = airspace.polygon(entry["boundary"])
        if not airspace.simple(volume["polygon"]):
            problems.append(f"{entry['type']} {entry['name']}: crosses itself")
            continue
        if freetext.approximate(entry["boundary"]):
            volume["approximate"] = True
        key = (entry["type"], entry["name"])
        if entry["type"] in ("P", "R", "D", "TRA", "TSA"):
            # several areas may have the same name: EER3 FAUNA, EER4 FAUNA
            key = (entry["type"], entry.get("designator") or entry["name"])
        target = found.setdefault(
            key,
            {
                "type": entry["type"],
                "name": entry["name"],
                **(
                    {"designator": entry["designator"]}
                    if entry.get("designator") and entry["type"] != "SECTOR"
                    else {}
                ),
                "volumes": [],
            },
        )
        if entry["type"] == "SECTOR":
            # a sector per designator
            key = (entry["type"], entry["designator"])
            target = found.setdefault(
                key,
                {
                    "type": "SECTOR",
                    "name": entry["name"],
                    "designator": entry["designator"],
                    "volumes": [],
                },
            )
            volume.pop("part", None)
        target["volumes"].append(volume)
    result = [a for a in found.values() if a["volumes"]]
    return airspace.identify(result), problems
