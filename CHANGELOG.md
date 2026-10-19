# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and versions follow
[Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-10-19

### Added

- Altimetry module (`src/isa_aero/altimetry.py`): pressure altitude and
  density altitude from measured static pressure and temperature, found
  by bisection as exact inverses of the ISA column; QNH/QFE reduction
  for any field elevation via the standard barometric formula;
  altimeter indicated altitude for a given QNH setting; flight-level
  lookup; ISA temperature deviation; feet, hPa, and inHg unit converters.
- Inversions extend the troposphere lapse rate below sea level to
  -2000 m (documented extrapolation) so high-pressure days and
  below-sea-level fields give answers instead of errors.
- CLI `altimetry` subcommand: full pressure/density altitude report
  from a QNH (`--qnh-hpa`) or a measured station pressure
  (`--pressure-hpa`), with OAT (`--temp-c`, ISA assumed if omitted)
  and field elevation (`--field-elev-ft`).
- Test suite 18 -> 42 (`tests/test_altimetry.py`, 24 new): inversion
  round-trips at nine altitudes, published-table inversion (22632 Pa to
  11 km), QNH/QFE round-trips and the 1000 m sanity value, the
  27-30 ft per hPa altimeter-setting rule, the hot-day density altitude
  rule-of-thumb band, CLI paths and error handling.
- Worked example `examples/altimetry_example.py`: hot-and-high takeoff
  (1500 m field, 35 C, QNH 1008 hPa) where density altitude sits about
  3480 ft above the altimeter reading.

## [1.0.0] - 2026-10-01

First stable release.

### Added

- Layered ISA atmosphere model from sea level to 51 km covering all five
  standard layers: troposphere, isothermal lower stratosphere, two warming
  stratosphere layers, and the stratopause layer.
- Full state lookup (`state`) returning temperature, pressure, density,
  speed of sound, and dynamic viscosity (Sutherland's formula) at any
  geopotential altitude.
- Geopotential and geometric altitude conversion helpers.
- Aerodynamics helpers: dynamic pressure, Reynolds number, Mach number,
  lift and drag forces from Cl / Cd, and stall speed.
- Airspeed conversions: TAS to EAS by the incompressible density
  correction, and TAS to CAS (and back) through the pitot impact pressure,
  with compressibility accounted for and a clear error above Mach 1.
- Command-line interface with `at` and `convert` subcommands.
- Test suite of 18 tests checked against the published ISA table values at
  sea level, 11 km, and 20 km, plus GitHub Actions CI on Python 3.12.
- Example: ISA flight-level table with a worked light-aircraft stall and
  cruise calculation.
