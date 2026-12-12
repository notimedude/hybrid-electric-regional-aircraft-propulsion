# HEP-70: Hybrid-Electric Regional Aircraft Propulsion Trade Study

1-D mission-energy trade study and systems-engineering package for a parallel hybrid-electric regional turboprop (ATR 72-600 / PW127XT-M class) over a **400 NM** mission at **6,650 kg** fixed study payload and a **23,000 kg** MTOW limit.

## One-Command Reproduction
```bash
pip install -r requirements.txt
python hep70_study_v4.py
```

## Headline Model Finding
In this model, climb-boost hybridization crosses into net total propulsion energy savings (`MJ/(t·km)`) at a pack-level specific energy of **≈575 Wh/kg** (`≈460–770 Wh/kg` under ±10% input uncertainty across electric drive efficiency, battery EoL capacity retention, cruise `L/D`, and baseline SFC). Engine downsizing cases (`eng_scale < 1.0`) are unvalidated and excluded from headline claims.

## Pack-Level Specific Energy & Energy Decomposition
- **Pack-level specific energy (`Wh/kg`):** Gravimetric energy density of the battery pack itself (`installed_bat_kwh * 1000 / bat_kg`), excluding separate motor/inverter mass (`MOTOR_INV_KG_PER_KW`) and thermal management mass (`TMS_KG_PER_KW_HEAT`).
- **Three-term energy balance:** At 25% split and `600 Wh/kg`, climb boost saves fuel energy (`fuel_mj` drop) while adding electrical energy (`elec_mj`) and mass/off-design penalties (`net_delta_mj = h_total_mj - b_total_mj`); see console output from `hep70_study_v4.py` for exact MJ values.

## Validation & OEI Net-vs.-Gross Ceiling Note
- **Baseline & One Validation Point (7,400 kg):** At `6,650 kg` payload (`0%` split), takeoff mass is `21,734.6 kg`, physical reserves are `497.0 kg`, fuel is `1,087.6 kg`, and specific energy is `9.4936 MJ/(t·km)`. At a single validation point of `7,400 kg` payload (`400 NM`), the model gives `1,124.2 kg` vs. ATR's `1,115 kg` reference (`+0.83%`); this checks a single point and a lumped efficiency/L/D/SFC ratio rather than individual parameters.
- **OEI Net vs. Gross Ceiling:** ATR's `9,800 ft` one-engine-out net ceiling (`95%` MTOW, `ISA + 10°C`) corresponds to net gradient reaching zero (where a positive gross gradient remains under applicable certification/AFM rules such as CS-25.123), whereas the v4 calibration solves for zero gross gradient at `9,800 ft` using a `sigma^0.75` lapse assumption and fits `L_OVER_D_OEI = 10.796` as a nuisance parameter absorbing unmodeled OEI effects.

## Limitations
- Climb-only electrical boost; no takeoff roll/rotation segment.
- Electricity counted at battery discharge with no charging or upstream grid/generator losses (flattering hybrid energy).
- 1-D point-mass model with many unverified parameters (`model-verified, unvalidated`).

## Trade Study Visualization
![Paired Hybrid Energy Delta vs. Installed Battery Capacity](se_outputs_v4/energy_vs_battery_kwh.png)

## Outputs (`se_outputs_v4/`)
- `sweep_v4.csv`, `breakeven_by_split.csv`, `delta_sens_hybrid.csv`, `energy_vs_battery_kwh.png`
- `requirements_shall.csv`, `architecture_fmea.csv`, `risk_register.csv`, `vv_matrix_from_sweep.csv`, `architecture_summary.md`

## Archive & License
Superseded files are in `superseded/` (`superseded/README.md`). Released under the [MIT License](LICENSE).
