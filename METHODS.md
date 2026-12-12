# HEP-70 v4 Methodology, Assumptions & Limitations

## 1. Mission & Energy Formulation
- Fixed-point iteration couples mission fuel burn (`fuel_mission_kg`), climb electric boost (`p_elec_kw`), installed battery energy (`installed_bat_kwh`), battery/motor/TMS mass growth, mass-scaled reserves (`compute_physical_reserves_kg`), and takeoff mass (`m_TO_kg` up to `23,000 kg` MTOW).
- Total mission energy (`MJ`) combines aviation fuel lower heating value (`43.0 MJ/kg`) and electrical energy adjusted by `CHARGE_GRID_EFF` (`1.00` discharge-only baseline; `0.85` scenario with charging/grid losses).
- Specific energy metric is `MJ/(t*km)` over `400 NM` mission distance and `6,650 kg` fixed study payload (`7,400 kg` used in single validation check).
- Three-term energy decomposition at `25%` split and `600 Wh/kg` separates gross climb fuel displaced (`-3,744.4 MJ`), battery energy drawn (`+1,129.4 MJ`), and a residual term (`+2,598.3 MJ`, capturing extra fuel/drag from carrying hardware mass plus part-load SFC shifts) into net delta (`-16.6 MJ`, `-0.036%`).

## 2. OEI Ceiling & Engine Scaling
- Reference OEI check evaluates `9,800 ft` at `95%` MTOW and `ISA + 10 C` using a `sigma^0.75` power lapse and fitted nuisance `L_OVER_D_OEI = 10.796`.
- Net vs. gross OEI ceiling definitions per CS-25.121/.123 and AFM data remain `[TODO-VERIFY]`; engine downsizing (`eng_scale < 1.0`) is unvalidated and excluded from headline claims.

## 3. Key Assumptions & Limitations
- Climb-only electric boost; no takeoff roll/rotation segment.
- 1-D point-mass flight profile; unvalidated parameters (`model-verified, unvalidated`).
- Break-even pack specific energy is ~`591-594 Wh/kg` with mass-scaled reserves (`~474-795 Wh/kg` across +-10% parameter shifts), and MTOW-feasible savings saturate around `~7-8%` at `3,000-4,000 Wh/kg` at higher splits.
