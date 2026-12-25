# Malaysia

aiploader reads the ATS routes, navaids and points of the eAIP of Malaysia
(see [eaip.md](eaip.md)), not its airspaces.

## Airspaces: not read

ENR 2.1 and ENR 5.1 publish the airspaces as free text, too varied and not
precise enough to be read without guessing (eAIP of 3 November 2026):

- the terminal areas (KUALA LUMPUR, BUTTERWORTH, KOTA KINABALU…) give their
  vertical limits per class of airspace in rows of their own (`Class of
  airspace: 3500 FT ALT - FL 245`), not per part of the area;
- the sectors of Singapore ACC over Malaysia and the holding areas (NYLON,
  HOSBA, LAMA) are defined by distances and radials of DME (`AREA 'A' (PU
  DVOR/DME - 30 DME PU)`, `13 DME VTK R-023`), or along the boundaries of
  other airspaces;
- in ENR 5.1, most arcs have no direction (`then along arc 20NM from VKB
  VOR/DME to`), or a centre without coordinates (`centred on helipad
  reference point`, `from centre of runway`), and some areas are a
  racetrack or two circles joined by lines; each value is split in
  paragraphs of its own (`2000`, `FT ALT / GND`).

With the reader of the other eAIP (`aiploader.formats.eaip.airspaces`), 6
of the 31 airspaces of ENR 2.1 and about half of the 104 of ENR 5.1 are
understood; the rest would need a reading by hand of each area. The hidden
parameters of the eAIP editor (`<span class="sdParams">TAIRSPACE_VERTEX;
GEO_LAT;…</span>`) do not help: they tag some values only (5 types of
vertices for 107 latitudes in ENR 5.1), not the structure of the areas.
