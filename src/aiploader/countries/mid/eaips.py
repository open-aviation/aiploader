"""ATS routes, points and airspaces of the open eAIP of three states of
the Middle East region of ICAO (MID): Bahrain, Oman and the United Arab
Emirates.

Their sites are open to everyone, in the EUROCONTROL format, with tables of
their own: read as those of the European states
(``aiploader.countries.europe.eaips``), except the airspaces. The terms of
use of the United Arab Emirates exclude robots: see docs/mid.md.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

import lxml.html

from aiploader.countries.europe.eaips import State, _date, _info, eurocontrol
from aiploader.formats import airspace, eaip, eaiprows, freetext

Info = dict[str, Any]

BAHRAIN = "https://aim.mtt.gov.bh/eaip"
OMAN = "https://aim.caa.gov.om/eAIP_Oman/history-en-GB.html"
EMIRATES = (
    "https://www.gcaa.gov.ae/en/ais/AIPHtmlFiles/AIP/Current/UAE_AIP.html"
)


def emirates(page: bytes, index: str = EMIRATES) -> list[Info]:
    """The packages of the site having an amendment (``AIRAC AMDT
    12/2026``), with its effective date: the others only add supplements,
    and link the pages of the package before."""
    found = []
    for row in lxml.html.fromstring(page).xpath("//tr[td//a[@href]]"):
        cells = row.findall("td")
        name = re.search(r"(AIRAC )?AMDT \d+/\d{4}", eaip.text(row))
        link = row.xpath(".//a/@href")[0]
        if len(cells) != 4 or name is None or "/html/index" not in link:
            continue
        url = urllib.parse.urljoin(index, link)
        menu = url.rsplit("/", 1)[0] + "/eAIP/menu-en-GB.html"
        found.append(
            _info(
                name[0],
                _date(eaip.text(cells[2])),
                name[1] is not None,
                url,
                menu,
            )
        )
    return found


def oman(page: str, index: str = OMAN) -> list[Info]:
    """The editions of the script of the page (``amdtData``). The menu of
    an edition is in a folder named in its index: see ``_oman``."""
    found = []
    for date, link, name in re.findall(
        r'effDate:\s*"(\d{4}-\d\d-\d\d)T[^"]*".*?link:\s*"([^"]+)".*?'
        r'desc:\s*"((?:Non-)?(?:AIRAC )?(?:AIP )?AMDT \d+-\d+)',
        page,
        re.DOTALL,
    ):
        url = urllib.parse.urljoin(index, link)
        found.append(_info(name, date, name.startswith("AIRAC"), url, ""))
    return found


class Oman(State):
    def routes(self, edition: Info) -> dict[str, Any]:
        """The frames of the index give the folder of the edition:
        final/2026-11-26/html/toc-frameset-en-GB.html."""
        frame = re.search(
            r'src="([^"]*/)toc-frameset-en-GB\.html"',
            eaip.request(edition["index"]).decode("utf-8", errors="replace"),
        )
        if frame is None:
            raise ValueError(f"no menu in {edition['index']}")
        base = urllib.parse.urljoin(edition["index"], frame[1])
        return super().routes(
            {**edition, "menu": f"{base}eAIP/menu-en-GB.html"}
        )


#: coordinates with the hemisphere first, to the minute or the second, the
#: two values sometimes apart: N233528.04 E0581536.48, N2314 E05807,
#: N175506 - E0540118 (Oman)
HEMISPHERE_FIRST = re.compile(
    r"([NS])\s?(\d{4}(?:\d{2}(?:\.\d+)?)?)[\s–-]*"
    r"([EW])\s?(\d{5}(?:\d{2}(?:\.\d+)?)?)(?!\d)"
)
#: the start of the lateral limits, after the name
LATERAL = re.compile(
    r"\b(?:(?:area|sector)\s+(?:bounded|enclosed)|(?:a )?circle\b|arc of a circle"
    r"|from (?=\d{6}))|the boundary of the UIR is the same"
    r"|(?<![\d.])\d{4,6}(?:\.\d+)?\s?[NS]\b",
    re.IGNORECASE,
)
#: the start of the vertical limits: Upper limit: UNL, FL 155 / 1,500 FT
VERTICAL = re.compile(
    r"\bupper\s+limit|(?:\bFL\s?\d{2,3}|\bUNL|\b\d[\d,]*\s?FT(?: A[MG]?[SG]L)?)"
    r"\*?\s*/",
    re.IGNORECASE,
)
PAIR = re.compile(
    r"upper\s+limit\s*:(?P<upper>.*?)lower\s+limit\s*:"
    r"(?P<lower>.*?)(?=upper\s+limit|$)",
    re.IGNORECASE,
)
LETTER = re.compile(
    r"\bclass(?: of airspace)?\s*:\s*([A-G])\b(?!\s*(?:,|\(|and\b))",
    re.IGNORECASE,
)
EXCLUDING = re.compile(r"\bexcluding [^:]*$", re.IGNORECASE)
#: Sector bounded by arcs of circle, between 10 NM and 50 NM radius,
#: centered on Muscat DVOR/DME at … between radials 290° and 072°.
ANNULUS = re.compile(
    r"between (?P<inner>\d+) NM and (?P<outer>\d+) NM radius.*"
    r"between radials (?P<a>\d{3})° and (?P<b>\d{3})°",
    re.IGNORECASE,
)


def layers(lines: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """The vertical limits (``upper / lower``) and the class of the layers
    of an airspace, and the lines giving other limits for a part of it, as
    published: ``FL 155 / 1,500 FT AMSL``, ``Class: C``, ``1,500 FT AMSL /
    GND``, ``1,000 FT AMSL / GND for that part which lies within …``,
    ``Class: G``."""
    text = " ".join(lines)
    found: list[list[str]] = []
    notes = []
    if re.search(r"upper\s+limit", text, re.IGNORECASE):
        for match in PAIR.finditer(text):
            pair = freetext.limits(f"{match['upper']} / {match['lower']}")
            if pair is None:
                return [], []
            letter = LETTER.search(match["lower"])
            found.append([_texts(pair), letter[1] if letter else ""])
        return [(a, b) for a, b in found], []
    for line in lines:
        if re.search(r"\bfor that part\b", line):
            notes.append(line)
            continue
        if pair := freetext.limits(
            re.split(r"\bclass\b", line, flags=re.IGNORECASE)[0]
        ):
            found.append([_texts(pair), ""])
        if (letter := LETTER.search(line)) and found:
            found[-1][1] = letter[1]
    return [(a, b) for a, b in found], notes


def _texts(pair: tuple) -> str:
    return f"{pair[0]['text']} / {pair[1]['text']}"


def _open(remark: str) -> str:
    """The vertical limits of the sectors of Bahrain, in their remarks:
    ``(Above FL295 to FL345)``, ``(SFC to FL345)``, ``(Above FL345)``,
    ``(FL295 and Below)``."""
    match = re.search(
        r"\((?:above )?(?P<low>SFC|FL\d{3})(?: to (?P<high>FL\d{3})|"
        r"(?P<below> and below))?\)",
        remark,
        re.IGNORECASE,
    )
    if match is None:
        return ""
    if match["below"]:
        return f"{match['low']} / SFC"
    return f"{match['high'] or 'UNL'} / {match['low']}"


def _name(lines: str, restricted: bool) -> str:
    name = " ".join(lines.upper().split()).strip(" .,:-–")
    if restricted:
        return name
    # MUSCAT UPPER CONTROL AREA (UTA) MUSCAT UTA (A)
    name = re.sub(r"^.*\(UTA\)\s+(?=\S)", "", name)
    return re.sub(r"^SECTOR \((\w+)\)$", r"\1 SECTOR", name)


def _rings(lateral: str) -> list[str]:
    """The lateral limits in two pieces, each one closed (BAHRAIN CTA: …
    284400.00N 0494000.00E And 250224N 0523054E - …), else as they are."""
    pieces = re.split(r"\s+and\s+(?=\d{6})", lateral, flags=re.IGNORECASE)
    for piece in pieces:
        found = [
            freetext.coordinates(m)
            for m in freetext.COORDINATES.finditer(piece)
        ]
        if len(found) < 4 or found[0] != found[-1]:
            return [lateral]
    return pieces


def airspaces(
    content: bytes, points: list[dict[str, Any]], restricted: bool
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of a page of ENR 2.1 or ENR 5.1 (``restricted``), and
    the problems found. The first cell of a row has the name, the lateral
    limits and, in ENR 2.1, the vertical limits and the class of each layer.
    What an airspace excludes and the limits of a part of it are in the
    remarks, not in the polygon."""
    navaids = eaip.navaid_positions(points)
    table = eaiprows.table_rows(content)
    #: the note of a limit: * Lower limit 2,500 FT AMSL within …
    star = next(
        (x for r in table for c in r[:1] for x in c if x.startswith("* ")), ""
    )
    rows: list[list[list[str]]] = []
    problems: list[str] = []
    read: dict[str, str] = {}  #: the lateral limits, by name
    sectors: list[tuple[str, re.Match, tuple[str, str]]] = []
    for cells in table:
        if not cells or not cells[0]:
            continue
        # the limits may start in the middle of a line, the coordinates be
        # cut by its end
        text = HEMISPHERE_FIRST.sub(r"\2\1 \4\3", "\n".join(cells[0]))
        text = re.sub(r"(\d[NS])[\s–-]+(?=\d{5})", r"\1 ", text)
        start = LATERAL.search(text)
        if start is None:
            if restricted and eaip.AREA.match(" ".join(text.split()).upper()):
                problems.append(f"{cells[0][0]}: no coordinates")
            continue
        if len(cells) < 3 and not VERTICAL.search(
            " / ".join(x for c in cells for x in c)
        ):
            continue  # a note, the frequencies of the row before
        name = _name(text[: start.start()], restricted)
        rest = text[start.start() :]
        remarks = [x for x in cells[-1] if x] if len(cells) > 2 else []
        if restricted:
            pair = freetext.limits(" / ".join(cells[1]))
            found = [(_texts(pair), "")] if pair else []
            lateral = rest
        else:
            vertical = VERTICAL.search(rest)
            lateral = rest[: vertical.start()] if vertical else rest
            lines = rest[vertical.start() :].split("\n") if vertical else []
            found, notes = layers(lines)
            if not found and (limits := _open(" ".join(remarks))):
                found = [(limits, "")]
            if any("*" in line for line in lines) and star:
                notes.append(star)
            remarks = notes + remarks
        lateral = " ".join(lateral.split())
        if match := EXCLUDING.search(lateral):
            remarks.insert(0, match[0].strip(" .,"))
            lateral = lateral[: match.start()]
        if not found:
            problems.append(f"{name}: no vertical limits")
            continue
        if re.search(r"the same as that of the FIR", lateral, re.IGNORECASE):
            whole = re.sub(r" UIR$", " FIR", name)
            if whole not in read:
                problems.append(f"{name}: {whole} left out")
                continue
            lateral = read[whole]
        lateral = re.sub(r"\bcw\b", "clockwise", lateral)
        first = freetext.COORDINATES.search(lateral)
        if annulus := ANNULUS.search(lateral):
            sectors += [(name, annulus, layer) for layer in found]
            continue
        if (
            re.search(
                r"arc centre|\(true\)|commencing|between arcs|\.\s*and\s?\d{6}",
                lateral,
                re.IGNORECASE,
            )
            or first is None
        ):
            problems.append(f"{name}: not understood: {lateral[:80]}")
            continue
        read[name] = lateral
        for limits, letter in found:
            for ring in _rings(lateral):
                lines = [name, ring, limits]
                if letter:
                    lines.append(f"Class {letter}")
                rows.append([lines, [], remarks])
    result, more = eaip.airspaces(rows, navaids, True)
    for name, annulus, layer in sectors:
        _annulus(result, name, annulus, layer, points)
    return result, problems + more


def _annulus(
    result: list[dict[str, Any]],
    name: str,
    annulus: re.Match,
    layer: tuple[str, str],
    points: list[dict[str, Any]],
) -> None:
    """Add a part of a TMA between two distances and two radials of its
    VOR/DME (``MUSCAT TMA B``)."""
    named = eaip.name_of([name])
    position = freetext.COORDINATES.search(annulus.string)
    latitude, longitude = freetext.coordinates(position)
    station = next(
        p
        for p in points
        if "declination" in p
        and abs(p["latitude"] - latitude) < 0.001
        and abs(p["longitude"] - longitude) < 0.001
    )
    boundary = [
        {
            "kind": "sector",
            "center": {"latitude": latitude, "longitude": longitude},
            "navaid": station["name"],
            "inner": float(annulus["inner"]),
            "outer": float(annulus["outer"]),
            "unit": "NM",
            "radials": [float(annulus["a"]), float(annulus["b"])],
            "declination": station["declination"],
        }
    ]
    upper, lower = freetext.limits(layer[0])
    volume = {
        "part": named["part"],
        **({"class": layer[1]} if layer[1] else {}),
        "lower": lower,
        "upper": upper,
        "boundary": boundary,
        "polygon": airspace.polygon(boundary),
    }
    for entry in result:
        if (entry["type"], entry["name"]) == (named["type"], named["name"]):
            entry["volumes"].append(volume)
            return
    result.append(
        {"type": named["type"], "name": named["name"], "volumes": [volume]}
    )


#: AA408, MS407: the waypoints of the procedures are in ENR 4.4
NAMES = r"[A-Z]{2,5}|[A-Z]{2}\d{3}"

STATES = {
    "bahrain": State(
        "Bahrain",
        lambda: eurocontrol(BAHRAIN, "OB-menu-en-BH.html"),
        airspaces,
        NAMES,
    ),
    "emirates": State(
        "United Arab Emirates",
        lambda: emirates(eaip.request(EMIRATES)),
        airspaces,
        NAMES,
    ),
    "oman": Oman(
        "Oman",
        lambda: oman(eaip.request(OMAN).decode("utf-8", errors="replace")),
        airspaces,
        NAMES,
    ),
}
