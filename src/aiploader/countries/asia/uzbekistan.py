"""The AIP of Uzbekistan (Uzaeronavigation), PDF with a text layer, no
registration: https://uzaeronavigation.com/ais/ links each part of the AIP
(``FileView('/media/file/enr31_<hash>.pdf')``); ENR 3.1 holds every ATS
route (upper and lower airspace)."""

from __future__ import annotations

import re
from typing import Any

from aiploader.formats import pdfsource

INDEX = "https://uzaeronavigation.com/ais/"
FILE = re.compile(r"FileView\('(/media/file/enr3\d?_[^']+\.pdf)'\)")


def pages() -> list[str]:
    html = pdfsource.request(INDEX).decode("utf-8", "replace")
    found = sorted(set(FILE.findall(html)))
    # the whole ENR 3.1 (enr31_*), not the PDF of each group of routes
    return [
        f"https://uzaeronavigation.com{path}"
        for path in found
        if "/enr31_" in path
    ]


def edition() -> dict[str, Any]:
    return pdfsource.edition("uzbekistan", pages(), INDEX)
