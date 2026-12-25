"""Airspaces of the AIP of France, from the export of the database of the
SIA (Service de l'Information Aéronautique).

The SIA publishes, for each AIRAC cycle, an export of its database,
``export_xml_bd_sia_<date>-v<NN>.zip``, free, under the Licence Ouverte
(the source and its date are to be mentioned), in the "Produits numériques
en libre disposition" of its shop (a free account is needed):
``AIXM4.5_all_FR_OM_<date>.xml`` (AIXM 4.5, France and overseas, read here
by ``aiploader.formats.aixm45``) and ``XML_SIA_<date>.xml`` (the format of
the SIA, not read).

The zip is downloaded by hand into ``$AIRAC_DATA/sia_france/<YYYYMMDD>/``, and
read as it is: the AIXM member is streamed from it.
"""

from __future__ import annotations

import hashlib
import logging
import re
import zipfile
from datetime import datetime
from importlib.metadata import version as package_version
from pathlib import Path
from typing import Any

from pitot.airac import airac_cycle, airac_interval

from aiploader.dataset import Edition
from aiploader.formats import aixm45
from aiploader.formats.airspace import components, identify

_log = logging.getLogger(__name__)

SHOP = (
    "https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-"
    "disposition/les-bases-de-donnees-sia.html"
)


#: the export of the database of the SIA, one per AIRAC cycle
EXPORT = re.compile(
    r"^export_xml_bd_sia_(?P<date>\d{4}-\d{2}-\d{2})-v(?P<version>\d+)\.zip$",
    re.IGNORECASE,
)
#: the types of the airspaces in the export (codeType, txtLocalType)
LOCAL_TYPES = {"FLIGHT INFORMATION SECTOR": "SIV", "DLG-ATS": "DELEGATION"}


def exports(folder: Path) -> dict[str, Path]:
    """The exports of the SIA downloaded in a folder, one sub-folder per
    edition (<folder>/20261126/export_xml_bd_sia_2026-11-26-v03.zip), by
    effective date: the highest version of each."""
    found: dict[str, tuple[int, Path]] = {}
    for path in Path(folder).expanduser().glob("*/*"):
        if (match := EXPORT.match(path.name)) is None:
            continue
        version = int(match["version"])
        if version >= found.get(match["date"], (-1, path))[0]:
            found[match["date"]] = (version, path)
    return {date: path for date, (_, path) in sorted(found.items())}


def export_in_effect(folder: Path, when: None | str = None) -> None | Path:
    """The export of the edition in effect at a date (today by default),
    if downloaded: the AIRAC cycle of its effective date is in effect."""
    day = when or datetime.now().strftime("%Y-%m-%d")
    for effective, path in reversed(exports(folder).items()):
        if effective <= day:
            if airac_cycle(effective) == airac_cycle(day):
                return path
            return None
    return None


def missing(folder: Path, when: None | str = None) -> str:
    """Where to get the export of the edition in effect at a date, and
    where to put it."""
    day = when or datetime.now().strftime("%Y-%m-%d")
    cycle = airac_cycle(day)
    effective = airac_interval(cycle)[0]
    return (
        f"No export of the SIA for the AIRAC cycle {cycle} (in effect on "
        f"{day}) in {folder}.\n"
        f"Download export_xml_bd_sia_<date>-v<NN>.zip (free, a free account "
        f"of the shop) from\n  {SHOP}\n"
        f'("Données aéronautiques XML AIRAC {cycle[2:]}/{cycle[:2]}", '
        f"under the Licence Ouverte), and put it, as it is, in\n"
        f"  {folder / f'{effective:%Y%m%d}'}/"
    )


def kind(ase: dict[str, Any]) -> str:
    """The type of an airspace of the export, as in the eAIP: SIV for the
    flight information sectors, the local type of the other airspaces
    (LTA, RMZ, TMZ, AER…)."""
    local = ase.get("txtLocalType")
    if ase["type"] == "RAS":
        return LOCAL_TYPES.get(local or "", local or "RAS")
    if ase["type"] == "D-OTHER":
        return local or ase["type"]
    return ase["type"]


def edition(path: Path) -> Edition:
    """The aerodromes, points, navaids, ATS routes and airspaces of the
    AIXM 4.5 data set of an export of the SIA, read from the zip file."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    with zipfile.ZipFile(path) as archive:
        members = [
            n
            for n in archive.namelist()
            if re.match(
                r"AIXM4\.5_.*\.xml$", n.rsplit("/", 1)[-1], re.IGNORECASE
            )
        ]
        if not members:
            raise ValueError(f"{path}: no AIXM 4.5 data set")
        with archive.open(members[0]) as f:
            data = aixm45.read(f)
    effective = EXPORT.match(path.name)["date"]
    result = Edition(
        country="france",
        effective=effective,
        airac=airac_cycle(effective),
        edition=path.stem,
        sources=[
            {
                "file": path.name,
                "member": members[0],
                "sha256": digest.hexdigest(),
            }
        ],
        extraction={"tool": f"aiploader {package_version('aiploader')}"},
    )
    aixm45.fill(result, data)
    found, merged = components(aixm45.airspaces(data, kind))
    _log.info(f"{merged} airspaces made of parts sharing type and designator")
    result.airspaces = identify(found)
    return result
