# Parameters

Generated from `data/parameters.csv` by `scripts/make_parameter_table.py`. Edit the CSV, not this file.

## Part

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `part_mass` | 0.01 to 0.05 (uniform) | kg | assumption | Finished aluminium wheel of about 35 mm (tip speed ~370 m/s at ~205 krpm in Karaefe et al. 2025). Mass not reported, so a wide range. |
| `density_al` | 2.67 | g/cm3 | assumption | Typical density of AlSi10Mg; used only to turn deposited mass into build volume. |

## Milled

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `buy_to_fly` | 3 to 8 (uniform) | kg bar/kg part | assumption (Priarone et al. 2018) | Bar stock per finished wheel. Priarone et al. report machined-away shares up to ~85% (ratio ~6.7) for their aluminium parts. |
| `sec_extrusion` | 4.77 | MJ/kg | Priarone et al. 2018 | Electricity for hot extrusion of bar. |

## Material

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `recycled_content` | 0.0 to 0.5 (uniform) | - | assumption | Share of recycled aluminium in bar and powder feedstock. Same value for both routes so neither gets an unfair head start. |
| `ef_al_primary` | 4.0 to 22.0, mode 15.1 (triangular) | kg CO2e/kg | IAI | Primary aluminium, cradle-to-gate. Mode = 2022 global average 15.1 t/t; range = typical 4.5-22 t/t, lower bound set to 4 for low-carbon brands. |
| `ef_al_recycled` | 0.52 | kg CO2e/kg | IAI | Recycled aluminium, gate-to-gate (2022). |
| `ced_al_primary` | 204 +/- 51 (normal, SD) | MJ/kg | Priarone et al. 2018 | Primary energy for primary ingot (mean, SD), from Ashby as used by Priarone et al. |
| `ced_al_recycled` | 6.85 | MJ/kg | Priarone et al. 2018 | Primary energy for secondary ingot (ecoinvent-based). |

## Machining

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `sec_machining` | 1.9 to 6.8 (uniform) | MJ/kg removed | Priarone et al. 2018 | Electricity per kg removed: roughing 1.9 to finishing 6.8 (AA-7075 turning, used as a proxy for milling). |

## End of life

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `chip_recovery` | 0.85 | - | Priarone et al. 2018 | Share of chips and supports recovered for remelting (15% loss). |

## Am

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `ef_atomization` | 4.61 to 16.71 (uniform) | kg CO2e/kg powder | Ehmsen et al. 2025 | Closed-coupled gas atomisation, German electricity mix. Inert gas is a main contributor. The preprint excerpt does not say whether metal feedstock is inside the boundary; it is treated here as processing only. |
| `ced_atomization` | 8.1 | MJ/kg powder | Kellens et al. 2017 | Atomisation energy for AlSi10Mg (natural gas). Inert gas production is not included, so this is a lower bound. |
| `sec_pbf` | 309 to 566 (uniform) | MJ/kg deposited | Kellens et al. 2017 | Electricity of PBF-LB per kg deposited: 309-533 MJ/kg for aluminium on a Concept Laser Mlab and 566 MJ/kg for AlSi10Mg on a Renishaw AM250. |
| `support_fraction` | 0.20 | kg/kg | Priarone et al. 2018 | Support structures as a share of part plus allowance. |
| `allowance_fraction` | 0.05 to 0.15 (uniform) | kg/kg | assumption (Priarone et al. 2018) | Finish-machining allowance as a share of part mass (Priarone et al. use 1 mm). |

## Energy

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `pef_electricity` | 1.9 | MJ primary/MJ electricity | EU Delegated Regulation 2023/807 | Default primary energy factor for electricity. |

## Surface

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `ra_milled` | 0.5 to 2.0 (uniform) | um | assumption (Cardiff SDM 2022 paper) | Finish-milled impeller. Milled surfaces are typically 0.5-6 um Ra; a precision wheel sits at the low end. |
| `ra_as_built` | 5.0 to 15.0 (uniform) | um | Cardiff SDM 2022 paper | As-built PBF-LB surfaces, typically ~5-15 um Ra. |
| `ra_polished` | 0.2 to 2.0 (uniform) | um | assumption (Cardiff SDM 2022 paper; Micromachines 2025) | After polishing. Upper bound ~ best laser-polished PBF AlSi10Mg (Sa 1.81 um); abrasive flow machining has reached 0.05 um on a machined impeller, so 0.2 um is used as a cautious lower bound. |
| `k_roughness` | 2.0 to 6.0 (uniform) | points per decade of Ra | Ruecker (MIT thesis) and assumption | Efficiency lost per tenfold increase in Ra. Ruecker found ~4% impeller efficiency lost from Ra 1 to 10 um; Karaefe et al. found ~4 points at Rz 0.5 um vs smooth. +/-2 is assumed. |

## Use

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `eta0` | 0.70 to 0.80 (uniform) | - | Karaefe et al. 2025 and assumption | Isentropic efficiency with the milled wheel; 0.75 is the cycle assumption in Karaefe et al. |
| `p_el` | 1.0 to 3.2 (uniform) | kW | Karaefe et al. 2025 and assumption | Average compressor electrical input. Upper bound = maximum supply of the R-290 demonstrator (3.2 kWe). |
| `hours_per_year` | 1500 to 3500 (uniform) | h/yr | assumption | Annual operating hours of a domestic heat pump compressor. |
| `lifetime` | 15 to 20 (uniform) | yr | assumption | Service life. |
| `install_year` | 2027 | yr | assumption | Year the heat pump is made and installed. |

## Grid

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `ef_grid_2023` | 0.205 | kg CO2e/kWh | derived from EEA | EU electricity 2023: 59% below the 1990 level of 501 g/kWh. |
| `grid_zero_year` | 2050 | yr | assumption (EU climate neutrality) | Year the grid reaches zero in the baseline pathway (linear decline from 2023). Scenarios also use 2040 and no decline. |

## Cost

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `price_al_bar` | 4.0 to 8.0 (uniform) | EUR/kg | assumption | Extruded aluminium bar. No public list price was found, so a wide range is used. |
| `rate_cnc` | 75 to 200 (uniform) | EUR/h | Techpilot; Makerverse; Richconn | Loaded 5-axis milling rate in Europe. |
| `t_mill` | 0.5 to 2.0 (uniform) | h/part | assumption | 5-axis machining time for one small wheel, batch set-up included. |
| `price_powder` | 72 to 108 (uniform) | EUR/kg | Modern Machine Shop (converted) | AlSi10Mg powder from the machine maker, USD 80-120/kg at 0.9 EUR/USD. |
| `rate_pbf` | 27 to 45 (uniform) | EUR/h | Modern Machine Shop (converted) | PBF machine usage, USD 30-50/h before overhead, at 0.9 EUR/USD. |
| `build_rate` | 22 to 69 (uniform) | cm3/h | Defanti et al. 2022 (derived) | AlSi10Mg build rates from v*h*t on an SLM 500 (6.1-19.2 mm3/s). |
| `pbf_time_overhead` | 1.4 to 2.2 (uniform) | - | Defanti et al. 2022 (derived) | Total time / laser exposure time; recoating took ~4 h against 3.3-10.5 h of exposure in their job. |
| `am_direct_share` | 0.592 | - | Modern Machine Shop | Material plus machine time as a share of total metal AM part cost (industry average). |
| `t_finish_am` | 0.1 to 0.5 (uniform) | h/part | assumption | Support removal and finish machining of a printed wheel. |
| `cost_polish` | 10 to 60 (uniform) | EUR/part | assumption | Abrasive flow or laser polishing of one wheel. |
| `price_elec` | 0.2872 | EUR/kWh | Eurostat | EU household electricity price, second half of 2024, taxes included. |
| `discount_rate` | 0.0 to 0.06 (uniform) | - | assumption | Real discount rate for the electricity bill. |

## Polish

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `e_polish` | 0.05 to 0.5 (uniform) | kWh/part | assumption | Electricity for polishing one wheel. |

## Budget

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `rcb_1p5` | 130 | Gt CO2 | Forster et al. 2025 (IGCC 2024) | Remaining carbon budget from the start of 2025 for 1.5 C at 50% probability (Table 8). The IPCC AR6 value was 500 Gt from 2020. |
| `rcb_2p0` | 870 | Gt CO2 | Forster et al. 2025 (IGCC 2024) | Remaining carbon budget from the start of 2025 for 2 C at 67% probability (Table 8). The IPCC AR6 value was 1150 Gt from 2020. |
| `population` | 8.2e9 | persons | UN World Population Prospects 2024 | World population, mid-2024. |

## Fleet

| Name | Value | Unit | Source | Note |
|---|---|---|---|---|
| `hp_sales` | 2.31e6 | units/yr | EHPA | Heat pumps sold in 19 European countries in 2024. |
| `fleet_share` | 0.10 | - | assumption | Share of new heat pumps assumed to use this kind of small centrifugal compressor (the technology is still at demonstrator stage). |
