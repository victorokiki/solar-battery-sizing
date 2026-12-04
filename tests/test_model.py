"""Each test checks the model against something known: a hand calculation, a published figure or a physical law."""

import numpy as np
import pytest

from regina_home import battery, building, economics, run, solar, solar_heat, weather
from regina_home.inputs import Battery, Costs, Emissions, HeatPump, Home, Prices, Solar


def test_weather_is_a_full_regina_year():
    w = weather.load()
    assert len(w) == 8760 and not w.isna().any().any()
    assert w.temp_c.min() < -30 and w.temp_c.max() > 30
    assert w.temp_c.iloc[:744].mean() < -8 and w.temp_c.iloc[4344:5088].mean() > 16  # January, July


def test_sun_is_highest_at_solar_noon_and_below_the_horizon_at_night():
    s = weather.sun()
    june_21 = s[(s.index.month == 6) & (s.index.day == 21)]
    assert june_21.apparent_elevation.max() == pytest.approx(90 - 50.43 + 23.44, abs=1)
    assert june_21.apparent_elevation.idxmax().hour in (12, 13)  # longitude 104.67 W in UTC-6: solar noon at 13:00
    assert weather.on_surface(52.0, 180.0)[s.apparent_elevation < -1].max() < 5  # W/m2: only faint twilight


def test_flat_surface_gets_the_measured_global_sunlight():
    flat, measured = weather.on_surface(0.0, 180.0).sum(), weather.load().ghi.sum()
    assert flat == pytest.approx(measured, rel=0.02)


def test_solar_yield_is_near_published_values_for_regina():
    """Natural Resources Canada's maps put Regina among the sunniest Canadian cities, around 1,300 to 1,400 kWh per kW."""
    assert 1250 < solar.output(Solar(kw_dc=1)).sum() < 1450


def test_solar_never_exceeds_the_inverter_and_scales_with_size():
    nine = solar.output(Solar())
    assert nine.max() <= 7.5 + 1e-9 and nine.min() == 0
    assert nine == pytest.approx(9 * solar.output(Solar(kw_dc=1)))


def test_steady_heat_loss_matches_the_hand_calculation(monkeypatch):
    """223.8 W/K at 21 C inside and -28 C outside, less 1,200 W of gains: 9.77 kW, as in the report."""
    w = weather.load().copy()
    w["temp_c"] = -28.0
    dark = w.temp_c * 0
    monkeypatch.setattr(building, "load", lambda: w)
    monkeypatch.setattr(building, "on_surface", lambda *_: dark)
    heating, cooling = building.thermal_loads(Home())
    assert heating == pytest.approx(0.2238 * 49 - 1.2) and cooling.sum() == 0


def test_heat_pump_efficiency_passes_through_the_measured_points(monkeypatch):
    w = weather.load().head(4).copy()
    w["temp_c"] = [-21.1, 4.9, 30.0, -26.0]
    monkeypatch.setattr(building, "load", lambda: w)
    assert building.cop(HeatPump()) == pytest.approx([1.5, 3.0, 3.5, 1.0])


def test_backup_heat_covers_what_the_heat_pump_cannot(monkeypatch):
    w = weather.load().head(2).copy()
    w["temp_c"] = [-21.1, -30.0]
    monkeypatch.setattr(building, "load", lambda: w)
    use, _ = building.heat_pump_electricity(np.array([3.0, 10.0]), np.zeros(2), HeatPump())
    assert use == pytest.approx([2.0, 10.0])


@pytest.mark.parametrize("kwh", [0, 5, 20, 50])
def test_energy_is_conserved(kwh):
    use, made = run.electricity_use(run.MEASURED), solar.output(Solar())
    b = Battery(usable_kwh=kwh)
    f = battery.dispatch(use, made, b)
    assert f.direct + f.discharge + f.imported == pytest.approx(use)
    assert f.direct + f.charge + f.exported == pytest.approx(made)
    assert f.charge.sum() * b.round_trip == pytest.approx(f.discharge.sum(), abs=0.01)
    assert f.level.min() >= -1e-9 and f.level.max() <= kwh + 1e-9
    assert not np.any((f.charge > 1e-9) & (f.discharge > 1e-9))
    assert max(f.charge.max(), f.discharge.max()) <= b.power_kw + 1e-9


def test_battery_by_hand():
    """10 kWh spare at noon, 81% round trip: 9 kWh stored, 8.1 kWh back in the evening."""
    use, made = np.array([0.0, 20.0]), np.array([10.0, 0.0])
    f = battery.dispatch(use, made, Battery(usable_kwh=100, power_kw=100, round_trip=0.81))
    assert f.level[0] == pytest.approx(9.0) and f.discharge[1] == pytest.approx(8.1) and f.imported[1] == pytest.approx(11.9)


def test_more_battery_never_means_more_import():
    imports = [run.case(run.MEASURED, 9, k)["import"] for k in (0, 5, 10, 20, 50)]
    assert imports == sorted(imports, reverse=True)


def test_npv_matches_the_annuity_formula():
    c = Costs(inverter_replacement=0, upkeep=0, solar_fade=0)
    annuity = (1 - 1.03**-25) / 0.03
    assert economics.upgrade(1000, 5, 0, c)["npv"] == pytest.approx(1000 * annuity - 14_000)


def test_gas_emission_factor_and_energy_content():
    e = Emissions()
    assert e.gas == pytest.approx(1.930, abs=0.001)  # kg CO2e per m3
    assert e.gas_kwh_per_m3 == pytest.approx(10.97, abs=0.01)  # 39.5 MJ per m3


def test_bill():
    assert economics.bill(1000, 100, Prices()) == pytest.approx(154.76 - 7.50)


def test_solar_heat_balance():
    r = solar_heat.useful_heat(np.full(8760, 2.0))
    assert r["used"] <= r["demand"] and r["used"] + r["wasted"] < r["collected"] + 70
