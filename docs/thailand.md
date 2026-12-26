# Thailand

aiploader reads the ATS routes, navaids, points and some airspaces of the
eAIP of Thailand (see [eaip.md](eaip.md)).

## Airspaces

- ENR 5.1: the prohibited, restricted and danger areas (`VTP…`, `VTR…`,
  `VTD…`).
- ENR 2.1: the CTR, TMA and ATZ only. A row may hold a CTR and its TMA
  (`BURI RAM CONTROLLED AIRSPACES`, `A. BURI RAM CONTROL ZONE`, `B. BURI
  RAM TERMINAL CONTROL AREA`): they are split. The arcs are often centred
  on a navaid named by its identifier (`20 NM arc from BRM DVOR/DME`),
  taken from the navaids of the edition.

Not read:

- the FIR and the sectors of Bangkok ACC: the FIR follows the national
  borders, published without coordinates, and the sectors follow `the
  Bangkok/Yangon FIR boundary`, so that no polygon of the FIR is there to
  follow (see [dme.md](dme.md)); the rows of ENR 2.1 mix them with text
  (sector organization, width of airways);
- the sectors of the Bangkok TMA (`BKK R035/51.3D thence clockwise by the
  arc of a circle of 50 NM`): fixes on radials of BKK, whose declination is
  not published (the column `VOR/VAR` of ENR 4.1 is empty), and areas
  `excluding` others;
- what the reader does not understand, reported: arcs without centre
  (`along 20 NM arc radius on VTSM ARP`), semicircles,
  limits written elsewhere (CTR TAKHLI, TMA PHRAE…), and polygons whose
  points, joined in the published order, cross each other (TMA CHUMPHON,
  HAT YAI, MAE SOT, NAKHON SI THAMMARAT, SURAT THANI, TRAT: their arcs are
  published in the wrong direction or order).

An arc without direction (`then along the arc of 30 NM radius centred on
HHN DVOR/DME`, VTD20 HUA HIN; VTD77 KHON KAEN / ROI-ET) is the shorter one,
of less than 180°; an arc `clockwise along 25 NM from HHN DVOR/DME` (TMA
HUA HIN, CTR BETONG) is centred on the navaid.

In ENR 5.1, the parts of an area (`Area 2` after `VTD59 SURAT THANI`) are
volumes of that area; the training areas `VTTRA…` have the type `TRA`.

Edition of 26 November 2026: 115 airspaces, 118 volumes, 14 approximate
(12 %) (100 and 114 before the arcs of DME without direction and
`clockwise along 25 NM from HHN DVOR/DME` were read); edition of 24
December 2026: 116 airspaces, 119 volumes. CTR BANGKOK: `SFC`–`11000ft AMSL`, class C; TMA BANGKOK `3000ft AMSL`–
`FL 160`; VTR1 `SFC`–`3000ft AMSL`.
