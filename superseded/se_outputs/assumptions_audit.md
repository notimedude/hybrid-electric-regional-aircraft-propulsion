# HEP-70 Assumptions Audit Checklist (Verify Before Thesis / Final Sign-Off)

Replace or verify every provisional parameter below against primary aircraft/engine/battery sources:

1. **Aircraft & Payload Baseline:** `MTOW_KG = 23000.0`, `OEW_BASE_KG = 13500.0`, `PAYLOAD_FIXED_KG = 6650.0`, `RESERVE_FRACTION = 0.25`, `TARGET_BLOCK_FUEL_KG = 1115.0`.
2. **Mission & Aerodynamics:** `CRUISE_ALT_FT = 20000.0`, `CRUISE_KTAS = 270.0`, `CLIMB_KTAS = 190.0`, `MEAN_ROC_FPM = 970.0`, `DESCENT_NM_PER_1000FT = 3.0`, `L_OVER_D_CRUISE = 15.0`, `ETA_P_CRUISE = 0.85`, `ETA_P_CLIMB = 0.78`.
3. **Turboshaft & OEI Limits:** `BASE_ENG_TOTAL_KW` (`2 * 2750 shp`), `BASE_ENG_MASS_KG = 960.0`, `ENG_MASS_EXP = 0.82`, `SFC_BASE_KG_KWH = 0.305`, `MIN_OEI_CLIMB_FPM = 450.0` at `MIN_OEI_CLIMB_KTAS = 140.0`.
4. **Hybrid Drive, Battery & Thermal:** `ELEC_DRIVE_EFF = 0.90`, `MIN_SOC_LIMIT = 0.20`, `EOL_CAPACITY_RETENTION = 0.80`, `MOTOR_INV_KG_PER_KW = 0.25`, `TMS_KG_PER_KW_HEAT = 0.60`, `COOLING_POWER_PENALTY_PER_KW = 2.0e-5`, `BATTERY_LOSS_FRACTION = 0.06`.
