"""ATS routes of the AIP of Singapore.

The Civil Aviation Authority of Singapore publishes the eAIP (EUROCONTROL
eAIP format) on https://aim-sg.caas.gov.sg/aip/, without registration: the
edition in effect only, linked as
/aim-content/uploads/aip/10-DEC-2026/AIP-2/2026-10-29-000000/html/index-en-GB.html
(effective date, then the AIRAC date of the base edition).
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from aiploader.formats import eaip

HOST = "https://aim-sg.caas.gov.sg"
CATALOGUE = f"{HOST}/aip/"
EDITION = re.compile(
    r'href="(?P<path>/aim-content/uploads/aip/(?P<date>\d{2}-[A-Z]{3}-\d{4})'
    r'/[^"]*?)/html/index-en-GB\.html"'
)


def editions() -> list[dict[str, Any]]:
    page = eaip.request(CATALOGUE).decode("utf-8", errors="replace")
    found = {}
    for m in EDITION.finditer(page):
        date = datetime.strptime(m["date"], "%d-%b-%Y").strftime("%Y-%m-%d")
        found[m["path"]] = {
            "edition": m["path"].split("/aip/", 1)[1],
            "effective_date": date,
            "airac": False,
            "index": f"{HOST}{m['path']}/html/index-en-GB.html",
        }
    return sorted(found.values(), key=lambda e: e["effective_date"])


def in_effect(when: None | str = None) -> dict[str, Any]:
    day = when or datetime.now().strftime("%Y-%m-%d")
    found = editions()
    candidates = [e for e in found if e["effective_date"] <= day]
    return (candidates or found)[-1]


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    menu = edition["index"].replace(
        "index-en-GB.html", "eAIP/SG-menu-en-GB.html"
    )
    return eaip.routes_of_menu("Singapore", edition, menu)
