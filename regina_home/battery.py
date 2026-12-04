"""Hour-by-hour energy flows: solar serves the house first, then the battery, then the grid."""

from dataclasses import dataclass

import numpy as np

from .inputs import Battery


@dataclass(frozen=True)
class Flows:
    direct: np.ndarray  # solar used as it is made
    charge: np.ndarray  # solar into the battery
    discharge: np.ndarray  # battery to the house
    imported: np.ndarray
    exported: np.ndarray
    level: np.ndarray  # kWh in the battery at the end of each hour


def dispatch(load: np.ndarray, solar: np.ndarray, battery: Battery) -> Flows:
    n = len(load)
    direct = np.minimum(load, solar)
    spare, short = solar - direct, load - direct
    charge, discharge, level = np.zeros(n), np.zeros(n), np.zeros(n)
    one_way = battery.round_trip**0.5
    stored = 0.0
    for lap in range(2):  # the second lap starts with the level the first one ended on
        for h in range(n):
            charge[h] = min(spare[h], battery.power_kw, (battery.usable_kwh - stored) / one_way)
            stored += charge[h] * one_way
            discharge[h] = min(short[h], battery.power_kw, stored * one_way)
            stored -= discharge[h] / one_way
            level[h] = stored
    return Flows(direct, charge, discharge, short - discharge, spare - charge, level)
