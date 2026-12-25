"""ATS routes and airspaces of an AIP in PDF (see pdfroutes and
pdfairspaces), downloaded each time: the
pages are small. The effective date of the edition is the latest date
printed on the pages (``02 OCT 25``)."""

from __future__ import annotations

import hashlib
import re
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from aiploader.formats.airspace import identify
from aiploader.formats.pdfroutes import parse_routes, text

DATE = re.compile(
    r"\b(\d{2} (?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) \d{2})\b"
)


def request(url: str) -> bytes:
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "aiploader"}),
        timeout=180,
    ) as response:
        return response.read()


def edition(
    country: str,
    urls: list[str],
    index: str,
    airspaces: None | dict[str, Any] = None,
) -> dict[str, Any]:
    """The routes of the pages ``urls``, and the airspaces of the pages
    ``airspaces`` (URL: the reader of their text, giving the airspaces and
    the problems found, ``aiploader.formats.pdfairspaces``)."""
    routes: list[dict[str, Any]] = []
    found: list[dict[str, Any]] = []
    readers = airspaces or {}
    sources: list[dict[str, Any]] = [{"index": index}]
    dates: set[str] = set()
    with tempfile.TemporaryDirectory() as folder:
        for url in [*urls, *readers]:
            data = request(url)
            path = Path(folder) / url.rsplit("/", 1)[-1]
            path.write_bytes(data)
            content = text(path)
            sources.append(
                {"url": url, "sha256": hashlib.sha256(data).hexdigest()}
            )
            dates.update(
                datetime.strptime(d, "%d %b %y").date().isoformat()
                for d in DATE.findall(content[:200_000])
            )
            if url in readers:
                found.extend(readers[url](content)[0])
            else:
                routes.extend(parse_routes(content))
    return {
        "country": country,
        "effective_date": max(dates),
        "sources": sources,
        "routes": routes,
        "airspaces": identify(found),
    }
