"""Altimetry worked example: hot-and-high density altitude.

A light aircraft departs a 1500 m airfield on a 35 C day with QNH
1008 hPa. The altimeter, set to QNH, reads the field elevation on the
ground, but the wing and the engine feel the density altitude, which
is what this example computes step by step.
"""

from isa_aero import altimetry

FIELD_ELEV_FT = 4921.0  # about 1500 m
QNH_HPA = 1008.0
OAT_C = 35.0

elev_m = altimetry.feet_to_meters(FIELD_ELEV_FT)
qnh_pa = altimetry.hpa_to_pa(QNH_HPA)
oat_k = OAT_C + 273.15

# Station pressure from the reported QNH, then the altitudes it implies.
station_pa = altimetry.qfe(qnh_pa, elev_m)
pa_m = altimetry.pressure_altitude(station_pa)
da_m = altimetry.density_altitude(station_pa, oat_k)
deviation = altimetry.isa_temperature_deviation(oat_k, pa_m)

print(f"Field elevation:   {FIELD_ELEV_FT:.0f} ft")
print(f"QNH:               {QNH_HPA:.1f} hPa")
print(f"Station pressure:  {altimetry.pa_to_hpa(station_pa):.1f} hPa")
print(f"Pressure altitude: {altimetry.meters_to_feet(pa_m):.0f} ft")
print(f"OAT:               {OAT_C:.0f} C ({deviation:+.1f} C vs ISA)")
print(f"Density altitude:  {altimetry.meters_to_feet(da_m):.0f} ft")
print()
print("The altimeter reads the field elevation, but the aircraft")
print("performs as if it were thousands of feet higher. That gap is")
print("why hot-and-high takeoffs catch pilots out.")
