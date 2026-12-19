"""ATS routes of the AIP of Thailand.

The Civil Aviation Authority of Thailand publishes the eAIP (EUROCONTROL eAIP
format) on https://aip.caat.or.th, without registration. Its index lists
every AIRAC edition since 2020 (`2026-11-26-AIRAC`). The navaids are named
in full in ENR 3 (BANGKOK DVOR); their identifiers come from ENR 4.1.
"""

from __future__ import annotations

from typing import Any

from aiploader.formats import eaip

HOST = "https://aip.caat.or.th"
SITE = eaip.Site(
    country="Thailand",
    history=f"{HOST}/",
    base=HOST,
    menu="VT-menu-en-GB.html",
    language="en-GB",
)


def editions() -> list[dict[str, Any]]:
    return SITE.editions()


def in_effect(when: None | str = None) -> dict[str, Any]:
    return SITE.in_effect(when)


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    return SITE.routes(edition)
