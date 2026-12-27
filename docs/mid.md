# Middle East states

aiploader reads the ATS routes, navaids, points and airspaces of the eAIP of
Bahrain, Oman and the United Arab Emirates (see [eaip.md](eaip.md)). Their sites need no account.
The region has no organisation equivalent to EUROCONTROL. The archives are
grouped under `mid`, the Middle East region of ICAO: `mid/bahrain/`,
`mid/oman/` and `mid/emirates/`. The [office of ICAO in
Cairo](https://www.icao.int/middle-east-regional-office) is accredited to 15
states: Bahrain, Egypt, Iran, Iraq, Jordan, Kuwait, Lebanon, Libya, Oman,
Qatar, Saudi Arabia, Sudan, Syria, the United Arab Emirates and Yemen.

| Country | Command | Editions listed |
| --- | --- | --- |
| [Bahrain](https://aim.mtt.gov.bh/eaip) | `bahrain` | in effect, previous |
| [Oman](https://aim.caa.gov.om/eAIP_Oman/history-en-GB.html) | `oman` | 12, since May 2024 |
| [United Arab Emirates](https://www.gcaa.gov.ae/en/ais/AIPHtmlFiles/AIP/Current/UAE_AIP.html) | `emirates` | in effect, next |

- Oman: the index of an edition names the folder of its pages, which may be
  the one of another amendment of the same day.
- United Arab Emirates: a package only has the pages it changes, the menu
  links the others in the packages before. The packages without an amendment
  (supplements only) are not listed.

## Terms of use

- United Arab Emirates (GEN 0.1.5): the information may be extracted and used
  for aviation related activities; the AIP may not be reproduced in its
  original format. The permission does not include the right to use "software
  robots, spiders, crawlers, or similar data gathering and extraction tools".
  Read these terms, and ask the GCAA if needed, before running the command.
- Bahrain (GEN 0.1.5): the copyright policy is "to be developed".
- Oman: nothing about it in GEN 0.1 nor GEN 3.1.

## Content

Editions of 26 November 2026:

| Country | points | routes | airspaces | volumes | approximate |
| --- | --- | --- | --- | --- | --- |
| Bahrain | 115 | 30 | 14 | 15 | 0 |
| Oman | 272 | 71 | 93 | 108 | 1 |
| United Arab Emirates | 746 | 56 | 78 | 112 | 4 |

The points of ENR 4.4 include the waypoints of the procedures (`AA408`,
`MS407`). The VFR reporting points of Bahrain (`N1`, `E`) are not read. The
procedures (AD 2) are not read.

## Airspaces

The tables have a cell with the name, the lateral limits, the vertical limits
and the class:

- the layers of an airspace are its volumes, each with its class (`FL 155 /
  1,500 FT AMSL`, class C, then `1,500 FT AMSL / GND`, class G);
- the limits of a part of an airspace (`for that part which lies within …`)
  and what it excludes (`excluding Muscat TMA`) are in the remarks: the polygon
  is the whole airspace;
- Oman writes the hemisphere first (`N233528.04 E0581536.48`);
- the parts B to L of the TMA of Muscat are drawn between two distances and two
  radials of the VOR/DME `MCT`, with the declination of ENR 4.1 (see
  [dme.md](dme.md));
- the vertical limits of the sectors of Bahrain are in the remarks (`(Above
  FL295 to FL345)`).

The FIR of Muscat, and the FIR and UIR of the Emirates, are `approximate`: they
follow borders published by name only.

### What is left out

The command prints it. On the editions above:

- Bahrain, 3: the FIR, whose text follows territorial waters and adds a second
  shape; the UIR, defined from the FIR; `OTR52`, without coordinates.
- Oman, 10: the `GIZRA BOX`, without a type; `OO R 6`, along a road; `OO R 9`,
  `OO R 11`, `OO R 15`, `OO D 17` and `OO D 30`, arcs of a circle between two
  true bearings; `OO R 97`, `OO D 57` and `OO D 93`, arcs written in another
  way.
- United Arab Emirates, 1: `OMR 79`, an arc around the tip of an island.

## Checks

- ENR 4.4 gives the routes of each point. The 940 pairs of a five-letter point
  and a route read in ENR 3 are all in ENR 4.4. The other way, ENR 4.4 of Oman
  names two routes which are not in ENR 3, `L700` and `N570`.
- 723 points and navaids are also in the AIRAC data set of EUROCONTROL (cycle
  2613), all within 0.1 NM.
- The routes of that data set are not complete in the region: 62 of the 157
  routes are not there under the same designator. For the others, 314 of the
  463 segments between consecutive points are consecutive there too. The
  other segments were not checked one by one.
- The airspaces were not compared with another source.

## Other states

Looked at in December 2026, not read by aiploader:

| State | Found |
| --- | --- |
| Iran | PDF by section, open ([ais.airport.ir](https://ais.airport.ir/146)) |
| Iraq | the site blocks automated access |
| Kuwait | the whole AIP in PDF, open ([dgca.gov.kw](https://www.dgca.gov.kw/AIP?menuid=16)) |
| Qatar | an account is needed |
| Jordan | the site did not answer |
| Saudi Arabia, and Israel (not in the MID region) | not determined |
