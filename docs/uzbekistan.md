# Uzbekistan

aiploader reads the ATS routes and airspaces of the AIP of Uzbekistan, in
PDF (see [pdf.md](pdf.md)).

## Airspaces

ENR 2.1 (`enr21_*.pdf`: FIR, CTA and its sectors, TMA, CTR, ATZ) and ENR
5.1 (`enr51_*.pdf`: P, R, D areas), read by `aiploader.formats.pdfairspaces`.
The coordinates are written with the hemisphere first (`N423000.0
E0635000.0`, sometimes without the `E`); limits in feet may be written
`8000'`. The designators are kept as published (`UZ(P)101`).

- ENR 2.1: 37 airspaces, 42 volumes; 23 volumes are `approximate`: the FIR
  and the CTA sectors follow the state borders, published by name only.
- ENR 5.1: the 30 areas published, none skipped.

Edition of 30 October 2025: 67 airspaces, 72 volumes (32 % approximate).
Tashkent has no CTR in ENR 2.1; the FIR TASHKENT has a second volume,
`FL 210`–`FL 510`, over the enclave along the border of Kyrgyzstan and
Tajikistan, as published.
