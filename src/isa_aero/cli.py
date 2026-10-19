"""Command-line interface for isa-aero.

Usage:
    isa-aero at --altitude 11000
    isa-aero convert --tas 250 --altitude 11000
    isa-aero altimetry --qnh-hpa 1002 --temp-c 33 --field-elev-ft 150
"""

from __future__ import annotations

import argparse
import sys

from . import aero, altimetry, atmosphere


def _cmd_at(args: argparse.Namespace) -> int:
    s = atmosphere.state(args.altitude)
    print(f"ISA state at {args.altitude:.0f} m (geopotential)")
    print(f"  Temperature:     {s.temperature_k:.2f} K ({s.temperature_c:.2f} C)")
    print(f"  Pressure:        {s.pressure_pa:.1f} Pa")
    print(f"  Density:         {s.density_kg_m3:.4f} kg/m3")
    print(f"  Speed of sound:  {s.speed_of_sound_m_s:.2f} m/s")
    print(f"  Viscosity:       {s.dynamic_viscosity_pa_s:.4e} Pa s")
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    tas = args.tas
    a = atmosphere.speed_of_sound(args.altitude)
    eas = aero.tas_to_eas(tas, args.altitude)
    cas = aero.tas_to_cas(tas, args.altitude)
    print(f"Airspeed conversion at {args.altitude:.0f} m (ISA)")
    print(f"  TAS:             {tas:.2f} m/s (Mach {aero.mach_number(tas, a):.3f})")
    print(f"  EAS:             {eas:.2f} m/s")
    print(f"  CAS:             {cas:.2f} m/s")
    return 0


def _cmd_altimetry(args: argparse.Namespace) -> int:
    try:
        elev_m = altimetry.feet_to_meters(args.field_elev_ft)
        if args.pressure_hpa is not None:
            station_pa = altimetry.hpa_to_pa(args.pressure_hpa)
            qnh_pa = altimetry.qnh(station_pa, elev_m)
        else:
            qnh_pa = altimetry.hpa_to_pa(args.qnh_hpa)
            station_pa = altimetry.qfe(qnh_pa, elev_m)
        pa_m = altimetry.pressure_altitude(station_pa)
        if args.temp_c is not None:
            oat_k = args.temp_c + 273.15
            temp_note = ""
        else:
            oat_k = atmosphere.temperature(max(pa_m, 0.0))
            temp_note = " (ISA assumed)"
        da_m = altimetry.density_altitude(station_pa, oat_k)
        dev_k = altimetry.isa_temperature_deviation(oat_k, pa_m)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    pa_ft = altimetry.meters_to_feet(pa_m)
    da_ft = altimetry.meters_to_feet(da_m)
    print("Altimetry report (ISA column, QNH-scaled)")
    print(f"  Field elevation:      {args.field_elev_ft:.0f} ft "
          f"({elev_m:.0f} m)")
    print(f"  QNH:                  {altimetry.pa_to_hpa(qnh_pa):.1f} hPa "
          f"({altimetry.pa_to_inhg(qnh_pa):.2f} inHg)")
    print(f"  QFE (station press.): {altimetry.pa_to_hpa(station_pa):.1f} hPa")
    print(f"  Pressure altitude:    {pa_ft:.0f} ft ({pa_m:.0f} m)")
    print(f"  OAT:                  {oat_k - 273.15:.1f} C{temp_note}"
          f" (ISA deviation {dev_k:+.1f} C)")
    print(f"  Density altitude:     {da_ft:.0f} ft ({da_m:.0f} m)")
    if pa_m >= 0.0:
        print(f"  Nearest flight level: FL{altimetry.flight_level(pa_m)}")
    else:
        print("  Nearest flight level: n/a (pressure altitude below sea level)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="isa-aero",
        description="ISA atmosphere and aerodynamics utilities.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_at = sub.add_parser("at", help="print the full ISA state at an altitude")
    p_at.add_argument(
        "--altitude", type=float, default=0.0,
        help="geopotential altitude in metres (default 0)",
    )
    p_at.set_defaults(func=_cmd_at)

    p_conv = sub.add_parser(
        "convert", help="convert a true airspeed to EAS and CAS at an altitude"
    )
    p_conv.add_argument(
        "--tas", type=float, default=100.0,
        help="true airspeed in m/s (default 100)",
    )
    p_conv.add_argument(
        "--altitude", type=float, default=0.0,
        help="geopotential altitude in metres (default 0)",
    )
    p_conv.set_defaults(func=_cmd_convert)

    p_alt = sub.add_parser(
        "altimetry",
        help="pressure/density altitude, QNH/QFE, and flight level report",
    )
    src = p_alt.add_mutually_exclusive_group()
    src.add_argument(
        "--qnh-hpa", type=float, default=1013.25,
        help="altimeter setting in hPa, as reported (default 1013.25)",
    )
    src.add_argument(
        "--pressure-hpa", type=float, default=None,
        help="measured station pressure in hPa (alternative to --qnh-hpa)",
    )
    p_alt.add_argument(
        "--temp-c", type=float, default=None,
        help="outside air temperature in C "
             "(default: ISA temperature at the pressure altitude)",
    )
    p_alt.add_argument(
        "--field-elev-ft", type=float, default=0.0,
        help="field elevation in feet (default 0)",
    )
    p_alt.set_defaults(func=_cmd_altimetry)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
