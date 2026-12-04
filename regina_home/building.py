"""Heat the house needs each hour, and what it takes to supply it."""

import numpy as np

from .inputs import Emissions, HeatPump, Home
from .weather import load, on_surface

# Share of a day's use in each hour (assumption): small morning peak, larger evening peak, as in the report's load curves.
APPLIANCE_SHAPE = np.array([2.4, 2.1, 2.0, 2.0, 2.1, 2.6, 3.8, 5.2, 5.0, 4.0, 3.6, 3.6, 3.8, 3.6, 3.6, 4.0, 5.0, 6.8, 7.8, 7.6, 6.6, 5.6, 4.2, 3.0])
HOT_WATER_SHAPE = np.array([1, 0.5, 0.5, 0.5, 1, 3, 9, 11, 8, 5, 4, 3.5, 3.5, 3, 2.5, 3, 4, 6, 8, 8, 6, 4.5, 2.5, 1.5])


def spread(annual_kwh: float, shape: np.ndarray) -> np.ndarray:
    return np.tile(annual_kwh / 365 * shape / shape.sum(), 365)


def thermal_loads(home: Home) -> tuple[np.ndarray, np.ndarray]:
    """Heating and cooling, kWh of heat in each hour. One indoor temperature with thermal mass; ideal thermostat."""
    outside = load().temp_c.to_numpy()
    sunlight = sum(area * on_surface(90.0, azimuth).to_numpy() for azimuth, area in home.windows_m2)
    gains = (home.internal_gains_w + sunlight * home.shgc * home.window_factor) / 1000  # kW
    ua = (home.ua_envelope + home.ua_air) / 1000  # kW/K
    mass = home.heat_capacity * home.floor_area_m2 / 3.6e6  # kWh/K
    heating, cooling = np.zeros(8760), np.zeros(8760)
    inside = home.heat_to_c
    for lap in range(2):  # the first lap only settles the starting temperature
        for h in range(8760):
            # Implicit step: where the house would drift to with no heating or cooling.
            drift = (mass * inside + ua * outside[h] + gains[h]) / (mass + ua)
            inside = min(max(drift, home.heat_to_c), home.cool_to_c)
            power = (inside - drift) * (mass + ua)
            if lap:
                heating[h], cooling[h] = max(power, 0), max(-power, 0)
    return heating, cooling


def cop(heat_pump: HeatPump) -> np.ndarray:
    """Heating efficiency each hour; 1 where electric backup has taken over."""
    outside = load().temp_c.to_numpy()
    x, y = map(np.array, zip(*heat_pump.cop_points))
    value = np.interp(outside, x, y)
    low, high = (y[1] - y[0]) / (x[1] - x[0]), (y[-1] - y[-2]) / (x[-1] - x[-2])
    value = np.where(outside < x[0], y[0] + low * (outside - x[0]), value)
    value = np.where(outside > x[-1], y[-1] + high * (outside - x[-1]), value)
    top = max(heat_pump.cop_max, y.max())
    return np.where(outside < heat_pump.off_below_c, 1.0, np.clip(value, 1.0, top))


def heat_pump_electricity(heating: np.ndarray, cooling: np.ndarray, heat_pump: HeatPump) -> tuple[np.ndarray, np.ndarray]:
    """Electricity for heating (with backup) and for cooling, kWh each hour."""
    outside = load().temp_c.to_numpy()
    capacity = np.interp(outside, *map(np.array, zip(*heat_pump.capacity_points)))
    capacity = np.where(outside < heat_pump.off_below_c, 0.0, capacity)
    from_pump = np.minimum(heating, capacity)
    return from_pump / cop(heat_pump) + (heating - from_pump), cooling / heat_pump.cooling_cop


def gas_m3(heating_kwh: float, hot_water_kwh: float, e: Emissions) -> float:
    return (heating_kwh / e.furnace + hot_water_kwh / e.gas_water_heater) / e.gas_kwh_per_m3
