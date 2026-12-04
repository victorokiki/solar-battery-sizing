"""Electricity from the roof, kWh (AC) each hour."""

import numpy as np
import pvlib

from .inputs import Solar
from .weather import load, on_surface


def output(solar: Solar) -> np.ndarray:
    w, poa = load(), on_surface(solar.tilt, solar.azimuth)
    cell = pvlib.temperature.faiman(poa, w.temp_c, w.wind_ms)
    dc = solar.kw_dc * poa / 1000 * (1 + solar.temp_coefficient * (cell - 25)) * (1 - solar.losses)
    return np.minimum(dc.to_numpy() * solar.inverter_efficiency, solar.kw_dc / solar.dc_to_ac).clip(0)
