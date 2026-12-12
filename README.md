# HEP-70: Hybrid-Electric Regional Aircraft Propulsion Trade Study

Systems engineering and 1-D mission-energy trade study for a parallel hybrid-electric regional turboprop (ATR 72-600 / PW127XT-M class) evaluated over a **400 NM** closed mission at **6,650 kg** fixed study payload and a **23,000 kg** MTOW ceiling.

## One-Command Reproduction
```bash
pip install -r requirements.txt
python hep70_study_v4.py
```

## Headline Model Finding
In this model, climb-boost hybridization crosses into net total propulsion energy savings (`MJ/(t·km)`) at a pack-level specific energy of **≈575 Wh/kg** (`576.4 Wh/kg` at 15% split, `576.3 Wh/kg` at 25% split, `573.3 Wh/kg` at 40% split under baseline parameters), shifting across **≈461–768 Wh/kg** under ±10% perturbations to electric drive efficiency (`ELEC_DRIVE_EFF`), battery EoL capacity retention (`EOL_CAPACITY_RETENTION`), cruise `L/D`, and baseline SFC. Engine downsizing cases (`eng_scale < 1.0`) are unvalidated and not part of the headline claim.

## Definition: Pack-Level Specific Energy (`Wh/kg`)
`PACK_WH_KG` is gravimetric energy density at the battery pack level (`installed_bat_kwh * 1000 / bat_kg`), before adding separate motor/inverter mass (`MOTOR_INV_KG_PER_KW`) and thermal management mass (`TMS_KG_PER_KW_HEAT`).

## Baseline & Matched-Payload Validation
- **Study Baseline (0% split, 6,650 kg fixed payload, 23,000 kg MTOW):** `21,734.6 kg` takeoff mass, `497.0 kg` physical reserves, `1,087.6 kg` block fuel, and `9.4936 MJ/(t·km)`.
- **Matched-Payload Check (7,400 kg payload, 400 NM):** Compared against ATR 72-600's published 400 NM standard-route block fuel of `1,115 kg` (verify exact EASA reserve/taxi basis), the baseline model at `7,400 kg` payload gives ~`1,124 kg` (~`+0.8%`).
- **OEI Ceiling Anchor:** Calibrated against ATR 72-600's published one-engine-out net ceiling of `9,800 ft` at `95%` MTOW and `ISA + 10°C` using a simple altitude/temperature power-lapse model and zero electric OEI credit.

## Limitations
- **Climb-only boost:** Electrical boost is active only during climb.
- **No takeoff roll/rotation segment:** Ground roll and initial liftoff are not modeled separately.
- **No charging or upstream grid/generator losses:** Electricity is counted at battery discharge without charging/grid losses (flattering hybrid energy).
- **1-D model & unverified parameters:** Lumped 1-D mission/OEI/thermal model; many inputs remain unverified pending datasheets/AFM.

## Trade Study Visualization
![Paired Hybrid Energy Delta vs. Installed Battery Capacity](se_outputs_v4/energy_vs_battery_kwh.png)

## Outputs (`se_outputs_v4/`)
- `sweep_v4.csv`, `breakeven_by_split.csv`, `delta_sens_hybrid.csv`, `energy_vs_battery_kwh.png`
- `requirements_shall.csv`, `architecture_fmea.csv`, `vv_matrix_from_sweep.csv`, `architecture_summary.md`

## Archive
Superseded scripts and v1/v3 folders are in `superseded/` (`superseded/README.md`).

## License
Released under the [MIT License](LICENSE).
