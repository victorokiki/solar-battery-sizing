"""Cut the Regina CWEC2020v2 weather file (.epw) down to the five columns the model needs.

    python scripts/make_weather.py path/to/CAN_SK_Regina.Intl.AP.718630_CWEC2020v2.epw
"""

import sys
from pathlib import Path

import pandas as pd

COLUMNS = {1: "month", 2: "day", 3: "hour_ending", 6: "temp_c", 13: "ghi", 14: "dni", 15: "dhi", 21: "wind_ms"}

if __name__ == "__main__":
    epw = pd.read_csv(sys.argv[1], skiprows=8, header=None, usecols=list(COLUMNS)).rename(columns=COLUMNS)
    assert len(epw) == 8760
    out = Path(__file__).parents[1] / "data" / "regina_cwec2020.csv"
    epw.to_csv(out, index=False)
    print(out, epw.temp_c.mean().round(2), epw.ghi.sum() / 1000)
