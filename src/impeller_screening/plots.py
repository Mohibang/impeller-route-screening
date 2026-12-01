"""Figures. Each function takes data from analysis.py and writes one PNG."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .inventory import ROUTES  # noqa: E402

LABEL = {"milled": "Milled", "as_built": "Printed, as built", "polished": "Printed + polished"}
COLOUR = {"milled": "#3b6ea8", "as_built": "#d0743c", "polished": "#5a9e6f"}
STAGE_COLOUR = {"metal": "#7f7f7f", "atomisation": "#b5a36a",
                "electricity": "#e3b448", "scrap credit": "#9ac0d8"}

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "savefig.dpi": 200})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def manufacturing_boxes(res, path):
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4))
    for ax, (key, title, unit) in zip(axes, [("ghg_mfg", "Greenhouse gases", "kg CO2e per wheel"),
                                              ("ced_mfg", "Primary energy", "MJ per wheel"),
                                              ("cost_mfg", "Manufacturing cost", "EUR per wheel")]):
        data = [res[r][key] for r in ROUTES]
        bp = ax.boxplot(data, whis=(5, 95), showfliers=False, patch_artist=True, widths=0.55)
        for patch, r in zip(bp["boxes"], ROUTES):
            patch.set_facecolor(COLOUR[r])
            patch.set_alpha(0.7)
        ax.set_xticks([1, 2, 3], [LABEL[r] for r in ROUTES], rotation=15)
        ax.set_title(title)
        ax.set_ylabel(unit)
    fig.suptitle("Making one wheel (boxes: 25-75%, whiskers: 5-95%)", fontsize=10)
    _save(fig, path)


def contribution_bars(contrib, path):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, (col, unit) in zip(axes, [("ghg_kg", "kg CO2e per wheel"), ("ced_mj", "MJ per wheel")]):
        x = np.arange(len(ROUTES))
        pos = np.zeros(len(ROUTES))
        neg = np.zeros(len(ROUTES))
        for stage, colour in STAGE_COLOUR.items():
            vals = np.array([contrib[(contrib.route == r) & (contrib.stage == stage)][col].iloc[0]
                             for r in ROUTES])
            base = np.where(vals >= 0, pos, neg)
            ax.bar(x, vals, 0.55, bottom=base, color=colour, label=stage)
            pos += np.where(vals >= 0, vals, 0)
            neg += np.where(vals < 0, vals, 0)
        ax.axhline(0, color="black", lw=0.6)
        ax.set_xticks(x, [LABEL[r] for r in ROUTES], rotation=15)
        ax.set_ylabel(unit)
        ax.set_ylim(min(0, neg.min() * 1.1), pos.max() * 1.12)
    axes[0].set_title("Greenhouse gases by stage (central values, cut-off)")
    axes[1].set_title("Primary energy by stage (central values, cut-off)")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    _save(fig, path)


def break_even(scan_ghg, d_ghg, scan_cost, d_cost, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    styles = [":", "-", "--"]
    for (label, prob), ls in zip(scan_ghg.items(), styles):
        axes[0].plot(d_ghg, prob, ls, lw=2, label=f"grid: {label}")
    # cost does not depend on the grid pathway, so one line is enough
    axes[1].plot(d_cost, next(iter(scan_cost.values())), "-", lw=2, color="#444",
                 label="any grid pathway")
    for ax, title in zip(axes, ["Greenhouse gases", "Life cycle cost"]):
        ax.axvline(0, color="grey", lw=0.8)
        ax.set_title(title)
        ax.set_xlabel("Efficiency lost by the printed wheel (percentage points)")
    axes[1].legend(frameon=False, fontsize=8, loc="lower left")
    axes[0].set_xticks([-0.01, -0.005, 0, 0.005, 0.01])
    axes[0].set_ylabel("P(printed wheel better over its life)")
    axes[0].set_ylim(-0.02, 1.02)
    axes[0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Mind the x-axes: the climate break-even lies within +/-0.01 points, the cost break-even near +0.3 points",
                 fontsize=10)
    _save(fig, path)


def roughness_target(ra, scan, ra_milled_range, path):
    fig, ax = plt.subplots(figsize=(7, 3.8))
    names = {"ghg": "Greenhouse gases", "ced": "Primary energy", "cost": "Life cycle cost"}
    for (k, prob), ls in zip(scan.items(), ["-", "--", ":"]):
        ax.plot(ra, prob, ls, lw=2, label=names[k])
    ax.axvspan(*ra_milled_range, color="#3b6ea8", alpha=0.12, label="range assumed for milled Ra")
    ax.set_xscale("log")
    ax.set_xlabel("Ra reached by polishing (um, log scale)")
    ax.set_ylabel("P(polished wheel beats milled)")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Polishing wins when it gets smoother than the milled surface")
    ax.legend(frameon=False, fontsize=8)
    _save(fig, path)


def sobol_panels(sob, outputs, path, top=10):
    fig, axes = plt.subplots(1, len(outputs), figsize=(4.2 * len(outputs), 4.2))
    for ax, label in zip(np.atleast_1d(axes), outputs):
        d = sob[sob.output == label].sort_values("ST").tail(top)
        y = np.arange(len(d))
        ax.barh(y - 0.2, d.ST, 0.4, xerr=d.ST_ci95, color="#555", label="total order")
        ax.barh(y + 0.2, d.S1, 0.4, xerr=d.S1_ci95, color="#aaa", label="first order")
        ax.set_yticks(y, d.factor, fontsize=8)
        ax.set_xlim(0, 1.05)
        ax.set_title(label, fontsize=9)
    np.atleast_1d(axes)[0].legend(frameon=False, fontsize=8, loc="lower right")
    _save(fig, path)


def scenarios(matrix, path):
    """Median life-cycle GHG difference vs milled (5-95% bars) per grid pathway and method."""
    sub = matrix[matrix.metric == "ghg"]
    pathways = list(dict.fromkeys(sub["grid pathway"]))
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    x = np.arange(len(pathways))
    for ax, method in zip(axes, ["cut-off", "avoided burden"]):
        for i, route in enumerate(["as_built", "polished"]):
            rows = [sub[(sub.method == method) & (sub.route == route) & (sub["grid pathway"] == pw)].iloc[0]
                    for pw in pathways]
            med = np.array([r["median difference vs milled"] for r in rows])
            err = np.vstack([med - np.array([r["p5"] for r in rows]),
                             np.array([r["p95"] for r in rows]) - med])
            ax.bar(x + (i - 0.5) * 0.35, med, 0.35, yerr=err, capsize=3,
                   color=COLOUR[route], label=LABEL[route])
        ax.axhline(0, color="black", lw=0.6)
        ax.set_xticks(x, pathways)
        ax.set_title(f"Recycling handled by: {method}")
    axes[0].set_ylabel("kg CO2e over life, minus milled")
    axes[0].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle("Grid pathway and recycling method change the size of the gap, not the picture", fontsize=10)
    _save(fig, path)


def budget_fleet(res, s, per_capita, fleet, path):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    data = [100 * res[r]["ghg_total"] / per_capita for r in ROUTES]
    bp = axes[0].boxplot(data, whis=(5, 95), showfliers=False, patch_artist=True, widths=0.55)
    for patch, r in zip(bp["boxes"], ROUTES):
        patch.set_facecolor(COLOUR[r])
        patch.set_alpha(0.7)
    axes[0].set_xticks([1, 2, 3], [LABEL[r] for r in ROUTES], rotation=15)
    axes[0].set_ylabel("% of one person's 1.5 C budget (from 2025)")
    axes[0].set_title("Wheel manufacturing plus compressor electricity")

    shares = sorted(fleet["fleet share"].unique())
    x = np.arange(len(shares))
    for i, route in enumerate(["as_built", "polished"]):
        f = fleet[fleet.route == route].set_index("fleet share").loc[shares]
        med = f["cohort difference kt CO2e (median)"].values
        err = np.vstack([med - f["p5"].values, f["p95"].values - med])
        axes[1].bar(x + (i - 0.5) * 0.35, med, 0.35, yerr=err, color=COLOUR[route],
                    label=LABEL[route], capsize=3)
    axes[1].axhline(0, color="black", lw=0.6)
    axes[1].set_xticks(x, [f"{int(100 * s_)}% of sales" for s_ in shares])
    axes[1].set_ylabel("kt CO2e over life, vs milled")
    axes[1].set_title("One year of European heat pump sales")
    axes[1].legend(frameon=False, fontsize=8)
    _save(fig, path)


def convergence(conv, path, top=5):
    last = conv[conv.N == conv.N.max()].sort_values("ST", ascending=False).head(top).factor
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for name in last:
        d = conv[conv.factor == name]
        ax.errorbar(d.N, d.ST, yerr=d.ST_ci95, marker="o", ms=3, capsize=2, label=name)
    ax.set_xscale("log", base=2)
    ax.set_xlabel("Base sample size N (model runs = N x (factors + 2))")
    ax.set_ylabel("Total-order index")
    ax.set_title("Sobol indices settle by N = 2^12 (GHG, polished minus milled)")
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    _save(fig, path)
