# Impeller route screening

Should the aluminium impeller of a small heat pump compressor be milled from bar or 3D-printed? I built this model to answer that the way an engineer would have to early in a project: with incomplete data, wide uncertainty, and the whole life of the machine in view, not just the factory.

It compares three routes:

1. milled from bar,
2. printed by laser powder bed fusion (PBF-LB) and left as built,
3. printed and then polished.

It reports greenhouse gases, primary energy and cost, propagates the uncertainty with Monte Carlo and Sobol analysis, and puts the results in context against a per-person carbon budget and the European heat pump market.

It is a screening model, not a peer-reviewed study. Every input is in [`data/parameters.csv`](data/parameters.csv) with its source; the ones I had to assume are marked as such. The method, equations and weak points are written up in [`docs/methodology.md`](docs/methodology.md).

## What I found

All figures below are for the baseline: recycling handled by cut-off, the EU grid falling to zero by 2050, and 200,000 Monte Carlo runs. The ranges are 5th to 95th percentiles.

**Where you make the wheel matters much less than how smooth it comes out.** Making one wheel costs 1.7 to 2.0 kg CO2e on any route at central values. The compressor it sits in uses about 92 MWh of electricity over 15 to 20 years. The as-built printed surface is rough enough to cost about 3.5 efficiency points (1.7 to 6.2). That adds a median 440 kg CO2e over the life (160 to 1,090), and the printed wheel loses on climate in every single run.

**The manufacturing comparison on its own is a coin flip.** It depends on how recycling is counted:

- Cut-off: printing has the lower footprint in about half the runs.
- Avoided burden: milling wins clearly (0.9 against 1.7 kg CO2e at central values), because the chips it produces earn a large recycling credit.

On primary energy, printing uses more in 84% of runs, mostly electricity for the laser.

**The break-even is tiny for climate and wider for cost.**

- Climate: the two routes tie when the printed wheel loses about 0.0001 efficiency points (−0.009 to +0.013).
- Cost: printing is cheaper to make in 88% of runs, so it can afford to lose about 0.3 points (−0.09 to +1.1) before the bigger electricity bill wipes out the saving.
- What this means: climate and money point to the same target, but money is far more forgiving. Even at the top of each range, climate allows about 0.01 points and cost about 1 point, so roughly a hundred times more.

**Polishing turns the question into a surface-finish target.** Polished wheels beat milled ones in:

- 59% of runs on climate (median −24 kg CO2e, range −370 to +210),
- 66% of runs on cost.

The probability passes 50% when polishing reaches about 1.25 µm Ra, which is simply the middle of the range I assumed for a milled surface. On cost the threshold is a little looser, about 1.4 µm, because the printed wheel is cheaper to make.

**The Sobol analysis says what to measure next.**

- Polished against milled: the variance comes almost entirely from the two surface finishes. Total-order indices are 0.69 for the polished Ra and 0.30 for the milled Ra.
- As-built against milled: compressor power, the roughness–efficiency slope and operating hours lead.
- Manufacturing inputs: indices are close to zero over the life cycle. Within manufacturing alone they matter, with buy-to-fly ratio at 0.51 and primary aluminium at 0.30.

**In context:**

- The whole life cycle (wheel plus compressor electricity) is about 60% of one person's share of the 1.5 °C carbon budget left at the start of 2025 (28 to 108%). In about 9% of runs (12% with the as-built printed wheel), one heat pump alone uses more than a whole share. The budget is 130 Gt CO2 from Forster et al. (2025), split equally among 8.2 billion people.
- If 10% of one year of European heat pump sales used as-built printed wheels instead of milled ones, the extra emissions over their life would be about 100 kt CO2e (37 to 250). That equals the 1.5 °C budget shares of roughly 6,500 people.

![Making one wheel](results/fig1_manufacturing.png)

![Manufacturing by stage](results/fig2_contributions.png)

![Break-even efficiency penalty](results/fig3_break_even.png)

![Surface finish target for polishing](results/fig4_roughness_target.png)

![Sobol indices](results/fig5_sobol.png)

![Grid pathways and recycling methods](results/fig6_scenarios.png)

![Carbon budget and fleet](results/fig7_budget_fleet.png)

![Convergence of the Sobol indices](results/fig8_sobol_convergence.png)

## Checks

- **Tests:** 19 tests run with `pytest`. They cover:
  - the mass balance of each route,
  - a hand calculation of the milled footprint,
  - agreement of the two recycling methods when there is nothing to recycle,
  - the annuity formula,
  - the grid average against a numerical integral,
  - that every break-even point really is a tie,
  - the Sobol code against the known indices of the Ishigami function.
- **Validation against Monti et al. (2025):** printing comes out higher than their measured value, so the model is, if anything, hard on printing. Powder footprints bracket their numbers. Details: [`results/validation.csv`](results/validation.csv) and [`docs/methodology.md`](docs/methodology.md).
- **Convergence:** the Sobol indices settle by a base sample of 2^12 (fig. 8).

## Limitations

The main ones, with the rest in [`docs/methodology.md`](docs/methodology.md):

- The link from roughness to efficiency is a simple log law fitted to two published data points, not a compressor map.
- Several cost inputs and the wheel mass are my own assumptions.
- The model ignores any efficiency gain from a better printed blade shape.
- It covers greenhouse gases, primary energy and cost only.

## Running it

```bash
pip install -r requirements.txt
python run_analysis.py           # about 10 s, writes everything in results/
python run_analysis.py --quick   # small samples, for checking changes
python scripts/make_parameter_table.py   # rebuild docs/parameters.md from the CSV
pytest -q
```

## Layout

```
data/parameters.csv        every input: unit, distribution, source, note
src/impeller_screening/
    parameters.py          loading and sampling the inputs
    inventory.py           material, energy, scrap and machine time per route
    grid.py                grid carbon intensity pathways
    lifecycle.py           GHG, primary energy, cost, use phase, break-even
    context.py             carbon budget and fleet scale-up
    sobol.py               Sobol indices (Saltelli design, Jansen estimator)
    analysis.py            the analyses behind each table and figure
    plots.py               figures
run_analysis.py            runs everything
scripts/                   helper to rebuild the parameter table
tests/                     19 checks
docs/                      methodology and parameter table
results/                   tables (CSV) and figures (PNG)
```

## Author

Mohib Abbasi, LUT University (mohibtanveer777@gmail.com). Corrections and better data are very welcome, especially measured efficiency against roughness for small compressor wheels. Open an issue or email me.

MIT licence.
