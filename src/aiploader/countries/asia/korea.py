"""ATS routes and airspaces (ENR 2.1, ENR 5.1, see docs/korea.md) of the
AIP of the Republic of Korea.

The Office of Civil Aviation publishes the eAIP (EUROCONTROL eAIP format) on
https://aim.koca.go.kr, without registration. The history page lists every
edition since December 2021, AIRAC (`2026-11-25-AIRAC`) and between cycles
(`2026-12-10`), with its effective date.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from aiploader.formats import eaip

HOST = "https://aim.koca.go.kr"
PACKAGE = f"{HOST}/eaipPub/Package"
HISTORY = f"{PACKAGE}/history-en-GB.html"
EDITION = re.compile(
    r'href="(?P<path>(?P<date>\d{4}-\d{2}-\d{2})(?P<airac>-AIRAC)?)'
    r'/html/index-en-GB\.html"'
)


def editions() -> list[dict[str, Any]]:
    """The editions of the eAIP, by effective date."""
    page = eaip.request(HISTORY).decode("utf-8", errors="replace")
    found = {
        m["path"]: {
            "edition": m["path"],
            "effective_date": m["date"],
            "airac": m["airac"] is not None,
            "index": f"{PACKAGE}/{m['path']}/html/index-en-GB.html",
        }
        for m in EDITION.finditer(page)
    }
    return sorted(found.values(), key=lambda e: e["effective_date"])


def in_effect(when: None | str = None) -> dict[str, Any]:
    """The edition in effect at a date (today by default)."""
    day = when or datetime.now().strftime("%Y-%m-%d")
    candidates = [e for e in editions() if e["effective_date"] <= day]
    return candidates[-1]


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    base = f"{PACKAGE}/{edition['edition']}/html/eAIP"
    menu = f"{base}/KR-menu-en-GB.html"
    found, sources = eaip.routes_of_pages(eaip.menu_pages(menu))
    points, more = eaip.points_of_menu(menu)
    sources += more
    airspaces, _, more = eaip.airspaces_of_menu(menu, points)
    sources += more
    return {
        "country": "Korea",
        **edition,
        "sources": sources,
        "points": points,
        "routes": found,
        "airspaces": airspaces,
    }
