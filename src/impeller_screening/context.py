"""Put per-wheel results in context: carbon budgets and the European fleet."""

from __future__ import annotations

KG_PER_GT = 1e12


def per_capita_budget(p, target="1p5"):
    """Remaining CO2 budget per person from the start of 2025, kg CO2 (equal shares)."""
    rcb = p["rcb_1p5"] if target == "1p5" else p["rcb_2p0"]
    return rcb * KG_PER_GT / p["population"]


def budget_share(ghg_kg, p, target="1p5"):
    """Share of one person's remaining budget used by `ghg_kg`.

    Note: the budget covers CO2 only, while the model counts CO2e, so this
    slightly overstates the share. It is a yardstick, not an allocation.
    """
    return ghg_kg / per_capita_budget(p, target)


def fleet_cohort(per_unit, p):
    """Scale a per-unit value to one year of European heat pump sales."""
    return per_unit * p["hp_sales"] * p["fleet_share"]
