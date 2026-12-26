"""The figure of docs/dme.md: the sectors of Singapore ACC in the Kuala
Lumpur FIR, read from the text of ENR 2.1 (edition of 24 December 2026)
by aiploader, drawn in the azimuthal equidistant projection of each
VOR/DME (distances in NM).

    uv run python docs/scripts/dme_figure.py   # writes docs/dme-singapore.svg
"""

from __future__ import annotations

import math
from pathlib import Path

from aiploader.countries.asia import singapore
from aiploader.formats import dme, freetext

#: ENR 4.1 of Singapore: SINJON and PAPA UNIFORM DVOR/DME
NAVAIDS = {
    ident: freetext.coordinates(freetext.COORDINATES.search(text))
    for ident, text in (("SJ", "011321N 1035115E"), ("PU", "012524N 1035600E"))
}
#: ENR 2.1, as published (one line per line of the cell)
ROWS = [
    [["SECTOR 1:"], []],
    [
        [
            (
                "That airspace contained within coordinates 011300N 1033000E - "
                "012203N 1030209E thence along an arc radius 50 DME SJ to 014529N "
                "1031305E - 014225N 1031728E, thence along the Johor TMA western "
                "boundary to 013022N 1033437E - 012600N 1034055E, thence along the "
                "Peninsular Malaysia and Singapore international boundary to "
                "011700N 1033600E - 011300N 1033000E. The airspace herein is "
                "designated as follows:"
            ),
            "AREA B (SJ DVOR/DME - 35 DME SJ)",
            "- 3 000ft to FL245",
            "AREA D (35 DME SJ - 45 DME SJ)",
            "- 5 500ft to FL245",
            "AREA F (45 DME SJ - 50 DME SJ)",
            "- 9 500ft to FL245",
        ],
        [],
    ],
    [["SECTOR 2:"], []],
    [
        [
            "That airspace contained within coordinates",
            (
                "013206N 1035031E - 022205N 1034724E - 025234N 1033340E - 025432N "
                "1034341E - 033822N 1034139E - 023600N 1044500E - 012000N 1042000E"
                " - 012000N 1040528E"
            ),
            (
                "thence along the Peninsular Malaysia and Singapore international "
                "boundary to 012600N 1034055E to 013022N 1033437E - 013130N "
                "1034236E to 013206N 1035031E. The airspace herein is designated "
                "as follows:"
            ),
            (
                "AREA A (PU DVOR/DME - 30 DME PU excluding the northern portion of "
                "Changi CTR) - 2 000FT to FL245"
            ),
            "AREA C (30 DME PU - 61 DME PU)",
            "- 5 500FT to FL300",
            "AREA E (61 DME PU - 90 DME PU)",
            "- FL120 to FL360",
            (
                "AREA H (from 025432N 1034341E thence along the 90 DME PU arc to "
                "the FIR boundary (024712N 1043337E) thence to 033822N 1034139E - "
                "025432N 1034341E) - FL145 to FL360"
            ),
        ],
        [],
    ],
]
#: one hue per sector (blue, orange), its areas from near to far
FILLS = ["#b6d5f8", "#6aabf1", "#2370cd"], ["#fcd2bb", "#f8a57a", "#e76624"]
INK, MUTED = "#1f1f1f", "#6b6b6b"
SIZE, MARGIN = 330, 16  # a panel, in pixels


def panel(sector, station_id, rings, x0, scale, centre, angle):
    """The SVG of a sector around its VOR/DME: the outline published, the
    DME rings (labelled at a true bearing ``angle``), the areas computed,
    their letters and limits."""
    lat, lon = NAVAIDS[station_id]
    station = dme.Station(lat, lon, ident=station_id)
    cx, cy = centre

    def xy(longitude, latitude):
        x, y = station.xy(latitude, longitude)
        return (
            x0 + cx + x / 1852 * scale,
            MARGIN + cy - y / 1852 * scale,
        )

    def path(ring):
        return (
            "M"
            + "L".join(f"{x:.1f},{y:.1f}" for x, y in (xy(*p) for p in ring))
            + "Z"
        )

    out = [
        (
            f'<clipPath id="c{station_id}"><rect x="{x0}" y="{MARGIN}" '
            f'width="{SIZE}" height="{SIZE}"/></clipPath>'
        ),
        f'<g clip-path="url(#c{station_id})">',
    ]
    fills = FILLS[0] if station_id == "SJ" else FILLS[1]
    for volume, fill in zip(sector["volumes"], fills):
        out.append(
            f'<path d="{path(volume["polygon"])}" fill="{fill}" '
            'stroke="#fff" stroke-width="2"/>'
        )
    # the DME rings, dotted, and their distances
    sx, sy = xy(lon, lat)
    for r in rings:
        out.append(
            f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r * scale:.1f}" '
            f'fill="none" stroke="{MUTED}" stroke-width="0.8" '
            'stroke-dasharray="2 3"/>'
        )
    # the outline of the sector, as published (straight borders dashed)
    from aiploader.formats.airspace import polygon

    outline = [
        e for e in sector["volumes"][0]["boundary"] if e["kind"] != "sector"
    ]
    out.append(
        f'<path d="{path(polygon(outline))}" fill="none" stroke="{INK}" '
        'stroke-width="1.5"/>'
    )
    out.append("</g>")
    for element in outline:
        if element["kind"] == "arc":  # the radials of the ends of the arc
            i = outline.index(element)
            for end in (outline[i - 1], outline[i + 1]):
                ex, ey = xy(end["longitude"], end["latitude"])
                bearing = station.azimuth(end["latitude"], end["longitude"])
                out.append(
                    f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" '
                    f'y2="{ey:.1f}" stroke="{INK}" stroke-width="0.8" '
                    'stroke-dasharray="6 3"/>'
                )
                out.append(
                    f'<text x="{ex - 4:.1f}" y="{ey - 6:.1f}" '
                    f'fill="{INK}" text-anchor="end">{bearing:.0f}°T'
                    "</text>"
                )
    for r in rings:
        a = math.radians(angle)
        out.append(
            f'<text x="{sx + r * scale * math.sin(a):.1f}" '
            f'y="{sy - r * scale * math.cos(a) + 4:.1f}" '
            f'fill="{MUTED}" text-anchor="middle">{r} NM</text>'
        )
    # the station
    out.append(
        f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="4" fill="{INK}" '
        'stroke="#fff" stroke-width="2"/>'
    )
    out.append(
        f'<text x="{sx + 7:.1f}" y="{sy + 14:.1f}" fill="{INK}" '
        f'font-weight="600">{station_id}</text>'
    )
    # the letter of each area, inside it; its limits under the panel
    import shapely

    for n, volume in enumerate(sector["volumes"]):
        inside = shapely.Polygon(volume["polygon"]).point_on_surface()
        x, y = xy(inside.x, inside.y)
        letter = volume["part"][-1]
        out.append(
            f'<text x="{x:.1f}" y="{y + 4:.1f}" fill="{INK}" '
            'text-anchor="middle" font-weight="600" paint-order="stroke"'
            f' stroke="#fff" stroke-width="3">{letter}</text>'
        )
        band = volume["boundary"][-1]
        where = (
            f"{band['inner']:g}–{band['outer']:g} DME {station_id}"
            if band["kind"] == "sector"
            else f"beyond 90 DME {station_id}"
        )
        low = volume["lower"]["text"].replace("ft AMSL", " ft")
        out.append(
            f'<text x="{x0 + 4}" y="{MARGIN + SIZE + 14 + 14 * n}" '
            f'fill="{INK}">{letter}: {where}, {low} – '
            f"{volume['upper']['text']}</text>"
        )
    return out


def main() -> None:
    found, problems = singapore.enr21(ROWS, NAVAIDS)
    sectors = {a["designator"]: a for a in found}
    svg = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{2 * SIZE + 3 * MARGIN}" '
            f'height="{SIZE + 2 * MARGIN + 80}" font-family="Helvetica, Arial, '
            'sans-serif" font-size="11">'
        ),
        '<rect width="100%" height="100%" fill="#fff"/>',
    ]
    svg += panel(sectors["1"], "SJ", (35, 45, 50), MARGIN, 5.0, (290, 215), 245)
    svg += panel(
        sectors["2"],
        "PU",
        (30, 61, 90),
        2 * MARGIN + SIZE,
        2.1,
        (130, 305),
        65,
    )
    y = SIZE + 2 * MARGIN + 52
    svg.append(
        f'<text x="{MARGIN}" y="{y}" fill="{INK}">Sector 1 (left, around SJ) and '
        "Sector 2 (right, around PU) of Singapore ACC: outline as published "
        "(black), DME rings (dotted),</text>"
    )
    svg.append(
        f'<text x="{MARGIN}" y="{y + 14}" fill="{INK}">areas computed by '
        "aiploader (filled). Area A of Sector 2 (0–30 DME PU, “excluding "
        "the northern portion of Changi CTR”) is not read.</text>"
    )
    svg.append("</svg>")
    target = Path(__file__).parents[1] / "dme-singapore.svg"
    target.write_text("\n".join(svg) + "\n")
    print(target, problems)


if __name__ == "__main__":
    main()
