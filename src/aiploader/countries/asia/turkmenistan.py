"""The AIP of Turkmenistan («Turkmenhowayollary» State Service), PDF with a
text layer, no registration, published by the CAICA (Russia):
http://www.caica.ru/aiptkm/validaip/ (linked from caa.gov.tm). ENR 3.1 to
3.5 are ``aiptkm/enr/enr3/enr3-<n>.pdf``; ENR 3.2 holds the upper routes."""

from __future__ import annotations

from typing import Any

from aiploader.formats import pdfsource

INDEX = "http://www.caica.ru/aiptkm/validaip/"
PAGES = [f"{INDEX}aiptkm/enr/enr3/enr3-{n}.pdf" for n in (1, 2, 3, 5)]


def edition() -> dict[str, Any]:
    return pdfsource.edition("turkmenistan", PAGES, INDEX)
