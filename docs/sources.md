# Sources

aiploader reads the AIP of each state where it is published: eAIP pages,
PDF files, the files of a portal or an export of a database. Some sites are
open, and aiploader downloads them itself; others need an account, and the
files are downloaded by hand into `$AIRAC_DATA` before
`aiploader <country> build`.

## Downloaded by aiploader

No registration is needed. Each command downloads the pages it reads, and
writes their URL and SHA-256 in the manifest of the archive.

| Country      | Site                                                                        | Format | Editions online                                             | Command                         |
| ------------ | --------------------------------------------------------------------------- | ------ | ----------------------------------------------------------- | ------------------------------- |
| Korea        | [aim.koca.go.kr](https://aim.koca.go.kr/eaipPub/Package/history-en-GB.html) | eAIP   | every edition since December 2021, AIRAC and between cycles | `aiploader korea routes`        |
| Kazakhstan   | [ans.kz](https://www.ans.kz/en/ais/eaip)                                    | eAIP   | the edition in effect and the next one                      | `aiploader kazakhstan routes`   |
| Thailand     | [aip.caat.or.th](https://aip.caat.or.th/)                                   | eAIP   | every AIRAC edition since 2020                              | `aiploader thailand routes`     |
| Malaysia     | [aip.caam.gov.my](https://aip.caam.gov.my/aip/eAIP/history-en-MS.html)      | eAIP   | the editions since May 2026, AIRAC and between cycles       | `aiploader malaysia routes`     |
| Singapore    | [aim-sg.caas.gov.sg](https://aim-sg.caas.gov.sg/aip/)                       | eAIP   | the edition in effect only                                  | `aiploader singapore routes`    |
| Bahrain, Oman, United Arab Emirates | see [mid.md](mid.md), with their terms of use | eAIP | depends on the state | `aiploader <country> routes` |
| 15 European states | see [europe.md](europe.md) | eAIP | depends on the state | `aiploader <country> routes` |
| Austria, Denmark, North Macedonia, Romania | see [europe.md](europe.md#open-aip-in-pdf-read-by-aiploader) | PDF | depends on the state | `aiploader <country> routes` |
| Uzbekistan   | [uzaeronavigation.com](https://uzaeronavigation.com/ais/)                   | PDF    | the edition online only                                     | `aiploader uzbekistan routes`   |
| Turkmenistan | [caica.ru](http://www.caica.ru/aiptkm/validaip/)                            | PDF    | the edition online only                                     | `aiploader turkmenistan routes` |

For the eAIP, `aiploader <country> editions` lists the editions of the
site, and `routes` takes the edition in effect today, at a date (`--date
YYYY-MM-DD`, repeated as needed) or every edition listed (`--all`). See
[eaip.md](eaip.md) and [pdf.md](pdf.md).

## Downloaded by hand

These sources need an account. The files are downloaded from a browser
and put in a folder per edition; `aiploader <country> editions` lists the
folders found, and `aiploader <country> build` reads them.

| Country | Site                                                                                                                              | Account                                                    | Files                                                                                                                                                                                 | Folder                                           |
| ------- | --------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Japan   | [SWIM portal](https://top.swim.mlit.go.jp/swim/) of the Civil Aviation Bureau                                                     | free, then the service "AIP file download" (S2002) started | shapefiles and KML, the PDF of each aerodrome (`AD2_Combine`): the edition in effect and the next one                                                                                 | `$AIRAC_DATA/aiploader/apac/japan/swim/<YYYYMMDD>/`   |
| China   | [eaipchina.cn](https://www.eaipchina.cn/)                                                                                         | registration with a mobile phone number                    | the national tables and the pages of the aerodromes of your choice, saved by a script run in the logged-in browser (`aiploader china script`): the edition in effect and the next one | `$AIRAC_DATA/aiploader/apac/china/eaip/<YYYY-MM-DD>/` |
| France  | [shop of the SIA](https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-disposition/les-bases-de-donnees-sia.html) | free                                                       | the export of the database (AIXM 4.5), a zip per AIRAC cycle, at 0 €: the cycle in effect and the next one                                                                            | `$AIRAC_DATA/sia_france/<YYYYMMDD>/`             |

The steps for each are on the page of the country: [japan.md](japan.md),
[china.md](china.md), [france.md](france.md).

The files of the SWIM portal and of the eAIP of China are for registered
users: they are never redistributed, and the tests use small hand-written
samples instead. The export of the SIA is under the Licence Ouverte
(mention the SIA and the date of the edition).

## Not in aiploader

Some states publish their data in AIXM, complete and machine-readable.
There is nothing to extract, except that `aiploader <country> download` gets
and sorts by feature the data sets of Germany, the United Kingdom, Spain and
Georgia: thrust and traffic read these data sets
directly, as sources of their own (see [thrust-traffic.md](thrust-traffic.md)).

| Provider            | Data                                                                                                                                                   | Access                                                                                                                                                                                         | Source in thrust and traffic |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| FAA (United States) | [NASR 28-day subscription](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/) (CSV and AIXM 5.1), one archive per cycle | open                                                                                                                                                                                           | `faa_nasr`                   |
| FAA (United States) | [open data portal](https://adds-faa.opendata.arcgis.com/) (ArcGIS): airports, navaids, points, airways, airspaces                                      | open                                                                                                                                                                                           | `faa_arcgis`                 |
| EUROCONTROL         | AIRAC data set in AIXM 5.1, one per cycle                                                                                                              | authorised users (e.g. through the [B2B web services](https://www.eurocontrol.int/service/network-manager-business-business-b2b-web-services), with [pyb2b](https://github.com/xoolive/pyb2b)) | `eurocontrol_aixm`           |
| EUROCONTROL         | environment data of the Demand Data Repository (DDR)                                                                                                   | authorised users                                                                                                                                                                               | `eurocontrol_ddr`            |
| China               | AIP data set in AIXM 5.1.1 (`CN_AIP-DS_*.zip`), one per cycle, on [eaipchina.cn/dataset](https://www.eaipchina.cn/dataset)                             | account, by hand                                                                                                                                                                               | `eaipchina_aixm`             |
| Germany, United Kingdom, Spain, Georgia | AIP data sets in AIXM 5.1, one per cycle, see [europe.md](europe.md#open-data-sets-in-aixm)                                                            | open                                                                                                                                                                                           | none of their own: once sorted, read as `eurocontrol_aixm`, see [thrust-traffic.md](thrust-traffic.md#traffic) |

The FAA data are open and cover the United States completely: traffic
downloads the NASR file of the cycle in effect at a date into the folder
of `[airac.faa.nasr]` (by convention `$AIRAC_DATA/faa_nasr`).

The AIP data set of China has the en-route data (points, navaids, routes,
airspaces) but no procedures. aiploader complements it with what only the
eAIP has: the SID, STAR, approach transitions and holdings of the coding
tables, the aerodromes and runways, and the airspaces of AD 2.17 (see
[china.md](china.md)). The data set is in trial operation: it should not
be published, nor anything derived from it.

Japan also delivers its AIP as an AIXM data set, by messages to a system
after a review (see [japan.md](japan.md)); aiploader reads the files of
the SWIM portal instead.
