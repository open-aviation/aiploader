"""aiploader japan build [YYYYMMDD ...]
aiploader <country> editions | aiploader <country> routes [--date YYYY-MM-DD]
(eAIP: korea, kazakhstan, thailand, malaysia, singapore; albania,
bosnia, czechia, estonia, finland, hungary, iceland, ireland, kosovo, latvia,
norway, poland, serbia, slovakia, sweden; bahrain, emirates, oman)
aiploader <country> routes [--date YYYY-MM-DD] (PDF: austria, denmark,
north-macedonia, romania)
aiploader <country> routes (PDF: uzbekistan, turkmenistan)
aiploader france editions | aiploader france build [--date YYYY-MM-DD]
(the export of the SIA, downloaded by hand)
aiploader <country> editions | aiploader <country> download [--date YYYY-MM-DD]
(AIXM 5.1, no archive, read by thrust: georgia, germany, spain, uk)
aiploader china editions | aiploader china build [--date YYYY-MM-DD]
(the eAIP, downloaded in a logged-in browser: aiploader china script)"""

from __future__ import annotations

import argparse
import logging
import os
from datetime import date
from importlib.metadata import version as package_version
from pathlib import Path

from pitot.airac import airac_cycle

from .countries.apac import korea, malaysia, singapore, thailand
from .countries.apac.china import edition as china
from .countries.apac.japan import swim
from .countries.eur import kazakhstan, turkmenistan, uzbekistan
from .countries.europe import eaips, france, opendata, pdfs
from .countries.mid import eaips as mid
from .dataset import country_folder
from .formats import aixm, eaip


def xdg(variable: str, default: str) -> Path:
    """A base directory of the XDG specification ($XDG_DATA_HOME,
    $XDG_CACHE_HOME), or its default under the home directory."""
    value = os.environ.get(variable)
    return Path(value).expanduser() if value else Path.home() / default


#: where the archives are written: the aiploader folder of $AIRAC_DATA (the
#: folder of all AIRAC data, one subfolder per source); no default
AIRAC_DATA = os.environ.get("AIRAC_DATA")
ROOT = Path(AIRAC_DATA or ".").expanduser() / "aiploader"
#: the files downloaded by hand from the SWIM portal of Japan, one folder per
#: edition (<root>/apac/japan/swim/20261126/), next to the archives they give
JAPAN_SOURCES = country_folder(ROOT, "japan") / "swim"
#: the words of the PDF of Japan, extracted once (pdfplumber takes about a
#: minute per 300 pages): $XDG_CACHE_HOME/aiploader/japan
CACHE = xdg("XDG_CACHE_HOME", ".cache") / "aiploader" / "japan"

_log = logging.getLogger("aiploader")


def build_japan(editions: list[str]) -> None:
    """The AIP of Japan downloaded from the SWIM portal, as
    <root>/apac/japan/<date>.tar.zst: each edition folder of JAPAN_SOURCES (all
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
    **eaips.STATES,
    **mid.STATES,
    **pdfs.STATES,
}


def build_eaip_routes(
    country: str, dates: list[str], every: bool = False
) -> None:
    """The ATS routes of an eAIP, as
    <root>/<region>/<country>/<date>.tar.zst: the edition in
    effect today, at each date, or every edition."""
    module = EAIP[country]
    if every:
        selected = module.editions()
    else:
        selected = [module.in_effect(day) for day in dates or [None]]
    for info in {e["edition"]: e for e in selected}.values():
        path = (
            country_folder(ROOT, country) / f"{info['effective_date']}.tar.zst"
        )
        if path.exists():
            _log.info(f"{path} exists")
            continue
        content = module.routes(info)
        # Denmark: the date of the edition is on its pages
        path = path.with_name(f"{info['effective_date']}.tar.zst")
        if path.exists():
            _log.info(f"{path} exists")
            continue
        result = eaip.edition(country, info, content)
        result.airac = airac_cycle(info["effective_date"])
        result.extraction = {
            "tool": f"aiploader {package_version('aiploader')}"
        }
        written = result.write(ROOT)
        tables = result.tables()
        _log.info(
            f"{written}: {len(tables['routes'])} routes, "
            f"{len(tables['points'])} points, "
            f"{len(tables.get('airspaces', []))} airspaces"
        )


#: the data sets in AIXM, sorted by feature:
#: $AIRAC_DATA/open_aixm/germany/AIRAC_2613/Route.BASELINE.zip
OPEN_AIXM = Path(AIRAC_DATA or ".").expanduser() / "open_aixm"


def download_aixm(country: str, dates: list[str], every: bool = False) -> None:
    """The AIP data set of a country in AIXM, sorted by feature in OPEN_AIXM:
    the edition in effect today, at each date, or every edition."""
    dataset = opendata.DATASETS[country]
    if every:
        selected = dataset.editions()
    else:
        selected = [dataset.in_effect(day) for day in dates or [None]]
    for info in {e["effective_date"]: e for e in selected}.values():
        cycle = airac_cycle(info["effective_date"])
        path = OPEN_AIXM / country / f"AIRAC_{cycle}"
        if path.exists():
            _log.info(f"{path} exists")
            continue
        folder, counts = dataset.download(info, OPEN_AIXM)
        features = ", ".join(f"{counts[k]} {k}" for k in aixm.REQUIRED)
        _log.info(f"{folder} ({info['effective_date']}): {features}")


PDF = {"uzbekistan": uzbekistan, "turkmenistan": turkmenistan}


def build_pdf_routes(country: str) -> None:
    """The ATS routes of an AIP in PDF, the edition online today, as
    <root>/<region>/<country>/<date>.tar.zst."""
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
        f"{len(tables['points'])} points, "
        f"{len(tables.get('airspaces', []))} airspaces"
    )


#: the exports of the SIA (France), downloaded by hand from its shop, one
#: folder per edition: $AIRAC_DATA/sia_france/20261126/export_xml_bd_sia_….zip
FRANCE_EXPORTS = Path(AIRAC_DATA or ".").expanduser() / "sia_france"


def build_france(dates: list[str]) -> None:
    """The aerodromes, points, navaids, ATS routes and airspaces of France,
    as <root>/eurocontrol/france/<date>.tar.zst, for the edition in effect
    today, or at each date, from the export of the SIA downloaded in
    FRANCE_EXPORTS."""
    done = set()
    for day in dates or [None]:
        export = france.export_in_effect(FRANCE_EXPORTS, day)
        if export is None:
            raise SystemExit(france.missing(FRANCE_EXPORTS, day))
        if export in done:
            continue
        done.add(export)
        result = france.edition(export)
        written = result.write(ROOT)
        counts = ", ".join(f"{len(v)} {k}" for k, v in result.tables().items())
        _log.info(f"{written}: {counts}")


#: the files of the eAIP of China, saved by hand from a logged-in browser,
#: one folder per edition: <root>/apac/china/eaip/2026-12-23/ZBTJ/index.json
CHINA_SOURCES = ROOT


def build_china(dates: list[str]) -> None:
    """The aerodromes, points, procedures and airspaces of the eAIP of
    China downloaded, as <root>/apac/china/<date>.tar.zst: the edition in effect
    today, or at each date."""
    available = china.editions(CHINA_SOURCES)
    if not available:
        raise SystemExit(
            f"no edition in {country_folder(CHINA_SOURCES, 'china') / 'eaip'}"
        )
    chosen = set()
    for day in dates or [None]:
        when = day or date.today().isoformat()
        in_effect = [e for e in available if e <= when]
        chosen.add(max(in_effect) if in_effect else min(available))
    for effective in sorted(chosen):
        result = china.edition(available[effective])
        written = result.write(ROOT)
        counts = ", ".join(f"{len(v)} {k}" for k, v in result.tables().items())
        _log.info(f"{written}: {counts}")


def main() -> None:
    logging.basicConfig(format="%(message)s", level=logging.INFO)
    parser = argparse.ArgumentParser(prog="aiploader")
    country = parser.add_subparsers(dest="country", required=True)
    japan = country.add_parser("japan", help="AIP of Japan")
    command = japan.add_subparsers(dest="command", required=True)
    b = command.add_parser(
        "build", help="routes, points, procedures, airspaces"
    )
    b.add_argument("edition", nargs="*", help="YYYYMMDD (default: all)")
    for name in EAIP:
        sub = country.add_parser(name, help=f"AIP of {name.title()}")
        sub_command = sub.add_subparsers(dest="command", required=True)
        sub_command.add_parser("editions", help="list the editions")
        e = sub_command.add_parser(
            "routes",
            help="ATS routes (ENR 3), points, airspaces (ENR 2.1, 5.1)",
        )
        e.add_argument("--date", action="append", default=[], help="YYYY-MM-DD")
        e.add_argument("--all", action="store_true", help="every edition")
    for name in opendata.DATASETS:
        sub = country.add_parser(name, help=f"AIP data set of {name} (AIXM)")
        sub_command = sub.add_subparsers(dest="command", required=True)
        sub_command.add_parser("editions", help="list the editions")
        o = sub_command.add_parser(
            "download", help="AIXM files, sorted by feature for thrust"
        )
        o.add_argument("--date", action="append", default=[], help="YYYY-MM-DD")
        o.add_argument("--all", action="store_true", help="every edition")
    cn = country.add_parser("china", help="AIP of China (eAIP, by hand)")
    cn_command = cn.add_subparsers(dest="command", required=True)
    cn_command.add_parser("editions", help="list the editions downloaded")
    cn_command.add_parser(
        "script",
        help="print the script downloading the eAIP from a logged-in browser",
    )
    c = cn_command.add_parser(
        "build", help="aerodromes, points, procedures, airspaces"
    )
    c.add_argument("--date", action="append", default=[], help="YYYY-MM-DD")
    fr = country.add_parser("france", help="AIP of France (export of the SIA)")
    fr_command = fr.add_subparsers(dest="command", required=True)
    fr_command.add_parser("editions", help="list the exports downloaded")
    a = fr_command.add_parser(
        "build", help="aerodromes, points, navaids, routes, airspaces"
    )
    a.add_argument("--date", action="append", default=[], help="YYYY-MM-DD")
    for name in PDF:
        sub = country.add_parser(name, help=f"AIP of {name.title()} (PDF)")
        sub_command = sub.add_subparsers(dest="command", required=True)
        sub_command.add_parser(
            "routes", help="ATS routes (ENR 3), airspaces (ENR 2.1, 5.1)"
        )
    args = parser.parse_args()
    if args.country == "china" and args.command == "script":
        script = Path(china.__file__).with_name("download.js")
        print(script.read_text(), end="")
        return
    if not AIRAC_DATA:
        parser.error("set AIRAC_DATA to the folder of the AIRAC data")
    if args.country == "china":
        if args.command == "editions":
            for effective, path in china.editions(CHINA_SOURCES).items():
                print(effective, path)
        else:
            build_china(args.date)
        return
    if args.country == "france":
        if args.command == "editions":
            for effective, path in france.exports(FRANCE_EXPORTS).items():
                print(effective, path)
        else:
            build_france(args.date)
        return
    if args.country in opendata.DATASETS:
        if args.command == "editions":
            for e in opendata.DATASETS[args.country].editions():
                print(e["effective_date"], len(e["urls"]), "file(s)")
        else:
            download_aixm(args.country, args.date, every=args.all)
        return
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
