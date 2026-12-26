"""The tables of an AIP in PDF, from the position of its words.

``pdftotext -tsv`` gives the words with their position. The margin of the
odd and even pages differs, the width of the columns does not: a table is
described by its columns, counted in points from the leftmost word of each
page. ``lines`` puts the words of a column in lines, ``records`` cuts a
table where the first column starts a new entry (the name of an airspace),
with the lines of each column of the entry, over several pages if needed.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

#: coordinates in groups: 47 32 21.0120N 009 33 49.4028E
GROUPS = re.compile(
    r"(?<![\d.])(\d{2}) (\d{2}) (\d{2}(?:\.\d+)?) ?([NS])\s+"
    r"(\d{3}) (\d{2}) (\d{2}(?:\.\d+)?) ?([EW])"
)
#: the page height in the numbering of the lines over the pages
PAGE = 2000.0


@dataclass(frozen=True)
class Word:
    page: int
    x: float
    y: float
    text: str


@dataclass(frozen=True)
class Line:
    """A line of a column: ``y`` increases over the pages."""

    y: float
    x: float
    text: str


def words(pdf: Path) -> list[Word]:
    """The words of a PDF."""
    output = subprocess.run(
        ["pdftotext", "-tsv", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    result = []
    for row in output.splitlines()[1:]:
        fields = row.split("\t")
        if len(fields) == 12 and fields[0] == "5":
            x, y, _, height = map(float, fields[6:10])
            # the middle of the word: small and large ones are aligned
            result.append(
                Word(int(fields[1]), x, y + height / 2, fields[11].strip())
            )
    return result


def compact(text: str) -> str:
    """Coordinates without spaces: 473221.0120N 0093349.4028E."""
    return GROUPS.sub(r"\1\2\3\4 \5\6\7\8", text)


def lines(
    found: list[Word],
    left: float,
    right: float,
    top: float = 0,
    bottom: float = PAGE,
) -> list[Line]:
    """The lines of a column, between two abscissas counted from the
    leftmost word of each page, without what is above ``top`` (the header
    of the page and of the table) and below ``bottom``."""
    pages: dict[int, list[Word]] = {}
    for word in found:
        if top <= word.y <= bottom and word.text:
            pages.setdefault(word.page, []).append(word)
    result = []
    for page, content in sorted(pages.items()):
        margin = min(w.x for w in content)
        rows: list[list[Word]] = []
        for word in sorted(content, key=lambda w: (w.y, w.x)):
            if not left <= word.x - margin < right:
                continue
            if rows and word.y - rows[-1][0].y < 4:
                rows[-1].append(word)
            else:
                rows.append([word])
        for row in rows:
            row.sort(key=lambda w: w.x)
            result.append(
                Line(
                    page * PAGE + row[0].y,
                    row[0].x - margin,
                    compact(" ".join(w.text for w in row)),
                )
            )
    return result


def records(
    columns: list[list[Line]], start: Callable[[Line], bool], above: float = 3
) -> list[list[list[str]]]:
    """The entries of a table: the text of the lines of each column, from a
    line of the first one which ``start``\\ s an entry to the next. The other
    columns may begin ``above`` points higher."""
    starts = [line.y for line in columns[0] if start(line)]
    ends = [*starts, float("inf")][1:]
    return [
        [
            [
                line.text
                for line in column
                if first - (above if i else 0)
                <= line.y
                < last - (above if i else 0)
            ]
            for i, column in enumerate(columns)
        ]
        for first, last in zip(starts, ends, strict=True)
    ]
