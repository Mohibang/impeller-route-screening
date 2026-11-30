"""Analyses behind the results folder. Each function returns plain data
(dicts, numpy arrays, pandas DataFrames); plotting lives in plots.py."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import context, grid, lifecycle as lc, sobol
from .inventory import ROUTES
from .parameters import nominal_values, sample

BASE = {"method": "cut-off", "zero_year": 2050}
ALT_ROUTES = ("as_built", "polished")


def _q(x, q):
    return float(np.percentile(x, q))


def describe(x):
    return {"mean": float(np.mean(x)), "p5": _q(x, 5), "median": _q(x, 50), "p95": _q(x, 95)}


# ------------------------------------------------------------------ central case
def central_values(params) -> pd.DataFrame:
    p = nominal_values(params)
    rows = []
    for method in lc.METHODS:
        for route in ROUTES:
            e = lc.evaluate(route, p, method, BASE["zero_year"])
            rows.append({"method": method, "route": route,
                         **{k: float(v) for k, v in e.items()}})
    return pd.DataFrame(rows)


def contributions(params, method="cut-off") -> pd.DataFrame:
    p = nominal_values(params)
    rows = []
    for route in ROUTES:
        g = lc.manufacturing_ghg(route, p, method, BASE["zero_year"])
        c = lc.manufacturing_ced(route, p, method)
        for stage in ("metal", "atomisation", "electricity", "scrap credit"):
            rows.append({"route": route, "stage": stage,
                         "ghg_kg": float(g[stage]), "ced_mj": float(c[stage])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- Monte Carlo
def monte_carlo(params, n, rng, method="cut-off", zero_year=2050):
    s = sample(params, n, rng)
    res = {r: lc.evaluate(r, s, method, zero_year) for r in ROUTES}
    return s, res


def mc_summary(res) -> pd.DataFrame:
    rows = []
    labels = {"ghg": "kg CO2e", "ced": "MJ", "cost": "EUR"}
    for route in ROUTES:
        for metric, unit in labels.items():
            for stage in ("mfg", "use", "total"):
                rows.append({"route": route, "quantity": f"{metric}_{stage}", "unit": unit,
                             **describe(res[route][f"{metric}_{stage}"])})
        rows.append({"route": route, "quantity": "delta_eta", "unit": "points",
                     **describe(res[route]["delta_eta"])})
    for route in ALT_ROUTES:
        for metric, unit in labels.items():
            d = res[route][f"{metric}_total"] - res["milled"][f"{metric}_total"]
            rows.append({"route": route, "quantity": f"{metric}_total minus milled", "unit": unit,
                         **describe(d), "p_better_than_milled": float(np.mean(d < 0))})
            dm = res[route][f"{metric}_mfg"] - res["milled"][f"{metric}_mfg"]
            rows.append({"route": route, "quantity": f"{metric}_mfg minus milled", "unit": unit,
                         **describe(dm), "p_better_than_milled": float(np.mean(dm < 0))})
    return pd.DataFrame(rows)


def break_even_table(s) -> pd.DataFrame:
    rows = []
    for metric in ("ghg", "ced", "cost"):
        for method in lc.METHODS:
            be = lc.break_even_penalty("as_built", s, metric, method, BASE["zero_year"])
            rows.append({"metric": metric, "method": method, "unit": "points", **describe(be)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------- scenario matrix
def scenario_matrix(params, n, rng) -> pd.DataFrame:
    s = sample(params, n, rng)
    rows = []
    for method in lc.METHODS:
        for pathway, zy in grid.PATHWAYS.items():
            for route in ALT_ROUTES:
                for metric in ("ghg", "ced", "cost"):
                    d = lc.difference(route, s, metric, method, zy)
                    rows.append({"method": method, "grid pathway": pathway, "route": route,
                                 "metric": metric, "median difference vs milled": _q(d, 50),
                                 "p5": _q(d, 5), "p95": _q(d, 95),
                                 "P(better than milled)": float(np.mean(d < 0))})
    return pd.DataFrame(rows)


# ------------------------------------------------------ efficiency break-even scan
def penalty_scan(params, n, rng, grid_points, metric):
    """P(printed wheel has lower life-cycle `metric`) for fixed efficiency penalties."""
    s = sample(params, n, rng)
    out = {}
    for pathway, zy in grid.PATHWAYS.items():
        mfg = (lc.evaluate("as_built", s, BASE["method"], zy)[f"{metric}_mfg"]
               - lc.evaluate("milled", s, BASE["method"], zy)[f"{metric}_mfg"])
        unit = lc.use_unit_values(s, zy)[metric]
        e_ref = lc.reference_energy(s)
        out[pathway] = np.array([
            np.mean(mfg + e_ref * (lc.energy_factor(d, s) - 1.0) * unit < 0) for d in grid_points
        ])
    return out


# ---------------------------------------------------------- roughness target scan
def roughness_target_scan(params, n, rng, ra_values):
    """P(polished beats milled) when polishing reaches a given Ra."""
    s = sample(params, n, rng)
    out = {"ghg": [], "ced": [], "cost": []}
    for ra in ra_values:
        s["ra_polished"] = np.full(n, ra)
        for metric in out:
            out[metric].append(float(np.mean(lc.difference("polished", s, metric, **BASE) < 0)))
    return {k: np.array(v) for k, v in out.items()}


# ----------------------------------------------------------------- sensitivity
def uncertain_names(params):
    return [k for k, prm in params.items() if prm.is_uncertain]


def make_sobol_model(params, factors, output):
    def f(u):
        p = nominal_values(params)
        for j, name in enumerate(factors):
            p[name] = params[name].ppf(u[:, j])
        return output(p)
    return f


SOBOL_OUTPUTS = {
    "GHG, as-built minus milled": lambda p: lc.difference("as_built", p, "ghg", **BASE),
    "GHG, polished minus milled": lambda p: lc.difference("polished", p, "ghg", **BASE),
    "Cost, polished minus milled": lambda p: lc.difference("polished", p, "cost", **BASE),
    "GHG manufacturing, as-built minus milled": lambda p: (
        lc.evaluate("as_built", p, **BASE)["ghg_mfg"] - lc.evaluate("milled", p, **BASE)["ghg_mfg"]),
}


def sobol_all(params, n, rng) -> pd.DataFrame:
    factors = uncertain_names(params)
    rows = []
    for label, fn in SOBOL_OUTPUTS.items():
        res = sobol.analyse(make_sobol_model(params, factors, fn), len(factors), n, rng)
        for j, name in enumerate(factors):
            rows.append({"output": label, "factor": name,
                         "S1": res["S1"][j], "S1_ci95": res["S1_ci"][j],
                         "ST": res["ST"][j], "ST_ci95": res["ST_ci"][j]})
    return pd.DataFrame(rows)


def sobol_convergence(params, sizes, rng, label="GHG, polished minus milled") -> pd.DataFrame:
    factors = uncertain_names(params)
    model = make_sobol_model(params, factors, SOBOL_OUTPUTS[label])
    rows = []
    for n in sizes:
        res = sobol.analyse(model, len(factors), n, rng, n_boot=100)
        for j, name in enumerate(factors):
            rows.append({"N": n, "factor": name, "ST": res["ST"][j], "ST_ci95": res["ST_ci"][j]})
    return pd.DataFrame(rows)


# -------------------------------------------------------------- context metrics
def budget_and_fleet(params, res, s) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    for route in ROUTES:
        share = context.budget_share(res[route]["ghg_total"], s, "1p5")
        rows.append({"route": route, "metric": "life-cycle GHG as share of one person's 1.5 C budget",
                     **describe(share)})
        share2 = context.budget_share(res[route]["ghg_total"], s, "2p0")
        rows.append({"route": route, "metric": "life-cycle GHG as share of one person's 2 C budget",
                     **describe(share2)})
    budget = pd.DataFrame(rows)

    rows = []
    for share in (0.01, 0.10, 0.50):
        for route in ALT_ROUTES:
            d = res[route]["ghg_total"] - res["milled"]["ghg_total"]
            cohort_kt = d * s["hp_sales"] * share / 1e6
            persons = (d * s["hp_sales"] * share) / context.per_capita_budget(s, "1p5")
            rows.append({"fleet share": share, "route": route,
                         "cohort difference kt CO2e (median)": _q(cohort_kt, 50),
                         "p5": _q(cohort_kt, 5), "p95": _q(cohort_kt, 95),
                         "person 1.5 C budgets (median)": _q(persons, 50)})
    return budget, pd.DataFrame(rows)


# ------------------------------------------------------------------ validation
def validation(params) -> pd.DataFrame:
    """Compare model building blocks with independent literature values."""
    p = nominal_values(params)
    lo, hi = params["sec_pbf"].a, params["sec_pbf"].b
    ef = p["ef_grid_2023"]
    rows = [
        {"check": "PBF-LB process GHG per kg deposited (EU 2023 grid)",
         "model": f"{lo / 3.6 * ef:.1f}-{hi / 3.6 * ef:.1f} kg CO2e/kg",
         "literature": "15.2 +/- 1.2 kg CO2/kg measured (Monti et al. 2025)",
         "comment": "Model is higher: conservative towards printing."},
        {"check": "Powder GHG, virgin feedstock",
         "model": f"{p['ef_al_primary'] + params['ef_atomization'].a:.1f}-"
                  f"{p['ef_al_primary'] + params['ef_atomization'].b:.1f} kg CO2e/kg",
         "literature": "31.5 +/- 1.8 kg CO2/kg (Monti et al. 2025, Al-Cu-Ti-Cr-Fe alloy)",
         "comment": "Same order; their alloy carries Cu, Ti and Cr."},
        {"check": "Powder GHG, recycled feedstock",
         "model": f"{p['ef_al_recycled'] + params['ef_atomization'].a:.1f}-"
                  f"{p['ef_al_recycled'] + params['ef_atomization'].b:.1f} kg CO2e/kg",
         "literature": "15.5 +/- 1.0 kg CO2/kg (Monti et al. 2025)",
         "comment": "Within range."},
        {"check": "Efficiency lost by as-built surface (central)",
         "model": f"{float(lc.efficiency_penalty('as_built', p)):.1f} points",
         "literature": "~4 points at Rz 0.5 um vs smooth (Karaefe et al. 2025); ~4% from Ra 1 to 10 um (Ruecker)",
         "comment": "Consistent."},
    ]
    return pd.DataFrame(rows)
