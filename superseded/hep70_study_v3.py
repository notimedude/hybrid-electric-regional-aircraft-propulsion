import math
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

G_MPS2 = 9.80665
NM_TO_M = 1852.0
KTAS_TO_MPS = 0.514444
SHP_TO_KW = 0.7456999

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
DESCENT_TIME_HR = 0.20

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
BASE_ENG_MASS_KG = 960.0
ENG_MASS_EXP = 0.82
MIN_OEI_CLIMB_FPM = 450.0
MIN_OEI_CLIMB_KTAS = 140.0

ELEC_DRIVE_EFF = 0.90
MIN_SOC_LIMIT = 0.20
EOL_CAPACITY_RETENTION = 0.80
MOTOR_INV_KG_PER_KW = 0.25
TMS_KG_PER_KW_HEAT = 0.60
COOLING_POWER_PENALTY_PER_KW = 2.0e-5
BATTERY_LOSS_FRACTION = 0.06


def build_mission_steps(params: dict) -> dict:
    v_climb = params["CLIMB_KTAS"] * KTAS_TO_MPS
    roc = params["MEAN_ROC_FPM"] * 0.00508
    t_climb_hr = (params["CRUISE_ALT_FT"] * 0.3048) / (roc * 3600.0)
    dist_climb_nm = (v_climb * t_climb_hr * 3600.0) / NM_TO_M

    dist_descent_nm = min(
        params["MISSION_RANGE_NM"] * 0.4,
        (params["CRUISE_ALT_FT"] / 1000.0) * params["DESCENT_NM_PER_1000FT"],
    )
    dist_cruise_nm = params["MISSION_RANGE_NM"] - dist_climb_nm - dist_descent_nm
    if dist_cruise_nm <= 0.0:
        raise ValueError("Climb + descent distance exceeds total mission range.")

    v_cruise = params["CRUISE_KTAS"] * KTAS_TO_MPS
    t_cruise_hr = (dist_cruise_nm * NM_TO_M) / (v_cruise * 3600.0)

    raw_segments = [
        ("Taxi_Out", 0.10, 0.05, 0.0, 0.0, 250.0, False, False, False),
        ("Climb", t_climb_hr, max(0.02, t_climb_hr / 6.0), v_climb, roc, 0.0, True, True, False),
        ("Cruise", t_cruise_hr, max(0.05, t_cruise_hr / 10.0), v_cruise, 0.0, 0.0, False, False, True),
        (
            "Descent",
            params["DESCENT_TIME_HR"],
            0.05,
            v_cruise * 0.8,
            -(params["CRUISE_ALT_FT"] * 0.3048) / (params["DESCENT_TIME_HR"] * 3600.0),
            450.0,
            False,
            False,
            False,
        ),
        ("Taxi_In", 0.05, 0.05, 0.0, 0.0, 200.0, False, False, False),
    ]

    steps = []
    for name, dur_hr, dt_hr, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise in raw_segments:
        n_sub = max(1, int(round(dur_hr / dt_hr)))
        dt_actual = dur_hr / n_sub
        for _ in range(n_sub):
            steps.append((name, dt_actual, v_mps, roc_mps, p_const_kw, hyb_act, cool_act, is_cruise))

    return {
        "steps": steps,
        "dist_cruise_nm": dist_cruise_nm,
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


def check_oei_climb(mass_kg: float, engine_scale: float, params: dict) -> tuple[bool, float]:
    avail_oei_kw = params["BASE_ENG_TOTAL_KW"] * engine_scale * (1.0 / NUM_ENGINES)
    roc_oei_mps = params["MIN_OEI_CLIMB_FPM"] * 0.00508
    v_oei_mps = params["MIN_OEI_CLIMB_KTAS"] * KTAS_TO_MPS
    req_oei_kw = (
        mass_kg * G_MPS2 * (roc_oei_mps + v_oei_mps / params["L_OVER_D_CRUISE"])
    ) / (params["ETA_P_CLIMB"] * 1000.0)
    grad_pct = (roc_oei_mps / max(1e-6, v_oei_mps)) * 100.0
    return (avail_oei_kw >= req_oei_kw), grad_pct


def simulate_case(
    power_split: float = 0.0,
    engine_scale: float = 1.0,
    pack_wh_per_kg: float = 400.0,
    params: dict | None = None,
    max_iter: int = 100,
    tol_kg: float = 0.25,
) -> dict:
    p = dict(globals()) if params is None else params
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
    installed_bat_kwh = 0.0

    min_soc_seen = 1.0
    fuel_climb_kg = 0.0
    fuel_cruise_kg = 0.0
    fuel_other_kg = 0.0
    elec_energy_drawn_kwh = 0.0
    final_reserve_kg = 0.0
    final_bat_mass_kg = 0.0
    final_motor_inv_kg = 0.0
    final_tms_kg = 0.0
    final_m_to_kg = 0.0

    for _ in range(1, max_iter + 1):
        final_reserve_kg = compute_physical_reserves_kg(
            fuel_mission_kg, p["OEW_BASE_KG"] + p["PAYLOAD_FIXED_KG"], p
        )
        final_motor_inv_kg = peak_elec_shaft_kw * p["MOTOR_INV_KG_PER_KW"]
        final_tms_kg = peak_heat_kw * p["TMS_KG_PER_KW_HEAT"]
        final_bat_mass_kg = (installed_bat_kwh * 1000.0) / pack_wh_per_kg if installed_bat_kwh > 0.0 else 0.0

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
        elec_energy_drawn_kwh = 0.0
        unclamped_elec_kwh = 0.0
        max_heat_step_kw = 0.0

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
                heat_step_kw = p_elec_bus_kw * ((1.0 - p["ELEC_DRIVE_EFF"]) + p["BATTERY_LOSS_FRACTION"])
            else:
                p_elec_des_kw = 0.0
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

        if (
            abs(new_fuel_mission_kg - fuel_mission_kg) < tol_kg
            and abs(new_installed_bat_kwh - installed_bat_kwh) < 0.5
            and abs(new_peak_heat_kw - peak_heat_kw) < 0.5
        ):
            fuel_mission_kg = new_fuel_mission_kg
            installed_bat_kwh = new_installed_bat_kwh
            peak_heat_kw = new_peak_heat_kw
            final_reserve_kg = compute_physical_reserves_kg(
                fuel_mission_kg, p["OEW_BASE_KG"] + p["PAYLOAD_FIXED_KG"], p
            )
            final_motor_inv_kg = peak_elec_shaft_kw * p["MOTOR_INV_KG_PER_KW"]
            final_tms_kg = peak_heat_kw * p["TMS_KG_PER_KW_HEAT"]
            final_bat_mass_kg = (installed_bat_kwh * 1000.0) / pack_wh_per_kg if installed_bat_kwh > 0.0 else 0.0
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
    oei_ok, oei_grad_pct = check_oei_climb(final_m_to_kg, engine_scale, p)
    payload_km = (p["PAYLOAD_FIXED_KG"] / 1000.0) * (p["MISSION_RANGE_NM"] * (NM_TO_M / 1000.0))
    total_energy_mj = fuel_mission_kg * 43.0 + elec_energy_drawn_kwh * 3.6

    return {
        "feasible": bool(mtow_ok and oei_ok),
        "mtow_ok": bool(mtow_ok),
        "oei_ok": bool(oei_ok),
        "oei_grad_%": round(oei_grad_pct, 2),
        "pack_Wh_kg": pack_wh_per_kg,
        "eng_scale": engine_scale,
        "split_%": round(power_split * 100.0, 1),
        "bat_kWh": round(installed_bat_kwh, 1),
        "bat_kg": round(final_bat_mass_kg, 1),
        "tms_kg": round(final_tms_kg, 1),
        "reserve_kg": round(final_reserve_kg, 1),
        "m_TO_kg": round(final_m_to_kg, 1),
        "mtow_margin_kg": round(p["MTOW_KG"] - final_m_to_kg, 1),
        "fuel_kg": round(fuel_mission_kg, 1),
        "g_fuel_t_km": round((fuel_mission_kg * 1000.0) / payload_km, 1),
        "MJ_t_km": round(total_energy_mj / payload_km, 2),
        "min_SoC_%": round(min_soc_seen * 100.0, 1),
    }


def run_all_v3(out_dir: str = "se_outputs_v3") -> None:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    params = {k: v for k, v in globals().items() if k.isupper() or k in {"NUM_ENGINES"}}

    base = simulate_case(0.0, 1.0, 400.0, params)
    rows = []
    for pack_wh in [250.0, 400.0, 600.0, 800.0, 1000.0, 1200.0]:
        for eng_sc in [1.00, 0.95, 0.85]:
            for sp in [0.0, 0.15, 0.25, 0.40]:
                r = simulate_case(sp, eng_sc, pack_wh, params)
                r["fuel_delta_%"] = round(((r["fuel_kg"] - base["fuel_kg"]) / base["fuel_kg"]) * 100.0, 2)
                r["MJ_delta_%"] = round(((r["MJ_t_km"] - base["MJ_t_km"]) / base["MJ_t_km"]) * 100.0, 2)
                rows.append(r)

    df = pd.DataFrame(rows)
    df.to_csv(out_path / "sweep_v3.csv", index=False)

    oei_rows = []
    for sc in np.arange(0.85, 1.001, 0.025):
        ok, grad = check_oei_climb(base["m_TO_kg"], float(sc), params)
        oei_rows.append({"eng_scale": round(float(sc), 3), "oei_ok": ok, "oei_grad_%": round(grad, 2)})
    pd.DataFrame(oei_rows).to_csv(out_path / "oei_fine_grid.csv", index=False)

    sens_specs = [
        ("L_OVER_D_CRUISE", 0.90), ("L_OVER_D_CRUISE", 1.10),
        ("SFC_BASE_KG_KWH", 0.90), ("SFC_BASE_KG_KWH", 1.10),
        ("MOTOR_INV_KG_PER_KW", 0.90), ("MOTOR_INV_KG_PER_KW", 1.10),
        ("TMS_KG_PER_KW_HEAT", 0.90), ("TMS_KG_PER_KW_HEAT", 1.10),
        ("BATTERY_LOSS_FRACTION", 0.90), ("BATTERY_LOSS_FRACTION", 1.10),
    ]
    sens_rows = []
    for key, mult in sens_specs:
        p_mod = dict(params)
        p_mod[key] = params[key] * mult
        r_mod = simulate_case(0.25, 1.00, 600.0, p_mod)
        sens_rows.append({
            "parameter": key,
            "mult": mult,
            "m_TO_kg": r_mod["m_TO_kg"],
            "fuel_kg": r_mod["fuel_kg"],
            "MJ_t_km": r_mod["MJ_t_km"],
            "MJ_delta_vs_base_%": round(((r_mod["MJ_t_km"] - base["MJ_t_km"]) / base["MJ_t_km"]) * 100.0, 2),
        })
    pd.DataFrame(sens_rows).to_csv(out_path / "oat_sensitivity.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    sub = df[(df["eng_scale"] == 1.00) & (df["split_%"] > 0.0)]
    for pack_wh, grp in sub.groupby("pack_Wh_kg"):
        grp = grp.sort_values("bat_kWh")
        ax.plot(grp["bat_kWh"], grp["MJ_delta_%"], marker="o", label=f"{int(pack_wh)} Wh/kg")
        bad = grp[~grp["feasible"]]
        if not bad.empty:
            ax.scatter(bad["bat_kWh"], bad["MJ_delta_%"], marker="x", s=70, zorder=5)
    ax.axhline(0.0, linestyle="--", color="gray", linewidth=1.0, label="Zero-battery baseline")
    ax.set_title("Total Propulsion Energy Delta vs. Installed Battery Energy (eng_scale=1.00)")
    ax.set_xlabel("Installed Battery Capacity (kWh)")
    ax.set_ylabel("Total Energy Delta vs. Baseline (%)")
    ax.legend()
    ax.grid(True, linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(out_path / "energy_vs_battery_kwh.png", dpi=220)
    plt.close(fig)

    arch_fmea = pd.DataFrame([
        {"id": "FMEA-H1", "component": "HV Battery Pack", "failure_mode": "Cell thermal runaway / overtemp", "effect": "Pack trip & loss of electric boost", "mitigation": "Cell temp monitoring, contactor isolation, thermal barrier"},
        {"id": "FMEA-H2", "component": "Liquid Cooling Loop", "failure_mode": "Pump failure or coolant leak", "effect": "Reduced heat rejection during climb/boost", "mitigation": "Boost power derating & redundant pump/flow alarm"},
        {"id": "FMEA-H3", "component": "Power Gearbox / Clutch", "failure_mode": "Clutch fails to disengage on seize", "effect": "Mechanical drag on accessory/propulsion shaft", "mitigation": "Shear/disconnect feature & shaft torque/speed trip"},
        {"id": "FMEA-H4", "component": "HV DC Bus & Inverter", "failure_mode": "Ground fault / inverter open or short", "effect": "Loss of electric shaft assist", "mitigation": "Bus protection trip & graceful reversion to turboshaft"},
        {"id": "FMEA-H5", "component": "Energy Mgmt Controller", "failure_mode": "Stale sensor / split command fault", "effect": "Suboptimal or uncommanded power split", "mitigation": "Command plausibility checks & safe fallback split = 0"},
    ])
    arch_fmea.to_csv(out_path / "architecture_fmea.csv", index=False)

    shall_reqs = pd.DataFrame([
        {"id": "REQ-01", "statement": "The propulsion system shall complete the 400 NM mission with 6,650 kg payload at takeoff mass <= 23,000 kg.", "threshold": "m_TO_kg <= 23000.0", "rationale": "Enforces certified MTOW envelope at fixed payload and range."},
        {"id": "REQ-02", "statement": "The propulsion system shall achieve one-engine-inoperative climb without relying on unverified electric boost credit.", "threshold": "oei_ok == True at electric_credit = 0", "rationale": "Prevents single-point electrical loss from causing OEI climb shortfall."},
        {"id": "REQ-03", "statement": "The battery management function shall maintain State of Charge >= 20% across the mission including end-of-life capacity retention.", "threshold": "min_SoC_% >= 20.0", "rationale": "Preserves reserve energy margin and limits cycle/aging degradation."},
        {"id": "REQ-04", "statement": "The thermal management system shall reject peak electrical and battery heat losses during active boost without exceeding cell temperature limits.", "threshold": "T_cell <= T_max; active cooling only when heat > 0", "rationale": "Prevents thermal runaway while avoiding continuous cooling drag."},
    ])
    shall_reqs.to_csv(out_path / "requirements_shall.csv", index=False)

    print(f"Baseline: m_TO={base['m_TO_kg']} kg, reserve={base['reserve_kg']} kg, fuel={base['fuel_kg']} kg, MJ/t-km={base['MJ_t_km']}")
    print(f"Total sweep cases: {len(df)}, Feasible: {int(df['feasible'].sum())}, MTOW-exceeded cases: {int((~df['mtow_ok']).sum())}")
    print(f"Wrote outputs to {out_path.resolve()}")


if __name__ == "__main__":
    run_all_v3()
