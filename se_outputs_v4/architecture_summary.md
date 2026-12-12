# HEP-70 v4 Architecture & Interface Summary

## Block Flow (Climb-Boost Parallel Hybrid)
`[Ground Grid / Charger] -> [Battery Pack] -> [HV Bus & Inverter] -> [Electric Motor & Clutch] + [Turboprop Engine] -> [Propeller & Airframe]`
`[Battery / Inverter / Motor] <-> [Thermal Management System (TMS)]`

## Interfaces (`architecture_interfaces.csv`)
| ID | From | To | Flow | Notes |
| --- | --- | --- | --- | --- |
| IF-01 | Battery Pack | HV Bus / Inverter | DC electrical power & BMS telemetry | Subject to SoC floor, peak kW, and charging/grid loss |
| IF-02 | HV Bus / Inverter | Electric Motor / Clutch | Controlled electrical power & fault status | Scaled by drive efficiency and motor/inverter kg/kW |
| IF-03 | Electric Motor + Turboprop | Propeller / Airframe | Mechanical shaft torque & climb thrust | Climb-only boost in baseline v4 |
| IF-04 | Battery / Inverter / Motor | TMS | Waste heat & temp/flow signals | Sizes TMS mass and cooling power penalty |

## Traceability Matrix (`traceability_matrix.csv`)
| Trace | Need | Req | Function | Component | Verification | Current Result |
| --- | --- | --- | --- | --- | --- | --- |
| TRC-01 | STK-NEED-01 | SYS-REQ-01 | Close 400 NM mission within MTOW | Airframe + Hybrid Propulsion | `sweep_v4.csv` | 400.00 NM closed; baseline m_TO=21,734.6 kg (unvalidated) |
| TRC-02 | STK-NEED-02 | SYS-REQ-02 | Reduce net mission energy vs. baseline | Battery Pack + Drivetrain | `breakeven_by_split.csv`, `sweep_v4.csv` | Break-even ~591–594 Wh/kg with mass-scaled reserves; ~7–8% at 3,000–4,000 Wh/kg |
| TRC-03 | STK-NEED-03 | SYS-REQ-03 | Sustain OEI climb without electric credit | Turboprop Engine + Airframe | `sweep_v4.csv` | Fitted nuisance `L_OVER_D_OEI=10.796` at 9,800 ft; unvalidated |
| TRC-04 | STK-NEED-02 | SYS-REQ-04 | Manage heat & electrical power limits | TMS + Battery + HV Bus | `hep70_study_v4.py`, `architecture_fmea.csv` | Peak battery kW and TMS mass logged; preliminary FMEA classes set |
