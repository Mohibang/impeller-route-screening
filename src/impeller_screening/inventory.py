"""Physical inventory of one impeller for each manufacturing route.

Routes
------
milled    : extruded bar, 5-axis milling.
as_built  : PBF-LB print, support removal and finish machining, surfaces left as printed.
polished  : as_built plus a surface polishing step (abrasive flow or laser polishing).

Everything is per finished wheel. Inputs are dicts of floats or numpy arrays
keyed by the names in data/parameters.csv.
"""

from __future__ import annotations

import numpy as np

ROUTES = ("milled", "as_built", "polished")
MJ_PER_KWH = 3.6


def inventory(route: str, p: dict) -> dict:
    """Material, energy, scrap and machine time for one wheel."""
    m = p["part_mass"]
    zero = np.zeros_like(np.asarray(m, dtype=float))

    if route == "milled":
        m_bar = p["buy_to_fly"] * m
        removed = m_bar - m
        return {
            "metal_in": m_bar,                     # kg aluminium entering the route
            "powder": zero,                        # kg atomised powder
            "elec_extrusion": m_bar * p["sec_extrusion"] / MJ_PER_KWH,   # kWh
            "elec_pbf": zero,
            "elec_machining": removed * p["sec_machining"] / MJ_PER_KWH,
            "elec_polish": zero,
            "scrap": removed,                      # kg chips and offcuts
            "cnc_hours": p["t_mill"] + zero,
            "pbf_hours": zero,
        }

    if route in ("as_built", "polished"):
        m_near_net = m * (1.0 + p["allowance_fraction"])
        m_dep = m_near_net * (1.0 + p["support_fraction"])
        removed = m_dep - m
        volume_cm3 = 1000.0 * m_dep / p["density_al"]
        pbf_hours = volume_cm3 / p["build_rate"] * p["pbf_time_overhead"]
        return {
            "metal_in": m_dep,      # unfused powder is assumed to be sieved and reused
            "powder": m_dep,
            "elec_extrusion": zero,
            "elec_pbf": m_dep * p["sec_pbf"] / MJ_PER_KWH,
            "elec_machining": removed * p["sec_machining"] / MJ_PER_KWH,
            "elec_polish": (p["e_polish"] + zero) if route == "polished" else zero,
            "scrap": removed,
            "cnc_hours": p["t_finish_am"] + zero,
            "pbf_hours": pbf_hours,
        }

    raise ValueError(f"unknown route {route!r}")


def surface_roughness(route: str, p: dict):
    """Ra of the flow surfaces (um) for each route."""
    return {"milled": p["ra_milled"],
            "as_built": p["ra_as_built"],
            "polished": p["ra_polished"]}[route]


def mass_balance_error(route: str, p: dict) -> np.ndarray:
    """metal_in - part_mass - scrap; should be zero for every route."""
    inv = inventory(route, p)
    return inv["metal_in"] - p["part_mass"] - inv["scrap"]
