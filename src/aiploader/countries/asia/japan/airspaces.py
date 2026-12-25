"""Airspaces of Japan, from the shapefiles of the SWIM portal
(``shapefile_kml_<date>.zip``): one layer per kind of airspace, a polygon
per record, its limits in ``ALT_UPPER`` and ``ALT_LOWER`` (empty: the
surface) or, for the sectors of the ACC, in ``REMARKS`` (``At or above
FL335, Below FL415``) and the layer (below FL335, at or above FL335).

Not read: ``ADIZ_INNER``, ``ADIZ_OUTER`` (no limits), ``QNH_Application_
Area`` (lines), ``Take_off_flight_path_area`` (obstacle surfaces). The 36
restricted areas without upper limit (``ALT_UPPER`` ``-``: flight over the
nuclear power stations…) are read as ``SFC``–``UNL``, the remarks keeping
``upper: -``. The holes of a polygon (a part of a training
area excluded) are not kept: the remarks say so.
"""

from __future__ import annotations

import re
import zipfile
from typing import Any

from shapefile import signed_area

from aiploader.formats import airspace, freetext

#: layer, type, the field of the name
LAYERS = {
    "Control_zone_and_Information_zone": (None, "NAME"),
    "Approach_control_area_CIVIL": ("APP", "NAME"),
    "Approach_control_area_MIL": ("APP", "NAME"),
    "Civil_training_and_testing_areas": ("TRAINING", "NAME1"),
    "JSDF_training_and_testing_areas_HIGH": ("MILITARY TRAINING", "NAME2"),
    "JSDF_training_and_testing_areas_LOW": ("MILITARY TRAINING", "NAME2"),
    "Corridors": ("CORRIDOR", "NAME"),
    "Restricted_area_Airspace_restrictions": (None, "ID_NAME"),
    "Supersonic_flight_area": ("SUPERSONIC", "NAME"),
}
#: the type of a control zone or an information zone, from its name
ZONES = {
    "CTR": "CTR",
    "ZONE": "INFORMATION ZONE",
    "AREA": "AIRPORT TRAFFIC AREA",
}
SIMPLE = re.compile(r"^(FL\d{2,3}|\d+FT( AGL)?|SFC|GND|UNL)$")
SECTOR = re.compile(r"(At or above|Above|Below|At or below) FL(\d{3})")


def _rings(points: list, parts: list[int]) -> tuple[list[list], int]:
    """The outer rings of a polygon (clockwise, in the shapefiles), and the
    number of holes."""
    bounds = [*parts, len(points)]
    rings = [points[bounds[i] : bounds[i + 1]] for i in range(len(parts))]
    outer = [r for r in rings if signed_area(r) < 0]
    return outer or rings[:1], len(rings) - len(outer)


def _volume(ring: list, lower: dict, upper: dict, **extra: Any) -> dict:
    boundary = [
        {"kind": "point", "latitude": round(lat, 7), "longitude": round(lon, 7)}
        for lon, lat in ring
    ]
    if boundary[0] == boundary[-1]:
        boundary = boundary[:-1]
    return {
        **{k: v for k, v in extra.items() if v},
        "lower": lower,
        "upper": upper,
        "boundary": boundary,
        "polygon": airspace.polygon(boundary),
    }


def _limit(value: str, missing: str) -> None | dict[str, Any]:
    """A limit, ``missing`` (``SFC``, ``UNL``) when not given (empty, ``-``:
    the flight restrictions over nuclear facilities have no upper limit)."""
    value = (value or "").strip()
    return freetext.limit(missing if value in ("", "-") else value)


def airspaces(
    archive: zipfile.ZipFile, layer: Any
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The airspaces of the shapefiles of an archive (``layer`` reads a
    layer, ``aiploader.countries.asia.japan.swim.layer``), and the number
    of records skipped, by reason."""
    found: dict[tuple[str, str], dict[str, Any]] = {}
    skipped: dict[str, int] = {}

    def add(kind: str, name: str, volume: dict, designator: str = "") -> None:
        entry = found.setdefault(
            (kind, name), {"type": kind, "name": name, "volumes": []}
        )
        if designator:
            entry["designator"] = designator
        if volume not in entry["volumes"]:
            entry["volumes"].append(volume)

    for name, (kind, field) in LAYERS.items():
        for r in layer(archive, name):
            title = " ".join(str(r[field] or "").replace("　", " ").split())
            if not title and field == "NAME2":
                title = " ".join(str(r["NAME1"]).split())
            this = kind
            if name.startswith("Control_zone"):
                this = ZONES.get(title.split()[-1], "CTR")
                title = re.sub(
                    r"\s+(CTR|INFO(RMATION)? ZONE|ZONE|AIRPORT TRAFFIC AREA)$",
                    "",
                    title,
                )
            elif name.startswith("Restricted"):
                this = title.split("-")[0] if "-" in title[:3] else "R"
            upper = _limit(r["ALT_UPPER"], "UNL")
            lower = _limit(r["ALT_LOWER"], "SFC")
            if upper is None or lower is None:
                skipped["limits not understood"] = (
                    skipped.get("limits not understood", 0) + 1
                )
                continue
            if upper == lower:  # Iwakuni: FL150 / FL150
                skipped["upper = lower"] = skipped.get("upper = lower", 0) + 1
                continue
            remarks = []
            for key in ("RMKS", "RMK_ALT", "REMARKS"):
                if (value := str(r.get(key) or "").strip()) and value:
                    remarks.append(value)
            for key, published in (
                ("upper", r["ALT_UPPER"]),
                ("lower", r["ALT_LOWER"]),
            ):
                published = (published or "").strip()
                if published and not SIMPLE.match(published):
                    remarks.append(f"{key}: {published}")
            rings, holes = _rings(r["points"], r["parts"])
            if holes:
                remarks.append(f"{holes} part(s) excluded, not represented")
            for ring in rings:
                volume = _volume(
                    ring,
                    lower,
                    upper,
                    part=r.get("NAME2") if field == "NAME1" else None,
                    remarks="; ".join(remarks),
                )
                group = str(r.get("AREA") or "") if field == "NAME1" else ""
                add(this, title if not group else f"{title}", volume)
    # the sectors of the ACC: the limits in the remarks, else the layer
    for name, low, high in (
        ("ACC_Sector_below_FL335", "SFC", "FL 335"),
        ("ACC_Sector_at_or_above_FL335", "FL 335", "UNL"),
    ):
        for r in layer(archive, name):
            lower, upper = freetext.limit(low), freetext.limit(high)
            # within the layer: a sector across FL335 is in both layers
            for way, level in SECTOR.findall(r["REMARKS"] or ""):
                value = freetext.limit(f"FL {level}")
                if way in ("At or above", "Above"):
                    if lower.get("value", 0) < int(level):
                        lower = value
                elif upper.get("reference") == "UNL" or upper["value"] > int(
                    level
                ):
                    upper = value
            rings, _ = _rings(r["points"], r["parts"])
            sector = " ".join(r["NAME"].split())
            remarks = "; ".join(
                v for v in (r["REMARKS"], r["CS"], r["FREQ"]) if v
            )
            for ring in rings:
                add(
                    "SECTOR",
                    sector,
                    _volume(ring, lower, upper, remarks=remarks),
                    designator=sector,
                )
    # the FIR: two lines, end to end
    lines = [r["points"] for r in layer(archive, "FIR")]
    if len(lines) == 2 and lines[0][-1] == lines[1][0]:
        ring = lines[0] + lines[1][1:]
        add(
            "FIR",
            "FUKUOKA",
            _volume(ring, freetext.limit("SFC"), freetext.limit("UNL")),
            designator="RJJJ",
        )
    return airspace.identify(list(found.values())), skipped
