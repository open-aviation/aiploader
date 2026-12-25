# Kazakhstan

aiploader reads the ATS routes, navaids, points and airspaces of the eAIP of
Kazakhstan (see [eaip.md](eaip.md)).

## Airspaces

The most regular text of the eAIP read: a row per airspace, its name
(`ALMATY TMA 1`, `UAAA FIR`), its lateral limits as coordinates separated by
`-`, circles (`A circle radius 35 NM centered on 435220N 0510352E`) and
borders (`along border KAZAKHSTAN_RUSSIA`), then `upper / lower` and `Class
of airspace`. The CTA and UTA `Within the lateral limits of UAxx FIR` take
the lateral limits of that FIR.

- ENR 2.1: FIR, CTA/UTA, sectors, TMA, CTR. 29 of the 68 volumes are
  `approximate`: the FIR and the sectors and TMA along the state borders,
  which are published by name only (straight lines between their ends).
- ENR 5.1: 253 prohibited, restricted and danger areas, none approximate.

Nothing is skipped (edition of 26 November 2026): 312 airspaces, 321
volumes. ALMATY TMA 1: `FL 240` /
`8000ft AMSL`, class C, as published; UAP1: a circle of 2 km.

The navaids of ENR 4.1 have their magnetic declination (`AKTAUDVOR/DME
(8E/2021)`: `declination` 8, 27 navaids), see [format.md](format.md). No
airspace of ENR 2.1 or 5.1 is drawn from a radial.
