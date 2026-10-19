"""Altimetry tests: inversions, QNH/QFE, flight levels, unit helpers.

Round-trip tests prove the inversions are exact inverses of the forward
ISA model; published-table and rule-of-thumb checks prove they agree
with the real world.
"""

import pytest

from isa_aero import altimetry, atmosphere
from isa_aero.cli import main as cli_main


def test_pressure_altitude_sea_level():
    assert altimetry.pressure_altitude(101325.0) == pytest.approx(0.0, abs=1e-6)


def test_pressure_altitude_round_trip():
    for h in (0.0, 500.0, 1524.0, 5000.0, 11000.0, 20000.0, 32000.0,
              47000.0, 51000.0):
        assert altimetry.pressure_altitude(atmosphere.pressure(h)) == \
            pytest.approx(h, abs=1e-6)


def test_pressure_altitude_11km_table_value():
    # Published ISA table: 22632 Pa at 11 km.
    assert altimetry.pressure_altitude(22632.06) == \
        pytest.approx(11000.0, abs=2.0)


def test_pressure_altitude_negative_on_high_pressure_day():
    # About 98 m per 1175 Pa near sea level: 102500 Pa sits near -98 m.
    pa = altimetry.pressure_altitude(102500.0)
    assert -115.0 < pa < -80.0


def test_pressure_altitude_out_of_range_raises():
    with pytest.raises(ValueError):
        altimetry.pressure_altitude(1.0)  # far above the model top
    with pytest.raises(ValueError):
        altimetry.pressure_altitude(200000.0)  # far below the extension


def test_density_altitude_sea_level_standard_day():
    assert altimetry.density_altitude(101325.0, 288.15) == \
        pytest.approx(0.0, abs=1e-6)


def test_density_altitude_round_trip():
    for h in (0.0, 1524.0, 5000.0, 11000.0, 20000.0):
        p = atmosphere.pressure(h)
        t = atmosphere.temperature(h)
        assert altimetry.density_altitude(p, t) == pytest.approx(h, abs=1e-6)


def test_density_altitude_hot_day_above_pressure_altitude():
    # 5000 ft pressure altitude, 30 C day: the wing feels much higher.
    pa_m = 1524.0
    p = atmosphere.pressure(pa_m)
    da_ft = altimetry.meters_to_feet(altimetry.density_altitude(p, 303.15))
    assert da_ft > 5000.0
    # Rule of thumb: DA = PA + 120 * deviation; deviation is about 25 C.
    assert 7500.0 < da_ft < 8500.0


def test_density_altitude_cold_day_below_pressure_altitude():
    p = atmosphere.pressure(1524.0)
    da = altimetry.density_altitude(p, 263.15)  # -10 C at 5000 ft PA
    assert da < 1524.0


def test_density_altitude_nonpositive_temperature_raises():
    with pytest.raises(ValueError):
        altimetry.density_altitude(101325.0, 0.0)
    with pytest.raises(ValueError):
        altimetry.density_altitude(101325.0, -5.0)


def test_qnh_sea_level_identity():
    assert altimetry.qnh(101325.0, 0.0) == pytest.approx(101325.0)


def test_qnh_scales_linearly_with_station_pressure():
    # Halving the station pressure halves the QNH at the same elevation.
    assert altimetry.qnh(90000.0, 1000.0) == pytest.approx(
        2.0 * altimetry.qnh(45000.0, 1000.0), rel=1e-12)


def test_qnh_sanity_1000m_field():
    # 900 hPa measured at a 1000 m field reduces to about 1014.6 hPa,
    # matching the standard barometric reduction (about 1 hPa per 8 m).
    qnh_hpa = altimetry.pa_to_hpa(altimetry.qnh(90000.0, 1000.0))
    assert 1013.0 < qnh_hpa < 1017.0


def test_qfe_is_inverse_of_qnh():
    for elev in (0.0, 150.0, 1000.0, 2500.0):
        station = 95000.0
        assert altimetry.qfe(altimetry.qnh(station, elev), elev) == \
            pytest.approx(station, rel=1e-12)


def test_indicated_altitude_standard_setting_is_identity():
    assert altimetry.indicated_altitude(0.0, 101325.0) == \
        pytest.approx(0.0, abs=1e-6)
    assert altimetry.indicated_altitude(1500.0, 101325.0) == \
        pytest.approx(1500.0, abs=1e-6)


def test_indicated_altitude_low_qnh_reads_low():
    # QNH below standard: the altimeter reads lower than pressure
    # altitude ("from high to low, look out below").
    assert altimetry.indicated_altitude(1500.0, 100000.0) < 1500.0
    assert altimetry.indicated_altitude(1500.0, 103000.0) > 1500.0


def test_indicated_altitude_about_30ft_per_hpa():
    # One hPa of setting moves the reading about 27-30 ft near sea level.
    shift_m = altimetry.indicated_altitude(1500.0, 101425.0) - 1500.0
    assert 5.0 < shift_m < 12.0


def test_flight_level_values():
    assert altimetry.flight_level(0.0) == 0
    assert altimetry.flight_level(1524.0) == 50  # 5000 ft
    assert altimetry.flight_level(10668.0) == 350  # 35000 ft
    assert altimetry.flight_level(10660.0) == 350  # rounds half up


def test_isa_temperature_deviation():
    assert altimetry.isa_temperature_deviation(288.15, 0.0) == \
        pytest.approx(0.0, abs=1e-9)
    # 30 C at 5000 ft PA: ISA there is about 5.1 C.
    assert altimetry.isa_temperature_deviation(303.15, 1524.0) == \
        pytest.approx(24.9, abs=0.2)


def test_unit_converters():
    assert altimetry.meters_to_feet(1524.0) == pytest.approx(5000.0, rel=1e-9)
    assert altimetry.feet_to_meters(5000.0) == pytest.approx(1524.0, rel=1e-9)
    assert altimetry.pa_to_hpa(101325.0) == pytest.approx(1013.25)
    assert altimetry.hpa_to_pa(1013.25) == pytest.approx(101325.0)
    assert altimetry.pa_to_inhg(101325.0) == pytest.approx(29.92, abs=0.01)
    assert altimetry.inhg_to_pa(29.92) == pytest.approx(101325.0, rel=1e-3)


def test_cli_altimetry_qnh_path(capsys):
    rc = cli_main(["altimetry", "--qnh-hpa", "1002",
                   "--temp-c", "33", "--field-elev-ft", "150"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Pressure altitude" in out
    assert "Density altitude" in out
    assert "QNH" in out
    assert "QFE" in out
    assert "FL" in out


def test_cli_altimetry_station_pressure_path(capsys):
    rc = cli_main(["altimetry", "--pressure-hpa", "978",
                   "--temp-c", "25", "--field-elev-ft", "500"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Density altitude" in out


def test_cli_altimetry_default_temperature(capsys):
    rc = cli_main(["altimetry", "--qnh-hpa", "1013.25"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "ISA assumed" in out


def test_cli_altimetry_bad_temperature_fails(capsys):
    rc = cli_main(["altimetry", "--temp-c", "-300"])
    assert rc == 2
