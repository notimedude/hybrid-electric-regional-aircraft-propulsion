# HEP-70 v4 Model Parameters & Verification Status

Every parameter in `hep70_study_v4.py` is listed below with its current value, source basis, and verification status. Items marked `[TODO-VERIFY]` require primary OEM/AFM/certification/test data or thesis supervisor confirmation.

| Parameter | Value | Source / Basis | Status |
| --- | --- | --- | --- |
| `MTOW_KG` | `23000.0` | ATR 72-600 study baseline | `[TODO-VERIFY]` against exact ATR AFM/spec sheet |
| `OEW_BASE_KG` | `13500.0` | Study baseline (ATR sheets vary ~13,010–13,750 kg) | `[TODO-VERIFY]` exact configuration OEW |
| `PAYLOAD_FIXED_KG` | `6650.0` | Fixed study mission payload (7,400 kg used for single reference check) | Study assumption / `[TODO-VERIFY]` |
| `TARGET_BLOCK_FUEL_KG` | `1115.0` | Single reference block-fuel figure at 7,400 kg payload, 400 NM | `[TODO-VERIFY]` exact reserve/taxi/payload basis |
| `MISSION_RANGE_NM` | `400.0` | Study mission distance | Study assumption |
| `CRUISE_ALT_FT` | `20000.0` | Nominal regional turboprop cruise altitude | `[TODO-VERIFY]` against ATR 400 NM profile |
| `CRUISE_KTAS` / `CLIMB_KTAS` / `DESCENT_KTAS` | `270.0` / `190.0` / `216.0` | 1-D mission profile speeds | `[TODO-VERIFY]` against AFM speeds |
| `MEAN_ROC_FPM` / `DESCENT_NM_PER_1000FT` | `970.0` / `3.0` | 1-D climb/descent profile rates | `[TODO-VERIFY]` against AFM climb/descent |
| `L_OVER_D_CRUISE` | `15.0` | Conceptual regional turboprop cruise L/D | `[TODO-VERIFY]` (lumped with SFC & eta_p at 7,400 kg check) |
| `ETA_P_CRUISE` / `ETA_P_CLIMB` | `0.85` / `0.78` | Propeller propulsive efficiencies | `[TODO-VERIFY]` |
| `SFC_BASE_KG_KWH` | `0.305` | Turboprop baseline specific fuel consumption | `[TODO-VERIFY]` |
| Part-load SFC curve (`0.18`, `0.85` optimum) | `0.18`, `0.85` | Quadratic part-load SFC model in `part_load_sfc` | `[TODO-VERIFY]` against engine deck |
| `CONTINGENCY_FRACTION` / `ALTERNATE_DIST_NM` / `HOLD_TIME_HR` | `0.05` / `100.0` NM / `0.50` hr | Reserve mission assumptions | `[TODO-VERIFY]` against EASA / OPS / AFM reserve rules |
| `NUM_ENGINES` / `BASE_ENG_TOTAL_KW` | `2` / `2 * 2750 SHP` | Twin turboprop power rating | `[TODO-VERIFY]` takeoff/APR vs. MCT/OEI rating |
| `ENG_MASS_EXP` / `BASE_ENG_MASS_KG` | `0.82` / `960.0` | Engine scaling exponent & baseline mass | `[TODO-VERIFY]` |
| `OEI_REF_CEILING_FT` / `OEI_REF_MASS_FRAC` / `OEI_ISA_DELTA_C` | `9800.0` ft / `0.95` / `+10.0 C` | Reference OEI net ceiling condition | `[TODO-VERIFY]` net vs. gross gradient (CS-25.123 / AFM) |
| `L_OVER_D_OEI` | `10.796` (fitted) | Fitted nuisance parameter matching 9,800 ft anchor with `sigma^0.75` | Fitted nuisance parameter (not physical aero data) |
| Power lapse exponent | `sigma ** 0.75` | Simplified altitude power-lapse approximation | `[TODO-VERIFY]` against turboprop lapse curve |
| `ELEC_DRIVE_EFF` / `MOTOR_INV_KG_PER_KW` | `0.90` / `0.25` | Electric drivetrain efficiency & specific mass | `[TODO-VERIFY]` |
| `MIN_SOC_LIMIT` / `EOL_CAPACITY_RETENTION` | `0.20` / `0.80` | Usable SoC floor & end-of-life capacity retention | `[TODO-VERIFY]` with thesis supervisor / cell spec |
| `PACK_WH_KG` | `600.0` (sweep `250–4000`) | Pack-level gravimetric energy density (`Wh/kg`) | `[TODO-VERIFY]` against realistic aviation pack benchmarks |
| `TMS_KG_PER_KW_HEAT` / `COOLING_POWER_PENALTY_PER_KW` / `BATTERY_LOSS_FRACTION` | `0.60` / `2.0e-5` / `0.06` | Thermal management sizing, cooling power & battery loss | `[TODO-VERIFY]` |
