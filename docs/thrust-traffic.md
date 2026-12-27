# Use with thrust and traffic

The archives of aiploader are made to be read by
[thrust](https://github.com/xoolive/thrust) and
[traffic](https://github.com/xoolive/traffic). They do not need aiploader
to be installed.

## thrust

thrust is written in Rust, with Python bindings and a WebAssembly build. It
reads the AIRAC data of several providers (the AIXM data sets of EUROCONTROL
and China, the FAA data, the export of the SIA) and the archives of
aiploader. No AIXM file is involved for the latter: the JSON tables of
[format.md](format.md) are read as they are.

thrust is given the folder of the archives, by convention
`$AIRAC_DATA/aiploader/`, next to the folders of the other providers
(`$AIRAC_DATA/<source>/`: `faa_nasr/`, `eurocontrol_aixm/`, `eaipchina/`,
`sia_france/`…). At a given date, it uses for each country and table the
latest edition effective at or before that date, else the earliest one
(as `aiploader.dataset.at`, see [format.md](format.md#reading-a-folder)).

The first level of folders is the region (`apac/`, `eur/`,
`eurocontrol/`, `mid/`): thrust and traffic ignore its name, and read a country right under the root too. This
needs a version of thrust after 0.4.0, which only finds a country right under
the root, and a version of traffic after 2.6.4, which does not read these
archives.

The open AIXM data sets of [europe.md](europe.md#open-data-sets-in-aixm) are
folders of the same form as the data set of EUROCONTROL:
`$AIRAC_DATA/open_aixm/<country>/AIRAC_<cycle>/`.

## traffic

traffic resolves names (points, navaids, airways, airspaces, procedures)
with thrust. The archives of aiploader are declared in the configuration
file of traffic (`traffic.conf`), in the section `[airac.aiploader]`, whose
`root` is the folder `$AIRAC_DATA/aiploader`:

```ini
[airac.aiploader]
root = ~/Documents/data/airac/aiploader/  # <region>/<country>/<date>.tar.zst
```

An open AIXM data set takes the place of the data set of EUROCONTROL, under
the same name `eurocontrol_aixm`: one at a time.

```ini
[airac.eurocontrol.aixm]
root = ~/Documents/data/airac/open_aixm/germany/  # AIRAC_<cycle>/
```

Each country of aiploader is a source of its own, named `aiploader_<country>`:
`aiploader_china`, `aiploader_japan`, `aiploader_korea`…, with the edition
in effect at the date asked for. The tables of the archives are then
available with the other data sets:

```python
from traffic.data import airspaces, resolver

# a SID of Tianjin Binhai, from the eAIP of China
procedure = resolver.resolve(sid="BOTPU3T", airport="ZBTJ", runway="34L").procedure

# the airspaces of one country
airspaces.source("aiploader_china")
```

The navaids, fixes and airways of the archives are found the same way, and
the routes of the flight plans (field 15) are resolved with the points,
airways and procedures of the edition in effect at the date of the flight.

A procedure has the designator published in the AIP (`designator`) and,
when the source gives it and it differs, the designator of six characters
of the navigation databases (ARINC 424, `database_designator`): `OSHIMA1A`
and `XAC1A` in Japan, `BOTPU7X` and `BOTP7X` at Beijing Capital (see
[standards.md](standards.md)). Without it, thrust derives the six
characters by the rule of ARINC 424 (`BOTPU3T` at Tianjin is `BOTP3T`),
when no other procedure of the aerodrome has the same ones. A query
matches either name; flight plans file one or the other.

See the documentation of traffic for the details:
[navigation data](https://www.xoolive.org/traffic/user-guide/navigation/#other-states-aiploader)
and [airspaces](https://www.xoolive.org/traffic/user-guide/airspace/).
