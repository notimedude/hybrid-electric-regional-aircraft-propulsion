import math
import pandas as pd

# ==============================================================================
# 1. BASELINE INPUTS (VERIFY EACH VALUE AGAINST YOUR PRIMARY SOURCE DOCUMENT)
# ==============================================================================
G_MPS2 = 9.80665                 # Standard gravity [m/s^2]
NM_TO_M = 1852.0                 # Nautical mile to meters
KTAS_TO_MPS = 0.514444           # Knots true airspeed to m/s

MISSION_RANGE_NM = 400.0         # Fixed mission range [NM]
MTOW_KG = 23000.0                # Maximum Takeoff Weight limit [kg] - verify source
OEW_KG = 13750.0                 # Operating Empty Weight [kg] - verify source
PAYLOAD_KG = 6650.0              # Fixed payload [kg] (e.g., 70 pax * 95 kg) - verify source
RESERVE_FUEL_KG = 700.0          # Reserve fuel allowance [kg] - verify source
TARGET_BLOCK_FUEL_KG = 1115.0    # Reference 400 NM block fuel [kg] - verify source

# Aerodynamic, speed, and propulsion parameters (verify each independently)
CRUISE_KTAS = 270.0              # Cruise true airspeed [KTAS]
CRUISE_ALT_FT = 20000.0          # Cruise altitude [ft]
MEAN_ROC_FPM = 970.0             # Mean climb rate [ft/min] - verify source
CLIMB_TAS_KTAS = 190.0           # Mean climb true airspeed [KTAS]
DESCENT_NM_PER_1000FT = 3.0      # Descent ground distance rule [NM per 1000 ft]

L_OVER_D_CRUISE = 14.0           # Cruise lift-to-drag ratio - verify / check implied value
ETA_P_CRUISE = 0.85              # Cruise propeller efficiency
ETA_P_CLIMB = 0.78               # Climb propeller efficiency (lower than cruise)
SFC_KG_PER_KWH = 0.310           # Shaft specific fuel consumption [kg/(kW*h)] - verify source


def closed_distance_budget_nm():
    """Compute climb, cruise, and descent distances so they sum to MISSION_RANGE_NM."""
    v_climb_mps = CLIMB_TAS_KTAS * KTAS_TO_MPS
    roc_mps = MEAN_ROC_FPM * 0.00508  # 1 ft/min = 0.00508 m/s
    climb_alt_m = CRUISE_ALT_FT * 0.3048
    t_climb_hr = climb_alt_m / (roc_mps * 3600.0)
    dist_climb_nm = (v_climb_mps * t_climb_hr * 3600.0) / NM_TO_M

    dist_descent_nm = min(
        MISSION_RANGE_NM * 0.5,
        (CRUISE_ALT_FT / 1000.0) * DESCENT_NM_PER_1000FT,
    )
    t_descent_hr = 0.20  # Fixed descent segment time placeholder [hr]

    dist_cruise_nm = MISSION_RANGE_NM - dist_climb_nm - dist_descent_nm
    if dist_cruise_nm <= 0.0:
        raise ValueError("Climb + descent distance exceeds total mission range.")

    v_cruise_mps = CRUISE_KTAS * KTAS_TO_MPS
    t_cruise_hr = (dist_cruise_nm * NM_TO_M) / (v_cruise_mps * 3600.0)

    return {
        "dist_climb_nm": dist_climb_nm,
        "t_climb_hr": t_climb_hr,
        "roc_mps": roc_mps,
        "v_climb_mps": v_climb_mps,
        "dist_cruise_nm": dist_cruise_nm,
        "t_cruise_hr": t_cruise_hr,
        "v_cruise_mps": v_cruise_mps,
        "dist_descent_nm": dist_descent_nm,
        "t_descent_hr": t_descent_hr,
    }


def cruise_shaft_power_w(mass_kg: float, v_mps: float, l_over_d: float, eta_p: float) -> float:
    """Steady level cruise shaft power [W]: P_shaft = (W * V) / (eta_p * L/D)."""
    weight_n = mass_kg * G_MPS2
    return (weight_n * v_mps) / (eta_p * l_over_d)


def climb_shaft_power_w(
    mass_kg: float, roc_mps: float, v_mps: float, l_over_d: float, eta_p: float
) -> float:
    """Steady climb shaft power [W] for small climb angles."""
    weight_n = mass_kg * G_MPS2
    return weight_n * (roc_mps + v_mps / l_over_d) / eta_p


def breguet_cruise_fuel_kg(
    m_start_kg: float,
    dist_cruise_m: float,
    sfc_kg_per_kwh: float,
    l_over_d: float,
    eta_p: float,
) -> float:
    """
    Breguet cruise fuel burn [kg] using shaft SFC c_shaft [kg/(kW*h)]:
    m_final = m_start * exp( - (g * c_shaft_si * R) / (eta_p * L/D) )
    eta_p appears once to convert shaft energy to thrust work.
    """
    c_shaft_si = sfc_kg_per_kwh / 3.6e6  # kg / (W * s)
    exponent = (G_MPS2 * c_shaft_si * dist_cruise_m) / (eta_p * l_over_d)
    m_final_kg = m_start_kg * math.exp(-exponent)
    return m_start_kg - m_final_kg


def simulate_zero_battery_baseline(tol_kg: float = 0.25, max_iter: int = 100) -> dict:
    """Iterate mission fuel and takeoff mass to fixed-point convergence."""
    budget = closed_distance_budget_nm()
    dist_cruise_m = budget["dist_cruise_nm"] * NM_TO_M

    # Fixed segment allowances (verify against source)
    fuel_taxi_out_kg = 45.0
    fuel_descent_taxi_in_kg = 55.0
    fuel_climb_guess_kg = 220.0
    fuel_cruise_guess_kg = 750.0

    for iteration in range(1, max_iter + 1):
        mission_fuel_guess_kg = fuel_taxi_out_kg + fuel_climb_guess_kg + fuel_cruise_guess_kg + fuel_descent_taxi_in_kg
        m_to_kg = OEW_KG + PAYLOAD_KG + RESERVE_FUEL_KG + mission_fuel_guess_kg
        feasible_mtow = m_to_kg <= MTOW_KG

        # Start of climb mass after taxi-out
        m_after_taxi_kg = m_to_kg - fuel_taxi_out_kg
        p_climb_w = climb_shaft_power_w(
            mass_kg=m_after_taxi_kg,
            roc_mps=budget["roc_mps"],
            v_mps=budget["v_climb_mps"],
            l_over_d=L_OVER_D_CRUISE,
            eta_p=ETA_P_CLIMB,
        )
        fuel_climb_kg = (p_climb_w / 1000.0) * budget["t_climb_hr"] * SFC_KG_PER_KWH

        # Start of cruise mass after taxi-out and climb
        m_soc_kg = m_after_taxi_kg - fuel_climb_kg
        p_cruise_start_w = cruise_shaft_power_w(
            mass_kg=m_soc_kg,
            v_mps=budget["v_cruise_mps"],
            l_over_d=L_OVER_D_CRUISE,
            eta_p=ETA_P_CRUISE,
        )
        fuel_cruise_kg = breguet_cruise_fuel_kg(
            m_start_kg=m_soc_kg,
            dist_cruise_m=dist_cruise_m,
            sfc_kg_per_kwh=SFC_KG_PER_KWH,
            l_over_d=L_OVER_D_CRUISE,
            eta_p=ETA_P_CRUISE,
        )

        total_block_fuel_kg = fuel_taxi_out_kg + fuel_climb_kg + fuel_cruise_kg + fuel_descent_taxi_in_kg
        diff_kg = abs(total_block_fuel_kg - mission_fuel_guess_kg)

        fuel_climb_guess_kg = fuel_climb_kg
        fuel_cruise_guess_kg = fuel_cruise_kg

        if diff_kg < tol_kg:
            mtow_headroom_kg = MTOW_KG - m_to_kg
            err_vs_target_pct = ((total_block_fuel_kg - TARGET_BLOCK_FUEL_KG) / TARGET_BLOCK_FUEL_KG) * 100.0
            fuel_per_payload_km_g = (total_block_fuel_kg * 1000.0) / (PAYLOAD_KG * (MISSION_RANGE_NM * 1.852))
            return {
                "iterations": iteration,
                "feasible_mtow": feasible_mtow,
                "m_to_kg": round(m_to_kg, 1),
                "mtow_headroom_kg": round(mtow_headroom_kg, 1),
                "m_soc_kg": round(m_soc_kg, 1),
                "dist_climb_nm": round(budget["dist_climb_nm"], 1),
                "dist_cruise_nm": round(budget["dist_cruise_nm"], 1),
                "dist_descent_nm": round(budget["dist_descent_nm"], 1),
                "p_climb_kw": round(p_climb_w / 1000.0, 1),
                "p_cruise_start_kw": round(p_cruise_start_w / 1000.0, 1),
                "fuel_climb_kg": round(fuel_climb_kg, 1),
                "fuel_cruise_kg": round(fuel_cruise_kg, 1),
                "total_block_fuel_kg": round(total_block_fuel_kg, 1),
                "target_fuel_kg": TARGET_BLOCK_FUEL_KG,
                "err_vs_target_%": round(err_vs_target_pct, 2),
                "g_per_payload_km": round(fuel_per_payload_km_g, 2),
            }

    raise RuntimeError("Mass loop did not converge within max_iter.")


if __name__ == "__main__":
    res = simulate_zero_battery_baseline()
    print(pd.DataFrame([res]).T.rename(columns={0: "Value"}))