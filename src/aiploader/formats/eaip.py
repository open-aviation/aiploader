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
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Any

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


def request(url: str) -> bytes:
    quoted = urllib.parse.quote(url, safe=":/?=&%#")
    headers = {"User-Agent": "aiploader"}
    with urllib.request.urlopen(
        urllib.request.Request(quoted, headers=headers), timeout=300
    ) as response:
        return response.read()


def degrees(d: str, m: str, s: str, hemisphere: str) -> float:
    value = int(d) + int(m) / 60 + float(s) / 3600
    return round(-value if hemisphere in "SW" else value, 7)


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


def menu_pages(menu_url: str, section: str = "ENR-3") -> list[str]:
    """The pages of a section, from the menu of an edition."""
    root = lxml.html.fromstring(request(menu_url))
    pages = []
    for href in root.xpath("//a/@href"):
        url = urllib.parse.urljoin(menu_url, href.split("#")[0].split("?")[0])
        if f"-{section}" in url and url not in pages:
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


def parse_points(html: bytes, navaids: bool) -> list[dict[str, Any]]:
    """The navaids (ENR 4.1: name and type, identifier, frequency,
    coordinates) or significant points (ENR 4.4: name, coordinates) of a
    page, from the rows having coordinates."""
    root = without_parameters(lxml.html.fromstring(html))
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
        else:
            name = cells[0].split()[0] if cells[0] else ""
            if not re.fullmatch(r"[A-Z]{2,5}", name) or re.fullmatch(
                KIND, name
            ):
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
        attributes = {k: p[k] for k in ("description", "frequency") if k in p}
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
    return result


def routes_of_menu(
    country: str, edition: dict[str, Any], menu: str
) -> dict[str, Any]:
    """The routes (ENR 3), navaids (ENR 4.1) and points (ENR 4.4) of an
    edition, from its menu."""
    found, sources = routes_of_pages(menu_pages(menu))
    points, more = points_of_menu(menu)
    return {
        "country": country,
        **edition,
        "sources": sources + more,
        "points": points,
        "routes": found,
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
        return routes_of_menu(self.country, edition, menu)
