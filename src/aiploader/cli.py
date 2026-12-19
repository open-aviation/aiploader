"""aiploader japan build [YYYYMMDD ...]
aiploader <country> editions | aiploader <country> routes [--date YYYY-MM-DD]
(eAIP: korea, kazakhstan, thailand, malaysia, singapore)
aiploader <country> routes (PDF: uzbekistan, turkmenistan)"""

from __future__ import annotations

import argparse
import logging
import os
from importlib.metadata import version as package_version
from pathlib import Path

from pitot.airac import airac_cycle

from .countries.asia import (
    kazakhstan,
    korea,
    malaysia,
    singapore,
    thailand,
    turkmenistan,
    uzbekistan,
)
from .countries.asia.japan import swim
from .formats import eaip


def xdg(variable: str, default: str) -> Path:
    """A base directory of the XDG specification ($XDG_DATA_HOME,
    $XDG_CACHE_HOME), or its default under the home directory."""
    value = os.environ.get(variable)
    return Path(value).expanduser() if value else Path.home() / default


#: where the archives are written: $AIPLOADER_DATA, else
#: $XDG_DATA_HOME/aiploader (~/.local/share/aiploader)
ROOT = Path(
    os.environ.get("AIPLOADER_DATA")
    or xdg("XDG_DATA_HOME", ".local/share") / "aiploader"
).expanduser()
#: the files downloaded by hand from the SWIM portal of Japan, one folder per
#: edition (<root>/japan/swim/20261126/), next to the archives they give
JAPAN_SOURCES = ROOT / "japan" / "swim"
#: the words of the PDF of Japan, extracted once (pdfplumber takes about a
#: minute per 300 pages): $XDG_CACHE_HOME/aiploader/japan
CACHE = xdg("XDG_CACHE_HOME", ".cache") / "aiploader" / "japan"

_log = logging.getLogger("aiploader")


def build_japan(editions: list[str]) -> None:
    """The AIP of Japan downloaded from the SWIM portal, as
    <root>/japan/<date>.tar.zst: each edition folder of JAPAN_SOURCES (all
    by default)."""
    folders = sorted(p for p in JAPAN_SOURCES.glob("[0-9]" * 8) if p.is_dir())
    for folder in folders:
        if editions and folder.name not in editions:
            continue
        result = swim.edition(folder, CACHE)
        result.airac = airac_cycle(result.effective)
        if not any(result.tables().values()):
            _log.warning(f"{folder}: no shapefiles nor AD2 PDF")
            continue
        written = result.write(ROOT)
        _log.info(
            f"{written}: "
            + ", ".join(f"{len(v)} {k}" for k, v in result.tables().items())
        )


EAIP = {
    "korea": korea,
    "kazakhstan": kazakhstan,
    "thailand": thailand,
    "malaysia": malaysia,
    "singapore": singapore,
}


def build_eaip_routes(
    country: str, dates: list[str], every: bool = False
) -> None:
    """The ATS routes of an eAIP, as <root>/<country>/<date>.tar.zst: the
    edition in effect today, at each date, or every edition."""
    module = EAIP[country]
    if every:
        selected = module.editions()
    else:
        selected = [module.in_effect(day) for day in dates or [None]]
    for info in {e["edition"]: e for e in selected}.values():
        path = ROOT / country / f"{info['effective_date']}.tar.zst"
        if path.exists():
            _log.info(f"{path} exists")
            continue
        result = eaip.edition(country, info, module.routes(info))
        result.airac = airac_cycle(info["effective_date"])
        result.extraction = {
            "tool": f"aiploader {package_version('aiploader')}"
        }
        written = result.write(ROOT)
        tables = result.tables()
        _log.info(
            f"{written}: {len(tables['routes'])} routes, "
            f"{len(tables['points'])} points"
        )


PDF = {"uzbekistan": uzbekistan, "turkmenistan": turkmenistan}


def build_pdf_routes(country: str) -> None:
    """The ATS routes of an AIP in PDF, the edition online today, as
    <root>/<country>/<date>.tar.zst."""
    content = PDF[country].edition()
    info = {
        "effective_date": content["effective_date"],
        "edition": content["effective_date"],
        "index": content["sources"][0]["index"],
    }
    content["sources"] = content["sources"][1:]
    result = eaip.edition(country, info, content)
    result.airac = airac_cycle(info["effective_date"])
    result.extraction = {
        "tool": f"aiploader {package_version('aiploader')}",
        "pdftotext": "pdftotext -layout",
    }
    written = result.write(ROOT)
    tables = result.tables()
    _log.info(
        f"{written}: {len(tables['routes'])} routes, "
        f"{len(tables['points'])} points"
    )


def main() -> None:
    logging.basicConfig(format="%(message)s", level=logging.INFO)
    parser = argparse.ArgumentParser(prog="aiploader")
    country = parser.add_subparsers(dest="country", required=True)
    japan = country.add_parser("japan", help="AIP of Japan")
    command = japan.add_subparsers(dest="command", required=True)
    b = command.add_parser("build", help="routes, points, procedures")
    b.add_argument("edition", nargs="*", help="YYYYMMDD (default: all)")
    for name in EAIP:
        sub = country.add_parser(name, help=f"AIP of {name.title()} (eAIP)")
        sub_command = sub.add_subparsers(dest="command", required=True)
        sub_command.add_parser("editions", help="list the editions")
        e = sub_command.add_parser("routes", help="ATS routes (ENR 3)")
        e.add_argument("--date", action="append", default=[], help="YYYY-MM-DD")
        e.add_argument("--all", action="store_true", help="every edition")
    for name in PDF:
        sub = country.add_parser(name, help=f"AIP of {name.title()} (PDF)")
        sub_command = sub.add_subparsers(dest="command", required=True)
        sub_command.add_parser("routes", help="ATS routes (ENR 3)")
    args = parser.parse_args()
    if args.country in PDF:
        build_pdf_routes(args.country)
        return
    if args.country in EAIP:
        if args.command == "editions":
            for e in EAIP[args.country].editions():
                print(e["effective_date"], e["edition"])
        else:
            build_eaip_routes(args.country, args.date, every=args.all)
        return
    build_japan(args.edition)


if __name__ == "__main__":
    main()
