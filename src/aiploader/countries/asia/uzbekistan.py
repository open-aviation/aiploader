"""The AIP of Uzbekistan (Uzaeronavigation), PDF with a text layer, no
registration: https://uzaeronavigation.com/ais/ links each part of the AIP
(``FileView('/media/file/enr31_<hash>.pdf')``); ENR 3.1 holds every ATS
route (upper and lower airspace); ENR 2.1 (``enr21_*``) and ENR 5.1
(``enr51_*``) the airspaces, see docs/uzbekistan.md."""

from __future__ import annotations

import functools
import re
from typing import Any

from aiploader.formats import freetext, pdfairspaces, pdfsource

INDEX = "https://uzaeronavigation.com/ais/"
FILE = re.compile(r"FileView\('(/media/file/enr\d+_[^']+\.pdf)'\)")
#: the name of an airspace of ENR 2.1, centred: TASHKENT CTA SECTOR «1UL»
NAME = re.compile(
    r'^[A-Z][A-Z «»0-9"/-]*\b(FIR|CTA|TMA|TCA|CTR|FIZ|ATZ|SECTOR)\b'
    r'[A-Z «»0-9"/-]*$'
)
#: the coordinates N423000.0 E0635000.0, sometimes without the E
NORMALIZE = functools.partial(freetext.hemisphere_first, east=True)


def files() -> list[str]:
    html = pdfsource.request(INDEX).decode("utf-8", "replace")
    return sorted(set(FILE.findall(html)))


def pages(found: None | list[str] = None) -> list[str]:
    found = files() if found is None else found
    # the whole ENR 3.1 (enr31_*), not the PDF of each group of routes
    return [
        f"https://uzaeronavigation.com{path}"
        for path in found
        if "/enr31_" in path
    ]


def airspaces(found: list[str]) -> dict[str, Any]:
    """The readers of ENR 2.1 and ENR 5.1, by URL."""
    result: dict[str, Any] = {}
    for path in found:
        url = f"https://uzaeronavigation.com{path}"
        if "/enr21_" in path:
            result[url] = lambda text: pdfairspaces.airspaces(
                text, NAME, 60, 60, normalize=NORMALIZE
            )
        elif "/enr51_" in path:
            result[url] = lambda text: pdfairspaces.airspaces(
                text,
                re.compile(r"^UZ\([PRD]\)\d+$"),
                35,
                48,
                normalize=NORMALIZE,
            )
    return result


def edition() -> dict[str, Any]:
    found = files()
    return pdfsource.edition(
        "uzbekistan", pages(found), INDEX, airspaces(found)
    )
