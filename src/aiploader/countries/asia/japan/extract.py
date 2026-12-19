"""The words of a PDF, with their position, page by page (pdfplumber)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

from .parse import Word


def words(pdf: Path, cache: None | Path = None) -> list[list[Word]]:
    """The words of each page: text, horizontal extent (x0, x1) and top, in
    points. The result is cached as gzipped JSON next to the PDF (or in
    ``cache``): the extraction takes about a minute for 300 pages."""
    import pdfplumber

    cache = cache or pdf.with_suffix(".words.json.gz")
    if cache.exists():
        with gzip.open(cache, "rt") as f:
            return json.load(f)
    pages: list[list[Word]] = []
    with pdfplumber.open(pdf) as document:
        for page in document.pages:
            pages.append(
                [
                    {
                        "text": w["text"],
                        "x0": round(w["x0"], 2),
                        "x1": round(w["x1"], 2),
                        "top": round(w["top"], 2),
                    }
                    for w in page.extract_words()
                ]
            )
    with gzip.open(cache, "wt") as f:
        json.dump(pages, f)
    return pages
