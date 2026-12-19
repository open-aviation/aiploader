"""ATS routes of the AIP of Malaysia.

The Civil Aviation Authority of Malaysia publishes the eAIP (EUROCONTROL
eAIP format) on https://aip.caam.gov.my, without registration. Its history
page lists the editions, AIRAC (`2026-10-29-AIRAC`) and between cycles
(`2026-11-03`).
"""

from __future__ import annotations

from typing import Any

from aiploader.formats import eaip

BASE = "https://aip.caam.gov.my/aip/eAIP"
SITE = eaip.Site(
    country="Malaysia",
    history=f"{BASE}/history-en-MS.html",
    base=BASE,
    menu="WM-menu-en-MS.html",
    language="en-MS",
)


def editions() -> list[dict[str, Any]]:
    return SITE.editions()


def in_effect(when: None | str = None) -> dict[str, Any]:
    return SITE.in_effect(when)


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    return SITE.routes(edition)
