"""The format written by aiploader, read by thrust and traffic.

One archive per country and edition, named after its effective date:
``<root>/<region>/<country>/<YYYY-MM-DD>.tar.zst``, the region being
``eurocontrol`` (its member states and their neighbours in Europe) or a
continent (``asia``), see ``region``. The folder is read as it is: the
editions available are listed from the file names, without opening them.

The archive holds one JSON file per type of data, each optional:

- ``manifest.json``: format version, country, effective date, AIRAC cycle,
  edition, sources (URL or file, SHA-256), extraction (tool and versions),
  and the number of entries of each table;
- ``points.json``: significant points and navaids,
  ``{id, ident, kind, latitude, longitude, name?, frequency?, ...}``;
- ``airports.json``: ``{icao, iata?, name?, latitude, longitude, ...}``;
- ``routes.json``: ATS routes, ``{designator, navigation?, points: [id]}``,
  the points in order (a route interrupted is several entries);
- ``procedures.json``: SID and STAR, ``{airport, kind, designator, name,
  runways, legs: [{sequence, path, fix: id?, ...}]}``;
- ``airspaces.json``: ``{id, type, name, designator?, volumes: [{part?,
  class?, lower, upper, boundary, polygon | point, ...}]}``, see
  ``aiploader.formats.airspace``.

The same identifier may designate several points (a navaid and a waypoint,
or points far apart): ``ident`` is the published identifier, ``id`` is
unique in the archive and used by routes and procedures. ``id`` is the
identifier when it is unique, and ``IDENT@KIND`` (then ``IDENT@KIND#n``)
otherwise.

An edition may have only some of the tables (e.g. routes, but no
procedures): a reader takes, for each table, the latest edition in effect
having it, with the points of the same edition (see ``at``).
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import tarfile
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

FORMAT = 1
TABLES = ("points", "airports", "routes", "procedures", "airspaces")
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.tar\.zst$")

#: the countries out of the area of EUROCONTROL, by continent
REGIONS = {
    "asia": (
        "china",
        "japan",
        "kazakhstan",
        "korea",
        "malaysia",
        "singapore",
        "thailand",
        "turkmenistan",
        "uzbekistan",
    ),
}


def region(country: str) -> str:
    """The region of a country, the folder above its own."""
    for name, countries in REGIONS.items():
        if country in countries:
            return name
    return "eurocontrol"


def link(root: Path, country: str) -> None:
    """A link to the folder of a country right under the root, where thrust
    looks for it (it does not know the regions). Nothing is replaced."""
    path = root / country
    if not path.exists() and not path.is_symlink():
        with contextlib.suppress(OSError):  # not allowed on some systems
            path.symlink_to(Path(region(country)) / country)


def country_folder(root: Path, country: str) -> Path:
    """The folder of the archives of a country."""
    return root / region(country) / country


@dataclass
class Edition:
    """The content of an edition, before it is written."""

    country: str
    effective: str  # YYYY-MM-DD
    airac: None | str = None
    edition: None | str = None
    sources: list[dict[str, Any]] = field(default_factory=list)
    extraction: dict[str, Any] = field(default_factory=dict)
    airports: list[dict[str, Any]] = field(default_factory=list)
    routes: list[dict[str, Any]] = field(default_factory=list)
    procedures: list[dict[str, Any]] = field(default_factory=list)
    airspaces: list[dict[str, Any]] = field(default_factory=list)
    _points: dict[tuple, dict[str, Any]] = field(default_factory=dict)

    def point(
        self,
        ident: str,
        kind: str,
        latitude: float,
        longitude: float,
        **attributes: Any,
    ) -> tuple:
        """Adds a point (once), and returns its key, to be used in routes
        and procedures (replaced by its id when written)."""
        key = (ident, kind, round(latitude, 5), round(longitude, 5))
        if key not in self._points:
            self._points[key] = {
                "ident": ident,
                "kind": kind,
                "latitude": round(latitude, 7),
                "longitude": round(longitude, 7),
                **{k: v for k, v in attributes.items() if v is not None},
            }
        return key

    def identifiers(self) -> dict[tuple, str]:
        """The id of each point: its identifier when unique."""
        by_ident: dict[str, list[tuple]] = defaultdict(list)
        for key in self._points:
            by_ident[key[0]].append(key)
        ids: dict[tuple, str] = {}
        for ident, keys in by_ident.items():
            if len(keys) == 1:
                ids[keys[0]] = ident
                continue
            by_kind: dict[str, list[tuple]] = defaultdict(list)
            for key in keys:
                by_kind[key[1]].append(key)
            for kind, same in by_kind.items():
                for i, key in enumerate(sorted(same)):
                    suffix = f"#{i + 1}" if len(same) > 1 else ""
                    ids[key] = f"{ident}@{kind}{suffix}"
        return ids

    def tables(self) -> dict[str, list[dict[str, Any]]]:
        ids = self.identifiers()

        def ref(key: Any) -> Any:
            return ids[key] if isinstance(key, tuple) else key

        points = [
            {"id": ids[key], **value} for key, value in self._points.items()
        ]
        points.sort(key=lambda p: p["id"])
        routes = [
            {**r, "points": [ref(k) for k in r["points"]]} for r in self.routes
        ]
        procedures = [
            {
                **p,
                "legs": [
                    {
                        **leg,
                        "fix": ref(leg.get("fix")),
                        # the centre of a radius to fix leg (RF), if any
                        **(
                            {"center": ref(leg["center"])}
                            if "center" in leg
                            else {}
                        ),
                    }
                    for leg in p["legs"]
                ],
            }
            for p in self.procedures
        ]
        return {
            "points": points,
            "airports": sorted(self.airports, key=lambda a: a["icao"]),
            "routes": routes,
            "procedures": procedures,
            "airspaces": sorted(self.airspaces, key=lambda a: a["id"]),
        }

    def write(self, root: Path) -> Path:
        tables = {k: v for k, v in self.tables().items() if v}
        manifest = {
            "format": FORMAT,
            "country": self.country,
            "effective": self.effective,
            "airac": self.airac,
            "edition": self.edition,
            "sources": self.sources,
            "extraction": self.extraction,
            "tables": {k: len(v) for k, v in tables.items()},
        }
        path = country_folder(root, self.country) / f"{self.effective}.tar.zst"
        path.parent.mkdir(parents=True, exist_ok=True)
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:") as archive:
            for name, content in {"manifest": manifest, **tables}.items():
                data = json.dumps(content, ensure_ascii=False).encode()
                info = tarfile.TarInfo(f"{name}.json")
                info.size = len(data)
                info.mtime = 0  # reproducible archives
                archive.addfile(info, io.BytesIO(data))
        path.write_bytes(compress(buffer.getvalue()))
        link(root, self.country)
        return path


def chains(segments: list[tuple[Any, Any, dict]]) -> list[list[tuple]]:
    """The segments of a route put end to end: a list of (point, segment
    attributes from the previous point) per continuous part."""
    neighbours: dict[Any, list[tuple[Any, dict]]] = defaultdict(list)
    for a, b, attributes in segments:
        neighbours[a].append((b, {**attributes, "reverse": False}))
        neighbours[b].append((a, {**attributes, "reverse": True}))
    seen: set[frozenset] = set()
    result = []
    # start from the ends (one neighbour), then from what is left (loops)
    starts = sorted(neighbours, key=lambda p: (len(neighbours[p]) != 1, p))
    for start in starts:
        if all(frozenset((start, n)) in seen for n, _ in neighbours[start]):
            continue
        chain: list[tuple] = [(start, None)]
        current = start
        while True:
            options = [
                (n, a)
                for n, a in neighbours[current]
                if frozenset((current, n)) not in seen
            ]
            if not options:
                break
            following, attributes = options[0]
            seen.add(frozenset((current, following)))
            chain.append((following, attributes))
            current = following
        if len(chain) > 1:
            result.append(chain)
    return result


def compress(data: bytes) -> bytes:
    """Zstandard, with Python 3.14 or the zstandard package."""
    try:
        from compression import zstd  # type: ignore[import-not-found]

        return zstd.compress(data)
    except ImportError:
        import zstandard

        return zstandard.ZstdCompressor().compress(data)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_archive(path: Path) -> tarfile.TarFile:
    """A .tar.zst archive, with Python 3.14 or the zstandard package."""
    try:
        return tarfile.open(path, "r:zst")
    except (tarfile.CompressionError, tarfile.ReadError):
        import zstandard

        data = zstandard.ZstdDecompressor().stream_reader(path.open("rb"))
        return tarfile.open(fileobj=io.BytesIO(data.read()), mode="r:")


def read(path: Path, tables: None | tuple[str, ...] = None) -> dict[str, Any]:
    """The manifest and the tables of an archive (all, or some)."""
    content: dict[str, Any] = {}
    with open_archive(path) as archive:
        for member in archive:
            name = member.name.removesuffix(".json")
            if name != "manifest" and tables is not None and name not in tables:
                continue
            f = archive.extractfile(member)
            if f is not None:
                content[name] = json.load(f)
    return content


def editions(root: Path) -> dict[str, list[tuple[str, Path]]]:
    """The editions available in a folder, by country (effective date and
    path, in order), from the names of the files only. A folder of a
    country right under the root (the former layout) is read too, unless it
    is a link."""
    found: dict[str, list[tuple[str, Path]]] = {}
    base = Path(root).expanduser()
    for path in [*base.glob("*/*/*.tar.zst"), *base.glob("*/*.tar.zst")]:
        if (match := NAME.match(path.name)) and not path.parent.is_symlink():
            found.setdefault(path.parent.name, []).append((match[1], path))
    return {country: sorted(found[country]) for country in sorted(found)}


def at(
    root: Path, when: None | str = None
) -> Iterator[tuple[str, str, dict[str, list[dict[str, Any]]]]]:
    """The tables to use at a date (today by default): for each country and
    table, the latest edition in effect having this table (or the earliest
    edition, before the first one).

    Yields (country, effective date, tables) for each edition used. The
    routes and procedures refer to the points of their own edition: they
    come with them, and the ids are resolved within an edition."""
    day = when or date.today().isoformat()
    for country, available in editions(root).items():
        in_effect = [e for e in available if e[0] <= day][::-1]
        later = [e for e in available if e[0] > day]
        chosen: dict[tuple[str, Path], set[str]] = {}
        for table in (*TABLES[1:], "points"):
            if table == "points" and chosen:
                break  # the points of the editions already chosen
            for effective, path in in_effect + later:
                manifest = read(path, ())["manifest"]
                if manifest["tables"].get(table):
                    chosen.setdefault((effective, path), set()).add(table)
                    break
        for (effective, path), tables in sorted(chosen.items()):
            content = read(path, (*tables, "points"))
            content.pop("manifest")
            yield country, effective, content
