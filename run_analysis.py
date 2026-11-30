"""Run every analysis and write tables and figures to results/.

    python run_analysis.py            # full sample sizes (about a minute)
    python run_analysis.py --quick    # small samples, for checking the code
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent / "src"))

from impeller_screening import analysis as an, context, plots  # noqa: E402
from impeller_screening.parameters import load_parameters  # noqa: E402

RESULTS = Path(__file__).parent / "results"
SEED = 2026


def main(quick: bool) -> None:
    t0 = time.time()
    RESULTS.mkdir(exist_ok=True)
    params = load_parameters()
    rng = np.random.default_rng(SEED)
    n_mc = 20_000 if quick else 200_000
    n_scan = 10_000 if quick else 50_000
    n_sobol = 2**10 if quick else 2**13
    conv_sizes = [2**k for k in range(8, 11 if quick else 15)]

    central = an.central_values(params)
    central.to_csv(RESULTS / "central_values.csv", index=False)
    contrib = an.contributions(params)
    contrib.to_csv(RESULTS / "manufacturing_contributions.csv", index=False)

    s, res = an.monte_carlo(params, n_mc, rng)
    summary = an.mc_summary(res)
    summary.to_csv(RESULTS / "monte_carlo_summary.csv", index=False)
    an.break_even_table(s).to_csv(RESULTS / "break_even.csv", index=False)

    matrix = an.scenario_matrix(params, n_scan, rng)
    matrix.to_csv(RESULTS / "scenario_matrix.csv", index=False)

    d_ghg = np.linspace(-0.01, 0.01, 81)
    d_cost = np.linspace(-1.0, 1.0, 81)
    scan_ghg = an.penalty_scan(params, n_scan, rng, d_ghg, "ghg")
    scan_cost = an.penalty_scan(params, n_scan, rng, d_cost, "cost")

    ra = np.logspace(np.log10(0.1), np.log10(10), 61)
    rough = an.roughness_target_scan(params, n_scan, rng, ra)
    import pandas as pd
    pd.DataFrame({"ra_polished_um": ra, **{f"P_{k}": v for k, v in rough.items()}}).to_csv(
        RESULTS / "roughness_target.csv", index=False)

    sob = an.sobol_all(params, n_sobol, rng)
    sob.to_csv(RESULTS / "sobol_indices.csv", index=False)
    conv = an.sobol_convergence(params, conv_sizes, rng)
    conv.to_csv(RESULTS / "sobol_convergence.csv", index=False)

    budget, fleet = an.budget_and_fleet(params, res, s)
    budget.to_csv(RESULTS / "budget_share.csv", index=False)
    fleet.to_csv(RESULTS / "fleet.csv", index=False)
    an.validation(params).to_csv(RESULTS / "validation.csv", index=False)

    plots.manufacturing_boxes(res, RESULTS / "fig1_manufacturing.png")
    plots.contribution_bars(contrib, RESULTS / "fig2_contributions.png")
    plots.break_even(scan_ghg, d_ghg, scan_cost, d_cost, RESULTS / "fig3_break_even.png")
    plots.roughness_target(ra, rough, (params["ra_milled"].a, params["ra_milled"].b),
                           RESULTS / "fig4_roughness_target.png")
    plots.sobol_panels(sob, list(an.SOBOL_OUTPUTS)[:3], RESULTS / "fig5_sobol.png")
    plots.scenarios(matrix, RESULTS / "fig6_scenarios.png")
    plots.budget_fleet(res, s, context.per_capita_budget(s, "1p5"), fleet,
                       RESULTS / "fig7_budget_fleet.png")
    plots.convergence(conv, RESULTS / "fig8_sobol_convergence.png")

    print(f"done in {time.time() - t0:.0f} s; N_mc={n_mc:,}, N_sobol={n_sobol:,}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick", action="store_true")
    main(ap.parse_args().quick)
