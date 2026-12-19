from aiploader.formats.eaip import parse_routes

PAGE = b"""<html><body><table><thead>
<tr class="Table-row-type-1"><th>Route Designator</th></tr></thead><tbody>
<tr class="Table-row-type-1"><td colspan="2">
<p class="Route-designator line">Y644</p><p>(RNAV2)</p></td></tr>
<tr class="Table-row-type-2 AmdtDeleted"><td>&#9650;</td>
<td>unknown reference: SP-AGAVO</td><td colspan="2"> </td></tr>
<tr class="Table-row-type-2 AmdtInserted"><td>&#9650;</td>
<td>AGAVO(FIR BDRY)</td><td colspan="2">371000N 1240000E</td></tr>
<tr class="Table-row-type-3"><td colspan="2"> </td><td>096</td></tr>
<tr class="Table-row-type-2"><td>&#9650;</td><td>BUSAN VORTAC (PSN)</td>
<td colspan="2">350553.50N 1285745E</td></tr>
</tbody></table></body></html>"""


def test_parse_routes() -> None:
    (route,) = parse_routes(PAGE)
    assert route["designator"] == "Y644"
    assert route["navigation"] == "RNAV2"
    agavo, psn = route["points"]
    assert agavo == {
        "name": "AGAVO",
        "kind": "waypoint",
        "fir_boundary": True,
        "latitude": 37.1666667,
        "longitude": 124.0,
    }
    assert (psn["name"], psn["kind"], psn["description"]) == (
        "PSN",
        "VORTAC",
        "BUSAN",
    )
    assert psn["latitude"] == round(35 + 5 / 60 + 53.5 / 3600, 7)
