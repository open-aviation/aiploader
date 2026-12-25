"""ATS routes of the AIP of Thailand.

The Civil Aviation Authority of Thailand publishes the eAIP (EUROCONTROL eAIP
format) on https://aip.caat.or.th, without registration. Its index lists
every AIRAC edition since 2020 (`2026-11-26-AIRAC`). The navaids are named
in full in ENR 3 (BANGKOK DVOR); their identifiers come from ENR 4.1.

The airspaces: ENR 5.1 (P, R, D) and the CTR, TMA and ATZ of ENR 2.1, not
its FIR and sectors (along the boundaries of the FIR, or by radials and
distances of a VOR), see docs/thailand.md.
"""

from __future__ import annotations

from typing import Any

from aiploader.formats import eaip

#: the types of ENR 2.1 read
TYPES = ("CTR", "TMA", "ATZ")


def airspaces(
    rows: list, navaids: dict, restricted: bool
) -> tuple[list[dict[str, Any]], list[str]]:
    # the arcs without direction (VTD20 HUA HIN: then along the arc of 30
    # NM radius centred on HHN DVOR/DME): the shorter one
    found, problems = eaip.airspaces(rows, navaids, restricted, shorter=True)
    if restricted:
        return found, problems
    return [a for a in found if a["type"] in TYPES], [
        p for p in problems if p.split(" ")[0] in TYPES
    ]


HOST = "https://aip.caat.or.th"
SITE = eaip.Site(
    country="Thailand",
    history=f"{HOST}/",
    base=HOST,
    menu="VT-menu-en-GB.html",
    language="en-GB",
    sections=("ENR-2.1", "ENR-5.1"),
    parse=airspaces,
)


def editions() -> list[dict[str, Any]]:
    return SITE.editions()


def in_effect(when: None | str = None) -> dict[str, Any]:
    return SITE.in_effect(when)


def routes(edition: dict[str, Any]) -> dict[str, Any]:
    return SITE.routes(edition)
