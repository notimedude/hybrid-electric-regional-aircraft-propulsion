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

## Trade Study Visualization

![Trade Study Overview](se_outputs/trade_study_overview.png)

## Assumptions & Verification

See `se_outputs/assumptions_audit.md` and `se_outputs/assumptions_verification.csv` for provisional inputs awaiting source confirmation.

## License

Released under the [MIT License](LICENSE).
