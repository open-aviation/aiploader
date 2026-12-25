"""Airspaces of a data set in AIXM 4.5 (EUROCONTROL), as published by some
states (the SIA in France, ``AIXM4.5_all_FR_OM_<date>.xml``).

The features read:

- ``Ase``: an airspace, ``AseUid`` (``mid``, ``codeType``, ``codeId``),
  ``txtLocalType``, ``txtName``, ``codeClass``, the vertical limits
  (``codeDistVerUpper`` ``STD``/``ALT``/``HEI``, ``valDistVerUpper``,
  ``uomDistVerUpper`` ``FL``/``FT``/``M``, the same for ``Lower``, and
  ``…Mnm``, ``…Max``: a second lower or upper limit, in ``alternatives``),
  ``txtRmk``;
- ``Abd``: the lateral limits of an airspace, a ``Circle`` or a list of
  ``Avx``: ``GRC`` (great circle) or ``RHL`` (rhumb line) to the next
  vertex, ``CWA``/``CCA`` (clockwise or counterclockwise arc, around
  ``geoLatArc``/``geoLongArc``) to the next vertex, ``FNT`` (following the
  border ``GbrUid``) to the next vertex; after the last vertex, the first;
- ``Gbr``: a border (national border, coast line), its points ``Gbv``;
- ``Adg``: an airspace made of others (``AseUidBase`` and
  ``AseUidComponent``, ``codeOpr`` ``UNION``: the parts of a TMA), or having
  the same lateral limits as another (``AseUidSameExtent``: another layer,
  e.g. ``LFBZ6.20`` of ``LFBZ6``).

The airspaces are written as in ``aiploader.formats.airspace``: an airspace
made of others has them as its volumes, the others have one volume, and the
layers sharing the lateral limits of a volume are volumes of the same
airspace; the borders are followed along the points of their ``Gbr``.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from typing import IO, Any

from lxml import etree

from . import airspace

COORDINATE = re.compile(
    r"^(?P<d>\d{2,3}?)(?P<m>\d{2})(?P<s>\d{2}(?:\.\d+)?)(?P<h>[NSEW])$"
)
DECIMAL = re.compile(r"^(?P<v>\d+\.\d+)(?P<h>[NSEW])$")


def coordinate(value: str) -> float:
    """A latitude (``440650.00N``) or a longitude (``0011814.00E``), or in
    decimal degrees (``47.46654728N``)."""
    value = value.strip()
    if (match := DECIMAL.match(value)) and len(value.split(".")[0]) <= 3:
        result = float(match["v"])
    elif match := COORDINATE.match(value):
        result = (
            int(match["d"]) + int(match["m"]) / 60 + float(match["s"]) / 3600
        )
    else:
        raise ValueError(f"coordinate: {value!r}")
    return round(-result if value[-1] in "SW" else result, 7)


def _position(element: Any, lat: str, lon: str) -> dict[str, float]:
    return {
        "latitude": coordinate(element.findtext(lat)),
        "longitude": coordinate(element.findtext(lon)),
    }


def limit(code: None | str, value: None | str, unit: None | str) -> dict:
    """A vertical limit, as in ``aiploader.formats.airspace``:
    ``STD`` (flight level, FL 999 being unlimited), ``ALT`` (above the mean
    sea level), ``HEI`` (above the surface, 0 being the surface); ``UNL``,
    ``GND``, and 99999 FT, unlimited."""
    if value is None:
        return {}
    word = value.strip().upper()
    if word in ("UNL", "UNLTD", "UNLIMITED"):
        return {"text": "UNL", "reference": "UNL"}
    if word in ("GND", "SFC"):
        return {"text": "SFC", "value": 0, "unit": "FT", "reference": "SFC"}
    number = float(value)
    number = int(number) if number.is_integer() else number
    unit = (unit or "").upper()
    if code == "STD" or unit == "FL":
        if number >= 999:
            return {"text": "UNL", "reference": "UNL"}
        text = f"FL {number:03d}" if isinstance(number, int) else f"FL {number}"
        return {"text": text, "value": number, "unit": "FL", "reference": "STD"}
    if number >= {"M": 30_000}.get(unit, 99_999):  # 99999 FT: unlimited
        return {"text": "UNL", "reference": "UNL"}
    if code == "HEI" and number == 0:
        return {"text": "SFC", "value": 0, "unit": "FT", "reference": "SFC"}
    reference = "SFC" if code == "HEI" else "MSL"
    suffix = "ASFC" if code == "HEI" else "AMSL"
    return {
        "text": f"{number}{unit.lower()} {suffix}",
        "value": number,
        "unit": unit,
        "reference": reference,
    }


def _text(element: Any, path: str) -> None | str:
    value = element.findtext(path)
    return " ".join(value.split()) if value else None


def _located(element: Any, uid: str) -> dict[str, Any]:
    """The identifier and the position of a feature, from its Uid."""
    found = element.find(uid)
    return {
        "mid": found.get("mid"),
        "ident": found.findtext("codeId"),
        **_position(found, "geoLat", "geoLong"),
    }


def _frequency(element: Any) -> None | str:
    value, unit = element.findtext("valFreq"), element.findtext("uomFreq")
    if value is None or float(value) == 0:  # 0: unknown (foreign navaids)
        return None
    units = {"MHZ": "MHz", "KHZ": "kHz"}
    return f"{value} {units.get(unit or '', unit or '')}".strip()


def _ahp(el: Any) -> dict[str, Any]:
    uid = el.find("AhpUid")
    return {
        "mid": uid.get("mid"),
        "ident": uid.findtext("codeId"),
        "icao": _text(el, "codeIcao"),
        "iata": _text(el, "codeIata"),
        "name": _text(el, "txtName"),
        "type": _text(el, "codeType"),
        **_position(el, "geoLat", "geoLong"),
    }


def _dpn(el: Any) -> dict[str, Any]:
    return {
        **_located(el, "DpnUid"),
        "type": _text(el, "codeType"),
        "name": _text(el, "txtName"),
        "airport": el.findtext("AhpUid/codeId"),
    }


def _vor(el: Any) -> dict[str, Any]:
    return {
        **_located(el, "VorUid"),
        "type": _text(el, "codeType"),
        "name": _text(el, "txtName"),
        "frequency": _frequency(el),
    }


def _measuring(uid: str) -> Any:
    """A reader of DME or TACAN, which may refer to their VOR."""

    def read(el: Any) -> dict[str, Any]:
        vor = el.find("VorUid")
        return {
            **_located(el, uid),
            "name": _text(el, "txtName"),
            "channel": _text(el, "codeChannel"),
            "vor": vor.get("mid") if vor is not None else None,
        }

    return read


_dme = _measuring("DmeUid")
_tcn = _measuring("TcnUid")


def _ndb(el: Any) -> dict[str, Any]:
    return {
        **_located(el, "NdbUid"),
        "name": _text(el, "txtName"),
        "frequency": _frequency(el),
    }


def _rte(el: Any) -> dict[str, Any]:
    uid = el.find("RteUid")
    return {
        "mid": uid.get("mid"),
        "designator": uid.findtext("txtDesig"),
        "area": uid.findtext("txtLocDesig"),
    }


#: the ends of a segment of route: a designated point or a navaid
ENDS = ("DpnUid", "VorUid", "DmeUid", "NdbUid", "TcnUid")


def _rsg(el: Any) -> dict[str, Any]:
    uid = el.find("RsgUid")
    ends = {}
    for side in ("Sta", "End"):
        for kind in ENDS:
            found = uid.find(f"{kind}{side}")
            if found is not None:
                ends[side] = (kind.removesuffix("Uid"), found.get("mid"))
                break
    entry = {
        "mid": uid.get("mid"),
        "route": uid.find("RteUid").get("mid"),
        "start": ends.get("Sta"),
        "end": ends.get("End"),
        "type": _text(el, "codeType"),
        "rnp": _text(el, "codeRnp"),
    }
    for side in ("Lower", "Upper"):
        found = limit(
            el.findtext(f"codeDistVer{side}"),
            el.findtext(f"valDistVer{side}"),
            el.findtext(f"uomDistVer{side}"),
        )
        if found:
            entry[side.lower()] = found
    return entry


def _rsu(el: Any) -> dict[str, Any]:
    uid = el.find("RsuUid")
    return {
        "mid": uid.get("mid"),
        "segment": uid.find("RsgUid").get("mid"),
        # F: from the start to the end of the segment, B: the other way
        "direction": _text(uid, "codeDir"),
    }


#: the features of aerodromes, points, navaids and routes read
NAVIGATION = {
    "Ahp": _ahp,
    "Dpn": _dpn,
    "Vor": _vor,
    "Dme": _dme,
    "Tcn": _tcn,
    "Ndb": _ndb,
    "Rte": _rte,
    "Rsg": _rsg,
    "Rsu": _rsu,
}


def read(source: str | IO[bytes]) -> dict[str, Any]:
    """The airspaces, their lateral limits, the borders and the derived
    airspaces of a data set (a path or a file object), read in one pass,
    without entities nor network."""
    ase: dict[str, Any] = {}
    abd: dict[str, Any] = {}
    gbr: dict[str, Any] = {}
    adg: list[dict[str, Any]] = []
    features: dict[str, dict[str, Any]] = {t: {} for t in NAVIGATION}
    tags = ("Ase", "Abd", "Gbr", "Adg", *NAVIGATION)
    for _, el in etree.iterparse(
        source,
        events=("end",),
        tag=tags,
        resolve_entities=False,
        no_network=True,
        huge_tree=True,
    ):
        if el.getparent() is None or el.getparent().getparent() is not None:
            continue  # only the features, not the references to them
        if el.tag == "Ase":
            uid = el.find("AseUid")
            entry = {
                "mid": uid.get("mid"),
                "type": uid.findtext("codeType"),
                "designator": uid.findtext("codeId"),
            }
            for key in ("txtLocalType", "txtName", "codeClass", "txtRmk"):
                if (value := el.findtext(key)) is not None:
                    entry[key] = " ".join(value.split())
            for side in ("Upper", "Lower", "Mnm", "Max"):
                found = limit(
                    el.findtext(f"codeDistVer{side}"),
                    el.findtext(f"valDistVer{side}"),
                    el.findtext(f"uomDistVer{side}"),
                )
                if found:
                    entry[side.lower()] = found
            if (hours := el.findtext("Att/txtRmkWorkHr")) is not None or (
                hours := el.findtext("Att/codeWorkHr")
            ) is not None:
                entry["hours"] = " ".join(hours.split())
            ase[entry["mid"]] = entry
        elif el.tag == "Abd":
            mid = el.find("AbdUid/AseUid").get("mid")
            circle = el.find("Circle")
            if circle is not None:
                abd[mid] = {
                    "circle": {
                        "center": _position(circle, "geoLatCen", "geoLongCen"),
                        "radius": float(circle.findtext("valRadius")),
                        "unit": circle.findtext("uomRadius").upper(),
                    }
                }
                continue
            vertices = []
            for avx in el.findall("Avx"):
                vertex = {
                    "type": avx.findtext("codeType"),
                    **_position(avx, "geoLat", "geoLong"),
                }
                if avx.find("geoLatArc") is not None:
                    vertex["center"] = _position(avx, "geoLatArc", "geoLongArc")
                    vertex["radius"] = float(avx.findtext("valRadiusArc"))
                    vertex["unit"] = avx.findtext("uomRadiusArc").upper()
                if (border := avx.find("GbrUid")) is not None:
                    vertex["border"] = border.get("mid")
                vertices.append(vertex)
            abd[mid] = {"vertices": vertices}
        elif el.tag == "Gbr":
            uid = el.find("GbrUid")
            gbr[uid.get("mid")] = {
                "name": uid.findtext("txtName"),
                "points": [
                    (
                        coordinate(v.findtext("geoLat")),
                        coordinate(v.findtext("geoLong")),
                    )
                    for v in el.findall("Gbv")
                ],
            }
        elif el.tag in NAVIGATION:
            entry = NAVIGATION[el.tag](el)
            features[el.tag][entry["mid"]] = entry
        elif el.tag == "Adg":
            entry = {"mid": el.find("AdgUid/AseUid").get("mid")}
            for key in ("AseUidBase", "AseUidComponent", "AseUidSameExtent"):
                found = [e.get("mid") for e in el.findall(key)]
                if found:
                    entry[key] = found
            adg.append(entry)
        el.clear()
    return {"ase": ase, "abd": abd, "gbr": gbr, "adg": adg, **features}


def _distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    """An approximate distance in degrees, to find the closest points."""
    return math.hypot(a[0] - b[0], (a[1] - b[1]) * math.cos(math.radians(a[0])))


def follow(
    points: list[tuple[float, float]],
    start: tuple[float, float],
    end: tuple[float, float],
) -> list[tuple[float, float]]:
    """The points of a border between two points (excluded), from start to
    end: from the point of the border closest to start to the point closest
    to end; on a closed border (a coast around an island), the shorter way
    round."""
    if len(points) < 2:
        return []
    i = min(range(len(points)), key=lambda k: _distance(points[k], start))
    j = min(range(len(points)), key=lambda k: _distance(points[k], end))
    if points[0] == points[-1]:  # closed: the shorter way round
        ring, n = points[:-1], len(points) - 1
        i, j = i % n, j % n
        forward = [ring[(i + k) % n] for k in range((j - i) % n + 1)]
        backward = [ring[(i - k) % n] for k in range((i - j) % n + 1)]
        path = min(forward, backward, key=len)
    elif i <= j:
        path = points[i : j + 1]
    else:
        path = points[j : i + 1][::-1]
    tolerance = 1e-4  # about 10 m
    if path and _distance(path[0], start) < tolerance:
        path = path[1:]
    if path and _distance(path[-1], end) < tolerance:
        path = path[:-1]
    return path


def boundary(geometry: dict[str, Any], borders: dict[str, Any]) -> list:
    """The lateral limits as in ``aiploader.formats.airspace``, the borders
    with their points (``path``, as [longitude, latitude])."""
    if "circle" in geometry:
        return [{"kind": "circle", **geometry["circle"]}]
    vertices = geometry["vertices"]
    result: list[dict[str, Any]] = []
    for k, v in enumerate(vertices):
        point = {"latitude": v["latitude"], "longitude": v["longitude"]}
        result.append({"kind": "point", **point})
        after = vertices[(k + 1) % len(vertices)]
        if v["type"] in ("CWA", "CCA") and "center" in v:
            result.append(
                {
                    "kind": "arc",
                    "direction": "clockwise"
                    if v["type"] == "CWA"
                    else "counterclockwise",
                    "center": v["center"],
                    "radius": v["radius"],
                    "unit": v["unit"],
                }
            )
        elif v["type"] == "FNT" and v.get("border") in borders:
            border = borders[v["border"]]
            path = follow(
                border["points"],
                (v["latitude"], v["longitude"]),
                (after["latitude"], after["longitude"]),
            )
            result.append(
                {
                    "kind": "border",
                    "name": border["name"],
                    "path": [[lon, lat] for lat, lon in path],
                }
            )
    first = result[0]
    result.append(dict(first))  # closed, as published in the eAIP
    return result


def airspaces(
    data: dict[str, Any], kind: Callable[[dict[str, Any]], str]
) -> list[dict[str, Any]]:
    """The airspaces of a data set read by ``read``, each with its volumes;
    ``kind`` gives the type of an airspace (``TMA``, ``SIV``…) from its
    ``Ase``."""
    ase, abd, gbr = data["ase"], data["abd"], data["gbr"]
    same = {
        d["mid"]: d["AseUidSameExtent"][0]
        for d in data["adg"]
        if "AseUidSameExtent" in d
    }
    # a component may be listed twice (France: the 15 of FPAE)
    unions = {
        d["mid"]: list(
            dict.fromkeys(
                d.get("AseUidBase", []) + d.get("AseUidComponent", [])
            )
        )
        for d in data["adg"]
        if "AseUidBase" in d or "AseUidComponent" in d
    }
    parts = {m for members in unions.values() for m in members}

    def geometry(mid: str) -> None | dict[str, Any]:
        return abd.get(mid) or abd.get(same.get(mid, ""))

    def volume(mid: str, parent: None | dict[str, Any]) -> None | dict:
        found = geometry(mid)
        if found is None or mid not in ase:
            return None
        a = ase[mid]
        result: dict[str, Any] = {}
        name = a.get("txtName", "")
        if parent is not None:
            prefix = parent.get("txtName", "")
            part = name.removeprefix(prefix).strip() if prefix else name
            result["part"] = part or name
            result["designator"] = a["designator"]
        if "codeClass" in a:
            result["class"] = a["codeClass"]
        # without lower limit: the surface; without upper limit: unlimited
        result["lower"] = a.get("lower") or limit("HEI", "0", "FT")
        result["upper"] = a.get("upper") or {"text": "UNL", "reference": "UNL"}
        if "mnm" in a:
            result["lower"] = {**a["lower"], "alternatives": [a["mnm"]]}
        if "max" in a:
            result["upper"] = {**a["upper"], "alternatives": [a["max"]]}
        for key, target in (("hours", "hours"), ("txtRmk", "remarks")):
            if key in a:
                result[target] = a[key]
        result["mid"] = mid
        result["boundary"] = boundary(found, gbr)
        if (position := airspace.point(result["boundary"])) is not None:
            # a single vertex (model flying, parachuting, winch…): a point,
            # without radius in the data set, not a polygon
            result["boundary"] = result["boundary"][:1]
            result["point"] = position
            return result
        result["polygon"] = airspace.polygon(result["boundary"])
        if any(
            e["kind"] == "border" and "path" not in e
            for e in result["boundary"]
        ):
            result["approximate"] = True  # borders as straight lines
        return result

    # an airspace having the lateral limits of another one is another layer
    # of it: a volume of the airspace owning the other one
    owner = {m: parent for parent, members in unions.items() for m in members}
    layers: dict[str, list[str]] = {}
    for derived, reference in same.items():
        if derived in unions or derived in parts or derived not in ase:
            continue
        top = owner.get(reference, reference)
        if top != derived and top in ase:
            layers.setdefault(top, []).append(derived)
    extra = {m for members in layers.values() for m in members}

    result = []
    for mid, a in ase.items():
        if mid in parts or mid in extra:
            continue  # a volume of another airspace
        members = unions.get(mid, [])
        volumes = [volume(m, a) for m in members if m in ase]
        if not members:
            volumes = [volume(mid, None)]
        volumes += [volume(m, a) for m in layers.get(mid, [])]
        volumes = [v for v in volumes if v is not None]
        if not volumes:
            continue
        entry = {
            "id": mid,  # the identifier of the Ase, stable across editions
            "type": kind(a),
            "name": a.get("txtName", ""),
            "designator": a["designator"],
            "volumes": volumes,
        }
        result.append(entry)
    return result


def _navaid_kind(vor: dict[str, Any], dme: bool, tacan: bool) -> str:
    if tacan:
        return "VORTAC"
    return "VOR/DME" if dme else "VOR"


def _along(attributes: dict[str, Any]) -> dict[str, Any]:
    """The attributes of a segment along the order of the points of its
    route: the directions swapped if the segment is reversed."""
    result = {k: v for k, v in attributes.items() if k != "reverse"}
    if attributes["reverse"] and "forward" in result:
        result["forward"], result["backward"] = (
            attributes["backward"],
            attributes["forward"],
        )
    return result


def fill(edition: Any, data: dict[str, Any]) -> None:
    """The aerodromes, the designated points and navaids, and the ATS
    routes of a data set read by ``read``, added to an
    ``aiploader.dataset.Edition``.

    - aerodromes (``Ahp``): ``icao`` (the ICAO code, else the identifier of
      the AIP, e.g. LF0153 for a heliport), ``iata``, ``name``, ``type``
      (``AD``, ``HP``, ``LS``…);
    - designated points (``Dpn``) as ``waypoint`` (their ``type``: ``ICAO``,
      ``OTHER``), the aerodromes among them (``ADHP``) only when a route
      ends there, as ``airport``;
    - navaids: a VOR with the DME or TACAN referring to it is one point,
      ``VOR/DME`` or ``VORTAC``; the others ``VOR``, ``DME``, ``TACAN``,
      ``NDB``; with ``name``, ``frequency``, ``channel``;
    - ATS routes (``Rte``, ``Rsg``): the segments of each route put end to
      end, by navigation specification (``RNAV5`` from ``codeType`` and
      ``codeRnp``), with the vertical limits of each segment and, from its
      usages (``Rsu``), the directions of flight along the points.
    """
    from aiploader.dataset import chains

    for a in data["Ahp"].values():
        edition.airports.append(
            {
                "icao": a["icao"] or a["ident"],
                "iata": a["iata"],
                "name": a["name"],
                "latitude": a["latitude"],
                "longitude": a["longitude"],
                "type": a["type"],
            }
        )
    keys: dict[tuple[str, str], tuple] = {}  # (feature, mid) -> point key

    def add(feature: str, entry: dict[str, Any], kind: str, **extra: Any):
        key = edition.point(
            entry["ident"], kind, entry["latitude"], entry["longitude"], **extra
        )
        keys[(feature, entry["mid"])] = key
        return key

    for p in data["Dpn"].values():
        if p["type"] != "ADHP":
            add("Dpn", p, "waypoint", name=p["name"], type=p["type"])
    with_dme = {d["vor"] for d in data["Dme"].values() if d["vor"]}
    with_tacan = {t["vor"] for t in data["Tcn"].values() if t["vor"]}
    measuring: dict[str, dict[str, Any]] = {}  # VOR mid -> DME or TACAN
    for d in (*data["Dme"].values(), *data["Tcn"].values()):
        if d["vor"]:
            measuring.setdefault(d["vor"], d)
    for v in data["Vor"].values():
        paired = measuring.get(v["mid"], {})
        add(
            "Vor",
            v,
            _navaid_kind(v, v["mid"] in with_dme, v["mid"] in with_tacan),
            name=v["name"] or paired.get("name"),
            frequency=v["frequency"],
            channel=paired.get("channel"),
        )
    for feature, kind in (("Dme", "DME"), ("Tcn", "TACAN")):
        for d in data[feature].values():
            if d["vor"] and ("Vor", d["vor"]) in keys:
                keys[(feature, d["mid"])] = keys[("Vor", d["vor"])]
            else:
                add(feature, d, kind, name=d["name"], channel=d["channel"])
    for n in data["Ndb"].values():
        add("Ndb", n, "NDB", name=n["name"], frequency=n["frequency"])

    def end(reference: None | tuple[str, str]) -> None | tuple:
        if reference is None:
            return None
        if reference in keys:
            return keys[reference]
        feature, mid = reference
        p = data.get(feature, {}).get(mid)
        if feature == "Dpn" and p is not None:  # an aerodrome
            return add(
                "Dpn", {**p, "ident": p["airport"] or p["ident"]}, "airport"
            )
        return None

    directions: dict[str, set[str]] = {}
    for usage in data["Rsu"].values():
        directions.setdefault(usage["segment"], set()).add(usage["direction"])
    parts: dict[tuple[str, str], list] = {}
    for segment in data["Rsg"].values():
        a, b = end(segment["start"]), end(segment["end"])
        route = data["Rte"].get(segment["route"])
        if a is None or b is None or route is None:
            continue
        navigation = ""
        if segment["type"] == "RNAV" and segment["rnp"]:
            navigation = f"RNAV{segment['rnp']}"
        attributes = {k: segment[k] for k in ("lower", "upper") if k in segment}
        if segment["mid"] in directions:
            attributes["forward"] = "F" in directions[segment["mid"]]
            attributes["backward"] = "B" in directions[segment["mid"]]
        parts.setdefault((segment["route"], navigation), []).append(
            (a, b, attributes)
        )
    for (mid, navigation), segments in parts.items():
        designator = data["Rte"][mid]["designator"]
        for chain in chains(segments):
            entry: dict[str, Any] = {"designator": designator}
            if navigation:
                entry["navigation"] = navigation
            entry["points"] = [p for p, _ in chain]
            entry["segments"] = [_along(a) for _, a in chain[1:]]
            edition.routes.append(entry)
    edition.routes.sort(key=lambda r: (r["designator"], r["points"][0]))
