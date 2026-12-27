"""The AIP of Turkmenistan («Turkmenhowayollary» State Service), PDF with a
text layer, no registration, published by the CAICA (Russia):
http://www.caica.ru/aiptkm/validaip/ (linked from caa.gov.tm). ENR 3.1 to
3.5 are ``aiptkm/enr/enr3/enr3-<n>.pdf``; ENR 3.2 holds the upper routes.
The airspaces are in ENR 2.1 (FIR, TMA) and ENR 5.1 (P, R, D), see
docs/turkmenistan.md."""

from __future__ import annotations

import re
from typing import Any

from aiploader.formats import pdfairspaces, pdfsource

INDEX = "http://www.caica.ru/aiptkm/validaip/"
PAGES = [f"{INDEX}aiptkm/enr/enr3/enr3-{n}.pdf" for n in (1, 2, 3, 5)]


#: the name of an airspace of ENR 2.1, in English: ASHGABAT FIR, Mary TMA
NAME = re.compile(r"^[A-Z][A-Za-z-]+( [A-Z][A-Za-z-]+)? (FIR|UIR|TMA|CTA|CTR)$")
#: the name and the lateral limits left of column 60 (the unit, the
#: call sign… on the right), the vertical limits below them (ENR 2.1) or
#: beside them (ENR 5.1, before the remarks)
AIRSPACES = {
    f"{INDEX}aiptkm/enr/enr2/enr2-1.pdf": lambda text: pdfairspaces.airspaces(
        text, NAME, 60, 60
    ),
    f"{INDEX}aiptkm/enr/enr5/enr5-1.pdf": lambda text: pdfairspaces.airspaces(
        text, re.compile(r"^UT[PRD]\d+$"), 60, 85
    ),
}


def edition() -> dict[str, Any]:
    return pdfsource.edition("turkmenistan", PAGES, INDEX, AIRSPACES)
