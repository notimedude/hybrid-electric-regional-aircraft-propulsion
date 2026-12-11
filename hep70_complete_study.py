import math
from pathlib import Path
import numpy as np
import pandas as pd

# ==============================================================================
# 1. BASELINE & HYBRID PARAMETERS (MARKED ASSUMPTIONS TO VERIFY AGAINST SOURCES)
# ==============================================================================
G_MPS2 = 9.80665
NM_TO_M = 1852.0
KTAS_TO_MPS = 0.514444
SHP_TO_KW = 0.7456999

# ATR 72-600 class reference (verify exact variant factsheet/brochure figures)
MTOW_KG = 23000.0                 #
OEW_BASE_KG = 13500.0             # [ASSUMPTION: baseline OEW before hybrid add-ons]
PAYLOAD_FIXED_KG = 6650.0         # [ASSUMPTION: fixed payload held across all cases]
RESERVE_FRACTION = 0.25           # [ASSUMPTION: reserve fuel fraction of mission fuel]
TARGET_BLOCK_FUEL_KG = 1115.0     # [SOURCE: ATR XT-M 400 NM reference figure to check]

# Mission & flight physics
MISSION_RANGE_NM = 400.0
CRUISE_ALT_FT = 20000.0
CRUISE_KTAS = 270.0
CLIMB_KTAS = 190.0
MEAN_ROC_FPM = 970.0              # [ASSUMPTION: mean climb rate]
DESCENT_NM_PER_1000FT = 3.0       # [ASSUMPTION: descent ground distance per 1,000 ft]
DESCENT_TIME_HR = 0.20            # [ASSUMPTION: descent time]

L_OVER_D_CRUISE = 15.0            # [ASSUMPTION: calibrated against cruise/block fuel]
ETA_P_CRUISE = 0.85               # [ASSUMPTION: cruise propeller efficiency]
ETA_P_CLIMB = 0.78                # [ASSUMPTION: climb propeller efficiency]
SFC_BASE_KG_KWH = 0.305           # [ASSUMPTION: baseline turboshaft BSFC]

# Twin-engine sizing & OEI constraint (ATR 72 has 2 engines)
NUM_ENGINES = 2
BASE_ENG_TOTAL_KW = 2 * 2750.0 * SHP_TO_KW
BASE_ENG_MASS_KG = 960.0          # [ASSUMPTION: total baseline turboshaft mass]
ENG_MASS_EXP = 0.82               # [ASSUMPTION: engine mass scaling exponent]
MIN_OEI_CLIMB_FPM = 450.0         # [ASSUMPTION: minimum OEI climb rate with 1 engine out]
MIN_OEI_CLIMB_KTAS = 140.0        # [ASSUMPTION: OEI climb speed]

# Hybrid powertrain & thermal parameters
ELEC_DRIVE_EFF = 0.90             # [ASSUMPTION: inverter + motor + bus efficiency]
MIN_SOC_LIMIT = 0.20              # [ASSUMPTION: minimum reserve SoC floor]
EOL_CAPACITY_RETENTION = 0.80     # [ASSUMPTION: end-of-life usable energy factor]
MOTOR_INV_KG_PER_KW = 0.25        # [ASSUMPTION: specific mass of electric drive]
TMS_KG_PER_KW_HEAT = 0.60         # [ASSUMPTION: thermal management mass per kW heat]
COOLING_POWER_PENALTY_PER_KW = 2.0e-5  # [ASSUMPTION: shaft power penalty per active heat kW]
BATTERY_LOSS_FRACTION = 0.06      # [ASSUMPTION: internal I^2R / pack thermal loss fraction]


def build_mission_steps():
    v_climb = CLIMB_KTAS * KTAS_TO_MPS
    roc = MEAN_ROC_FPM * 0.00508
    t_climb_hr = (CRUISE_ALT_FT * 0.3048) / (roc * 3600.0)
    dist_climb_nm = (v_climb * t_climb_hr * 3600.0) / NM_TO_M

    dist_descent_nm = min(MISSION_RANGE_NM * 0.4, (CRUISE_ALT_FT / 1000.0) * DESCENT_NM_PER_1000FT)
    dist_cruise_nm = MISSION_RANGE_NM - dist_climb_nm - dist_descent_nm
    if dist_cruise_nm <= 0.0:
        raise ValueError("Invalid distance budget: cruise distance <= 0.")

    v_cruise = CRUISE_KTAS * KTAS_TO_MPS
    t_cruise_hr = (dist_cruise_nm * NM_TO_M) / (v_cruise * 3600.0)

    # Segments: (name, total_hr, dt_hr, v_mps, roc_mps, p_const_kw, hyb_active, cool_active, is_cruise)
    raw_segments = [
        ("Taxi_Out", 0.10, 0.05, 0.0,      0.0,   250.0, False, False, False),
        ("Climb",    t_climb_hr, max(0.02, t_climb_hr / 6.0), v_climb, roc, 0.0, True, True, False),
        ("Cruise",   t_cruise_hr, max(0.05, t_cruise_hr / 10.0), v_cruise, 0.0, 0.0, False, False, True),
        ("Descent",  DESCENT_TIME_HR, 0.05, v_cruise * 0.8, -(CRUISE_ALT_FT * 0.3048) / (DESCENT_TIME_HR * 3600.0), 450.0, False, False, False),
        ("Taxi_In",  0.05, 0.05, 0.0,      0.0,   200.0, False, False, False),
    ]

    steps = []
    for name, dur_hr, dt_hr, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise in raw_segments:
        n_sub = max(1, int(round(dur_hr / dt_hr)))
        dt_actual = dur_hr / n_sub
        for _ in range(n_sub):
            steps.append((name, dt_actual, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise))

    return {
        "steps": steps,
        "dist_climb_nm": dist_climb_nm,
        "dist_cruise_nm": dist_cruise_nm,
        "dist_descent_nm": dist_descent_nm,
        "dist_cruise_m": dist_cruise_nm * NM_TO_M,
    }


def part_load_sfc(base_sfc: float, load_fraction: float) -> float:
    """Part-load SFC model: slight penalty when running well below rated power."""
    lf = max(0.20, min(1.10, load_fraction))
    return base_sfc * (1.0 + 0.18 * ((0.85 - lf) ** 2))


def check_oei_climb(mass_kg: float, engine_scale: float) -> bool:
    """Twin-engine OEI check with 1 engine inoperative and 0 electric boost credit."""
    avail_oei_kw = BASE_ENG_TOTAL_KW * engine_scale * (1.0 / NUM_ENGINES)
    roc_oei_mps = MIN_OEI_CLIMB_FPM * 0.00508
    v_oei_mps = MIN_OEI_CLIMB_KTAS * KTAS_TO_MPS
    req_oei_kw = (mass_kg * G_MPS2 * (roc_oei_mps + v_oei_mps / L_OVER_D_CRUISE)) / (ETA_P_CLIMB * 1000.0)
    return avail_oei_kw >= req_oei_kw


def simulate_case(
    power_split: float = 0.0,
    engine_scale: float = 1.0,
    pack_wh_per_kg: float = 400.0,
    max_iter: int = 80,
    tol_kg: float = 0.25,
) -> dict:
    """
    Jointly iterate mission fuel, reserve fuel, battery mass, motor/inverter mass,
    and TMS mass at fixed payload and fixed 400 NM range.
    """
    mission = build_mission_steps()
    steps = mission["steps"]
    dist_cruise_m = mission["dist_cruise_m"]

    rated_turbine_kw = BASE_ENG_TOTAL_KW * engine_scale
    turbine_mass_kg = BASE_ENG_MASS_KG * (engine_scale ** ENG_MASS_EXP)
    delta_turbine_mass_kg = turbine_mass_kg - BASE_ENG_MASS_KG
    peak_elec_shaft_kw = BASE_ENG_TOTAL_KW * power_split if power_split > 0.0 else 0.0

    # Initial guesses for coupled variables
    fuel_mission_kg = TARGET_BLOCK_FUEL_KG
    installed_bat_kwh = 0.0 if power_split == 0.0 else 150.0
    peak_heat_kw = 0.0

    converged = False
    soc_trace = []
    min_soc_seen = 1.0
    fuel_climb_kg = 0.0
    fuel_cruise_kg = 0.0
    fuel_other_kg = 0.0
    elec_energy_drawn_kwh = 0.0

    for it in range(1, max_iter + 1):
        reserve_fuel_kg = RESERVE_FRACTION * fuel_mission_kg
        motor_inv_mass_kg = peak_elec_shaft_kw * MOTOR_INV_KG_PER_KW
        tms_mass_kg = peak_heat_kw * TMS_KG_PER_KW_HEAT
        bat_mass_kg = (installed_bat_kwh * 1000.0) / pack_wh_per_kg if installed_bat_kwh > 0.0 else 0.0

        m_to_kg = (
            OEW_BASE_KG
            + delta_turbine_mass_kg
            + motor_inv_mass_kg
            + tms_mass_kg
            + bat_mass_kg
            + PAYLOAD_FIXED_KG
            + fuel_mission_kg
            + reserve_fuel_kg
        )

        curr_mass_kg = m_to_kg
        soc = 1.0
        soc_trace = []
        min_soc_seen = 1.0
        fuel_climb_kg = 0.0
        fuel_cruise_kg = 0.0
        fuel_other_kg = 0.0
        elec_energy_drawn_kwh = 0.0
        max_heat_step_kw = 0.0

        for name, dt_hr, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise in steps:
            if is_cruise:
                p_shaft_req_kw = (curr_mass_kg * G_MPS2 * v_mps) / (ETA_P_CRUISE * L_OVER_D_CRUISE * 1000.0)
            elif roc_mps > 0.0:
                p_shaft_req_kw = (curr_mass_kg * G_MPS2 * (roc_mps + v_mps / L_OVER_D_CRUISE)) / (ETA_P_CLIMB * 1000.0)
            else:
                p_shaft_req_kw = p_const_kw

            # Active heat & cooling drag apply only when cool_act is True
            if cool_act and power_split > 0.0 and soc > MIN_SOC_LIMIT:
                p_elec_try_kw = min(peak_elec_shaft_kw, p_shaft_req_kw * power_split)
                p_elec_bus_kw = p_elec_try_kw / ELEC_DRIVE_EFF
                heat_step_kw = p_elec_bus_kw * ((1.0 - ELEC_DRIVE_EFF) + BATTERY_LOSS_FRACTION)
            else:
                p_elec_try_kw = 0.0
                heat_step_kw = 0.0

            max_heat_step_kw = max(max_heat_step_kw, heat_step_kw)
            p_shaft_eff_kw = p_shaft_req_kw * (1.0 + COOLING_POWER_PENALTY_PER_KW * heat_step_kw)

            if hyb_act and power_split > 0.0 and soc > MIN_SOC_LIMIT:
                p_elec_kw = min(peak_elec_shaft_kw, p_shaft_eff_kw * power_split)
                bat_kwh_step = (p_elec_kw * dt_hr) / ELEC_DRIVE_EFF
                # Enforce EoL capacity retention and MIN_SOC_LIMIT
                usable_cap_kwh = max(1e-6, installed_bat_kwh * EOL_CAPACITY_RETENTION)
                delta_soc = bat_kwh_step / usable_cap_kwh
                if (soc - delta_soc) < MIN_SOC_LIMIT:
                    allowed_delta_soc = max(0.0, soc - MIN_SOC_LIMIT)
                    bat_kwh_step = allowed_delta_soc * usable_cap_kwh
                    p_elec_kw = (bat_kwh_step * ELEC_DRIVE_EFF) / max(1e-9, dt_hr)
                    soc = MIN_SOC_LIMIT
                else:
                    soc -= delta_soc
                elec_energy_drawn_kwh += bat_kwh_step
                p_turb_kw = max(0.0, p_shaft_eff_kw - p_elec_kw)
            else:
                p_elec_kw = 0.0
                p_turb_kw = p_shaft_eff_kw

            min_soc_seen = min(min_soc_seen, soc)
            soc_trace.append(round(soc * 100.0, 1))

            lf = p_turb_kw / max(1.0, rated_turbine_kw)
            sfc_eff = part_load_sfc(SFC_BASE_KG_KWH, lf)

            if is_cruise:
                # Breguet formula with eta_p counted once
                c_si = sfc_eff / 3.6e6
                # Distance fraction of this cruise step
                step_dist_m = dist_cruise_m * (dt_hr / ((mission["dist_cruise_nm"] * NM_TO_M) / (CRUISE_KTAS * KTAS_TO_MPS * 3600.0)))
                # Effective L/D adjusted for turbine share of cruise shaft power
                ld_eff = L_OVER_D_CRUISE * (p_shaft_eff_kw / max(1e-3, p_turb_kw))
                m_end_step = curr_mass_kg * math.exp(-(G_MPS2 * c_si * step_dist_m) / (ETA_P_CRUISE * ld_eff))
                f_step = max(0.0, curr_mass_kg - m_end_step)
                fuel_cruise_kg += f_step
            else:
                f_step = p_turb_kw * dt_hr * sfc_eff
                if roc_mps > 0.0:
                    fuel_climb_kg += f_step
                else:
                    fuel_other_kg += f_step

            curr_mass_kg = max(OEW_BASE_KG + PAYLOAD_FIXED_KG, curr_mass_kg - f_step)

        new_fuel_mission_kg = fuel_climb_kg + fuel_cruise_kg + fuel_other_kg
        new_installed_bat_kwh = (
            0.0
            if power_split == 0.0
            else elec_energy_drawn_kwh / ((1.0 - MIN_SOC_LIMIT) * EOL_CAPACITY_RETENTION)
        )
        new_peak_heat_kw = max_heat_step_kw

        diff_fuel = abs(new_fuel_mission_kg - fuel_mission_kg)
        diff_bat = abs(new_installed_bat_kwh - installed_bat_kwh)

        fuel_mission_kg = new_fuel_mission_kg
        installed_bat_kwh = new_installed_bat_kwh
        peak_heat_kw = new_peak_heat_kw

        if diff_fuel < tol_kg and diff_bat < 0.5:
            converged = True
            break

    final_reserve_kg = RESERVE_FRACTION * fuel_mission_kg
    final_bat_mass_kg = (installed_bat_kwh * 1000.0) / pack_wh_per_kg if installed_bat_kwh > 0.0 else 0.0
    final_motor_inv_kg = peak_elec_shaft_kw * MOTOR_INV_KG_PER_KW
    final_tms_kg = peak_heat_kw * TMS_KG_PER_KW_HEAT
    final_m_to_kg = (
        OEW_BASE_KG
        + delta_turbine_mass_kg
        + final_motor_inv_kg
        + final_tms_kg
        + final_bat_mass_kg
        + PAYLOAD_FIXED_KG
        + fuel_mission_kg
        + final_reserve_kg
    )

    mtow_ok = final_m_to_kg <= MTOW_KG
    oei_ok = check_oei_climb(final_m_to_kg, engine_scale)

    payload_tonnes = PAYLOAD_FIXED_KG / 1000.0
    range_km = MISSION_RANGE_NM * (NM_TO_M / 1000.0)
    payload_km = payload_tonnes * range_km

    # Total propulsion energy: Jet A-1 (~43.0 MJ/kg) + electrical battery energy (3.6 MJ/kWh)
    total_energy_mj = fuel_mission_kg * 43.0 + elec_energy_drawn_kwh * 3.6
    g_fuel_per_t_km = (fuel_mission_kg * 1000.0) / payload_km
    mj_per_t_km = total_energy_mj / payload_km

    return {
        "converged": converged,
        "iters": it,
        "mtow_ok": mtow_ok,
        "oei_ok": oei_ok,
        "feasible": mtow_ok and oei_ok,
        "split_%": round(power_split * 100.0, 1),
        "eng_scale": engine_scale,
        "pack_Wh_kg": pack_wh_per_kg,
        "bat_kWh": round(installed_bat_kwh, 1),
        "bat_kg": round(final_bat_mass_kg, 1),
        "tms_kg": round(final_tms_kg, 1),
        "m_TO_kg": round(final_m_to_kg, 1),
        "mtow_margin_kg": round(MTOW_KG - final_m_to_kg, 1),
        "fuel_kg": round(fuel_mission_kg, 1),
        "g_fuel_t_km": round(g_fuel_per_t_km, 1),
        "MJ_t_km": round(mj_per_t_km, 2),
        "min_SoC_%": round(min_soc_seen * 100.0, 1),
        "soc_trace": soc_trace,
    }


def run_study(out_dir: str = "se_outputs"):
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    base = simulate_case(power_split=0.0, engine_scale=1.0, pack_wh_per_kg=400.0)
    base_fuel = base["fuel_kg"]
    base_mj = base["MJ_t_km"]

    rows = []
    for pack_wh_kg in [250.0, 400.0, 600.0]:
        for eng_scale in [1.00, 0.85, 0.75]:
            for split in [0.0, 0.15, 0.25]:
                r = simulate_case(
                    power_split=split,
                    engine_scale=eng_scale,
                    pack_wh_per_kg=pack_wh_kg,
                )
                r["fuel_delta_%"] = round(((r["fuel_kg"] - base_fuel) / base_fuel) * 100.0, 2)
                r["MJ_delta_%"] = round(((r["MJ_t_km"] - base_mj) / base_mj) * 100.0, 2)
                rows.append(r)

    df = pd.DataFrame(rows)
    cols = [
        "feasible", "mtow_ok", "oei_ok", "pack_Wh_kg", "eng_scale", "split_%",
        "bat_kWh", "bat_kg", "tms_kg", "m_TO_kg", "mtow_margin_kg",
        "fuel_kg", "fuel_delta_%", "g_fuel_t_km", "MJ_t_km", "MJ_delta_%", "min_SoC_%",
    ]
    df_view = df[cols]

    print("=== ZERO-BATTERY BASELINE ===")
    print(f"m_TO={base['m_TO_kg']} kg (margin={base['mtow_margin_kg']} kg), fuel={base['fuel_kg']} kg "
          f"(vs {TARGET_BLOCK_FUEL_KG} kg target: {((base['fuel_kg']-TARGET_BLOCK_FUEL_KG)/TARGET_BLOCK_FUEL_KG)*100:+.1f}%), "
          f"g/(t*km)={base['g_fuel_t_km']}, MJ/(t*km)={base['MJ_t_km']}, OEI_OK={base['oei_ok']}")

    print("\n=== FIXED-PAYLOAD (6,650 kg), FIXED-RANGE (400 NM) TRADE SWEEP ===")
    print(df_view.to_string(index=False))

    df_view.to_csv(out_path / "trade_sweep_results.csv", index=False)
    print(f"\nSaved results to {out_path / 'trade_sweep_results.csv'}")


if __name__ == "__main__":
    run_study()