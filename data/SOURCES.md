# Sources

Checked on 4 December 2026. Prices and factors change: update `regina_home/inputs.py` and run the model again.

| Input | Value | Source |
| --- | --- | --- |
| Hourly weather | CWEC2020v2, Regina International Airport | Canadian Weather Year for Energy Calculation, Environment and Climate Change Canada, distributed by [climate.onebuilding.org](https://climate.onebuilding.org/WMO_Region_4_North_and_Central_America/CAN_Canada/index.html) |
| Electricity | 15.476 ¢/kWh (E01, from 1 February 2026) | [SaskPower residential rates](https://www.saskpower.com/-/media/SaskPower/Accounts-and-Services/Rates/Service-Rates/Power-Supply-Rates/Report-Rates-Residential.pdf) |
| Export credit | 7.5 ¢/kWh | [SaskPower net metering tips](https://saskpower.com/-/media/saskpower/our-power-future/our-electricity/renewable-energy-solutions/net-metering/net-metering-solar-tips-tricks.pdf) |
| Natural gas | 11.13 + 12.64 ¢/m³, $26.50 a month; 39.5 MJ/m³ from its $3.20/GJ | [SaskEnergy residential rates](https://www.saskenergy.com/manage-account/rates/residential-rates) |
| Grid emissions | 631 g CO₂e/kWh for 2026 (730 for 2023–24, 670 for 2025, 581 for 2027) | [ECCC emission factors and reference values](https://www.canada.ca/en/environment-climate-change/services/climate-change/pricing-pollution-how-it-will-work/output-based-pricing-system/federal-greenhouse-gas-offset-system/emission-factors-reference-values.html), tables 5.1 to 5.4 |
| Gas emissions | 1,920 g CO₂, 0.037 g CH₄ and 0.035 g N₂O per m³ | Same document, tables 1.3 and 2.3 |
| Heat pump efficiency (default) | COP 1.5 at −21.1 °C, 3.0 at 4.9 °C, measured | [NRCan and NRC test house, Ottawa, 2013](https://natural-resources.canada.ca/maps-tools-publications/publications/cooling-heating-season-performance-assessment-cold-climate-air-source-heat-pump-canadian-centre-housing-technology) |
| Heat pump efficiency ("modern") | COP 1.8 at −25 °C to 4.2 at 5 °C | The SEE 771 report's table. Better than the measured unit; not checked against a product |
| Solar losses | 14.08% | NREL PVWatts default |
| Solar price | $2,800 per kW | Middle of Regina quotes of $2.50 to $3.15 per watt listed by [solarcalculatorcanada.org](https://solarcalculatorcanada.org/solar-cost-regina). An installer guide, so rough |
| Battery price | $1,200 per kWh | Middle of about $14,000 to $24,000 for an installed 13.5 kWh unit, from Canadian installer guides. Rough |
| House, appliances, hot water | See `inputs.py` | SEE 771 heating and solar reports, Okikioluwa Victor Olarewaju, Simon Fraser University, 2025 |

Anything marked "assumption" in `inputs.py` has no measured source.
