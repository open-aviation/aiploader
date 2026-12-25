# Korea

aiploader reads the ATS routes, navaids, points and airspaces of the eAIP of
Korea (see [eaip.md](eaip.md)).

## Airspaces

ENR 2.1 (FIR, TMA, CTR, ATZ…) and ENR 5.1 (P, R, D areas) are read by
`aiploader.formats.eaip.airspaces`. The parts of a TMA (`T 01`, `T 02`…)
are volumes of one airspace (`TMA SEOUL`). The designators are kept as
published (`RK P73`, `RK R35`). In ENR 5.1, limits in feet are written
without unit in a column `Upper limit/Lower limit (ft)` (`2 500/GND`).

Not read (edition of 23 December 2026), and reported:

- TMA T07, T09, T15, T16: `50 NM Arc South of Gimpo Airport` (an arc
  without centre coordinates nor ends);
- S1, the protected area of the instrument procedures of Incheon (no
  type of airspace);
- P73 (two circles), P518 (relative to the Military Demarcation Line), R14
  (`By NOTAM`).

155 airspaces, 192 volumes.

6 of the 192 volumes are `approximate` (along the FIR boundary or the coast).
TMA SEOUL T 01: class B, D, E, `1000ft ASFC`–`FL 185`, as published; CTR
OSAN: a circle of 5 NM, `SFC`–`2200ft ASFC`.

The navaids of ENR 4.1 have their magnetic declination (`ANYANG VORTAC(8° W)`:
`declination` -8, 11 navaids), see [format.md](format.md). No airspace of
ENR 2.1 or 5.1 is drawn from a radial.
