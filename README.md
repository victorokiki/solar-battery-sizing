# Solar, battery and heat pump sizing for a home in Regina

An hourly model of a 240 m² house in Regina, Saskatchewan. It answers three questions: how much of its energy can the
house make, what does that save, and does it cut emissions on one of Canada's most carbon-heavy grids?

![White model of a two-storey house with 30 solar panels on its steep south roof, and a battery and heat pump in blue](docs/house.webp)

**Full write-up and a calculator you can try: [victorxai.com/projects/regina-solar-home](https://victorxai.com/projects/regina-solar-home/)**

It started as two course reports (SEE 771, Simon Fraser University, 2025). This version rebuilds the calculation in code,
with real hourly weather, current prices and official emission factors, and corrects the reports where they were wrong.

## Results

Simulated, one typical year, 2026 prices and emission factors, before tax.

| House | Grid electricity (kWh) | Own electricity | CO₂e (t) | Energy bill | 25-year value of solar and battery |
| --- | --- | --- | --- | --- | --- |
| Gas furnace, no solar | 9,074 | 0% | 10.3 | $2,280 | – |
| Gas furnace + 9 kW solar | 4,960 | 45% | 7.7 | $1,009 | −$8,509 |
| Heat pump, no solar | 22,801 | 0% | 14.4 | $3,529 | – |
| Heat pump + 9 kW solar | 16,791 | 26% | 10.6 | $2,107 | −$6,008 |
| Heat pump + 9 kW solar + 20 kWh battery | 12,202 | 46% | 7.7 | $1,779 | −$35,372 |

- **A heat pump alone raises emissions here.** It would need a seasonal efficiency (COP) above 3.4 to beat a gas furnace on
  today's grid. The measured unit reaches 1.9 over a Regina winter. The grid would have to fall below about 356 g/kWh.
- **Solar helps most, and the battery roughly doubles how much of it the house uses.**
- **Neither pays for itself** at today's prices over 25 years. Solar alone comes much closer than solar with a battery.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -m regina_home.run
```

Every input is in `regina_home/inputs.py`. Sources are in `data/SOURCES.md`.

## How it works

| File | What it does |
| --- | --- |
| `weather.py` | Hourly weather, and sunlight on any surface (pvlib) |
| `building.py` | Heating and cooling each hour from heat loss, sunlight, indoor gains and thermal mass; heat pump efficiency by outdoor temperature |
| `solar.py` | Panel output, with cell temperature and inverter limit |
| `battery.py` | Solar serves the house first, then the battery, then the grid |
| `solar_heat.py` | The first design's solar hot water collectors, to see how much of their heat the house can use |
| `economics.py` | Yearly bill, 25-year value and simple payback |

## Checks

- 18 automated tests against hand calculations, energy balances and measured points.
- Solar output is 12,565 kWh a year for 9 kW. The European Commission's PVGIS tool gives 13,331 kWh for the same panels,
  with different weather data: about 6% more.

## Limits

- One typical weather year. No snow on the panels: 20% less solar is one of the sensitivity cases.
- Basement heat loss is left out, as in the report, so real heating would be higher.
- The gas emission factor covers burning the gas, not leaks before it reaches the house.
- Furnace fan, pumps, taxes and the electricity used in standby are left out.
- Solar and battery prices come from installer guides. Use real quotes before deciding anything.
- This is a study, not a certified design.

## Licence

Code: MIT. The weather file comes from Environment and Climate Change Canada through climate.onebuilding.org.
