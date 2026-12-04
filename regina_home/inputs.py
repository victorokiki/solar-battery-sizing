"""Every input in one place. Sources are in data/SOURCES.md; "assumption" means there is no measured source."""

from dataclasses import dataclass, replace

__all__ = ["Home", "HeatPump", "Solar", "Battery", "Prices", "Emissions", "Costs", "replace"]


@dataclass(frozen=True)
class Home:
    """The 240 m2, two-storey house designed in the SEE 771 report."""

    floor_area_m2: float = 240.0
    ua_envelope: float = 43.5 + 86.4 + 18.0  # W/K: walls, windows, roof
    ua_air: float = 75.9  # W/K: 0.35 air changes per hour in 648 m3
    heat_capacity: float = 165_000.0  # J/K per m2 of floor: "medium" class in ISO 13790 (assumption)
    windows_m2: tuple = ((180.0, 18.0), (0.0, 8.0), (90.0, 11.0), (270.0, 11.0))  # (azimuth, area)
    shgc: float = 0.30
    window_factor: float = 0.75  # shading, dirt and off-angle light (assumption)
    internal_gains_w: float = 1200.0
    heat_to_c: float = 21.0
    cool_to_c: float = 25.0
    appliances_kwh: float = 8200.0  # a year, from the report: appliances, lights, electronics, cooking, other
    hot_water_kwh: float = 3830.0  # a year of heat, from the report: 200 L a day, 10 to 55 C


@dataclass(frozen=True)
class HeatPump:
    """Air-source heat pump. Default efficiency is what NRCan and NRC measured in a test house in Ottawa."""

    cop_points: tuple = ((-21.1, 1.5), (4.9, 3.0))  # (outdoor C, COP); straight lines in between and beyond
    cop_max: float = 3.5
    capacity_points: tuple = ((-28.0, 10.5), (-7.0, 15.0))  # kW, from the report
    off_below_c: float = -25.0  # electric backup takes over
    cooling_cop: float = 3.2


#: The efficiency curve used in the SEE 771 report (its Table 6), kept for comparison.
REPORT_COP = ((-25.0, 1.8), (-20.0, 2.2), (-15.0, 2.5), (-10.0, 3.0), (-5.0, 3.5), (0.0, 4.0), (5.0, 4.2), (10.0, 4.5), (15.0, 5.0))


@dataclass(frozen=True)
class Solar:
    kw_dc: float = 9.0
    tilt: float = 52.0
    azimuth: float = 180.0
    temp_coefficient: float = -0.004  # per C
    losses: float = 0.1408  # NREL PVWatts default: dirt, shade, wiring, mismatch, ageing, downtime. Snow is not included
    inverter_efficiency: float = 0.96
    dc_to_ac: float = 1.2  # 9 kW of panels on a 7.5 kW inverter


@dataclass(frozen=True)
class Battery:
    usable_kwh: float = 20.0
    power_kw: float = 7.5  # limited by the inverter
    round_trip: float = 0.90


@dataclass(frozen=True)
class Prices:
    """Energy charges only, before tax and fixed monthly charges."""

    electricity: float = 0.15476  # $/kWh, SaskPower E01, from 1 February 2026
    export: float = 0.075  # $/kWh, SaskPower net metering
    gas: float = 0.1113 + 0.1264  # $/m3, SaskEnergy delivery plus commodity
    gas_fixed: float = 26.50 * 12  # $/year, avoided when a home has no gas at all


@dataclass(frozen=True)
class Emissions:
    """Environment and Climate Change Canada reference values for 2026, in kg CO2e."""

    electricity: float = 0.631  # per kWh used in Saskatchewan
    gas: float = (1920 + 0.037 * 28 + 0.035 * 265) / 1000  # per m3, with CH4 and N2O
    gas_kwh_per_m3: float = 0.1264 / 3.20 * 1000 / 3.6  # SaskEnergy's own conversion, $/m3 to $/GJ
    furnace: float = 0.95
    gas_water_heater: float = 0.67  # assumption


@dataclass(frozen=True)
class Costs:
    """Installed, in 2026 Canadian dollars, before tax. No rebate: none was found for home solar in Saskatchewan."""

    solar_per_kw: float = 2800.0
    battery_per_kwh: float = 1200.0
    inverter_replacement: float = 2500.0  # year 13 (assumption)
    battery_replacement_share: float = 0.7  # of today's price, year 15 (assumption)
    upkeep: float = 150.0  # a year (assumption)
    years: int = 25
    discount: float = 0.03  # real
    solar_fade: float = 0.005  # a year
    price_growth: float = 0.0  # real, a year
