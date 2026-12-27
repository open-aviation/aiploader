"""ATS routes and airspaces of the AIP of Kazakhstan.

Kazaeronavigatsia publishes the eAIP (EUROCONTROL eAIP format, in English
and Russian) on https://www.ans.kz/en/ais/eaip, without registration: the
edition in effect and the next one only, no history. Each page of ENR 3
holds the whole ENR 3; the RNAV routes are in ENR 3.2 (one page per first
letter of the designator). The airspaces are in ENR 2.1 (FIR, sectors,
CTA, TMA, CTR, ATZ) and ENR 5.1 (P, R, D), see docs/kazakhstan.md.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from aiploader.formats import eaip

HOST = "https://www.ans.kz"
CATALOGUE = f"{HOST}/en/ais/eaip"
EDITION = re.compile(
    r'href="/AIP/eAIP/(?P<path>(?P<date>\d{4}-\d{2}-\d{2})(?P<airac>-AIRAC)?)'
    r'/html/index-en-GB\.html"'
)


def editions() -> list[dict[str, Any]]:
    """The editions on the site (the one in effect and the next one)."""
    page = eaip.request(CATALOGUE).decode("utf-8", errors="replace")
    found = {
        m["path"]: {
            "edition": m["path"],
            "effective_date": m["date"],
            "airac": m["airac"] is not None,
            "index": f"{HOST}/AIP/eAIP/{m['path']}/html/index-en-GB.html",
        }
        for m in EDITION.finditer(page)
    }
    return sorted(found.values(), key=lambda e: e["effective_date"])


def in_effect(when: None | str = None) -> dict[str, Any]:
    day = when or datetime.now().strftime("%Y-%m-%d")
    candidates = [e for e in editions() if e["effective_date"] <= day]
    if not candidates:
        raise ValueError(f"No edition in effect on {day} on {CATALOGUE}")
    return candidates[-1]


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    base = f"{HOST}/AIP/eAIP/{edition['edition']}/html/eAIP"
    menu = f"{base}/UA-menu-en-GB.html"
    found, sources = eaip.routes_of_pages(eaip.menu_pages(menu))
    points, more = eaip.points_of_menu(menu)
    sources += more
    airspaces, _, more = eaip.airspaces_of_menu(menu, points)
    sources += more
    return {
        "country": "Kazakhstan",
        **edition,
        "sources": sources,
        "points": points,
        "routes": found,
        "airspaces": airspaces,
    }
