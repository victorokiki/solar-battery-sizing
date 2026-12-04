"""Yearly bills, and whether an upgrade pays for itself."""

from .inputs import Costs, Prices


def bill(imported: float, exported: float, p: Prices) -> float:
    return imported * p.electricity - exported * p.export


def upgrade(saving: float, kw: float, kwh: float, c: Costs) -> dict[str, float | None]:
    """Net present value and simple payback of solar (kw) and battery (kwh) that save `saving` dollars in year 1."""
    price = kw * c.solar_per_kw + kwh * c.battery_per_kwh
    value = -price
    for year in range(1, c.years + 1):
        cash = saving * (1 - c.solar_fade) ** (year - 1) * (1 + c.price_growth) ** (year - 1) - c.upkeep
        if year == 13:
            cash -= c.inverter_replacement
        if year == 15:
            cash -= kwh * c.battery_per_kwh * c.battery_replacement_share
        value += cash / (1 + c.discount) ** year
    net = saving - c.upkeep
    return {"price": price, "npv": value, "payback": price / net if net > 0 else None}
