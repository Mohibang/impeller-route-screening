"""Life-cycle GHG, primary energy and cost of one impeller.

Two ways of handling recycled aluminium are supported, and they must not be
mixed:

cut-off          The feedstock carries its recycled content; scrap leaves the
                 system burden-free and earns no credit.
avoided burden   All metal input is counted as primary; recovered scrap earns
                 a credit for the primary metal it replaces.
"""

from __future__ import annotations

import numpy as np

from . import grid
from .inventory import inventory, surface_roughness

METHODS = ("cut-off", "avoided burden")
KWH_TO_MJ = 3.6


# ---------------------------------------------------------------- manufacturing
def _feedstock_factor(p, method, primary_key, recycled_key):
    if method == "cut-off":
        rc = p["recycled_content"]
        return (1.0 - rc) * p[primary_key] + rc * p[recycled_key]
    if method == "avoided burden":
        return p[primary_key]
    raise ValueError(f"unknown method {method!r}")


def _scrap_credit(inv, p, method, primary_key, recycled_key):
    if method == "cut-off":
        return 0.0 * inv["scrap"]
    return inv["scrap"] * p["chip_recovery"] * (p[primary_key] - p[recycled_key])


def factory_intensity(p, zero_year=2050):
    return grid.intensity(p["install_year"], p["ef_grid_2023"], zero_year)


def manufacturing_ghg(route, p, method="cut-off", zero_year=2050) -> dict:
    """kg CO2e per wheel, split by stage."""
    inv = inventory(route, p)
    ef = factory_intensity(p, zero_year)
    elec = inv["elec_extrusion"] + inv["elec_pbf"] + inv["elec_machining"] + inv["elec_polish"]
    parts = {
        "metal": inv["metal_in"] * _feedstock_factor(p, method, "ef_al_primary", "ef_al_recycled"),
        "atomisation": inv["powder"] * p["ef_atomization"],
        "electricity": elec * ef,
        "scrap credit": -_scrap_credit(inv, p, method, "ef_al_primary", "ef_al_recycled"),
    }
    parts["total"] = sum(parts.values())
    return parts


def manufacturing_ced(route, p, method="cut-off") -> dict:
    """MJ primary energy per wheel, split by stage."""
    inv = inventory(route, p)
    elec = inv["elec_extrusion"] + inv["elec_pbf"] + inv["elec_machining"] + inv["elec_polish"]
    parts = {
        "metal": inv["metal_in"] * _feedstock_factor(p, method, "ced_al_primary", "ced_al_recycled"),
        "atomisation": inv["powder"] * p["ced_atomization"],
        "electricity": elec * KWH_TO_MJ * p["pef_electricity"],
        "scrap credit": -_scrap_credit(inv, p, method, "ced_al_primary", "ced_al_recycled"),
    }
    parts["total"] = sum(parts.values())
    return parts


def manufacturing_cost(route, p) -> np.ndarray:
    """EUR per wheel."""
    inv = inventory(route, p)
    if route == "milled":
        return inv["metal_in"] * p["price_al_bar"] + inv["cnc_hours"] * p["rate_cnc"]
    direct = inv["powder"] * p["price_powder"] + inv["pbf_hours"] * p["rate_pbf"]
    cost = direct / p["am_direct_share"] + inv["cnc_hours"] * p["rate_cnc"]
    if route == "polished":
        cost = cost + p["cost_polish"]
    return cost


# ---------------------------------------------------------------------- use phase
def efficiency_penalty(route, p):
    """Percentage points of isentropic efficiency lost against the milled wheel.

    Delta eta = k * log10(Ra_route / Ra_milled). Negative means the route is
    smoother, and therefore more efficient, than the milled wheel.
    """
    ra = surface_roughness(route, p)
    return p["k_roughness"] * np.log10(ra / p["ra_milled"])


def reference_energy(p):
    """Lifetime compressor electricity with the milled wheel (kWh)."""
    return p["p_el"] * p["hours_per_year"] * p["lifetime"]


def energy_factor(delta_eta_points, p):
    """Lifetime electricity relative to the milled wheel: eta0 / (eta0 - delta)."""
    return p["eta0"] / (p["eta0"] - np.asarray(delta_eta_points) / 100.0)


def use_energy(route, p, delta_eta=None):
    d = efficiency_penalty(route, p) if delta_eta is None else delta_eta
    return reference_energy(p) * energy_factor(d, p)


def annuity_factor(p):
    """Present value of 1 EUR per year over the lifetime."""
    d = np.asarray(p["discount_rate"], dtype=float)
    life = p["lifetime"]
    safe = np.where(d > 1e-9, d, 1.0)
    return np.where(d > 1e-9, (1.0 - (1.0 + safe) ** (-life)) / safe, life + 0.0 * d)


def use_unit_values(p, zero_year=2050):
    """Impact of one kWh used by the heat pump, in each metric."""
    avg_ef = grid.average_intensity(p["install_year"], p["lifetime"], p["ef_grid_2023"], zero_year)
    return {
        "ghg": avg_ef,                                         # kg CO2e/kWh
        "ced": KWH_TO_MJ * p["pef_electricity"] + 0.0 * avg_ef,  # MJ/kWh
        "cost": p["price_elec"] * annuity_factor(p) / p["lifetime"],  # EUR (PV)/kWh
    }


# ------------------------------------------------------------------- life cycle
def evaluate(route, p, method="cut-off", zero_year=2050, delta_eta=None) -> dict:
    """Manufacturing, use and total for GHG (kg), CED (MJ) and cost (EUR)."""
    e_use = use_energy(route, p, delta_eta)
    unit = use_unit_values(p, zero_year)
    mfg = {
        "ghg": manufacturing_ghg(route, p, method, zero_year)["total"],
        "ced": manufacturing_ced(route, p, method)["total"],
        "cost": manufacturing_cost(route, p),
    }
    out = {}
    for k in ("ghg", "ced", "cost"):
        out[f"{k}_mfg"] = mfg[k]
        out[f"{k}_use"] = e_use * unit[k]
        out[f"{k}_total"] = mfg[k] + e_use * unit[k]
    out["delta_eta"] = efficiency_penalty(route, p) if delta_eta is None else delta_eta + 0.0 * e_use
    out["use_kwh"] = e_use
    return out


def difference(route, p, metric="ghg", method="cut-off", zero_year=2050, ref="milled"):
    """Life-cycle total of `route` minus that of `ref`. Negative = route is better."""
    a = evaluate(route, p, method, zero_year)[f"{metric}_total"]
    b = evaluate(ref, p, method, zero_year)[f"{metric}_total"]
    return a - b


def break_even_penalty(route, p, metric="ghg", method="cut-off", zero_year=2050, ref="milled"):
    """Efficiency penalty (points) at which `route` and `ref` tie on `metric`.

    Positive: the route can afford to lose this much efficiency.
    Negative: it must be this much more efficient to break even.
    """
    mfg_key = f"{metric}_mfg"
    d_mfg = (evaluate(route, p, method, zero_year)[mfg_key]
             - evaluate(ref, p, method, zero_year)[mfg_key])
    unit = use_unit_values(p, zero_year)[metric]
    k = -d_mfg / (reference_energy(p) * unit)
    return 100.0 * p["eta0"] * k / (1.0 + k)
