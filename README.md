# HEP-70: Hybrid-Electric Regional Aircraft Propulsion Trade Study

Systems engineering and mission-energy trade study for a parallel hybrid-electric regional turboprop (ATR 72-600 / PW127XT-M class) evaluated at a **400 NM** closed mission range, **6,650 kg** fixed payload, and **23,000 kg** MTOW ceiling.

## Model & Method (`hep70_study_v4.py`)
- **Closed Mission Profile:** Climb (`65.29 NM`), cruise (`274.71 NM`), and descent (`60.00 NM`) closing to `400.00 NM`, with physical reserves (contingency + `100 NM` alternate + holding burn; `497.0 kg` at baseline).
- **Energy-Sized Climb Boost:** Battery pack capacity is sized from climb electrical energy demand (`MIN_SOC_LIMIT = 0.20`, `EOL_CAPACITY_RETENTION = 0.80`) rather than a fixed guess, with MTOW (`23,000 kg`) and zero-electric-credit OEI climb checks (`L_OVER_D_OEI = 12.5`, `OEI_CLIMB_KTAS = 122.0`, `OEI_MIN_GRADIENT_PCT = 1.2%`).
- **Paired Delta & Break-Even Analysis:** Hybrid total energy change (`MJ/(t·km)`) is evaluated against a matched zero-battery baseline under identical parameters, with bisection for the `0%` energy break-even pack specific energy.

## Key v4 Findings
- **Baseline (0% split, 23,000 kg MTOW):** `21,734.6 kg` takeoff mass, `497.0 kg` reserve fuel, `1,087.6 kg` block fuel, and `9.4936 MJ/(t·km)` total propulsion energy.
- **Break-Even Specific Energy:** Climb-boost hybridization crosses into net total-energy savings around **~575 Wh/kg** (`576.4 Wh/kg` at 15% split, `576.3 Wh/kg` at 25% split, `573.3 Wh/kg` at 40% split under current assumptions).
- **Sensitivity:** At 25% split and `600 Wh/kg` (`-0.145%` reference delta), `±10%` perturbations shift the break-even across roughly **461–768 Wh/kg** for electric drive efficiency, **524–640 Wh/kg** for EoL capacity retention, **526–639 Wh/kg** for cruise `L/D`, and **543–623 Wh/kg** for baseline SFC.

## Trade Study Visualization
![Paired Hybrid Energy Delta vs. Installed Battery Capacity](se_outputs_v4/energy_vs_battery_kwh.png)

## Outputs (`se_outputs_v4/`)
- `sweep_v4.csv` — Pack density (`250–1,200 Wh/kg`), engine scale, and power-split (`0–40%`) sweep
- `breakeven_by_split.csv` — Bisected break-even pack specific energy across power splits
- `delta_sens_hybrid.csv` — Paired `±10%` parameter sensitivity on hybrid energy delta and break-even `Wh/kg`
- `energy_vs_battery_kwh.png` — Paired hybrid total energy delta vs. installed battery capacity by pack density

## Status & Verification Notes
- Many baseline aerodynamic, engine SFC, thermal, reserve-rule, and OEI parameters are provisional (`[TODO-VERIFY]` / `[ASSUMPTION]`) and should be calibrated against manufacturer datasheets, flight manuals, and applicable airworthiness/operational rules before treating outputs as certified design data.
- Superseded v1/v3 output folders are archived under `superseded/`.

## License
Released under the [MIT License](LICENSE).
