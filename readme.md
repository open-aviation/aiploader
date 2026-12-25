# aiploader

Points, navaids, aerodromes, ATS routes, instrument procedures (SID,
STAR, approaches) and airspaces extracted from national AIPs, as one archive per country and edition
(JSON tables in a `.tar.zst`, see [docs/format.md](docs/format.md)), to be
read by [thrust](https://github.com/xoolive/thrust), traffic and Travel,
with the trace of each edition (effective date, AIRAC cycle, source
documents and their checksums).

The code is sorted by continent and country
(`src/aiploader/countries/asia/japan/`, `.../korea.py`,
`.../europe/france.py`…); the readers shared
by several countries are in `src/aiploader/formats/` (eAIP pages, PDF with a
text layer).

| Country | Source | Versions | Content |
| --- | --- | --- | --- |
| Japan | SWIM portal (registration), shapefiles and PDF of aerodromes downloaded by hand | the edition in effect and the next one | points, navaids, aerodromes, ATS routes; RNAV SID and STAR coding tables; airspaces (CTR, APP, ACC sectors, training and restricted areas, FIR) |
| Korea | eAIP (aim.koca.go.kr) | every edition since December 2021 | ATS routes (ENR 3), navaids (ENR 4.1), points (ENR 4.4), airspaces (ENR 2.1, 5.1) |
| Kazakhstan | eAIP (ans.kz) | the edition in effect and the next one | same |
| Thailand | eAIP (aip.caat.or.th) | every AIRAC edition since 2020 | same, airspaces: CTR, TMA, ATZ of ENR 2.1 and ENR 5.1 |
| Malaysia | eAIP (aip.caam.gov.my) | the editions since May 2026 | same, no airspaces ([docs/malaysia.md](docs/malaysia.md)) |
| Singapore | eAIP (aim-sg.caas.gov.sg) | the edition in effect only | same, airspaces: FIR, ACC sectors (areas by DME distances, [docs/dme.md](docs/dme.md)), TMA of ENR 2.1, and ENR 5.1 ([docs/singapore.md](docs/singapore.md)) |
| Uzbekistan | PDF (uzaeronavigation.com) | the edition in effect only | ATS routes (ENR 3.1), airspaces (ENR 2.1, 5.1) |
| Turkmenistan | PDF (caica.ru) | the edition in effect only | ATS routes (ENR 3), airspaces (ENR 2.1, 5.1; no ellipses) |
| China | eAIP (eaipchina.cn, account), files downloaded by a script in a logged-in browser (`aiploader china script`) | the edition in effect | the aerodromes of your choice: aerodrome and runways (AD 2 JSON), RNAV SID, STAR, approach transitions, missed approaches and holdings (coding tables), terminal waypoints, CTR and areas of AD 2.17; navaids (ENR 4.1), points (ENR 4.4), ATS routes (ENR 3), airspaces (FIR, CTA, TMA, sectors of ENR 2.1; P, R, D of ENR 5.1) ([docs/china.md](docs/china.md)) |
| France | export of the SIA (AIXM 4.5), downloaded by hand: free account, [Produits numériques en libre disposition](https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-disposition/les-bases-de-donnees-sia.html) | each export downloaded aerodromes, points, navaids, ATS routes, airspaces (FIR, CTA, TMA, CTR, control sectors, SIV, R, P, D…), France, overseas and foreign ones of the AIP; no procedures |

The eAIP and PDF sites need no registration; the export of the SIA (France)
needs a free account of its shop, see [docs/france.md](docs/france.md).

China is also published as an AIXM 5.1.1 data set (`CN_AIP-DS_*.zip`, one
per AIRAC cycle, downloaded by hand after logging in on
https://www.eaipchina.cn/dataset), which thrust reads as it is, through the
`[airac.eaipchina]` section of the configuration of traffic. The data set is
in trial operation: it should not be published, nor anything derived from
it. aiploader reads the eAIP itself (PDF and JSON tables): the national
tables and seven aerodromes so far, see [docs/china.md](docs/china.md).

See [docs/japan.md](docs/japan.md), [docs/eaip.md](docs/eaip.md),
[docs/france.md](docs/france.md) and
[docs/pdf.md](docs/pdf.md) for how the data are extracted (and the
page of each country: china, kazakhstan, korea, thailand, singapore, malaysia,
uzbekistan, turkmenistan),
[docs/dme.md](docs/dme.md) for the airspaces drawn from a VOR/DME (DME
distances, arcs, radials), and
[docs/format.md](docs/format.md) for the archives.

## Usage

```sh
uv run aiploader japan build             # every edition folder downloaded
uv run aiploader japan build 20261126
uv run aiploader korea routes            # the edition in effect today
uv run aiploader korea routes --date 2024-08-20 --date 2025-12-16
uv run aiploader korea routes --all      # every edition
uv run aiploader kazakhstan routes
uv run aiploader thailand editions       # the editions on the site
uv run aiploader uzbekistan routes       # PDF: the edition online
uv run aiploader france build           # the export of the SIA in effect
uv run aiploader china build            # the eAIP folder in effect
```

## Data

The archives are written to the `aiploader` subfolder of the folder given by
the `AIRAC_DATA` environment variable (the folder of all AIRAC data, one
subfolder per source; there is no default), one per country and edition:

```text
$AIRAC_DATA/aiploader/
  japan/2026-11-26.tar.zst
  japan/swim/20261126/...     files of the SWIM portal, downloaded by hand
  france/2026-11-26.tar.zst
  korea/2026-12-10.tar.zst
  china/eaip/2026-12-23/...   files of the eAIP of China (aiploader china script)
  china/2026-12-23.tar.zst
  thailand/2026-11-26.tar.zst
  ...
```

See [docs/format.md](docs/format.md). The readers (aiploader, thrust) only
look at the `<country>/<date>.tar.zst` files.

The files of the AIP of Japan are downloaded by hand from the SWIM portal
(registration needed) into `$AIRAC_DATA/aiploader/japan/swim/<YYYYMMDD>/`, one
folder per edition, see [docs/japan.md](docs/japan.md).

The words of the PDF of Japan are extracted once and cached in
`$XDG_CACHE_HOME/aiploader/japan` (`~/.cache/aiploader/japan`): pdfplumber
takes about a minute per 300 pages, and the 134 aerodromes of an edition
have thousands of pages. The cache may be removed at any time.

## Licence

aiploader is released under the MIT licence (see [license.md](license.md)).


Check the terms of each source before publishing the extracted data (the
SWIM portal of Japan needs a registration; China is a trial data set, not
to be published; the data of the SIA, France, are under the Licence
Ouverte: mention the SIA and the date of the edition).
