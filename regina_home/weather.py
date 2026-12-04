"""Hourly Regina weather, and sunlight on any surface (pvlib)."""

from functools import lru_cache
from pathlib import Path

import pandas as pd
import pvlib

LATITUDE, LONGITUDE, ALTITUDE = 50.43, -104.67, 577.6
FILE = Path(__file__).parents[1] / "data" / "regina_cwec2020.csv"


@lru_cache
def load() -> pd.DataFrame:
    """8,760 hours. The index is the middle of each hour, in Saskatchewan time (UTC-6 all year)."""
    weather = pd.read_csv(FILE)
    weather.index = pd.date_range("2023-01-01 00:30", periods=8760, freq="h", tz="Etc/GMT+6")
    return weather


@lru_cache
def sun() -> pd.DataFrame:
    return pvlib.solarposition.get_solarposition(load().index, LATITUDE, LONGITUDE, ALTITUDE)


@lru_cache
def on_surface(tilt: float, azimuth: float) -> pd.Series:
    """Sunlight on a surface, W/m2 (Hay-Davies sky, 0.2 ground reflection)."""
    w, s = load(), sun()
    poa = pvlib.irradiance.get_total_irradiance(
        tilt, azimuth, s.apparent_zenith, s.azimuth, w.dni, w.ghi, w.dhi,
        dni_extra=pvlib.irradiance.get_extra_radiation(w.index), model="haydavies", albedo=0.2,
    )
    return poa.poa_global.fillna(0).clip(lower=0)
