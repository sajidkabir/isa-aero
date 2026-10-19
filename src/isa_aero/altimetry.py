"""Altimetry: pressure altitude, density altitude, QNH/QFE, flight levels.

An altimeter is a barometer with an altitude scale. Set to the standard
sea-level pressure 1013.25 hPa it reads pressure altitude: the altitude
in the ISA column whose pressure equals the measured static pressure.
Set to the local QNH it reads height above sea level (as long as the
real atmosphere matches the assumed column). Density altitude is the
altitude in the ISA column whose density equals the measured air
density, and it is the altitude the aircraft actually feels: engine,
propeller, and wing performance all follow density altitude, not the
altimeter reading.

Model assumptions, stated plainly:

- The ISA temperature column from :mod:`isa_aero.atmosphere` is used as
  given. QNH reduction scales the whole column so that sea-level
  pressure equals the reported QNH; this is the standard barometric
  reduction formula.
- Inversions (pressure altitude, density altitude) are found by
  bisection on the ISA column, so they are exact inverses of the
  forward model to well under a millimetre.
- Below sea level the troposphere lapse rate is extended down to
  -2000 m. Those values are an extrapolation, not tabulated ISA, and
  they exist so that high-pressure days and below-sea-level fields
  still give answers instead of errors.
- Altitudes are geopotential metres. The aviation unit helpers (feet,
  hPa, inHg) exist because altimetry is done in those units on every
  flight deck; the SI core stays untouched.
"""

from __future__ import annotations

import math

from . import atmosphere

# Lowest altitude the inversions extend to (troposphere extrapolation).
_MIN_EXTENDED_M = -2000.0

# ISA troposphere lapse rate, reused for the below-sea-level extension.
_TROP_LAPSE_K_PER_M = -0.0065

# Aviation unit: one inch of mercury in pascals (at 0 C).
_INHG_PA = 3386.389


def _temperature_extended(altitude_m: float) -> float:
    """ISA temperature, extended below sea level to -2000 m."""
    if altitude_m >= 0.0:
        return atmosphere.temperature(altitude_m)
    if altitude_m < _MIN_EXTENDED_M:
        raise ValueError(
            f"altitude {altitude_m} m is below the extended model range "
            f"({_MIN_EXTENDED_M:.0f} to {atmosphere.MAX_ALTITUDE_M:.0f} m)"
        )
    return atmosphere.T0_K + _TROP_LAPSE_K_PER_M * altitude_m


def _pressure_extended(altitude_m: float) -> float:
    """ISA pressure, extended below sea level to -2000 m."""
    if altitude_m >= 0.0:
        return atmosphere.pressure(altitude_m)
    t = _temperature_extended(altitude_m)  # raises below -2000 m
    return atmosphere.P0_PA * (t / atmosphere.T0_K) ** (
        -atmosphere.G0_M_S2 / (_TROP_LAPSE_K_PER_M * atmosphere.R_SPECIFIC)
    )


def _density_extended(altitude_m: float) -> float:
    """ISA density, extended below sea level to -2000 m."""
    return _pressure_extended(altitude_m) / (
        atmosphere.R_SPECIFIC * _temperature_extended(altitude_m)
    )


def _invert_decreasing(func, target: float, lo: float, hi: float) -> float:
    """Bisection inverse of a strictly decreasing function on [lo, hi]."""
    f_lo, f_hi = func(lo), func(hi)
    if not f_hi <= target <= f_lo:
        raise ValueError(
            f"value {target} is outside the invertible range "
            f"[{f_hi:.6g}, {f_lo:.6g}] for altitudes [{lo:.0f}, {hi:.0f}] m"
        )
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if func(mid) > target:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-9:
            break
    return 0.5 * (lo + hi)


def pressure_altitude(static_pressure_pa: float) -> float:
    """Pressure altitude in metres: the ISA altitude with this pressure.

    This is what an altimeter set to 1013.25 hPa reads. Pressures above
    sea-level standard give negative altitudes (high-pressure days use
    the documented below-sea-level extension).
    """
    return _invert_decreasing(
        _pressure_extended, static_pressure_pa,
        _MIN_EXTENDED_M, atmosphere.MAX_ALTITUDE_M,
    )


def density_altitude(static_pressure_pa: float, temperature_k: float) -> float:
    """Density altitude in metres: the ISA altitude with this air density.

    Air density comes from the ideal gas law, rho = p / (R T). This is
    the altitude that sets engine, propeller, and wing performance: on a
    hot day it can sit thousands of feet above what the altimeter reads.
    """
    if temperature_k <= 0.0:
        raise ValueError(f"temperature must be positive, got {temperature_k} K")
    rho = static_pressure_pa / (atmosphere.R_SPECIFIC * temperature_k)
    return _invert_decreasing(
        _density_extended, rho,
        _MIN_EXTENDED_M, atmosphere.MAX_ALTITUDE_M,
    )


def qnh(station_pressure_pa: float, field_elevation_m: float) -> float:
    """QNH in pascals: station pressure reduced to mean sea level.

    The reduction scales the ISA column so the station sits at the
    field elevation, which is the standard barometric reduction:
    QNH = QFE * (P0 / p_isa(elevation)). This is the altimeter setting
    airports report.
    """
    return station_pressure_pa * (
        atmosphere.P0_PA / _pressure_extended(field_elevation_m)
    )


def qfe(qnh_pa: float, field_elevation_m: float) -> float:
    """QFE in pascals: the station pressure at the field elevation.

    The exact inverse of :func:`qnh`. An altimeter set to QFE reads zero
    on the airfield.
    """
    return qnh_pa * (_pressure_extended(field_elevation_m) / atmosphere.P0_PA)


def indicated_altitude(pressure_altitude_m: float, qnh_pa: float) -> float:
    """Altimeter reading in metres with the altimeter set to ``qnh_pa``.

    ``pressure_altitude_m`` is what the same altimeter reads with
    1013.25 hPa set (equivalently, the pressure altitude of the ambient
    air). With QNH set, the instrument shows the altitude in the
    QNH-scaled ISA column at that pressure, so a lower-than-standard
    QNH reads lower: from high to low, look out below.
    """
    p = _pressure_extended(pressure_altitude_m) * (atmosphere.P0_PA / qnh_pa)
    return _invert_decreasing(
        _pressure_extended, p,
        _MIN_EXTENDED_M, atmosphere.MAX_ALTITUDE_M,
    )


def flight_level(pressure_altitude_m: float) -> int:
    """Flight level number for a pressure altitude: FL = PA_ft / 100.

    Rounds half up, so 34,950 ft is FL350. Only meaningful at or above
    sea level; negative pressure altitudes return negative numbers,
    which are not valid flight levels.
    """
    return int(math.floor(meters_to_feet(pressure_altitude_m) / 100.0 + 0.5))


def isa_temperature_deviation(
    temperature_k: float, pressure_altitude_m: float
) -> float:
    """OAT minus the ISA temperature at the pressure altitude, in kelvin.

    Positive means hotter than standard, which pushes density altitude
    above pressure altitude by roughly 120 ft per degree near sea level.
    """
    return temperature_k - _temperature_extended(pressure_altitude_m)


def meters_to_feet(altitude_m: float) -> float:
    """Metres to feet (1 ft = 0.3048 m exactly)."""
    return altitude_m / 0.3048


def feet_to_meters(altitude_ft: float) -> float:
    """Feet to metres (1 ft = 0.3048 m exactly)."""
    return altitude_ft * 0.3048


def pa_to_hpa(pressure_pa: float) -> float:
    """Pascals to hectopascals (1 hPa = 100 Pa)."""
    return pressure_pa / 100.0


def hpa_to_pa(pressure_hpa: float) -> float:
    """Hectopascals to pascals (1 hPa = 100 Pa)."""
    return pressure_hpa * 100.0


def pa_to_inhg(pressure_pa: float) -> float:
    """Pascals to inches of mercury."""
    return pressure_pa / _INHG_PA


def inhg_to_pa(pressure_inhg: float) -> float:
    """Inches of mercury to pascals."""
    return pressure_inhg * _INHG_PA


__all__ = [
    "density_altitude",
    "feet_to_meters",
    "flight_level",
    "hpa_to_pa",
    "indicated_altitude",
    "inhg_to_pa",
    "isa_temperature_deviation",
    "meters_to_feet",
    "pa_to_hpa",
    "pa_to_inhg",
    "pressure_altitude",
    "qfe",
    "qnh",
]
