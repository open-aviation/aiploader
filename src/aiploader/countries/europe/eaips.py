"""ATS routes, points and airspaces of the open eAIP of European states.

These states publish their eAIP on a site open to everyone. The tables are
read by ``aiploader.formats.eaiprows``, whatever the editor; what differs is
where the editions are listed, one function per site here, and the menu:

- the EUROCONTROL format has a menu ``html/eAIP/<prefix>-menu-….html``;
- the editor of IDS AirNav has a menu ``eAIP/menu.html``, or the list of
  its pages in ``v2/js/datasource.js`` (when its index is
  ``index-v2.html``).

See docs/europe.md.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from aiploader.formats import airspace, eaip, eaiprows

from . import ireland

_log = logging.getLogger("aiploader")

Info = dict[str, Any]


def _page(url: str) -> str:
    return eaip.request(url).decode("utf-8", errors="replace")


def _links(url: str) -> list[str]:
    """The links and frames of a page, as published (with the ``\\`` of IDS AirNav as
    ``/``)."""
    found = re.findall(r"""(?:href|src)\s*=\s*["']([^"'#]+)""", _page(url))
    return [link.strip().replace("\\", "/") for link in found]


def _date(text: str) -> str:
    """26 NOV 2026 or 26-Nov-2026 as 2026-11-26."""
    day = datetime.strptime(text.title().replace("-", " "), "%d %b %Y")
    return day.strftime("%Y-%m-%d")


def _info(name: str, date: str, airac: bool, index: str, menu: str) -> Info:
    return {
        "edition": name,
        "effective_date": date,
        "airac": airac,
        "index": index,
        "menu": menu,
    }


#: the folder of an edition in the EUROCONTROL format
FOLDER = re.compile(r"(?P<date>\d{4}-\d{2}-\d{2})(?P<airac>-AIRAC)?/html\b")
#: the folder of an edition of IDS AirNav: AIRAC AMDT 12-26_2026_11_26/
IDS = re.compile(
    r"^(?P<path>.*?(?P<name>[^/]+)_(?P<y>\d{4})_(?P<m>\d\d)_(?P<d>\d\d))"
    r"/(?P<index>index(?:-v2)?\.html)?$"
)


def eurocontrol(index: str, menu: str) -> list[Info]:
    """The editions linked from a page as …/2026-11-26-AIRAC/html/…"""
    found = {}
    for link in _links(index):
        if match := FOLDER.search(link):
            base = urllib.parse.urljoin(index, link[: match.end()])
            name = match["date"] + (match["airac"] or "")
            found[base] = _info(
                name,
                match["date"],
                match["airac"] is not None,
                link if link.startswith("http") else base + "/",
                f"{base}/eAIP/{menu}",
            )
    return list(found.values())


def ids(index: str) -> list[Info]:
    """The editions of a page of IDS AirNav."""
    found = {}
    for link in _links(index):
        if match := IDS.match(link):
            base = urllib.parse.urljoin(index, match["path"])
            v2 = match["index"] == "index-v2.html"
            found[base] = _info(
                match["name"],
                f"{match['y']}-{match['m']}-{match['d']}",
                "AIRAC" in match["name"],
                f"{base}/{match['index'] or ''}",
                f"{base}/"
                + ("v2/js/datasource.js" if v2 else "eAIP/menu.html"),
            )
    return list(found.values())


def _bosnia() -> list[Info]:
    """The editions are drawn by a script from ``updates.json``."""
    site = "https://eaip.bhansa.gov.ba"
    found = []
    for update in json.loads(_page(f"{site}/updates.json")):
        date = _date(update["effectiveDate"])
        airac = "AIRAC AMDT" in update["description"]
        name = date + ("-AIRAC" if airac else "")
        base = f"{site}/{name}/html"
        found.append(
            _info(
                name,
                date,
                airac,
                f"{base}/index-en-GB.html",
                f"{base}/eAIP/LQ-menu-en-GB.html",
            )
        )
    return found


def _czechia() -> list[Info]:
    """One edition only, without its date: the one of the last amendment of
    GEN 0.2 (number, publication date, effective date)."""
    base = "https://aim.rlp.cz/eaip/html"
    rows = re.findall(
        r'<tr id="(AIRAC|AMDT)-[^"]*">(?:<td>[^<]*</td>){2}'
        r"<td>(\d{2} [A-Z]{3} \d{4})</td>",
        _page(f"{base}/eAIP/LK-GEN-0.2-en-GB.html"),
    )
    if not rows:
        raise ValueError(f"no amendment in GEN 0.2 of {base}")
    date = max(_date(day) for _, day in rows)
    airac = any(k == "AIRAC" and _date(day) == date for k, day in rows)
    return [
        _info(
            date + ("-AIRAC" if airac else ""),
            date,
            airac,
            f"{base}/index-en-GB.html",
            f"{base}/eAIP/LK-menu-en-GB.html",
        )
    ]


def _hungary() -> list[Info]:
    """The index lists a folder per date, whose page links the edition."""
    index = "https://ais.hungarocontrol.hu/aip/"
    folders = {
        urllib.parse.urljoin(index, link)
        for link in _links(index)
        if re.search(r"(?:^|/)\d{4}-\d{2}-\d{2}/$", link)
    }
    found = []
    for folder in sorted(folders):
        try:
            found += eurocontrol(folder, "LH-menu-en-HU.html")
        except urllib.error.HTTPError as error:
            _log.warning(f"{folder}: {error}")
    return found


def _norway() -> list[Info]:
    """The address of the index has a number, given by a redirection."""
    request = urllib.request.Request(
        "https://aim-prod.avinor.no/no/AIP/",
        headers={"User-Agent": "aiploader"},
    )
    with urllib.request.urlopen(
        request, timeout=300, context=eaip.certificates()
    ) as response:
        return eurocontrol(response.url, "EN-menu-en-GB.html")


def _poland() -> list[Info]:
    """The page of the AIP links an index per edition (IFR part)."""
    found = []
    for link in dict.fromkeys(
        _links("https://ais.pansa.pl/en/publications/aip-poland/")
    ):
        if re.search(r"/eaipifr/default_offline_[\d-]+\.html$", link):
            found += ids(link)
    return found


def _slovakia() -> list[Info]:
    """The folder has the date, its menu is next to its pages:
    AIP_SR_EFF_24DEC2026_amdt/html/LZ-frameset-en-SK.html."""
    found = []
    for link in dict.fromkeys(
        _links("https://aim.lps.sk/web/index.php?fn=200&lng=en")
    ):
        if match := re.search(
            r"/AIP_SR_EFF_(\d{2})([A-Z]{3})(\d{4})\w*/html/LZ-frameset", link
        ):
            date = _date(" ".join(match.groups()))
            menu = link.replace("LZ-frameset", "LZ-menu")
            found.append(_info(date, date, False, link, menu))
    return found


@dataclass
class State:
    """An eAIP, with the functions of the modules of ``cli.EAIP``."""

    country: str
    catalogue: Callable[[], list[Info]]
    #: the reader of a page of ENR 2.1 or ENR 5.1 (from its content, the
    #: points of the edition, and whether it is ENR 5.1), if not the one of
    #: ``eaiprows``
    airspaces: (
        None
        | Callable[[bytes, list[dict[str, Any]], bool], tuple[list, list[str]]]
    ) = None
    #: the names of the points read in ENR 4.4
    names: str = r"[A-Z]{2,5}"

    def editions(self) -> list[Info]:
        """The editions on the site by effective date, one per date: the
        amendment between cycles, when it takes effect with an AIRAC one
        (Latvia), includes it."""
        found = sorted(
            self.catalogue(),
            key=lambda e: (
                e["effective_date"],
                "Non-AIRAC" in e["index"],
                not e["airac"],
            ),
        )
        return list({e["effective_date"]: e for e in found}.values())

    def in_effect(self, when: None | str = None) -> Info:
        """The edition in effect at a date (today by default)."""
        day = when or datetime.now().strftime("%Y-%m-%d")
        found = [e for e in self.editions() if e["effective_date"] <= day]
        if not found:
            raise ValueError(f"{self.country}: no edition in effect on {day}")
        return found[-1]

    def routes(self, edition: Info) -> dict[str, Any]:
        return read(self, edition)


def pages(menu: str, section: str) -> list[str]:
    """The pages of a section (``ENR 4.1``) in the menu of an edition."""
    if menu.endswith(("/menu.html", "/datasource.js")):
        base = menu.removesuffix("eAIP/menu.html").removesuffix(
            "v2/js/datasource.js"
        )
        names = re.findall(
            rf"""['"/]((?:[A-Z]{{2}}-)?{re.escape(section)}(?!\d)"""
            r"""[^'"#/\\<>]*-en-GB\.html)""",
            _page(menu),
        )
        return [f"{base}eAIP/{name}" for name in dict.fromkeys(names)]
    return [
        url
        for url in eaip.menu_pages(menu, section.replace(" ", "-"))
        if not re.search(rf"{re.escape(section.replace(' ', '-'))}\d", url)
    ]


def read(state: State, edition: Info) -> dict[str, Any]:
    """The routes (ENR 3), navaids (ENR 4.1), points (ENR 4.4) and
    airspaces (ENR 2.1, ENR 5.1) of an edition."""
    country = state.country
    sections = ("ENR 3", "ENR 4.1", "ENR 4.4", "ENR 2.1", "ENR 5.1")
    urls = {section: pages(edition["menu"], section) for section in sections}
    if not urls["ENR 4.4"]:
        raise ValueError(f"{country}: no page ENR 4.4 in {edition['menu']}")
    sources: list[dict[str, Any]] = []
    contents: dict[str, list[bytes]] = {}

    def fetch(url: str) -> bytes | int:
        try:
            return eaip.request(url)
        except urllib.error.HTTPError as error:
            return error.code

    with ThreadPoolExecutor(4) as executor:
        for section in sections:
            contents[section] = []
            for url, content in zip(
                urls[section], executor.map(fetch, urls[section])
            ):
                if isinstance(content, int):
                    sources.append({"url": url, "error": content})
                    continue
                digest = hashlib.sha256(content).hexdigest()
                sources.append({"url": url, "sha256": digest})
                contents[section].append(content)

    problems: list[str] = []
    routes: dict[str, dict[str, Any]] = {}
    for content in contents["ENR 3"]:
        found, issues = eaiprows.routes(eaiprows.table_rows(content))
        problems += issues
        for route in found:
            routes.setdefault(repr(route), route)
    points = []
    for content in contents["ENR 4.1"]:
        points += eaip.parse_points(content, True) or eaiprows.navaids(
            eaiprows.table_rows(content)
        )
    navaids = eaip.navaid_positions(points)
    for content in contents["ENR 4.4"]:
        points += eaip.parse_points(content, False, state.names)
    airspaces = []
    for section in ("ENR 2.1", "ENR 5.1"):
        for content in contents[section]:
            restricted = section == "ENR 5.1"
            if state.airspaces is not None:
                found, issues = state.airspaces(content, points, restricted)
            else:
                found, issues = eaiprows.airspaces(
                    eaiprows.table_rows(content), navaids, restricted
                )
            airspaces += found
            problems += issues
    for problem in dict.fromkeys(problems):
        _log.info(f"{country}, left out: {problem}")
    return {
        "country": country,
        **edition,
        "sources": sources,
        "points": points,
        "routes": sorted(
            routes.values(),
            key=lambda r: (r["designator"], r["points"][0]["name"]),
        ),
        "airspaces": airspace.identify(airspaces),
    }


STATES = {
    "albania": State(
        "Albania",
        lambda: eurocontrol(
            "https://www.albcontrol.al/aip/", "LA-menu-en-GB.html"
        ),
    ),
    "bosnia": State("Bosnia and Herzegovina", _bosnia),
    "czechia": State("Czechia", _czechia),
    "estonia": State(
        "Estonia",
        lambda: eurocontrol(
            "https://eaip.eans.ee/history-en-GB.html", "EE-menu-en-GB.html"
        ),
    ),
    "finland": State("Finland", lambda: ids("https://www.ais.fi/eaip/")),
    "hungary": State("Hungary", _hungary),
    "iceland": State("Iceland", lambda: ids("https://eaip.isavia.is/")),
    "ireland": State(
        "Ireland",
        lambda: ireland.editions(_links(ireland.INDEX)),
        ireland.airspaces,
    ),
    "kosovo": State(
        "Kosovo", lambda: ids("https://kans-ks.org/eAIP/default.html")
    ),
    "latvia": State(
        "Latvia",
        lambda: eurocontrol("https://ais.lgs.lv/aiseaip", "EV-menu-en-GB.html"),
    ),
    "norway": State("Norway", _norway),
    "poland": State("Poland", _poland),
    "serbia": State(
        "Serbia and Montenegro",
        lambda: eurocontrol(
            "https://smatsa.rs/upload/aip/published/start_page.html",
            "LY-menu-en-GB.html",
        ),
    ),
    "slovakia": State("Slovakia", _slovakia),
    "sweden": State(
        "Sweden",
        lambda: ids("https://aro.lfv.se/content/eaip/default_offline.html"),
    ),
}
