# aiploader

aiploader extracts points, navaids, aerodromes, ATS routes, instrument
procedures (SID, STAR, approaches, holdings) and airspaces from national
AIPs. It writes one archive per country and edition: JSON tables in a
`.tar.zst`, with the trace of the edition (effective date, AIRAC cycle,
source documents and their checksums), see [docs/format.md](docs/format.md).

The archives are read by [thrust](https://github.com/xoolive/thrust) and
[traffic](https://github.com/xoolive/traffic), next to the AIXM data sets of
EUROCONTROL, China and the FAA, see
[docs/thrust-traffic.md](docs/thrust-traffic.md).

## Why

Many states publish their AIP only as web pages or PDF files, made to be
read by people: no data set in AIXM, or one restricted to registered users.
aiploader reads these documents (eAIP pages, PDF with a text layer, the
files of the SWIM portal of Japan, the export of the SIA in France) and
writes their content in a simple format, so that routes, procedures and
airspaces of these countries can be used as those of the AIXM data sets.
See [docs/sources.md](docs/sources.md) for the sources and how to get them,
and [docs/standards.md](docs/standards.md) for the standards involved.

## Countries

| Country                              | Source                            | Access                | Content                                           |
| ------------------------------------ | --------------------------------- | --------------------- | ------------------------------------------------- |
| [Bahrain, Oman, United Arab Emirates](docs/mid.md) | eAIP                | automatic             | points, routes, airspaces                         |
| [China](docs/china.md)               | eAIP (eaipchina.cn): JSON and PDF | account, by hand      | points, routes, aerodromes, procedures, airspaces |
| [European states](docs/europe.md)    | eAIP (14 states), PDF (4 states)  | automatic             | points, routes, airspaces                         |
| [Georgia, Germany, Spain, United Kingdom](docs/europe.md#open-data-sets-in-aixm) | AIXM 5.1 | automatic | the data set, sorted for thrust |
| [France](docs/france.md)             | export of the SIA (AIXM 4.5)      | free account, by hand | points, routes, aerodromes, airspaces             |
| [Japan](docs/japan.md)               | SWIM portal: shapefiles and PDF   | account, by hand      | points, routes, aerodromes, procedures, airspaces |
| [Kazakhstan](docs/kazakhstan.md)     | eAIP (ans.kz)                     | automatic             | points, routes, airspaces                         |
| [Korea](docs/korea.md)               | eAIP (aim.koca.go.kr)             | automatic             | points, routes, airspaces                         |
| [Malaysia](docs/malaysia.md)         | eAIP (aip.caam.gov.my)            | automatic             | points, routes                                    |
| [Singapore](docs/singapore.md)       | eAIP (aim-sg.caas.gov.sg)         | automatic             | points, routes, airspaces                         |
| [Thailand](docs/thailand.md)         | eAIP (aip.caat.or.th)             | automatic             | points, routes, airspaces                         |
| [Turkmenistan](docs/turkmenistan.md) | PDF (caica.ru)                    | automatic             | points, routes, airspaces                         |
| [Uzbekistan](docs/uzbekistan.md)     | PDF (uzaeronavigation.com)        | automatic             | points, routes, airspaces                         |

The editions available and the details of each source are in
[docs/sources.md](docs/sources.md). The readers shared by several countries
are described in [docs/eaip.md](docs/eaip.md) (eAIP pages),
[docs/pdf.md](docs/pdf.md) (PDF with a text layer) and
[docs/dme.md](docs/dme.md) (airspaces drawn from a VOR/DME).

Other countries may be added: see
[docs/adding-a-country.md](docs/adding-a-country.md).

## Usage

```sh
uv run aiploader japan build             # every edition folder downloaded
uv run aiploader japan build 20261126
uv run aiploader korea routes            # the edition in effect today
uv run aiploader korea routes --date 2024-08-20 --date 2025-12-16
uv run aiploader korea routes --all      # every edition
uv run aiploader kazakhstan routes
uv run aiploader thailand editions       # the editions on the site
uv run aiploader sweden routes           # and 13 other European states
uv run aiploader oman routes             # also bahrain, emirates
uv run aiploader romania routes          # PDF, and 3 other European states
uv run aiploader germany download        # AIXM 5.1: also uk, spain, georgia
uv run aiploader uzbekistan routes       # PDF: the edition online
uv run aiploader france build            # the export of the SIA in effect
uv run aiploader china build             # the eAIP folder in effect
```

## Data

The archives are written to the `aiploader` subfolder of the folder given by
the `AIRAC_DATA` environment variable (the folder of all AIRAC data, one
subfolder per source; there is no default), one per country and edition. The
countries are sorted by region: `eurocontrol` for the states of its area,
else the region of ICAO: `apac` (Asia and Pacific), `eur` (Europe, with Central
Asia: Kazakhstan, Turkmenistan and Uzbekistan) or `mid` (Middle East):

```text
$AIRAC_DATA/aiploader/
  apac/japan/2026-11-26.tar.zst
  apac/japan/swim/20261126/...     files of the SWIM portal, by hand
  apac/korea/2026-12-10.tar.zst
  apac/china/eaip/2026-12-23/...   files of the eAIP of China, by hand
  apac/china/2026-12-23.tar.zst
  eur/kazakhstan/2026-11-26.tar.zst
  eurocontrol/france/2026-11-26.tar.zst
  eurocontrol/sweden/2026-11-26.tar.zst
  mid/oman/2026-11-26.tar.zst
  ...
$AIRAC_DATA/sia_france/20261126/export_xml_bd_sia_2026-11-26-v03.zip
$AIRAC_DATA/open_aixm/germany/AIRAC_2613/   AIXM 5.1, a zip per feature
```

In the `aiploader` folder, the readers (aiploader, thrust) only look at the
`<region>/<country>/<date>.tar.zst` files. The files downloaded by
hand are described in [docs/sources.md](docs/sources.md).

The words of the PDF of Japan are extracted once and cached in
`$XDG_CACHE_HOME/aiploader/japan` (`~/.cache/aiploader/japan`): pdfplumber
takes about a minute per 300 pages, and the 134 aerodromes of an edition
have thousands of pages. The cache may be removed at any time.

## Licence

aiploader is released under the MIT licence (see [license.md](license.md)).

Check the terms of each source before publishing the extracted data (the
SWIM portal of Japan needs a registration; the eAIP of China needs an
account, and its AIXM data set is in trial operation, not to be published,
nor anything derived from it; the data of the SIA, France, are under the
Licence Ouverte: mention the SIA and the date of the edition; those of the
DFS, Germany, under CC BY 4.0, and CC BY-NC 4.0 for a part). The source
files of China and Japan are never redistributed.
