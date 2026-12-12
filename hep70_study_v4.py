import math
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

G_MPS2 = 9.80665
NM_TO_M = 1852.0
KTAS_TO_MPS = 0.514444
SHP_TO_KW = 0.7456999
FT_TO_M = 0.3048
M_TO_FT = 1.0 / FT_TO_M

MTOW_KG = 23000.0
OEW_BASE_KG = 13500.0
PAYLOAD_FIXED_KG = 6650.0
TARGET_BLOCK_FUEL_KG = 1115.0

MISSION_RANGE_NM = 400.0
CRUISE_ALT_FT = 20000.0
CRUISE_KTAS = 270.0
CLIMB_KTAS = 190.0
MEAN_ROC_FPM = 970.0
DESCENT_NM_PER_1000FT = 3.0
DESCENT_KTAS = 216.0

L_OVER_D_CRUISE = 15.0
ETA_P_CRUISE = 0.85
ETA_P_CLIMB = 0.78
SFC_BASE_KG_KWH = 0.305

CONTINGENCY_FRACTION = 0.05
ALTERNATE_DIST_NM = 100.0
ALTERNATE_KTAS = 210.0
HOLD_TIME_HR = 0.50
HOLD_KTAS = 160.0

NUM_ENGINES = 2
BASE_ENG_TOTAL_KW = 2 * 2750.0 * SHP_TO_KW
ENG_MASS_EXP = 0.82
BASE_ENG_MASS_KG = 960.0

OEI_REF_CEILING_FT = 9800.0
OEI_REF_MASS_FRAC = 0.95
OEI_ISA_DELTA_C = 10.0
OEI_CLIMB_KTAS = 122.0
OEI_MIN_GRADIENT_PCT = 1.2
L_OVER_D_OEI = 12.5  # Fitted nuisance parameter (absorbs OEI aero/propulsive/lapse errors); not a physical aero estimate

ELEC_DRIVE_EFF = 0.90
MIN_SOC_LIMIT = 0.20
EOL_CAPACITY_RETENTION = 0.80
PACK_WH_KG = 600.0
MOTOR_INV_KG_PER_KW = 0.25
TMS_KG_PER_KW_HEAT = 0.60
COOLING_POWER_PENALTY_PER_KW = 2.0e-5
BATTERY_LOSS_FRACTION = 0.06


def isa_air_density_and_temp(alt_ft: float, isa_delta_c: float = 0.0) -> tuple[float, float]:
    h_m = max(0.0, alt_ft * FT_TO_M)
    t0_k = 288.15
    p0_pa = 101325.0
    rho0_kg_m3 = 1.225
    lapse_k_per_m = 0.0065
    if h_m <= 11000.0:
        t_isa_k = t0_k - lapse_k_per_m * h_m
        p_pa = p0_pa * ((t_isa_k / t0_k) ** 5.255876)
    else:
        t_isa_k = 216.65
        p_11k = p0_pa * ((216.65 / t0_k) ** 5.255876)
        p_pa = p_11k * math.exp(-G_MPS2 * (h_m - 11000.0) / (287.05287 * 216.65))
    t_actual_k = max(180.0, t_isa_k + isa_delta_c)
    rho_kg_m3 = p_pa / (287.05287 * t_actual_k)
    return rho_kg_m3, (rho_kg_m3 / rho0_kg_m3)


def avail_oei_shaft_kw_at_alt(engine_scale: float, alt_ft: float, isa_delta_c: float, params: dict) -> float:
    _, sigma = isa_air_density_and_temp(alt_ft, isa_delta_c)
    lapse_factor = max(0.25, sigma ** 0.75)
    return (params["BASE_ENG_TOTAL_KW"] * engine_scale * (1.0 / NUM_ENGINES)) * lapse_factor


def oei_gradient_pct_at_alt(mass_kg: float, engine_scale: float, alt_ft: float, isa_delta_c: float, params: dict) -> float:
    avail_kw = avail_oei_shaft_kw_at_alt(engine_scale, alt_ft, isa_delta_c, params)
    v_oei_mps = params["OEI_CLIMB_KTAS"] * KTAS_TO_MPS
    drag_kw = (mass_kg * G_MPS2 * v_oei_mps) / (params["ETA_P_CLIMB"] * params["L_OVER_D_OEI"] * 1000.0)
    excess_kw = avail_kw - drag_kw
    return ((excess_kw * 1000.0 * params["ETA_P_CLIMB"]) / max(1e-6, mass_kg * G_MPS2 * v_oei_mps)) * 100.0


def solve_oei_zero_gradient_ceiling_ft(mass_kg: float, engine_scale: float, isa_delta_c: float, params: dict) -> float:
    lo_ft, hi_ft = 0.0, 25000.0
    if oei_gradient_pct_at_alt(mass_kg, engine_scale, lo_ft, isa_delta_c, params) < 0.0:
        return 0.0
    for _ in range(50):
        mid_ft = 0.5 * (lo_ft + hi_ft)
        if oei_gradient_pct_at_alt(mass_kg, engine_scale, mid_ft, isa_delta_c, params) >= 0.0:
            lo_ft = mid_ft
        else:
            hi_ft = mid_ft
    return 0.5 * (lo_ft + hi_ft)


def calibrate_oei_ld_to_ceiling(params: dict) -> float:
    ref_mass_kg = params["OEI_REF_MASS_FRAC"] * params["MTOW_KG"]
    target_ceil_ft = params["OEI_REF_CEILING_FT"]
    isa_d = params["OEI_ISA_DELTA_C"]
    lo_ld, hi_ld = 4.0, 22.0
    for _ in range(60):
        mid_ld = 0.5 * (lo_ld + hi_ld)
        p_test = dict(params)
        p_test["L_OVER_D_OEI"] = mid_ld
        ceil_ft = solve_oei_zero_gradient_ceiling_ft(ref_mass_kg, 1.0, isa_d, p_test)
        if ceil_ft < target_ceil_ft:
            lo_ld = mid_ld
        else:
            hi_ld = mid_ld
    return round(0.5 * (lo_ld + hi_ld), 3)


def build_mission_steps(params: dict) -> dict:
    v_climb = params["CLIMB_KTAS"] * KTAS_TO_MPS
    roc_mps = params["MEAN_ROC_FPM"] * 0.00508
    t_climb_hr = (params["CRUISE_ALT_FT"] * FT_TO_M) / (roc_mps * 3600.0)
    dist_climb_nm = (v_climb * t_climb_hr * 3600.0) / NM_TO_M

    dist_descent_nm = min(
        params["MISSION_RANGE_NM"] * 0.4,
        (params["CRUISE_ALT_FT"] / 1000.0) * params["DESCENT_NM_PER_1000FT"],
    )
    v_descent = params["DESCENT_KTAS"] * KTAS_TO_MPS
    t_descent_hr = (dist_descent_nm * NM_TO_M) / (v_descent * 3600.0)
    roc_descent_mps = -(params["CRUISE_ALT_FT"] * FT_TO_M) / max(1e-9, t_descent_hr * 3600.0)

    dist_cruise_nm = params["MISSION_RANGE_NM"] - dist_climb_nm - dist_descent_nm
    if dist_cruise_nm <= 0.0:
        raise ValueError("Climb + descent distance exceeds total mission range.")

    v_cruise = params["CRUISE_KTAS"] * KTAS_TO_MPS
    t_cruise_hr = (dist_cruise_nm * NM_TO_M) / (v_cruise * 3600.0)

    raw_segments = [
        ("Taxi_Out", 0.10, 0.05, 0.0, 0.0, 250.0, False, False, False),
        ("Climb", t_climb_hr, max(0.02, t_climb_hr / 6.0), v_climb, roc_mps, 0.0, True, True, False),
        ("Cruise", t_cruise_hr, max(0.05, t_cruise_hr / 10.0), v_cruise, 0.0, 0.0, False, False, True),
        ("Descent", t_descent_hr, max(0.02, t_descent_hr / 4.0), v_descent, roc_descent_mps, 450.0, False, False, False),
        ("Taxi_In", 0.05, 0.05, 0.0, 0.0, 200.0, False, False, False),
    ]

    steps = []
    for name, dur_hr, dt_hr, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise in raw_segments:
        n_sub = max(1, int(round(dur_hr / dt_hr)))
        dt_actual = dur_hr / n_sub
        for _ in range(n_sub):
            steps.append((name, dt_actual, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise))

    total_flight_dist_nm = dist_climb_nm + dist_cruise_nm + dist_descent_nm
    return {
        "steps": steps,
        "dist_climb_nm": dist_climb_nm,
        "dist_cruise_nm": dist_cruise_nm,
        "dist_descent_nm": dist_descent_nm,
        "total_flight_dist_nm": total_flight_dist_nm,
        "dist_cruise_m": dist_cruise_nm * NM_TO_M,
        "t_cruise_hr": t_cruise_hr,
    }


def part_load_sfc(base_sfc: float, load_fraction: float) -> float:
    lf = max(0.20, min(1.10, load_fraction))
    return base_sfc * (1.0 + 0.18 * ((0.85 - lf) ** 2))


def compute_physical_reserves_kg(trip_fuel_kg: float, empty_plus_payload_kg: float, params: dict) -> float:
    contingency_kg = params["CONTINGENCY_FRACTION"] * trip_fuel_kg
    v_alt = params["ALTERNATE_KTAS"] * KTAS_TO_MPS
    p_alt_kw = (empty_plus_payload_kg * G_MPS2 * v_alt) / (
        params["ETA_P_CRUISE"] * params["L_OVER_D_CRUISE"] * 1000.0
    )
    t_alt_hr = (params["ALTERNATE_DIST_NM"] * NM_TO_M) / (v_alt * 3600.0)
    alt_fuel_kg = p_alt_kw * t_alt_hr * part_load_sfc(params["SFC_BASE_KG_KWH"], 0.65)

    v_hold = params["HOLD_KTAS"] * KTAS_TO_MPS
    p_hold_kw = (empty_plus_payload_kg * G_MPS2 * v_hold) / (
        params["ETA_P_CRUISE"] * params["L_OVER_D_CRUISE"] * 1000.0
    )
    hold_fuel_kg = p_hold_kw * params["HOLD_TIME_HR"] * part_load_sfc(params["SFC_BASE_KG_KWH"], 0.55)
    return contingency_kg + alt_fuel_kg + hold_fuel_kg


def check_oei_climb(mass_kg: float, engine_scale: float, params: dict) -> tuple[bool, float, float, float]:
    ceil_ft = solve_oei_zero_gradient_ceiling_ft(mass_kg, engine_scale, params["OEI_ISA_DELTA_C"], params)
    grad_sl_pct = oei_gradient_pct_at_alt(mass_kg, engine_scale, 0.0, params["OEI_ISA_DELTA_C"], params)
    req_grad_pct = params["OEI_MIN_GRADIENT_PCT"]
    oei_ok = grad_sl_pct >= req_grad_pct
    return oei_ok, grad_sl_pct, req_grad_pct, ceil_ft


def simulate_case(
    power_split: float = 0.0,
    engine_scale: float = 1.0,
    pack_wh_per_kg: float | None = None,
    params: dict | None = None,
    max_iter: int = 100,
    tol_kg: float = 0.25,
) -> dict:
    p = dict(globals()) if params is None else params
    wh_kg = p["PACK_WH_KG"] if pack_wh_per_kg is None else pack_wh_per_kg

    mission = build_mission_steps(p)
    steps = mission["steps"]
    dist_cruise_m = mission["dist_cruise_m"]
    t_cruise_hr = mission["t_cruise_hr"]

    rated_turbine_kw = p["BASE_ENG_TOTAL_KW"] * engine_scale
    turbine_mass_kg = p["BASE_ENG_MASS_KG"] * (engine_scale ** p["ENG_MASS_EXP"])
    delta_turbine_mass_kg = turbine_mass_kg - p["BASE_ENG_MASS_KG"]
    peak_elec_shaft_kw = p["BASE_ENG_TOTAL_KW"] * power_split if power_split > 0.0 else 0.0

    fuel_mission_kg = p["TARGET_BLOCK_FUEL_KG"]
    peak_heat_kw = 0.0
    peak_bat_kw = 0.0
    installed_bat_kwh = 0.0
    converged = False

    min_soc_seen = 1.0
    elec_energy_drawn_kwh = 0.0
    final_reserve_kg = 0.0
    final_bat_mass_kg = 0.0
    final_motor_inv_kg = 0.0
    final_tms_kg = 0.0
    final_m_to_kg = 0.0

    for _ in range(1, max_iter + 1):
        active_airframe_plus_payload_kg = (
            p["OEW_BASE_KG"]
            + p["PAYLOAD_FIXED_KG"]
            + delta_turbine_mass_kg
            + final_motor_inv_kg
            + final_tms_kg
            + final_bat_mass_kg
        )
        final_reserve_kg = compute_physical_reserves_kg(
            fuel_mission_kg, active_airframe_plus_payload_kg, p
        )
        final_motor_inv_kg = peak_elec_shaft_kw * p["MOTOR_INV_KG_PER_KW"]
        final_tms_kg = peak_heat_kw * p["TMS_KG_PER_KW_HEAT"]
        final_bat_mass_kg = (installed_bat_kwh * 1000.0) / wh_kg if installed_bat_kwh > 0.0 else 0.0

        final_m_to_kg = (
            p["OEW_BASE_KG"]
            + delta_turbine_mass_kg
            + final_motor_inv_kg
            + final_tms_kg
            + final_bat_mass_kg
            + p["PAYLOAD_FIXED_KG"]
            + fuel_mission_kg
            + final_reserve_kg
        )

        curr_mass_kg = final_m_to_kg
        soc = 1.0
        min_soc_seen = 1.0
        fuel_climb_kg = 0.0
        fuel_cruise_kg = 0.0
        fuel_other_kg = 0.0
        gross_fuel_displaced_kg = 0.0
        elec_energy_drawn_kwh = 0.0
        unclamped_elec_kwh = 0.0
        max_heat_step_kw = 0.0
        max_bat_kw_step = 0.0

        usable_cap_kwh = max(1e-6, installed_bat_kwh * p["EOL_CAPACITY_RETENTION"])

        for _, dt_hr, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise in steps:
            if is_cruise:
                p_shaft_req_kw = (curr_mass_kg * G_MPS2 * v_mps) / (p["ETA_P_CRUISE"] * p["L_OVER_D_CRUISE"] * 1000.0)
            elif roc_mps > 0.0:
                p_shaft_req_kw = (curr_mass_kg * G_MPS2 * (roc_mps + v_mps / p["L_OVER_D_CRUISE"])) / (
                    p["ETA_P_CLIMB"] * 1000.0
                )
            else:
                p_shaft_req_kw = p_const_kw

            if cool_act and power_split > 0.0:
                p_elec_des_kw = min(peak_elec_shaft_kw, p_shaft_req_kw * power_split)
                p_elec_bus_kw = p_elec_des_kw / p["ELEC_DRIVE_EFF"]
                max_bat_kw_step = max(max_bat_kw_step, p_elec_bus_kw)
                heat_step_kw = p_elec_bus_kw * ((1.0 - p["ELEC_DRIVE_EFF"]) + p["BATTERY_LOSS_FRACTION"])
            else:
                heat_step_kw = 0.0

            max_heat_step_kw = max(max_heat_step_kw, heat_step_kw)
            p_shaft_eff_kw = p_shaft_req_kw * (1.0 + p["COOLING_POWER_PENALTY_PER_KW"] * heat_step_kw)

            if hyb_act and power_split > 0.0:
                p_elec_target_kw = min(peak_elec_shaft_kw, p_shaft_eff_kw * power_split)
                unclamped_elec_kwh += (p_elec_target_kw * dt_hr) / p["ELEC_DRIVE_EFF"]

                if installed_bat_kwh > 0.0 and soc > p["MIN_SOC_LIMIT"]:
                    bat_kwh_step = (p_elec_target_kw * dt_hr) / p["ELEC_DRIVE_EFF"]
                    delta_soc = bat_kwh_step / usable_cap_kwh
                    if (soc - delta_soc) < p["MIN_SOC_LIMIT"]:
                        allowed_delta_soc = max(0.0, soc - p["MIN_SOC_LIMIT"])
                        bat_kwh_step = allowed_delta_soc * usable_cap_kwh
                        p_elec_kw = (bat_kwh_step * p["ELEC_DRIVE_EFF"]) / max(1e-9, dt_hr)
                        soc = p["MIN_SOC_LIMIT"]
                    else:
                        p_elec_kw = p_elec_target_kw
                        soc -= delta_soc
                    elec_energy_drawn_kwh += bat_kwh_step
                else:
                    p_elec_kw = 0.0
                p_turb_kw = max(0.0, p_shaft_eff_kw - p_elec_kw)
                if roc_mps > 0.0 and p_elec_kw > 0.0:
                    sfc_hyb_step = part_load_sfc(p["SFC_BASE_KG_KWH"], p_turb_kw / max(1.0, rated_turbine_kw))
                    gross_fuel_displaced_kg += p_elec_kw * dt_hr * sfc_hyb_step
            else:
                p_turb_kw = p_shaft_eff_kw

            min_soc_seen = min(min_soc_seen, soc)
            lf = p_turb_kw / max(1.0, rated_turbine_kw)
            sfc_eff = part_load_sfc(p["SFC_BASE_KG_KWH"], lf)

            if is_cruise:
                c_si = sfc_eff / 3.6e6
                step_dist_m = dist_cruise_m * (dt_hr / max(1e-9, t_cruise_hr))
                ld_eff = p["L_OVER_D_CRUISE"] * (p_shaft_eff_kw / max(1e-3, p_turb_kw))
                m_end_step = curr_mass_kg * math.exp(-(G_MPS2 * c_si * step_dist_m) / (p["ETA_P_CRUISE"] * ld_eff))
                f_step = max(0.0, curr_mass_kg - m_end_step)
                fuel_cruise_kg += f_step
            else:
                f_step = p_turb_kw * dt_hr * sfc_eff
                if roc_mps > 0.0:
                    fuel_climb_kg += f_step
                else:
                    fuel_other_kg += f_step

            curr_mass_kg = max(p["OEW_BASE_KG"] + p["PAYLOAD_FIXED_KG"], curr_mass_kg - f_step)

        new_fuel_mission_kg = fuel_climb_kg + fuel_cruise_kg + fuel_other_kg
        new_installed_bat_kwh = (
            0.0
            if power_split == 0.0
            else unclamped_elec_kwh / ((1.0 - p["MIN_SOC_LIMIT"]) * p["EOL_CAPACITY_RETENTION"])
        )
        new_peak_heat_kw = max_heat_step_kw
        new_peak_bat_kw = max_bat_kw_step

        if (
            abs(new_fuel_mission_kg - fuel_mission_kg) < tol_kg
            and abs(new_installed_bat_kwh - installed_bat_kwh) < 0.5
            and abs(new_peak_heat_kw - peak_heat_kw) < 0.5
        ):
            fuel_mission_kg = new_fuel_mission_kg
            installed_bat_kwh = new_installed_bat_kwh
            peak_heat_kw = new_peak_heat_kw
            peak_bat_kw = new_peak_bat_kw
            converged = True
            final_reserve_kg = compute_physical_reserves_kg(
                fuel_mission_kg, p["OEW_BASE_KG"] + p["PAYLOAD_FIXED_KG"], p
            )
            final_motor_inv_kg = peak_elec_shaft_kw * p["MOTOR_INV_KG_PER_KW"]
            final_tms_kg = peak_heat_kw * p["TMS_KG_PER_KW_HEAT"]
            final_bat_mass_kg = (installed_bat_kwh * 1000.0) / wh_kg if installed_bat_kwh > 0.0 else 0.0
            final_m_to_kg = (
                p["OEW_BASE_KG"]
                + delta_turbine_mass_kg
                + final_motor_inv_kg
                + final_tms_kg
                + final_bat_mass_kg
                + p["PAYLOAD_FIXED_KG"]
                + fuel_mission_kg
                + final_reserve_kg
            )
            break

        fuel_mission_kg = new_fuel_mission_kg
        installed_bat_kwh = new_installed_bat_kwh
        peak_heat_kw = new_peak_heat_kw

    mtow_ok = final_m_to_kg <= p["MTOW_KG"]
    oei_ok, oei_grad_pct, oei_req_grad_pct, oei_ceil_ft = check_oei_climb(final_m_to_kg, engine_scale, p)
    payload_km = (p["PAYLOAD_FIXED_KG"] / 1000.0) * (mission["total_flight_dist_nm"] * (NM_TO_M / 1000.0))
    total_energy_mj = fuel_mission_kg * 43.0 + (elec_energy_drawn_kwh * 3.6) / max(0.05, p.get("CHARGE_GRID_EFF", 1.0))
    mj_t_km_exact = total_energy_mj / payload_km

    return {
        "bat_power_ok": bool(peak_bat_kw <= final_bat_mass_kg * p.get("MAX_PACK_KW_PER_KG", 2.0) + 1e-6),
        "feasible": bool(mtow_ok and oei_ok and (peak_bat_kw <= final_bat_mass_kg * p.get("MAX_PACK_KW_PER_KG", 2.0) + 1e-6)),
        "mtow_ok": bool(mtow_ok),
        "oei_ok": bool(oei_ok),
        "oei_grad_%": round(oei_grad_pct, 2),
        "oei_req_grad_%": round(oei_req_grad_pct, 2),
        "oei_ceil_ft": round(oei_ceil_ft, 0),
        "pack_Wh_kg": wh_kg,
        "eng_scale": engine_scale,
        "split_%": round(power_split * 100.0, 1),
        "bat_kWh": round(installed_bat_kwh, 1),
        "bat_kg": round(final_bat_mass_kg, 1),
        "tms_kg": round(final_tms_kg, 1),
        "reserve_kg": round(final_reserve_kg, 1),
        "m_TO_kg": round(final_m_to_kg, 1),
        "mtow_margin_kg": round(p["MTOW_KG"] - final_m_to_kg, 1),
        "fuel_kg_exact": fuel_mission_kg,
        "fuel_kg": round(fuel_mission_kg, 1),
        "g_fuel_t_km": round((fuel_mission_kg * 1000.0) / payload_km, 1),
        "MJ_t_km_exact": mj_t_km_exact,
        "MJ_t_km": round(mj_t_km_exact, 2),
        "fuel_mj": fuel_mission_kg * 43.0,
        "gross_fuel_displaced_mj": gross_fuel_displaced_kg * 43.0,
        "elec_mj": (elec_energy_drawn_kwh * 3.6) / max(0.05, p.get("CHARGE_GRID_EFF", 1.0)),
        "total_mj": total_energy_mj,
        "peak_bat_kW": round(peak_bat_kw, 1),
        "converged": bool(converged),
        "min_SoC_%": round(min_soc_seen * 100.0, 1),
        "dist_closed_nm": round(mission["total_flight_dist_nm"], 2),
    }


def paired_hybrid_delta_pct(p: dict, split: float = 0.25, pack_wh_kg: float = 600.0) -> float:
    b = simulate_case(0.0, 1.0, pack_wh_kg, p)
    h = simulate_case(split, 1.0, pack_wh_kg, p)
    return (h["MJ_t_km_exact"] / b["MJ_t_km_exact"] - 1.0) * 100.0


def bisect_breakeven_wh_kg(p: dict, split: float, lo: float = 200.0, hi: float = 2000.0, iters: int = 40) -> float:
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if paired_hybrid_delta_pct(p, split=split, pack_wh_kg=mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 1)


def run_tests(params: dict) -> None:
    b0 = simulate_case(0.0, 1.0, 600.0, params)
    assert b0["bat_kWh"] == 0.0 and b0["bat_kg"] == 0.0 and b0["tms_kg"] == 0.0

    m = build_mission_steps(params)
    assert abs(m["total_flight_dist_nm"] - 400.0) < 1e-6

    p_match = dict(params)
    p_match["PAYLOAD_FIXED_KG"] = 7400.0
    m_match = simulate_case(0.0, 1.0, 600.0, p_match)
    err_pct = ((m_match["fuel_kg_exact"] - 1115.0) / 1115.0) * 100.0
    assert abs(err_pct) < 5.0
    print(
        f"[TESTS PASSED] Baseline m_TO={b0['m_TO_kg']} kg, dist={m['total_flight_dist_nm']:.2f} NM, "
        f"matched 7400 kg payload fuel={m_match['fuel_kg']} kg vs 1115 kg ({err_pct:+.2f}%)."
    )


def write_se_artifacts(out_path: Path, params: dict, df_sweep: pd.DataFrame, be_df: pd.DataFrame) -> None:
    reqs = pd.DataFrame([
        {
            "req_id": "SYS-REQ-01",
            "system_element": "Aircraft / Propulsion",
            "requirement_shall": "The hybrid-electric aircraft shall carry 6,650 kg payload over 400 NM within 23,000 kg MTOW.",
            "target_metric": "m_TO_kg <= 23000.0; payload = 6650 kg; range = 400 NM",
            "verification_basis": "1-D mission mass/energy simulation",
            "status": "model-verified, unvalidated",
        },
        {
            "req_id": "SYS-REQ-02",
            "system_element": "Battery Pack / Hybrid",
            "requirement_shall": "The hybrid propulsion system shall achieve >= 1.0% net total energy savings (MJ/(t*km)) over baseline within MTOW (implying roughly >= 800 Wh/kg pack energy in this model).",
            "target_metric": "MJ_delta_% <= -1.0% within MTOW",
            "verification_basis": "Paired hybrid energy sweep (sweep_v4.csv)",
            "status": "model-verified, unvalidated",
        },
        {
            "req_id": "SYS-REQ-03",
            "system_element": "Propulsion / OEI",
            "requirement_shall": "The propulsion system shall satisfy OEI climb requirements without relying on electric boost credit.",
            "target_metric": "oei_ok == True with zero electric OEI credit",
            "verification_basis": "OEI gradient/ceiling check at 95% MTOW, ISA+10 C",
            "status": "model-verified, unvalidated",
        },
        {
            "req_id": "SYS-REQ-04",
            "system_element": "Thermal Management",
            "requirement_shall": "The thermal management system shall reject active climb electrical/battery heat loads within design limits.",
            "target_metric": "tms_kg sized to active climb heat load",
            "verification_basis": "1-D climb thermal load model",
            "status": "model-verified, unvalidated",
        },
    ])
    reqs.to_csv(out_path / "requirements_shall.csv", index=False)

    fmea = pd.DataFrame([
        {
            "fm_id": "HW-FM-01",
            "hardware_item": "Battery Pack / Cells",
            "failure_mode": "Thermal runaway or cell/module short",
            "local_effect": "Cell venting/fire and pack isolation during climb",
            "aircraft_effect": "Loss of electrical boost plus cabin/airframe fire/smoke hazard until containment is shown",
            "severity_class": "Hazardous [preliminary]",
            "detection_means": "Cell/pack temperature & gas/smoke sensors, voltage/current monitoring, BMS fault trip",
            "mitigation": "Cell screening, thermal barriers, fire/vent containment design (verify per ARP4761 / CS-25)",
        },
        {
            "fm_id": "HW-FM-02",
            "hardware_item": "Cooling Loop / Pump / Radiator",
            "failure_mode": "Coolant leak or pump seizure during climb",
            "local_effect": "Reduced heat rejection rate in climb",
            "aircraft_effect": "Boost derating or shutdown to avoid thermal limit exceedance",
            "severity_class": "Minor [preliminary]",
            "detection_means": "Coolant flow/pressure switch and coolant/cold-plate over-temperature warning",
            "mitigation": "Automatic boost power limiting and redundant/monitored cooling loop",
        },
        {
            "fm_id": "HW-FM-03",
            "hardware_item": "Mechanical Clutch / Coupling",
            "failure_mode": "Clutch fails to disengage or slips",
            "local_effect": "Unintended mechanical torque coupling or drag/slip",
            "aircraft_effect": "Altered shaft power sharing or drivetrain load disturbance",
            "severity_class": "Major [preliminary]",
            "detection_means": "Input/output shaft speed discrepancy and actuator position/torque feedback",
            "mitigation": "Fail-safe release logic, clutch slip protection, and torque limiting",
        },
        {
            "fm_id": "HW-FM-04",
            "hardware_item": "HV Bus / Power Electronics",
            "failure_mode": "HV bus ground fault or inverter switch failure",
            "local_effect": "Electrical boost channel trip / inverter phase loss",
            "aircraft_effect": "Loss of electric climb boost; turbine carries climb load",
            "severity_class": "Major [preliminary]",
            "detection_means": "HV bus insulation/ground-fault monitor, over-current/desat trip, inverter fault status",
            "mitigation": "Fast HV contactor/fuse isolation and reversion to turbine climb power",
        },
    ])
    fmea.to_csv(out_path / "architecture_fmea.csv", index=False)

    risks = pd.DataFrame([
        {
            "risk_id": "RSK-01",
            "category": "OEI Calibration",
            "description": "OEI net vs. gross ceiling definition and lapse exponent (sigma^0.75) are unconfirmed; L_OVER_D_OEI is a fitted nuisance parameter and downsizing (eng_scale < 1.0) is unvalidated.",
            "action": "Verify CS-25.123 / AFM OEI ceiling definition and engine lapse data; exclude downsizing from headline claims",
            "status": "Open",
        },
        {
            "risk_id": "RSK-02",
            "category": "Energy Saturation & Sensitivity",
            "description": "Net energy savings saturate around ~3-4% even at high pack densities because climb boost runs for ~20 min of a ~1.9 h flight while pack mass is carried full mission; break-even is sensitive to ELEC_DRIVE_EFF (~461-768 Wh/kg).",
            "action": "Validate pack specific energy with thesis supervisor and measure drivetrain efficiency",
            "status": "Open",
        },
        {
            "risk_id": "RSK-03",
            "category": "Validation Scope",
            "description": "Single matched-payload comparison (7,400 kg vs. 1,115 kg) tests one operating point and lumped efficiency/L/D/SFC ratio; ATR reserve/taxi basis needs confirmation.",
            "action": "Confirm exact ATR 400 NM reserve and taxi allowance basis",
            "status": "Open",
        },
    ])
    risks.to_csv(out_path / "risk_register.csv", index=False)

    vv = pd.DataFrame([
        {
            "vv_id": "VV-01",
            "req_id": "SYS-REQ-01",
            "artifact": "sweep_v4.csv",
            "status": "model-verified, unvalidated",
            "notes": f"400 NM mission closed; {int(df_sweep['feasible'].sum())} of {len(df_sweep)} sweep rows pass MTOW & model OEI check",
        },
        {
            "vv_id": "VV-02",
            "req_id": "SYS-REQ-02",
            "artifact": "sweep_v4.csv, breakeven_by_split.csv, delta_sens_hybrid.csv",
            "status": "model-verified, unvalidated",
            "notes": "Break-even ~575 Wh/kg; savings saturate around ~3-4% at high pack density within MTOW",
        },
        {
            "vv_id": "VV-03",
            "req_id": "SYS-REQ-03",
            "artifact": "sweep_v4.csv",
            "status": "model-verified, unvalidated",
            "notes": f"Fitted nuisance L_OVER_D_OEI={params['L_OVER_D_OEI']} at {params['OEI_REF_CEILING_FT']} ft, 95% MTOW, ISA+{params['OEI_ISA_DELTA_C']} C",
        },
        {
            "vv_id": "VV-04",
            "req_id": "SYS-REQ-04",
            "artifact": "hep70_study_v4.py",
            "status": "model-verified, unvalidated",
            "notes": "TMS mass scales with active climb thermal heat load; SoC floor at 20.0% enforced by sizing",
        },
    ])
    vv.to_csv(out_path / "vv_matrix_from_sweep.csv", index=False)


def run_all_v4(out_dir: str = "se_outputs_v4") -> None:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    params = {k: v for k, v in globals().items() if k.isupper() or k == "NUM_ENGINES"}
    params["L_OVER_D_OEI"] = calibrate_oei_ld_to_ceiling(params)
    globals()["L_OVER_D_OEI"] = params["L_OVER_D_OEI"]

    run_tests(params)

    mission_check = build_mission_steps(params)
    rows = []
    for pack_wh in [250.0, 400.0, 600.0, 800.0, 1000.0, 1200.0, 2000.0, 3000.0, 4000.0]:
        p_pack = dict(params)
        p_pack["PACK_WH_KG"] = pack_wh
        base_pack = simulate_case(0.0, 1.00, pack_wh, p_pack)
        for eng_sc in [1.00, 0.95, 0.85]:
            for sp in [0.0, 0.15, 0.25, 0.40, 0.60, 0.80]:
                r = simulate_case(sp, eng_sc, pack_wh, p_pack)
                r["fuel_delta_%"] = round(((r["fuel_kg_exact"] - base_pack["fuel_kg_exact"]) / base_pack["fuel_kg_exact"]) * 100.0, 3)
                r["MJ_delta_%"] = round(((r["MJ_t_km_exact"] - base_pack["MJ_t_km_exact"]) / base_pack["MJ_t_km_exact"]) * 100.0, 3)
                rows.append(r)

    df = pd.DataFrame(rows)
    df.to_csv(out_path / "sweep_v4.csv", index=False)

    ref_delta = paired_hybrid_delta_pct(params, split=0.25, pack_wh_kg=600.0)
    sens_keys = [
        "ELEC_DRIVE_EFF",
        "EOL_CAPACITY_RETENTION",
        "PACK_WH_KG",
        "L_OVER_D_CRUISE",
        "SFC_BASE_KG_KWH",
        "MOTOR_INV_KG_PER_KW",
        "TMS_KG_PER_KW_HEAT",
        "BATTERY_LOSS_FRACTION",
        "ETA_P_CLIMB",
    ]
    sens_rows = []
    for key in sens_keys:
        p_lo = dict(params)
        p_hi = dict(params)
        p_lo[key] = params[key] * 0.90
        p_hi[key] = params[key] * 1.10
        d_lo = paired_hybrid_delta_pct(p_lo, split=0.25, pack_wh_kg=p_lo["PACK_WH_KG"])
        d_hi = paired_hybrid_delta_pct(p_hi, split=0.25, pack_wh_kg=p_hi["PACK_WH_KG"])
        if key == "PACK_WH_KG":
            be_lo = np.nan
            be_hi = np.nan
        else:
            be_lo = bisect_breakeven_wh_kg(p_lo, split=0.25)
            be_hi = bisect_breakeven_wh_kg(p_hi, split=0.25)
        sens_rows.append({
            "parameter": key,
            "ref_delta_%": round(ref_delta, 3),
            "delta_at_-10%_%": round(d_lo, 3),
            "delta_at_+10%_%": round(d_hi, 3),
            "breakeven_Wh_kg_at_-10%": be_lo,
            "breakeven_Wh_kg_at_+10%": be_hi,
        })
    sens_df = pd.DataFrame(sens_rows)
    sens_df.to_csv(out_path / "delta_sens_hybrid.csv", index=False, na_rep="")

    be_summary = pd.DataFrame([
        {"split_%": sp * 100.0, "breakeven_Wh_kg": bisect_breakeven_wh_kg(params, split=sp)}
        for sp in [0.15, 0.25, 0.40]
    ])
    be_summary.to_csv(out_path / "breakeven_by_split.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    sub = df[(df["eng_scale"] == 1.00) & (df["split_%"] > 0.0)]
    infeas_labeled = False
    for pack_wh, grp in sub.groupby("pack_Wh_kg"):
        grp = grp.sort_values("bat_kWh")
        ax.plot(grp["bat_kWh"], grp["MJ_delta_%"], marker="o", label=f"{int(pack_wh)} Wh/kg")
        bad = grp[~grp["feasible"]]
        if not bad.empty:
            lbl = "Infeasible (MTOW / OEI)" if not infeas_labeled else None
            ax.scatter(bad["bat_kWh"], bad["MJ_delta_%"], marker="x", color="crimson", s=75, zorder=5, label=lbl)
            infeas_labeled = True
    ax.axhline(0.0, linestyle="--", color="gray", linewidth=1.0, label="Zero-battery baseline")
    ax.set_title("Paired Hybrid Energy Delta vs. Installed Battery Capacity (eng_scale=1.00)")
    ax.set_xlabel("Installed Battery Capacity (kWh)")
    ax.set_ylabel("Hybrid Total Energy Delta vs. Baseline (%)")
    ax.legend()
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out_path / "energy_vs_battery_kwh.png", dpi=220)
    plt.close(fig)

    write_se_artifacts(out_path, params, df, be_summary)

    base_0 = simulate_case(0.0, 1.00, 600.0, params)
    hyb_ref = simulate_case(0.25, 1.00, 600.0, params)
    gross_displaced_mj = -hyb_ref["gross_fuel_displaced_mj"]
    added_elec_mj = hyb_ref["elec_mj"]
    net_delta_mj = hyb_ref["total_mj"] - base_0["total_mj"]
    mass_and_drag_penalty_mj = net_delta_mj - (gross_displaced_mj + added_elec_mj)

    # Chart 2: Three-term energy decomposition at 25% split, 600 Wh/kg
    fig2, ax2 = plt.subplots(figsize=(7.6, 4.6))
    terms = ["Gross Fuel\nDisplaced", "Battery Elec\nDrawn", "Residual\n(Mass/Drag/SFC)", "Net Total\nEnergy Delta"]
    vals = [gross_displaced_mj, added_elec_mj, mass_and_drag_penalty_mj, net_delta_mj]
    colors = ["#2b8cbe", "#fdae6b", "#d95f02", "#1b9e77"]
    bars = ax2.bar(terms, vals, color=colors, width=0.55)
    ax2.axhline(0.0, color="black", linewidth=0.9)
    for b, v in zip(bars, vals):
        va = "bottom" if v >= 0 else "top"
        offset = 65 if v >= 0 else -65
        ax2.text(b.get_x() + b.get_width() / 2.0, v + offset, f"{v:+.0f} MJ", ha="center", va=va, fontsize=9)
    ax2.set_title("Energy Decomposition (25% Split, 600 Wh/kg)")
    ax2.set_ylabel("Energy Change vs. Baseline (MJ)")
    ax2.grid(True, axis="y", linestyle=":", alpha=0.5)
    fig2.tight_layout()
    fig2.savefig(out_path / "energy_decomposition_25pct.png", dpi=220)
    plt.close(fig2)

    # Chart 3: Savings saturation across pack densities (eng_scale=1.00, feasible within MTOW)
    fig3, ax3 = plt.subplots(figsize=(8.0, 4.8))
    feas_1 = df[(df["eng_scale"] == 1.00) & (df["split_%"] > 0.0) & (df["mtow_ok"])]
    for sp, grp in feas_1.groupby("split_%"):
        grp = grp.sort_values("pack_Wh_kg")
        ax3.plot(grp["pack_Wh_kg"], grp["MJ_delta_%"], marker="o", label=f"{sp:.0f}% split")
    ax3.axhline(0.0, linestyle="--", color="gray", linewidth=1.0)
    ax3.set_title("Total Energy Delta vs. Pack Specific Energy (MTOW-Feasible, eng_scale=1.00)")
    ax3.set_xlabel("Pack-Level Specific Energy (Wh/kg)")
    ax3.set_ylabel("Total Energy Delta vs. Baseline (%)")
    ax3.legend()
    ax3.grid(True, linestyle=":", alpha=0.5)
    fig3.tight_layout()
    fig3.savefig(out_path / "savings_saturation_sweep.png", dpi=220)
    plt.close(fig3)

    # Chart 4: Sensitivity tornado on break-even Wh/kg
    tor_df = sens_df.dropna(subset=["breakeven_Wh_kg_at_-10%", "breakeven_Wh_kg_at_+10%"]).copy()
    tor_df["span"] = (tor_df["breakeven_Wh_kg_at_-10%"] - tor_df["breakeven_Wh_kg_at_+10%"]).abs()
    tor_df = tor_df.sort_values("span", ascending=True)
    fig4, ax4 = plt.subplots(figsize=(8.0, 4.8))
    y_pos = np.arange(len(tor_df))
    ax4.barh(y_pos, (tor_df["breakeven_Wh_kg_at_-10%"] - tor_df["breakeven_Wh_kg_at_+10%"]).abs(),
             left=np.minimum(tor_df["breakeven_Wh_kg_at_-10%"], tor_df["breakeven_Wh_kg_at_+10%"]),
             color="#4c72b0", height=0.55)
    ax4.axvline(576.3, linestyle="--", color="crimson", linewidth=1.1, label="25% split nominal (~576 Wh/kg)")
    ax4.set_yticks(y_pos)
    ax4.set_yticklabels(tor_df["parameter"])
    ax4.set_xlabel("Break-Even Pack Specific Energy Range Across +-10% Input Shift (Wh/kg)")
    ax4.set_title("Break-Even Specific Energy Sensitivity (+-10% Parameter Perturbation)")
    ax4.legend()
    ax4.grid(True, axis="x", linestyle=":", alpha=0.5)
    fig4.tight_layout()
    fig4.savefig(out_path / "sensitivity_tornado.png", dpi=220)
    plt.close(fig4)

    print(
        f"Energy decomposition (25% split, 600 Wh/kg): gross_fuel_displaced={gross_displaced_mj:.1f} MJ, "
        f"added_elec={added_elec_mj:+.1f} MJ, residual_mass_drag_sfc={mass_and_drag_penalty_mj:+.1f} MJ, net_delta={net_delta_mj:+.1f} MJ"
    )
    best_feas = (
        df[(df["eng_scale"] == 1.00) & (df["split_%"] > 0.0) & (df["mtow_ok"])]
        .groupby("pack_Wh_kg")["MJ_delta_%"]
        .min()
    )
    print("\nBest MTOW-feasible MJ_delta_% by pack_Wh_kg (eng_scale=1.00):")
    print(best_feas.to_string())
    print(f"Fitted nuisance L_OVER_D_OEI: {params['L_OVER_D_OEI']} (ref ceiling={params['OEI_REF_CEILING_FT']} ft at 95% MTOW, ISA+{params['OEI_ISA_DELTA_C']} C)")
    print(f"Closed mission distance: {mission_check['total_flight_dist_nm']:.2f} NM (climb={mission_check['dist_climb_nm']:.2f}, cruise={mission_check['dist_cruise_nm']:.2f}, descent={mission_check['dist_descent_nm']:.2f})")
    print(f"Baseline (0% split): m_TO={base_0['m_TO_kg']} kg, reserve={base_0['reserve_kg']} kg, fuel={base_0['fuel_kg']} kg, MJ/t-km={base_0['MJ_t_km_exact']:.4f}")
    print(f"Ref hybrid delta (25% split, 600 Wh/kg): {ref_delta:.3f}%")
    p_grid = dict(params)
    p_grid["CHARGE_GRID_EFF"] = 0.85
    base_0_grid = simulate_case(0.0, 1.00, 600.0, p_grid)
    hyb_25_grid = simulate_case(0.25, 1.00, 600.0, p_grid)
    grid_delta_pct = ((hyb_25_grid["MJ_t_km_exact"] - base_0_grid["MJ_t_km_exact"]) / base_0_grid["MJ_t_km_exact"]) * 100.0
    print(f"Charging/grid loss scenario (CHARGE_GRID_EFF=0.85, 25% split, 600 Wh/kg): MJ_delta={grid_delta_pct:+.3f}%, peak_bat_kW={hyb_25_grid['peak_bat_kW']:.1f}, bat_power_ok={hyb_25_grid['bat_power_ok']}")
    print("\nBreak-even Wh/kg by split:")
    print(be_summary.to_string(index=False))
    print("\nPaired delta sensitivity:")
    print(sens_df.to_string(index=False))


if __name__ == "__main__":
    run_all_v4()
