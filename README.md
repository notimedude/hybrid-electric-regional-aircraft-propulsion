# HEP-70: Hybrid-Electric Regional Aircraft Propulsion Trade Study

1-D mission-energy trade study and systems-engineering package for a parallel hybrid-electric regional turboprop (ATR 72-600 / PW127XT-M class) evaluated over a **400 NM** mission at **6,650 kg** fixed study payload and a **23,000 kg** MTOW ceiling.

## One-Command Reproduction
```bash
pip install -r requirements.txt
python hep70_study_v4.py
```

## Headline Model Finding
In this model, climb-boost hybridization reaches break-even near **~575 Wh/kg** (`~460–770 Wh/kg` under ±10% input uncertainty), and total-energy savings saturate around **~3–4%** even at very high pack specific energies within MTOW because electric boost operates only during climb (~20 min of a ~1.9 h mission) while the battery mass is carried throughout. Engine downsizing cases (`eng_scale < 1.0`) are unvalidated and excluded from headline claims.

## Pack-Level Specific Energy & Three-Term Energy Decomposition
- **Pack-level specific energy (`Wh/kg`):** Gravimetric energy density of the battery pack itself (`installed_bat_kwh * 1000 / bat_kg`), excluding separate motor/inverter mass (`MOTOR_INV_KG_PER_KW`) and thermal management mass (`TMS_KG_PER_KW_HEAT`).
- **Three-term energy decomposition (25% split, 600 Wh/kg):** Gross climb fuel displaced by electric shaft power (`-3,750 MJ` order), added battery energy drawn (`+1,128 MJ`), and extra fuel/drag penalty from carrying the hybrid hardware (`+2,554 MJ` order) leave a small net residual (`-68 MJ`, `-0.145%`). Because the net is a small difference between large terms, ±10% shifts on key parameters can flip the sign.

## Validation & OEI Net-vs.-Gross Ceiling Note
- **Baseline & One Validation Point (7,400 kg):** At `6,650 kg` payload (`0%` split), takeoff mass is `21,734.6 kg`, physical reserves are `497.0 kg`, fuel is `1,087.6 kg`, and specific energy is `9.4936 MJ/(t·km)`. At a single validation point of `7,400 kg` payload (`400 NM`), the model gives `1,124.2 kg` vs. ATR's `1,115 kg` reference (`+0.83%`); one point validates a lumped efficiency/L/D/SFC ratio rather than individual parameters.
- **OEI Net vs. Gross Ceiling:** ATR's `9,800 ft` one-engine-out net ceiling (`95%` MTOW, `ISA + 10°C`) corresponds to net climb gradient reaching zero (leaving a positive gross gradient under applicable certification/AFM rules such as CS-25.123), whereas this model solves for zero gross gradient at `9,800 ft` using a `sigma^0.75` power-lapse assumption and treats `L_OVER_D_OEI = 10.796` as a fitted nuisance parameter absorbing unmodeled OEI effects.

## Limitations
- Climb-only electrical boost; no takeoff roll/rotation segment.
- Electricity counted at battery discharge with no charging or upstream grid/generator losses (flattering hybrid energy).
- 1-D point-mass model with unvalidated inputs (`model-verified, unvalidated`).

## Trade Study Visuals
![Paired Hybrid Energy Delta vs. Installed Battery Capacity](se_outputs_v4/energy_vs_battery_kwh.png)
![Energy Decomposition at 25% Split and 600 Wh/kg](se_outputs_v4/energy_decomposition_25pct.png)
![Total Energy Delta Saturation vs. Pack Specific Energy](se_outputs_v4/savings_saturation_sweep.png)
![Break-Even Sensitivity Tornado](se_outputs_v4/sensitivity_tornado.png)

## Outputs (`se_outputs_v4/`)
- `sweep_v4.csv`, `breakeven_by_split.csv`, `delta_sens_hybrid.csv`
- `requirements_shall.csv`, `architecture_fmea.csv`, `risk_register.csv`, `vv_matrix_from_sweep.csv`, `architecture_summary.md`
- `energy_vs_battery_kwh.png`, `energy_decomposition_25pct.png`, `savings_saturation_sweep.png`, `sensitivity_tornado.png`

## Archive & License
Superseded files are in `superseded/` (`superseded/README.md`). Released under the [MIT License](LICENSE).
