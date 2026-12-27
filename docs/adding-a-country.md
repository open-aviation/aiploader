# Adding a country

aiploader is open to contributions: a new country, a section not read yet,
a fix after a site changed. Open an issue or a pull request on
[github.com/open-aviation/aiploader](https://github.com/open-aviation/aiploader).
An issue with the link to the AIP of a state, and what it publishes, is
already useful.

## Find the source

Look for the AIP of the state, on the site of its civil aviation authority
or its air navigation service provider, and check:

- its format: eAIP pages in the EUROCONTROL format (a page
  `history-en-GB.html` or an index of the editions, a menu
  `<prefix>-menu-en-GB.html`, pages `<prefix>-ENR-3.1-en-GB.html`), PDF
  files with a text layer (`pdftotext -layout` gives the text), or
  something else (a data set, shapefiles);
- whether it needs an account, and its terms of use;
- which editions are online (the one in effect, the next one, a history);
- the sections having the data: ENR 3 (routes), ENR 4.1 and 4.4 (navaids,
  points), ENR 2.1 and 5.1 (airspaces), AD 2 (aerodromes, coding tables of
  the procedures); see [standards.md](standards.md).

Start from the country whose source is the closest: Thailand or Malaysia
for an eAIP with a regular history page, Korea or Kazakhstan for an eAIP
listing its editions otherwise, Uzbekistan or Turkmenistan for PDF files,
France for AIXM 4.5, China or Japan for files downloaded by hand.

## Write the reader

The code of a country goes in `src/aiploader/countries/<region>/<country>.py`,
or in a package `src/aiploader/countries/<region>/<country>/` when it is
large (`apac/japan/`, `apac/china/`). The region is `europe` for the states of
the area of EUROCONTROL, else the one of ICAO (`apac`, `eur`, `mid`). Its docstring says who publishes the
AIP, where, with or without registration, and what is read.

Reuse the readers of `src/aiploader/formats/`:

| Module            | Reads                                                                                                                                       |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `eaip.py`         | the pages of an eAIP: editions (`Site`), routes of ENR 3, navaids and points of ENR 4.1 and 4.4, airspaces of ENR 2.1 and 5.1 (`airspaces`) |
| `eaiprows.py`     | the tables of an eAIP by their content, whatever their classes (the European states, the editor of IDS AirNav)                              |
| `pdfsource.py`    | an AIP in PDF: downloads the pages, reads the routes and the airspaces, the effective date printed on the pages                             |
| `pdfroutes.py`    | the routes of ENR 3 in the text of `pdftotext -layout`                                                                                      |
| `pdfairspaces.py` | the airspaces of ENR 2.1 and 5.1 in the text of `pdftotext -layout`, by columns                                                             |
| `pdftables.py`    | the tables of a PDF by the position of the words (`pdftotext -tsv`), when the columns of the text are not aligned                           |
| `freetext.py`     | vertical limits (`FL 245`, `3000 FT ALT`) and lateral limits (coordinates, arcs, circles, borders) written as text                          |
| `dme.py`          | fixes on a radial, DME arcs and areas between DME distances, see [dme.md](dme.md)                                                           |
| `airspace.py`     | the polygons of the lateral limits, and `identify`, the ids of the airspaces                                                                |
| `aixm45.py`       | a data set in AIXM 4.5                                                                                                                      |
| `aixm.py`         | a data set in AIXM 5.1: sorts its features for thrust, without converting them                                                              |

An eAIP whose history page links each edition as
`<date>[-AIRAC]/html/index-<language>.html` is a `Site` (see
`countries/apac/thailand.py`, `malaysia.py`): the country, the history
page, the base URL, the menu, the language, the sections of the airspaces
read and, if needed, a reader of their rows. The module has three
functions, `editions()`, `in_effect(when)` and `routes(edition)`. Another
layout lists its editions itself and calls `eaip.routes_of_menu`
(`kazakhstan.py`, `singapore.py`). The European states are in one module,
`europe/eaips.py`: a function listing the editions, and an entry in `STATES`.
`mid/eaips.py` does the same, with its own reader of airspaces.

An AIP in PDF has a function `edition()` calling `pdfsource.edition` with
the URLs of the pages of ENR 3, the index, and a reader of the text of each
page of airspaces (`uzbekistan.py`, `turkmenistan.py`). The European states
in PDF are in `europe/pdfs.py`, with an entry in `STATES`, as for the eAIP.
A data set in AIXM 5.1 is an entry in `DATASETS` of `europe/opendata.py`.

Other sources build an `Edition` of `src/aiploader/dataset.py` themselves
(`europe/france.py`, `apac/japan/swim.py`, `apac/china/edition.py`):

- `Edition(country, effective, airac, edition, sources, extraction)`, the
  effective date as `YYYY-MM-DD`, the sources with their SHA-256 (`sha256`);
- `point(ident, kind, latitude, longitude, **attributes)` adds a point once
  and returns its key, used in the routes and procedures (written as the
  `id` of the point);
- the lists `airports`, `routes`, `procedures` and `airspaces`, as in
  [format.md](format.md); `chains` puts the segments of a route end to end;
- `write(root)` writes `<root>/<region>/<country>/<effective>.tar.zst`.

What is not understood is left out and reported, never guessed: the
readers of airspaces return the airspaces and the problems found.

## Wire the command

A country out of the area of EUROCONTROL is added to its region in `REGIONS`
(`src/aiploader/dataset.py`), which gives the folder of its archives; any
other is written to `eurocontrol/`.

In `src/aiploader/cli.py`:

- an eAIP module goes in `EAIP`, which gives the commands
  `aiploader <country> editions` and `aiploader <country> routes [--date
YYYY-MM-DD] [--all]`;
- the entries of `STATES` and `DATASETS` have their commands without any
  change in `cli.py`;
- a PDF module goes in `PDF`, which gives `aiploader <country> routes`;
- a source downloaded by hand has its own subcommands, `editions` and
  `build [--date YYYY-MM-DD]`, and a function `build_<country>`, its files
  under `$AIRAC_DATA` (`$AIRAC_DATA/aiploader/<region>/<country>/...`, or
  `$AIRAC_DATA/<source>/` for a data set used by other tools, as
  `sia_france`).

Update the docstring of the module, which lists the commands.

## Document it

- a page `docs/<country>.md`: the source, how to get it, what is read, what
  is left out and why, the counts of an edition (as
  [thailand.md](thailand.md) or [uzbekistan.md](uzbekistan.md));
- its entry under Countries in the `nav` of `mkdocs.yml`;
- a row in the table of the readme, in [sources.md](sources.md), and in the
  content table of [format.md](format.md).

## Test it

Tests go in `tests/test_<country>.py`, on small hand-written samples: a
table of a page in a string (as in `tests/test_eaip.py`), the text of
`pdftotext`, or a file in `tests/data/`. They run without network. Never
add to the repository the files of a source whose terms forbid
redistributing them (China, Japan): write samples with invented names and
coordinates in the same layout (`tests/test_china.py`).

```sh
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
.venv/bin/pytest -q
```

Then build an edition, look at its tables (`aiploader.dataset.read`), and
check that thrust reads it: with traffic, the source `aiploader_<country>`
(see [thrust-traffic.md](thrust-traffic.md)) gives its points, routes and
airspaces.
