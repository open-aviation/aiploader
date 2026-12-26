# AIP in PDF

Some states publish their AIP as PDF files only, with a text layer, in the
layout of ICAO: in ENR 3, a column of points (name, then coordinates on the
next lines), and between two points the track, the distance and the limits
of the segment. `aiploader.formats.pdfroutes` reads them from the text of
`pdftotext -layout`:

- a point is a block of lines ending with its coordinates
  (`N412818.0 E0601154.0` in Uzbekistan, `412036.31N 0594002.58E` in
  Turkmenistan); a navaid is named by its identifier;
- two consecutive points belong to the same route when a distance (`40/22`
  in Uzbekistan, `69.8` in Turkmenistan) is printed between the middles of
  their blocks: the routes are cut where there is none;
- the designator of a route is the one printed between the end of the
  previous route and the end of the route; a designator printed in the left
  margin is removed from the name of the point next to it;
- page headers, Cyrillic letters (Turkmenistan prints some names in Cyrillic
  look-alikes) and glyphs of private use are cleaned before reading.

| Country | Site | Pages |
| --- | --- | --- |
| Uzbekistan | <https://uzaeronavigation.com/ais/> (links `FileView`, pages `enr31_*`) | ENR 3.1 |
| Turkmenistan | <http://www.caica.ru/aiptkm/validaip/> | ENR 3.1, 3.2, 3.3, 3.5 |

Only the edition online is available. Its effective date is the latest date
printed on the pages read. `aiploader uzbekistan routes` writes
`<root>/asia/uzbekistan/<date>.tar.zst`, as for the eAIP (see [eaip.md](eaip.md)).

The routes of a state end at its borders: a route published in parts by two
states (`N147`, from Uzbekistan to `BORIS`, then in Kazakhstan) is joined by
thrust where the parts share a point.

## Airspaces

ENR 2.1 and ENR 5.1 (`enr21_*`, `enr51_*` for Uzbekistan, `enr2/enr2-1.pdf`,
`enr5/enr5-1.pdf` for Turkmenistan) are read by
`aiploader.formats.pdfairspaces`: the columns of the text of the PDF, the
English lines of the lateral limits, the upper limit above the lower one.
See [uzbekistan.md](uzbekistan.md) and [turkmenistan.md](turkmenistan.md).

## Tables read by position

For Austria, Denmark, North Macedonia and Romania, the columns of the text of
`pdftotext -layout` are not aligned enough. `aiploader.formats.pdftables` uses
the position of each word (`pdftotext -tsv`):

- the columns are counted from the leftmost word of the page, as the margins
  of odd and even pages differ;
- the words of a column at the same height make a line;
- a record goes from a line recognised in the first column (a designator, a
  name) to the next one, over the pages.

`countries/europe/pdfs.py` has the widths of the columns and the layout of
each state. A PDF drawn without text (ENR 3.2 of Romania) is not read: there is
no character recognition. See [europe.md](europe.md) for the results.
