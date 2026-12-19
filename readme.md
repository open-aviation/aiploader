# aiploader

Points, navaids, aerodromes, ATS routes and instrument procedures (SID,
STAR) extracted from national AIPs, as one archive per country and edition
(JSON tables in a `.tar.zst`, see [docs/format.md](docs/format.md)), to be
read by [thrust](https://github.com/xoolive/thrust), traffic and Travel,
with the trace of each edition (effective date, AIRAC cycle, source
documents and their checksums).

The code is sorted by continent and country
(`src/aiploader/countries/asia/japan/`, `.../korea.py`…); the readers shared
by several countries are in `src/aiploader/formats/` (eAIP pages, PDF with a
text layer).

| Country | Source | Versions | Content |
| --- | --- | --- | --- |
| Japan | SWIM portal (registration), shapefiles and PDF of aerodromes downloaded by hand | the edition in effect and the next one | points, navaids, aerodromes, ATS routes; RNAV SID and STAR coding tables |
| Korea | eAIP (aim.koca.go.kr) | every edition since December 2021 | ATS routes (ENR 3), navaids (ENR 4.1), points (ENR 4.4) |
| Kazakhstan | eAIP (ans.kz) | the edition in effect and the next one | same |
| Thailand | eAIP (aip.caat.or.th) | every AIRAC edition since 2020 | same |
| Malaysia | eAIP (aip.caam.gov.my) | the editions since May 2026 | same |
| Singapore | eAIP (aim-sg.caas.gov.sg) | the edition in effect only | same |
| Uzbekistan | PDF (uzaeronavigation.com) | the edition in effect only | ATS routes (ENR 3.1) |
| Turkmenistan | PDF (caica.ru) | the edition in effect only | ATS routes (ENR 3) |

The eAIP and PDF sites need no registration.

China is not extracted: its AIP is published as an AIXM 5.1.1 data set
(`CN_AIP-DS_*.zip`, one per AIRAC cycle, downloaded by hand after logging in
on https://www.eaipchina.cn/dataset), which thrust reads as it is, through
the `[airac.eaipchina]` section of the configuration of traffic. The data
set is in trial operation: it should not be published, nor anything derived
from it.

See [docs/japan.md](docs/japan.md), [docs/eaip.md](docs/eaip.md) and
[docs/pdf.md](docs/pdf.md) for how the data are extracted, and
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
```

## Data

The archives are written to the folder given by the `AIPLOADER_DATA`
environment variable, else to `$XDG_DATA_HOME/aiploader`
(`~/.local/share/aiploader`), one per country and edition:

```text
$AIPLOADER_DATA/
  japan/2026-11-26.tar.zst
  japan/swim/20261126/...     files of the SWIM portal, downloaded by hand
  korea/2026-12-10.tar.zst
  thailand/2026-11-26.tar.zst
  ...
```

See [docs/format.md](docs/format.md). The readers (aiploader, thrust) only
look at the `<country>/<date>.tar.zst` files.

The files of the AIP of Japan are downloaded by hand from the SWIM portal
(registration needed) into `$AIPLOADER_DATA/japan/swim/<YYYYMMDD>/`, one
folder per edition, see [docs/japan.md](docs/japan.md).

The words of the PDF of Japan are extracted once and cached in
`$XDG_CACHE_HOME/aiploader/japan` (`~/.cache/aiploader/japan`): pdfplumber
takes about a minute per 300 pages, and the 134 aerodromes of an edition
have thousands of pages. The cache may be removed at any time.

## Licence

aiploader is released under the MIT licence (see [license.md](license.md)).


Check the terms of each source before publishing the extracted data (the
SWIM portal of Japan needs a registration; China is a trial data set, not
to be published).
