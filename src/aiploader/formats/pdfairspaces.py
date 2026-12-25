"""Airspaces of an AIP in PDF, from its text (``pdftotext -layout``).

The tables of ENR 2.1 and ENR 5.1 keep their columns in the text: the name
and the lateral limits on the left (often in Russian, then in English), the
vertical limits in a column of their own or below the lateral limits, the
upper limit above the lower one, then the unit, the hours, the remarks. A
line is cut in chunks (three spaces or more between them), each with its
column:

- an airspace starts at a chunk matching ``start`` (``UTP1``, ``ASHGABAT
  FIR``, ``TASHKENT CTA SECTOR «1UL»``);
- the chunks left of ``lateral`` (a column) without Cyrillic letters are its
  lateral limits, read by ``aiploader.formats.freetext``;
- a chunk left of ``limits`` which is a vertical limit alone (``FL490``,
  ``GND``, ``3300FT``) is the upper limit, then the lower one;
- lateral limits after both limits start another volume (a sector in two
  parts).
"""

from __future__ import annotations

import re
from typing import Any

from . import airspace, eaip, freetext

CYRILLIC = re.compile(r"[Ѐ-ӿ]")
CHUNK = re.compile(r"\S+(?: {1,2}\S+)*")
#: a vertical limit alone in a chunk
ALONE = re.compile(
    r"^(FL\s?\d{2,3}|UNL|GND|SFC|MSL|\d[\d ]*\s?(FT|ft|M|m|')(\s?(AMSL|AGL|ALT|"
    r"QFE|SFC))?)$"
)


def chunks(line: str) -> list[tuple[int, str]]:
    return [(m.start(), m.group(0)) for m in CHUNK.finditer(line)]


def airspaces(
    text: str,
    start: re.Pattern,
    lateral: int,
    limits: int,
    navaids: None | dict[str, tuple[float, float]] = None,
    normalize: Any = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """The airspaces of the text of a PDF (see the module), and the
    problems found; ``normalize`` rewrites the lateral limits before they
    are read (coordinates written N423000.0 E0635000.0, Uzbekistan)."""
    blocks: list[dict[str, Any]] = []
    for line in text.splitlines():
        found = chunks(line)
        named = [c for col, c in found if col < lateral and start.search(c)]
        if named:
            blocks.append({"name": named[0], "volumes": [], "lateral": []})
            found = [(col, c) for col, c in found if c != named[0]]
        if not blocks:
            continue
        block = blocks[-1]
        if any("Class of airspace" in c for _, c in found):
            last = found[-1][1].translate(eaip.CYRILLIC).strip()
            if re.fullmatch(r"[A-G](\s*,\s*[A-G])*", last):
                block["class"] = last  # far right (Uzbekistan)
        for col, chunk in found:
            if col >= limits:
                continue
            chunk = chunk.translate(eaip.CYRILLIC)
            if m := eaip.CLASS.search(chunk):
                block["class"] = m[1]
            if ALONE.match(chunk.strip()):
                block.setdefault("pending", []).append(chunk.strip())
                if len(block["pending"]) == 2:
                    block["volumes"].append(
                        (" ".join(block["lateral"]), *block.pop("pending"))
                    )
                    block["lateral"] = []
                continue
            if col < lateral and not CYRILLIC.search(chunk):
                block["lateral"].append(chunk)
    result: list[dict[str, Any]] = []
    problems: list[str] = []
    for block in blocks:
        volumes = block["volumes"]
        if block["lateral"] and volumes:
            # lateral limits continued below the limits (ENR 5.1)
            last = volumes[-1]
            volumes[-1] = (f"{last[0]} {' '.join(block['lateral'])}", *last[1:])
        # UZ(P)101: UZP101
        name = re.sub(r"\(([PRD])\)", r"\1", block["name"])
        named = eaip.name_of([name.replace("«", "").replace("»", "")])
        label = block["name"]
        if not volumes:
            problems.append(f"{label}: no vertical limits")
            continue
        for text_, upper, lower in volumes:
            if normalize is not None:
                text_ = normalize(text_)
            boundary, issues = freetext.lateral(text_, navaids)
            if issues or not boundary:
                problems.extend(f"{label}: {i}" for i in issues)
                continue
            upper_limit = freetext.limit(upper)
            lower_limit = freetext.limit(lower)
            if upper_limit is None or lower_limit is None:
                problems.append(f"{label}: limits {upper} / {lower}")
                continue
            volume: dict[str, Any] = {}
            if named.get("part"):
                volume["part"] = named["part"]
            if block.get("class"):
                volume["class"] = block["class"].replace(" ", "")
            volume["lower"], volume["upper"] = lower_limit, upper_limit
            volume["boundary"] = boundary
            volume["polygon"] = airspace.polygon(boundary)
            if not airspace.simple(volume["polygon"]):
                problems.append(f"{label}: crosses itself")
                continue
            if freetext.approximate(boundary):
                volume["approximate"] = True
            entry = {
                "type": named["type"],
                "name": named["name"],
                "volumes": [volume],
            }
            if named.get("designator"):
                # as published: UZ(P)101
                entry["designator"] = (
                    block["name"]
                    if named["type"] in ("P", "R", "D")
                    else named["designator"]
                )
            if named["type"] == "SECTOR":
                volume.pop("part", None)
            result.append(entry)
    return airspace.identify(result), problems
