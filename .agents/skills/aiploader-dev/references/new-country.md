# Adding a country: checklist

The full description is `docs/adding-a-country.md` (where the code goes,
the readers of `src/aiploader/formats/`, the `Edition` of
`src/aiploader/dataset.py`, the commands of `src/aiploader/cli.py`). This
is the order of work.

## 1. The source

- Find the AIP: the site of the civil aviation authority or of the air
  navigation service provider. Note the URL of the index of the editions.
- Check the terms of use and whether an account is needed. A source for
  registered users is downloaded by hand by the owner: do not create
  accounts or log in.
- Identify the format. eAIP in the EUROCONTROL format: `history-en-GB.html`
  or an index, `html/eAIP/<prefix>-menu-en-GB.html`, pages
  `<prefix>-ENR-3.1-en-GB.html`, rows `Table-row-type-1/2/3`. PDF: check
  that `pdftotext -layout` gives text (no text layer: not supported).
- List the editions online (in effect, next, history) and their effective
  dates.

## 2. Inspect the pages

Download into a scratch folder (never into the repository):

- ENR 3 (routes): a route row, a point row with coordinates, how navaids
  are named (`BUSAN VORTAC (PSN)`), FIR boundary marks, deleted rows
  (`AmdtDeleted`), hidden parameters (`sdParams`);
- ENR 4.1 and 4.4 (navaids, points), with the magnetic declination when
  published;
- ENR 2.1 and 5.1 (airspaces): how the lateral limits are written
  (coordinates, arcs with or without direction and centre, circles,
  borders, DME distances), the vertical limits and their units;
- AD 2 if procedures or aerodromes are wanted (coding tables, AD 2.17).

## 3. Start from the closest country

| Source                                                             | Start from                                                              |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| eAIP, history page linking `<date>[-AIRAC]/html/index-<lang>.html` | `countries/apac/thailand.py`, `malaysia.py` (`eaip.Site`)               |
| eAIP listing its editions otherwise                                | `countries/apac/korea.py`, `singapore.py`, `countries/eur/kazakhstan.py`; `countries/mid/eaips.py` |
| PDF with a text layer                                              | `countries/eur/uzbekistan.py`, `turkmenistan.py` (`pdfsource.edition`) |
| PDF with tables whose columns are not aligned in the text | `countries/europe/pdfs.py` (`formats/pdftables.py`) |
| AIXM 5.1 open to everyone | `countries/europe/opendata.py` (`formats/aixm.py`) |
| AIXM 4.5                                                           | `countries/europe/france.py` (`formats/aixm45.py`)                      |
| files downloaded by hand                                           | `countries/apac/japan/`, `countries/apac/china/`                        |

Wire it in `src/aiploader/cli.py` (`EAIP`, `PDF`, or its own subcommands
`editions` and `build`), and update the docstring of the module. Out of the
area of EUROCONTROL, add the country to `REGIONS` in `src/aiploader/dataset.py`.

## 4. Tests on samples

- `tests/test_<country>.py`, on hand-written samples: a few HTML rows in a
  string (`tests/test_eaip.py`), a few lines of `pdftotext -layout`, or a
  small file in `tests/data/`. For sources that may not be redistributed,
  invent names and coordinates in the same layout (`tests/test_china.py`).
- Cover each layout of the source that the reader handles, and one case
  left out on purpose (the reader must report it, not guess it).
- No network in tests.

```sh
.venv/bin/ruff check src tests
.venv/bin/ruff format --check src tests
.venv/bin/pytest -q
```

## 5. Build and check

- Build an edition into `$AIRAC_DATA/aiploader/<region>/<country>/`, read it back
  with `aiploader.dataset.read`, check counts and a few entries against the
  AIP (a route and its points, an airspace and its limits).
- Check that thrust reads it (traffic: `airspaces.source("aiploader_<country>")`,
  the navaids, the airways).

## 6. Document

- `docs/<country>.md`: source, access, what is read, what is left out and
  why, counts of an edition;
- the entry under Countries in the `nav` of `mkdocs.yml`;
- a row in the table of `readme.md`, in `docs/sources.md`, and in the
  content table of `docs/format.md`;
- `./tools/index.sh`, then `zensical build -f mkdocs.yml` without warnings.
