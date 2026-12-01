# Methodology

This note explains what the model does, why it is built this way and where it is weak. Every number used in the model is in `data/parameters.csv`, with its source and a short note; `docs/parameters.md` is the same table in readable form.

## 1. Question and scope

The question is a screening question of the kind an engineer faces early in a project: for the aluminium impeller of a small centrifugal compressor in a domestic heat pump, which manufacturing route is better over the life of the machine?

Three routes are compared:

1. **Milled**: an extruded aluminium bar, 5-axis milled to shape.
2. **Printed, as built**: laser powder bed fusion (PBF-LB) of AlSi10Mg, supports removed, mating surfaces finish-machined, flow surfaces left as printed.
3. **Printed + polished**: the same print, with the flow surfaces polished afterwards (abrasive flow machining or laser polishing).

The functional unit is one impeller over the service life of the compressor. The milled wheel is the reference: every other route is reported as a difference from it.

Three indicators are reported:

- greenhouse gas emissions (kg CO2e),
- cumulative primary energy demand (MJ),
- cost (EUR, with the electricity bill discounted to present value).

The system boundary covers metal production, powder atomisation, bar extrusion, printing, machining, polishing, recycling of scrap, and the electricity the compressor uses over its life. It leaves out the rest of the compressor (motor, bearings, housing), transport, tooling, heat treatment, argon for printing, and the end of life of the wheel itself, which is a few grams of aluminium in every route.

The deliberate choice here is to include the use phase. A wheel weighs tens of grams, but the compressor it sits in uses tens of megawatt-hours over its life, so a small change in efficiency can matter more than everything that happens in the factory. Testing that idea is the point of the model.

## 2. Manufacturing inventory

All flows are per finished wheel of mass *m* (`inventory.py`).

**Milled.** Bar mass is *m* times the buy-to-fly ratio *B*. Electricity for extrusion is the bar mass times 4.77 MJ/kg. Electricity for machining is the removed mass, (*B* − 1)*m*, times a specific energy between 1.9 MJ/kg (roughing) and 6.8 MJ/kg (finishing). The removed chips are scrap.

**Printed.** The printed mass is *m*(1 + *a*)(1 + *s*), where *a* is the finish-machining allowance and *s* = 0.20 is the support fraction. Unfused powder is assumed to be sieved and reused, so only the deposited mass is consumed. Printing electricity is the deposited mass times 309 to 566 MJ/kg, the range Kellens et al. (2017) report for aluminium on PBF machines. Supports and allowance are machined off and become scrap. The polished route adds 0.05 to 0.5 kWh of polishing electricity.

A mass balance check (metal in = part + scrap) runs in the tests for every route.

## 3. Impact of making the wheel

**Electricity in the factory** uses the grid intensity of the install year (section 5), so manufacturing and use are on the same pathway.

**Recycled aluminium** can be handled in two ways, and mixing them double-counts the benefit of recycling. The model offers both and never combines them:

- *Cut-off*: feedstock is a mix of primary and recycled metal (recycled content *r*, the same for bar and powder), and scrap leaves the system with no credit.
- *Avoided burden*: all feedstock is counted as primary, and recovered scrap (85% of it) earns a credit equal to primary minus recycled metal.

Cut-off is the baseline. Avoided burden is run as a sensitivity because it changes the manufacturing ranking (section 9).

**Powder** is the feedstock metal plus gas atomisation. For greenhouse gases, atomisation is 4.61 to 16.71 kg CO2e/kg (Ehmsen et al. 2025). For primary energy, only the 8.1 MJ/kg of natural gas reported by Kellens et al. is available. That excludes inert gas, so primary energy for powder is a lower bound.

**Primary energy** uses 204 ± 51 MJ/kg for primary aluminium, 6.85 MJ/kg for recycled aluminium, and a primary energy factor of 1.9 for electricity (the EU default from Delegated Regulation 2023/807).

## 4. From surface finish to efficiency

The model links each route to compressor efficiency through the roughness of the flow surfaces:

```
delta_eta = k * log10(Ra_route / Ra_milled)        [percentage points]
```

*k* is the efficiency lost per tenfold increase in Ra. Ruecker (MIT) found about 4% of impeller efficiency lost from Ra 1 to 10 µm, and Karaefe et al. (2025) found about 4 points lost at Rz 0.5 µm against a smooth surface in a small R-290 compressor. The model uses *k* = 2 to 6.

The roughness inputs are:

- milled: 0.5 to 2.0 µm (the low end of the 0.5 to 6 µm usually quoted for milling),
- as built: 5 to 15 µm,
- polished: 0.2 to 2.0 µm.

A negative delta_eta means the route is smoother, and so more efficient, than the milled wheel.

The log form is my assumption. It reproduces both data points above, but it has not been fitted to a dataset. Because of that, the model also reports the break-even penalty directly (section 7), which does not depend on this link at all.

## 5. Use phase

Lifetime electricity with the milled wheel is

```
E_ref = P_el * hours_per_year * lifetime
```

Compressor power scales with 1/η for the same duty, so a route with penalty Δη uses

```
E_route = E_ref * eta0 / (eta0 - delta_eta / 100)
```

The grid intensity falls linearly from 0.205 kg CO2e/kWh in 2023 to zero in a chosen year. The baseline is 2050; scenarios use 2040 and no decline. The heat pump is installed in 2027, and its electricity gets the exact time-average of the pathway over its life (`grid.average_intensity`; a test checks it against a numerical integral). The 0.205 figure is derived from the EEA: the EU grid in 2023 was 59% below its 1990 level of 501 g/kWh.

The electricity bill uses the EU household price for the second half of 2024 (0.2872 EUR/kWh, Eurostat), discounted over the life at 0 to 6% per year.

## 6. Manufacturing cost

- **Milled:** bar mass times bar price, plus machining hours times a loaded 5-axis rate of 75 to 200 EUR/h.
- **Printed:**
  - Printing hours = deposited volume ÷ build rate (22 to 69 cm3/h, derived from Defanti et al. 2022) × a recoating overhead of 1.4 to 2.2.
  - Direct cost = powder cost + printing hours × machine rate. Powder and machine time are about 59% of the full cost of a metal AM part (industry average quoted in Modern Machine Shop), so the direct cost is divided by 0.592.
  - Finish machining (0.1 to 0.5 h) and, for the polished route, 10 to 60 EUR of polishing are added.

Several of these numbers are thin (bar price, machining time, polishing cost). They are marked as assumptions in the parameter table and their influence shows up in the sensitivity analysis.

## 7. Break-even efficiency penalty

For any indicator, the two routes tie when

```
dM + E_ref * (eta0 / (eta0 - d) - 1) * u = 0
```

where dM is the difference in manufacturing impact and *u* is the impact of one kWh used by the heat pump (kg CO2e/kWh, MJ/kWh or discounted EUR/kWh). This solves in closed form for *d*, the efficiency the printed wheel can afford to lose (positive) or must gain (negative). The tests check that plugging *d* back in gives a tie.

## 8. Uncertainty and sensitivity

- **Monte Carlo:** 200,000 independent draws from the distributions in the parameter table.
- **Sobol indices:** variance-based sensitivity with the sampling design of Saltelli et al. (2010), the Saltelli first-order estimator and the Jansen total-order estimator, with bootstrap 95% intervals. The code is in `sobol.py`. A test checks it against the analytical indices of the Ishigami function, and `fig8` shows the indices settling as the sample grows from 2^8 to 2^14. Small negative first-order values (above −0.01) are estimator noise and fall inside their intervals.
- **Scenarios:** three grid pathways × two recycling methods.
- **Roughness target:** the polished Ra is fixed at each of 61 values between 0.1 and 10 µm and the probability that polishing beats milling is computed at each.
- **Context:**
  - A carbon budget yardstick: the remaining budget from the start of 2025 in the Indicators of Global Climate Change 2024 update (Forster et al. 2025, Table 8: 130 Gt CO2 for 1.5 °C at 50%; 870 Gt for 2 °C at 67%), shared equally among 8.2 billion people. That is about 16 t CO2 each for 1.5 °C. The IPCC AR6 budget from 2020 (500 Gt) is not used: most of it had been emitted by the time the heat pump is installed.
  - A fleet scale-up to one year of European heat pump sales (2.31 million units in 2024, EHPA), assuming 1%, 10% or 50% use this type of compressor.

## 9. Validation

| Check | Model | Literature |
|---|---|---|
| PBF-LB process, per kg deposited | 17.6–32.2 kg CO2e/kg (EU 2023 grid) | 15.2 ± 1.2 kg CO2/kg, measured (Monti et al. 2025) |
| Powder from virgin feedstock | 19.7–31.8 kg CO2e/kg | 31.5 ± 1.8 kg CO2/kg (Monti et al., an Al-Cu-Ti-Cr-Fe alloy) |
| Powder from recycled feedstock | 5.1–17.2 kg CO2e/kg | 15.5 ± 1.0 kg CO2/kg (Monti et al.) |
| Efficiency lost by as-built surface | 3.6 points (central) | about 4 points (Karaefe et al.; Ruecker) |

The printing estimate is higher than the measurement, so if anything the model is hard on printing. The powder estimates bracket the measured values.

## 10. What the model cannot tell you

- **Greenhouse gases, primary energy and cost only.** No toxicity, water or mineral depletion.
- **One wheel, not a product.** If printing allows a better blade shape, the efficiency gain would come on top of the surface effects modelled here, and is not included.
- **The roughness-to-efficiency link is a simple log law.** The *k* range covers the two data points I found, but a real compressor map would be better.
- **Some inputs are wide, honest guesses.** The cost inputs for milling time, bar price and polishing, and the impeller mass, are not taken from a source.
- **Parameters are sampled independently.** In reality some move together, for example powder price and powder footprint.
- **The carbon budget is CO2-only, while the model counts CO2e.** Equal per-capita sharing is one of several sharing principles. The budget figures are a yardstick, not an allocation.
- **Thin source.** Ehmsen et al. (2025) is a preprint, and the excerpt available does not say whether metal feedstock is inside its boundary. It is treated here as processing only.

## References

- Defanti, S., Cappelletti, C., Gatto, A., Tognoli, E., Fabbri, F. (2022). Boosting productivity of laser powder bed fusion for AlSi10Mg. *Journal of Manufacturing and Materials Processing* 6(5), 112. https://doi.org/10.3390/jmmp6050112
- EHPA (2025). 2.31 million heat pumps sold in 19 European countries in 2024. https://www.ehpa.org/?p=20516
- Ehmsen, S., Conrads, J., Klar, M., Aurich, J.C. (2025). Environmental impact of powder production for additive manufacturing: carbon footprint and cumulative energy demand of gas atomization. Research Square preprint. https://doi.org/10.21203/rs.3.rs-6202700/v1
- European Commission (2023). Delegated Regulation (EU) 2023/807 revising the primary energy factor for electricity. https://eur-lex.europa.eu/eli/reg_del/2023/807/oj/eng
- European Environment Agency. Greenhouse gas emission intensity of electricity generation. https://www.eea.europa.eu/ds_resolveuid/IND-353-en
- Eurostat (2025). Household electricity prices in the EU stable in 2024. https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20250506-2
- Forster, P.M. et al. (2025). Indicators of Global Climate Change 2024: annual update of key indicators of the state of the climate system and human influence. *Earth System Science Data* 17, 2641–2680 (remaining carbon budgets, Table 8). https://doi.org/10.5194/essd-17-2641-2025
- International Aluminium Institute. Aluminium carbon footprint FAQs and recycling factsheet. https://international-aluminium.org/landing/aluminium-carbon-footprint-faqs/
- IPCC (2022). Climate Change 2022: Mitigation of Climate Change, Summary for Policymakers (remaining carbon budgets, footnote 10). https://www.ipcc.ch/report/ar6/wg3/chapter/summary-for-policymakers/
- Karaefe, R.E., Teichel, S., Çokşen, A. (2025). Design of a small-scale, high-rotational-speed centrifugal compressor operating with R-290. *International Journal of Turbomachinery, Propulsion and Power* 10(4), 52. https://www.mdpi.com/2504-186X/10/4/52
- Kellens, K., Mertens, R., Paraskevas, D., Dewulf, W., Duflou, J.R. (2017). Environmental impact of additive manufacturing processes: does AM contribute to a more sustainable way of part manufacturing? *Procedia CIRP* 61, 582–587. https://doi.org/10.1016/j.procir.2016.11.153
- Cardiff University (2022). Laser polishing of PBF AlSi10Mg, Sustainable Design and Manufacturing (SDM 2022) paper: as-built Sa 8–28 µm, best 1.81 µm; quotes ~5–15 µm Ra for AM and ~0.5–6 µm for milling. https://orca.cardiff.ac.uk/151735/1/sdm22-030.pdf
- Monti et al. (2025). Evaluating the use of scrap metal to produce Al-5Cu-3Ti-1Cr-1Fe alloy powder for laser powder bed fusion. *Sustainable Materials and Technologies*. https://doi.org/10.1016/j.susmat.2025.e01606
- Micromachines (2025). Quality control technology for abrasive flow precision machining of a high-performance impeller. *Micromachines* 16(12), 1370 (Ra 0.766 to 0.047 µm). https://doi.org/10.3390/mi16121370
- Modern Machine Shop / Additive Manufacturing Media, "Why does my AM part cost so much?" and "Plotting a pathway to profitable AM" (powder price, machine rate, 59.2% direct share). https://www.mmsonline.com/articles/why-does-my-am-part-cost-so-much
- Priarone, P.C. et al. (2018). Environmental modelling of aluminium based components manufacturing routes: additive manufacturing versus machining versus forming. *Journal of Cleaner Production* 176, 261–275.
- Ruecker, K.A.L. Effects of tip clearance and surface roughness on small-scale turbopump impeller performance. S.M. thesis, MIT. https://dspace.mit.edu/handle/1721.1/157828
- Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., Tarantola, S. (2010). Variance based sensitivity analysis of model output. *Computer Physics Communications* 181, 259–270.
- UN DESA (2024). World Population Prospects 2024: Summary of Results. https://population.un.org/WPP/Publications/Files/WPP2024_Key-Messages.pdf
- Machining rates: Techpilot, Makerverse and Richconn cost guides (European 5-axis rates). https://www.makerverse.com/resources/cnc-manufacturing-costs-calculation/
