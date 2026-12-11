# HEP-70 Systems Engineering Sweep Summary (Generated From Simulation)

- **Zero-Battery Baseline (`eng_scale=1.00`, `split=0%`):** `m_TO = 21480.8 kg` (margin `1519.2 kg`), block fuel = `1064.6 kg`, specific fuel = `216.1 g/(t*km)`, total energy = `9.29 MJ/(t*km)`.
- **Feasible Cases Count:** `9` of `27` cases passed both `mtow_ok` and `oei_ok` at fixed `6,650 kg` payload and `400 NM` range.
- **Downsized Engine Cases (`eng_scale=0.85, 0.75`):** All failed `oei_ok` under the zero-electric-credit OEI climb check.
- **Lowest-Fuel Feasible Hybrid Case:** `pack=600.0 Wh/kg`, `eng_scale=1.0`, `split=15.0%` -> fuel delta `-0.35%`, total energy delta `0.43%`.
- **Lowest-Energy Feasible Hybrid Case:** `pack=250.0 Wh/kg`, `eng_scale=1.0`, `split=0.0%` -> fuel delta `0.0%`, total energy delta `0.0%`.

## Derived Requirements Traceability

- **SYS-01 (System):** The aircraft shall carry 6,650 kg fixed payload over 400 NM while keeping takeoff mass <= 23,000 kg. *Target:* `m_TO_kg <= 23000.0; payload = 6650.0 kg` | *Verification:* Simulation & Mass Budget Analysis.
- **SYS-02 (System):** Propulsion trade-offs shall be evaluated on both fuel burn and total propulsion energy per tonne-km at fixed payload and range. *Target:* `g/(t*km) and MJ/(t*km)` | *Verification:* Mission Energy Simulation.
- **SUB-PROP-01 (Subsystem):** Twin turboshaft engines shall satisfy the OEI climb requirement without relying on non-redundant electric boost. *Target:* `oei_ok == True at eng_scale >= threshold` | *Verification:* OEI Performance Analysis.
- **SUB-BAT-01 (Subsystem):** Battery pack sizing and energy management shall prevent State of Charge from dropping below 20% including EoL derating. *Target:* `min_SoC_% >= 20.0%` | *Verification:* Time-Stepped SoC Simulation.
- **SUB-TMS-01 (Subsystem):** Thermal management mass and cooling penalty shall scale with active electrical/battery heat rejection and remain active only during thermal load. *Target:* `tms_kg > 0 only when cooling active` | *Verification:* Thermal & Drag Model Audit.

# HEP-70: Hybrid-Electric Regional Aircraft Propulsion Trade Study

Systems engineering and mission-energy trade study for a parallel hybrid-electric regional turboprop (ATR 72-600 / PW127XT-M class) evaluated at a **400 NM** closed mission range, **6,650 kg** fixed payload, and **23,000 kg** MTOW ceiling.

## Model & Method (`hep70_study_v4.py`)
- **Closed Mission Profile:** Climb (`65.29 NM`), cruise (`274.71 NM`), and descent (`60.00 NM`) closing to `400.00 NM`, with physical reserves (contingency + `100 NM` alternate + holding burn; `497.0 kg` at baseline).
- **Energy-Sized Climb Boost:** Battery pack capacity is sized from climb electrical energy demand (`MIN_SOC_LIMIT = 0.20`, `EOL_CAPACITY_RETENTION = 0.80`) rather than a fixed guess, with MTOW (`23,000 kg`) and zero-electric-credit OEI climb checks.
- **Paired Delta & Break-Even Analysis:** Hybrid total energy change (`MJ/(t·km)`) is evaluated against a matched zero-battery baseline under identical parameters, with bisection for the `0%` energy break-even pack specific energy.

## Key v4 Findings
- **Baseline (0% split, 23,000 kg MTOW):** `21,734.6 kg` takeoff mass, `497.0 kg` reserve fuel, `1,087.6 kg` block fuel, and `9.4936 MJ/(t·km)` total propulsion energy.
- **Break-Even Specific Energy:** Climb-boost hybridization crosses into net total-energy savings around **~575 Wh/kg** (`576.4 Wh/kg` at 15% split, `576.3 Wh/kg` at 25% split, `573.3 Wh/kg` at 40% split under current assumptions).
- **Sensitivity:** At 25% split and `600 Wh/kg` (`-0.145%` reference delta), `±10%` perturbations shift the break-even across roughly **461–768 Wh/kg** for electric drive efficiency, **524–640 Wh/kg** for EoL capacity retention, **526–639 Wh/kg** for cruise `L/D`, and **543–623 Wh/kg** for baseline SFC.

## Outputs (`se_outputs_v4/`)
- `sweep_v4.csv` — Pack density (`250–1,200 Wh/kg`), engine scale, and power-split (`0–40%`) sweep
- `breakeven_by_split.csv` — Bisected break-even pack specific energy across power splits
- `delta_sens_hybrid.csv` — Paired `±10%` parameter sensitivity on hybrid energy delta and break-even `Wh/kg`
- `energy_vs_battery_kwh.png` — Paired hybrid total energy delta vs. installed battery capacity by pack density

## Status & Verification Notes
- Many baseline aerodynamic, engine SFC, thermal, reserve-rule, and OEI parameters are provisional (`[TODO-VERIFY]` / `[ASSUMPTION]`) and should be calibrated against manufacturer datasheets, flight manuals, and applicable airworthiness/operational rules before treating outputs as certified design data.

## Trade Study Visualization

![Trade Study Overview](se_outputs/trade_study_overview.png)

## Assumptions & Verification

See `se_outputs/assumptions_audit.md` and `se_outputs/assumptions_verification.csv` for provisional inputs awaiting source confirmation.

## License

Released under the [MIT License](LICENSE).
