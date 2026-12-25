# Turkmenistan

aiploader reads the ATS routes and airspaces of the AIP of Turkmenistan, in
PDF (see [pdf.md](pdf.md)).

## Airspaces

`aiptkm/enr/enr2/enr2-1.pdf` (FIR, TMA) and `aiptkm/enr/enr5/enr5-1.pdf`
(P, R, D areas), read by `aiploader.formats.pdfairspaces`: the text in
Russian and English, the lateral limits on the left, the upper limit above
the lower one on the right.

- ENR 2.1: 3 FIR and 7 TMA. 5 are `approximate` (along the state borders,
  published by name). The FIR TURKMENABAT is not read: its points, joined
  by straight lines instead of the border, cross each other.
- ENR 5.1: 19 areas. The danger areas UTD204 to UTD207 are ellipses
  (`Ellipse. Centre coordinates … Dimensions of axes 60x40 KM. Azimuth of
  major axis 197°`), not represented in the format: skipped.

Edition of 27 November 2025: 29 airspaces (17 % approximate). UTP1: a
circle of 2 km, `SFC`–`3300ft AMSL`, as published.
