"""Run every case and write results/: results.json (everything), website.json and website-hourly.json (for victorxai.com).

    python -m regina_home.run
"""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import battery, building, economics, solar, solar_heat
from .inputs import REPORT_COP, Battery, Costs, Emissions, HeatPump, Home, Prices, Solar, replace

OUT = Path(__file__).parents[1] / "results"
MONTH = np.repeat(np.arange(12), np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]) * 24)
MEASURED, MODERN = HeatPump(), HeatPump(cop_points=REPORT_COP)


@lru_cache
def home_loads(home: Home = Home()):
    return building.thermal_loads(home)


@lru_cache
def electricity_use(heat_pump: HeatPump | None, home: Home = Home()) -> np.ndarray:
    """Hourly electricity for the whole house. No heat pump means gas heat, gas hot water and an air conditioner."""
    heating, cooling = home_loads(home)
    use = building.spread(home.appliances_kwh, building.APPLIANCE_SHAPE)
    if heat_pump is None:
        return use + cooling / MEASURED.cooling_cop
    for_heat, for_cool = building.heat_pump_electricity(heating, cooling, heat_pump)
    return use + for_heat + for_cool + building.spread(home.hot_water_kwh, building.HOT_WATER_SHAPE)


def case(heat_pump: HeatPump | None, kw: float, kwh: float, p=Prices(), e=Emissions(), c=Costs(), pv=Solar()) -> dict:
    use = electricity_use(heat_pump)
    made = solar.output(replace(pv, kw_dc=kw))
    f = battery.dispatch(use, made, Battery(usable_kwh=kwh))
    gas = 0.0 if heat_pump else building.gas_m3(home_loads()[0].sum(), Home().hot_water_kwh, e)
    bought, sold = f.imported.sum(), f.exported.sum()
    without = economics.bill(use.sum(), 0, p)
    now = economics.bill(bought, sold, p)
    return {
        "use": use.sum(), "solar": made.sum(), "direct": f.direct.sum(), "from_battery": f.discharge.sum(),
        "import": bought, "export": sold, "gas_m3": gas,
        "self_sufficiency": 1 - bought / use.sum(), "solar_used_at_home": 1 - sold / made.sum() if kw else 0.0,
        "co2": bought * e.electricity + gas * e.gas,
        "energy_cost": now + (gas * p.gas + p.gas_fixed if gas else 0.0),
        "saving": without - now,
        **(economics.upgrade(without - now, kw, kwh, c) if kw or kwh else {"price": 0.0, "npv": 0.0, "payback": None}),
        "monthly": {k: np.bincount(MONTH, v).tolist() for k, v in {"use": use, "solar": made, "import": f.imported, "export": f.exported, "direct": f.direct, "from_battery": f.discharge}.items()},
    }


def everything() -> dict:
    heating, cooling = home_loads()
    e = Emissions()
    hot_water = building.spread(Home().hot_water_kwh, building.HOT_WATER_SHAPE)
    seasonal = {k: heating.sum() / building.heat_pump_electricity(heating, cooling, hp)[0].sum() for k, hp in {"measured": MEASURED, "modern": MODERN}.items()}
    gas_heat = e.gas / e.gas_kwh_per_m3 / e.furnace  # kg CO2e per kWh of heat from the furnace
    base = dict(heat_pump=MEASURED, kw=9.0, kwh=20.0)
    return {
        "heating_kwh": heating.sum(), "cooling_kwh": cooling.sum(), "peak_heating_kw": heating.max(),
        "seasonal_cop": seasonal, "break_even_cop": e.electricity / gas_heat, "break_even_grid": gas_heat * seasonal["measured"],
        "cases": {
            "gas": case(None, 0, 0), "gas_solar": case(None, 9, 0), "gas_solar_battery": case(None, 9, 20),
            "heat_pump": case(MEASURED, 0, 0), "heat_pump_solar": case(MEASURED, 9, 0), "heat_pump_solar_battery": case(MEASURED, 9, 20),
            "modern": case(MODERN, 0, 0), "modern_solar": case(MODERN, 9, 0), "modern_solar_battery": case(MODERN, 9, 20),
        },
        "battery_sizes": {str(k): {x: v for x, v in case(MEASURED, 9, k).items() if x != "monthly"} for k in (0, 5, 10, 15, 20, 30, 50)},
        "solar_sizes": {str(k): {x: v for x, v in case(MEASURED, k, 20).items() if x != "monthly"} for k in (3, 6, 9, 12, 15)},
        "solar_heat": solar_heat.useful_heat(heating + hot_water),
        "sensitivity": {
            "base": case(**base)["npv"],
            "electricity price +2% a year": case(**base, c=Costs(price_growth=0.02))["npv"],
            "electricity price +4% a year": case(**base, c=Costs(price_growth=0.04))["npv"],
            "battery at $600 per kWh": case(**base, c=Costs(battery_per_kwh=600))["npv"],
            "solar at $2,200 per kW": case(**base, c=Costs(solar_per_kw=2200))["npv"],
            "export credit equal to the retail price": case(**base, p=Prices(export=0.15476))["npv"],
            "20% less solar (snow, shade)": case(**base, pv=Solar(losses=1 - (1 - 0.1408) * 0.8))["npv"],
            "solar only, no battery": case(MEASURED, 9, 0)["npv"],
        },
    }


def summary(results: dict) -> dict:
    """What the website's project page needs: the results without the monthly series, and the inputs the calculator uses."""
    short = lambda group: {k: {x: v for x, v in r.items() if x != "monthly"} for k, r in group.items()}
    p, e, c = Prices(), Emissions(), Costs()
    return {
        **{k: short(v) if k in ("cases", "battery_sizes", "solar_sizes") else v for k, v in results.items()},
        "inputs": {
            "electricity": p.electricity, "export": p.export, "gas": p.gas, "gasFixed": p.gas_fixed,
            "gridCo2": e.electricity, "gasCo2": e.gas, "solarPerKw": c.solar_per_kw, "batteryPerKwh": c.battery_per_kwh,
            "inverterReplacement": c.inverter_replacement, "batteryReplacementShare": c.battery_replacement_share, "upkeep": c.upkeep,
            "years": c.years, "discount": c.discount, "fade": c.solar_fade, "batteryKw": Battery().power_kw, "roundTrip": Battery().round_trip,
        },
    }


def web_data() -> dict:
    """Hourly series for the calculator on the website, in whole watt-hours."""
    wh = lambda series: np.rint(series * 1000).astype(int).tolist()
    e = Emissions()
    return {
        "solarPerKw": wh(solar.output(Solar(kw_dc=1.0))),
        "use": {"gas": wh(electricity_use(None)), "measured": wh(electricity_use(MEASURED)), "modern": wh(electricity_use(MODERN))},
        "gasM3": building.gas_m3(home_loads()[0].sum(), Home().hot_water_kwh, e),
    }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    results = everything()
    (OUT / "results.json").write_text(json.dumps(results, indent=1, default=float))
    (OUT / "website.json").write_text(json.dumps(summary(results), indent=1, default=float))
    (OUT / "website-hourly.json").write_text(json.dumps(web_data(), separators=(",", ":"), default=float))
    for name, r in results["cases"].items():
        payback = f"{r['payback']:.0f} y" if r["payback"] else "-"
        print(f"{name:24} use {r['use']:7.0f}  solar {r['solar']:6.0f}  import {r['import']:6.0f}  export {r['export']:5.0f}  self-suff {r['self_sufficiency']:4.0%}  CO2 {r['co2']/1000:5.2f} t  cost ${r['energy_cost']:5.0f}  price ${r['price']:6.0f}  NPV ${r['npv']:7.0f}  payback {payback}")
    print({k: v for k, v in results.items() if k not in ("cases", "battery_sizes", "solar_sizes")})
    for group in ("battery_sizes", "solar_sizes"):
        print(group, {k: (round(v["self_sufficiency"], 3), round(v["npv"])) for k, v in results[group].items()})
