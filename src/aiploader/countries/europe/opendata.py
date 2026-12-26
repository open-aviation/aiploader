"""The states publishing their AIP data set in AIXM 5.1, without
registration: Germany (DFS), Spain (ENAIRE), Georgia (Sakaeronavigatsia)
and the United Kingdom (NATS). See docs/europe.md.

thrust reads AIXM, so there is no archive to build: the files are only
downloaded and sorted by feature (``aiploader.formats.aixm``), in
``<root>/<country>/AIRAC_<cycle>/``, with a ``manifest.json`` (the addresses
of the files, their SHA-256, the effective date)."""

from __future__ import annotations

import hashlib
import html
import io
import json
import re
import shutil
import urllib.parse
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from pitot.airac import airac_cycle

from aiploader.formats import aixm, eaip

Info = dict[str, Any]


def iso(value: str) -> str:
    """20261224: 2026-12-24."""
    return datetime.strptime(value, "%Y%m%d").date().isoformat()


#: the data sets of Germany read by thrust (the airspaces are published
#: twice: here with the borders drawn, not as references)
GERMANY = (
    "ED AirportHeliport",
    "ED Airspace StrokedBorders",
    "ED Navaids",
    "ED Routes",
    "ED Runway",
    "ED Waypoints",
)


def _germany(page: bytes, index: str) -> list[Info]:
    def leaves(item: Info) -> list[Info]:
        if "releases" in item:
            return [item]
        return [x for child in item.get("items", []) for x in leaves(child)]

    result = []
    for amendment in json.loads(page)["Amdts"]:
        files: dict[str, tuple[str, str]] = {}
        for group in (amendment.get("Metadata") or {}).get("datasets", []):
            for leaf in leaves(group):
                for release in leaf["releases"]:
                    if leaf["name"] in GERMANY and release["type"].startswith(
                        "AIXM"
                    ):
                        files[leaf["name"]] = (
                            f"{index}{amendment['Amdt']}/{release['filename']}",
                            release["effectiveDate"],
                        )
        dates = {effective for _, effective in files.values()}
        if len(files) == len(GERMANY) and len(dates) == 1:
            result.append(
                {
                    "effective_date": dates.pop(),
                    "urls": [url for url, _ in files.values()],
                }
            )
    return result


def _archives(pattern: str) -> Callable[[bytes, str], list[Info]]:
    """A page with one ZIP per edition, its date in its name."""
    link = re.compile(rf'href="([^"]*{pattern})"')

    def read(page: bytes, index: str) -> list[Info]:
        content = html.unescape(page.decode("utf-8", "replace"))
        found = {m[2]: m[1] for m in link.finditer(content)}
        return [
            {
                "effective_date": iso(day),
                "urls": [urllib.parse.urljoin(index, url)],
            }
            for day, url in found.items()
        ]

    return read


SPAIN = re.compile(
    r'href="(contenido_Datasets/[^"]*_AIP_DS_FULL_(?!Obst)[^"]*'
    r'(?<!_Metadata)\.xml)"'
)
#: 24-DEC-26 (Incorporados AIRAC 12/26 y AMDT 414/26)
SPAIN_DATE = re.compile(r"(\d{2}-[A-Z]{3}-\d{2}) \(Incorporados")


def _spain(page: bytes, index: str) -> list[Info]:
    """The edition in force only: one file for the airspaces, one for the
    routes, one per aerodrome, each from its last amendment."""
    content = html.unescape(page.decode("utf-8", "replace"))
    day = SPAIN_DATE.search(content)
    files = list(dict.fromkeys(SPAIN.findall(content)))
    if day is None or not files:
        return []
    months = [
        "JAN",
        "FEB",
        "MAR",
        "APR",
        "MAY",
        "JUN",
        "JUL",
        "AUG",
        "SEP",
        "OCT",
        "NOV",
        "DEC",
    ]
    # ENE, ABR, AGO, DIC in case the month is written in Spanish
    spanish = {"ENE": 1, "ABR": 4, "AGO": 8, "DIC": 12}
    d, month, y = day[1].split("-")
    number = spanish.get(month) or months.index(month) + 1
    return [
        {
            "effective_date": date(2000 + int(y), number, int(d)).isoformat(),
            "urls": [urllib.parse.urljoin(index, f) for f in files],
        }
    ]


def documents(url: str, data: bytes) -> list[bytes]:
    """The AIXM documents of a file downloaded: itself, or the full data
    set of a ZIP (not the differences with the previous one), checked with
    the SHA-256 next to it."""
    if not url.lower().endswith(".zip"):
        return [data]
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [
            n
            for n in archive.namelist()
            if n.lower().endswith(".xml") and "_DS_FULL_" in n
        ]
        if len(names) != 1:
            raise ValueError(f"{url}: {len(names)} full data sets")
        content = archive.read(names[0])
        for name in archive.namelist():
            stem = name.removesuffix(".sha256").removesuffix(".xml")
            if name.endswith(".sha256") and stem == names[0][:-4]:
                published = archive.read(name).decode("ascii", "replace")
                if hashlib.sha256(content).hexdigest() not in published:
                    raise ValueError(f"{url}: not the SHA-256 published")
    return [content]


@dataclass
class Dataset:
    """The data sets of a state, listed on its page ``index``."""

    country: str
    index: str
    catalogue: Callable[[bytes, str], list[Info]]
    licence: str

    def editions(self) -> list[Info]:
        """The editions online, by effective date."""
        found = self.catalogue(eaip.request(self.index), self.index)
        if not found:
            raise ValueError(f"{self.country}: no data set in {self.index}")
        return sorted(found, key=lambda e: e["effective_date"])

    def in_effect(self, when: None | str = None) -> Info:
        """The edition in effect at a date (today by default)."""
        day = when or date.today().isoformat()
        found = [e for e in self.editions() if e["effective_date"] <= day]
        if not found:
            raise ValueError(f"{self.country}: no edition in effect on {day}")
        return found[-1]

    def download(self, info: Info, root: Path) -> tuple[Path, dict[str, int]]:
        """Download an edition and sort it by feature; its folder, and the
        number of features. The folder appears once it is complete."""
        cycle = airac_cycle(info["effective_date"])
        folder = root / self.country / f"AIRAC_{cycle}"
        with ThreadPoolExecutor(4) as pool:
            files = list(pool.map(eaip.request, info["urls"]))
        contents = [
            document
            for url, data in zip(info["urls"], files, strict=True)
            for document in documents(url, data)
        ]
        partial = folder.with_name(f".{folder.name}.partial")
        shutil.rmtree(partial, ignore_errors=True)
        counts = aixm.sort(contents, partial)
        manifest = {
            "country": self.country,
            "effective": info["effective_date"],
            "airac": cycle,
            "index": self.index,
            "licence": self.licence,
            "sources": [
                {"url": url, "sha256": hashlib.sha256(data).hexdigest()}
                for url, data in zip(info["urls"], files, strict=True)
            ],
            "features": counts,
        }
        (partial / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        )
        partial.rename(folder)
        return folder, counts


DATASETS = {
    d.country: d
    for d in (
        Dataset(
            "georgia",
            "https://ais.airnav.ge/en/aip-dataset",
            _archives(r"/UG_AIP_DS_(\d{8})_AIRAC\.zip"),
            "see the page of the index",
        ),
        Dataset(
            "germany",
            "https://aip.dfs.de/datasets/rest/",
            _germany,
            "CC BY 4.0 (DFS); CC BY-NC 4.0 (data of the aerodrome operators)",
        ),
        Dataset(
            "spain",
            "https://aip.enaire.es/AIP/DatosDigitales-es.html",
            _spain,
            "see the page of the index",
        ),
        Dataset(
            "uk",
            "https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/"
            "digital-datasets/",
            _archives(r"/EG_AIP_DS_(\d{8})_XML\.zip"),
            "see the page of the index",
        ),
    )
}
