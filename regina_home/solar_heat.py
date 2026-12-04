"""Solar thermal collectors with a hot water tank, as designed in the SEE 771 heating report.

Deliberately generous: the report's fixed 65% collector efficiency in every hour. So the useful heat found here is an
upper limit for that design.
"""

import numpy as np

from .weather import on_surface


def useful_heat(demand: np.ndarray, area_m2: float = 25.0, efficiency: float = 0.65, tank_kwh: float = 70.0, loss_per_hour: float = 0.00129, tilt: float = 45.0) -> dict[str, float]:
    """Yearly kWh collected, used and thrown away. `loss_per_hour` gives about 790 kWh a year from a full tank, as in the report."""
    collected = on_surface(tilt, 180.0).to_numpy() / 1000 * area_m2 * efficiency
    stored = used = wasted = 0.0
    for lap in range(2):
        used = wasted = 0.0
        for h in range(len(demand)):
            stored = stored * (1 - loss_per_hour) + collected[h]
            take = min(stored, demand[h])
            stored -= take
            used += take
            if stored > tank_kwh:
                wasted += stored - tank_kwh
                stored = tank_kwh
    return {"collected": float(collected.sum()), "used": used, "wasted": wasted, "demand": float(demand.sum())}
