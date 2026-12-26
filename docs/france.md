# France

The SIA (Service de l'Information Aéronautique, DGAC/DSNA) publishes, for
each AIRAC cycle, an export of its database, under the Licence Ouverte: the
data may be reused, also commercially, mentioning the SIA and the date of
the edition, e.g. "Service de l'Information Aéronautique, export du 26
novembre 2026".

aiploader reads this export only (not the eAIP): aerodromes, designated
points, navaids, ATS routes and airspaces.

## Getting the export

1. Create an account (free) in the shop of the SIA,
   <https://www.sia.aviation-civile.gouv.fr>.
2. In "Produits numériques en libre disposition", "Les bases de données
   SIA",
   <https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-disposition/les-bases-de-donnees-sia.html>,
   take the product of the cycle, "Données aéronautiques XML AIRAC 12/26"
   (`.../donnees-aeronautiques-xml-airac-12-26.html`, 0 €, about 6 MB): add
   it to the cart, order, then download it from the account. The cycle in
   effect and the next one are listed.
3. Put the zip, as it is, in a folder named after the effective date of the
   cycle:

```text
$AIRAC_DATA/sia_france/20261126/export_xml_bd_sia_2026-11-26-v03.zip
```

The zip is read as it is (its XML member is streamed from it, without
entities nor network): unpacked files are not needed. When the SIA
publishes a new version of an export (`-v04`), the highest one in the
folder is read.

```sh
uv run aiploader france editions     # the exports downloaded
uv run aiploader france build        # the cycle in effect today
uv run aiploader france build --date 2026-12-01
```

`aiploader france build` writes `$AIRAC_DATA/aiploader/eurocontrol/france/<date>.tar.zst`
(see [format.md](format.md)). Without the export of the cycle in effect, it
stops and says where to get it and where to put it.

## Content

The zip has `AIXM4.5_all_FR_OM_<date>.xml` (AIXM 4.5, about 44 MB), read by
`aiploader.formats.aixm45`, `XML_SIA_<date>.xml` (the format of the SIA,
"non évolutive"), not read, and `Lisez_moi.txt`. Both data sets cover
metropolitan France and overseas, and the foreign airspaces published in
the AIP (CTR GENEVE, delegations…); all are kept.

| AIXM 4.5 | Read |
| --- | --- |
| `Ahp` | an aerodrome or heliport (`airports`): `codeIcao` (else `codeId`, `LF0153`…), `codeIata`, `txtName`, `codeType` (`AD`, `HP`, `LS`), its reference point |
| `Dpn` | a designated point (`points`, `waypoint`): `codeId`, `txtName`, `codeType` (`ICAO`, `OTHER`) as `type`; the points of aerodromes (`ADHP`) only where a route ends (`airport`) |
| `Vor`, `Dme`, `Tcn` | navaids (`points`): a VOR and the DME or TACAN referring to it (`VorUid`) are one point, `VOR/DME` or `VORTAC`; else `VOR`, `DME`, `TACAN`; `txtName`, `valFreq`, `codeChannel` |
| `Ndb` | `NDB` (`points`), `txtName`, `valFreq` |
| `Rte`, `Rsg`, `Rsu` | an ATS route and its segments (`routes`): put end to end, by navigation specification (`codeType` `RNAV` + `codeRnp`: `RNAV5`), with the vertical limits of each segment (`lower`, `upper`) and the directions of flight of its usages (`Rsu` `codeDir`: `F` from the start to the end of the segment, `B` the other way) as `forward`, `backward` along the points |
| `Ase` | an airspace: `AseUid` (`mid`, `codeType`, `codeId`, the designator), `txtLocalType`, `txtName`, `codeClass`, vertical limits (`codeDistVer…` `STD`/`ALT`/`HEI`, FL 999 is `UNL`; `…Mnm`, `…Max`: a second lower, upper limit, as `alternatives`, see [format.md](format.md); the activity text of `XML_SIA`, e.g. which aircraft each ceiling of a `SUR` applies to, is not in AIXM 4.5), `txtRmk`, hours |
| `Abd` | its lateral limits: a `Circle`, or `Avx` vertices: `GRC`/`RHL` (straight to the next one), `CWA`/`CCA` (arc around `geoLatArc`, `geoLongArc` to the next one), `FNT` (along the border `GbrUid` to the next one); after the last vertex, the first |
| `Gbr` | a border (`FRANCE_SPAIN_WEST`, `ANDORRA_SPAIN`, coast lines), its points `Gbv`: followed from the point closest to the vertex before to the point closest to the vertex after (the shorter way round a closed one) |
| `Adg` | `AseUidBase` + `AseUidComponent` (`UNION`): the parts of an airspace (`TMA TOULOUSE`, `LFBO`, is `LFBO1.1`, `LFBO1.2`…), its volumes; `AseUidSameExtent`: the lateral limits of another airspace, another layer of it (`LFBZ6.20` of `LFBZ6`), a volume of the same airspace |

The types are `codeType` (`TMA`, `CTA`, `CTR`, `FIR`, `SECTOR`, `SECTOR-C`
for the groups of sectors, `R`, `P`, `D`, `TRA`…), and for `RAS` and
`D-OTHER` their `txtLocalType` (`FLIGHT INFORMATION SECTOR` is `SIV`,
`DLG-ATS` `DELEGATION`, `RMZ`, `TMZ`, `LTA`, `AER`, `VOL`…). The id of an
airspace is the `mid` of its `Ase` (of the union for an airspace in parts),
the identifier of the database of the SIA, also in the ids of the eAIP
(`gaixm--1560649`). The 19 `Ase` of 7 designators published in parts
(`8425-1`, `8425-2`… of the AER `LFV8425MOD`) are 7 airspaces, a volume per
part, with the `mid` of the oldest part (see [format.md](format.md)).

The 2122 `Ase` with a single vertex and no radius (activity sites:
model flying, gliding, parachuting, ULM, `0m` around a point in `XML_SIA`)
are points, not polygons: their volume has `point` (`[longitude,
latitude]`) and no `polygon`, its `boundary` the single vertex (see
[format.md](format.md)); no lateral extent is published.

The export of 26 November 2026 gives 4088 airspaces (6482 volumes), read in
about a second; 807 volumes follow a border. The `Geometrie` of `XML_SIA`
(the polygons computed by the SIA, borders included) checks the borders
followed here: on the 155 volumes along a border found in both, the median
IoU is 0.999994, the lowest 0.988 (UIR FRANCE).

It also gives 876 aerodromes (534 `AD`, 276 `HP`, 66 `LS`), 3796 points
(3490 waypoints, 79 `VOR/DME`, 2 `VORTAC`, 12 `VOR`, 107 `DME`, 17
`TACAN`, 89 `NDB`) and 440 routes (426 designators, 1493 segments, all
read). There is no upper route of the former ATS network (`UN869`…)
since the free route airspace of France.

## Not in the export

- Procedures: neither data set has SID, STAR or approaches (no `Sid`,
  `Sia`, `Iap` in AIXM 4.5, nothing in `XML_SIA`); the SIA publishes them
  only as charts and, for RNAV procedures, coding tables in the AD 2 part
  of the eAIP (PDF). They could be read from these coding tables, as the
  procedures of Japan from its AD 2 PDF files, for the aerodromes wanted.
- Minimum altitudes of the segments (`mea`): the segments have their
  vertical limits (`lower`, `upper`) instead.
- Read but not written, no table for them in [format.md](format.md):
  runways and thresholds (`Rwy`, `Rdn`, `Tla`), ILS and markers (`Ils`,
  `Mkr`), frequencies and services (`Fqy`, `Ser`, `Uni`), obstacles
  (`Obs`).
