from pathlib import Path
import pandas as pd
import hep70_study_v3 as v3


def main() -> None:
    out_dir = Path("se_outputs_v3")
    params = {k: getattr(v3, k) for k in dir(v3) if k.isupper() or k == "NUM_ENGINES"}

    zero_bat_base = v3.simulate_case(0.0, 1.00, 400.0, params)
    hyb_ref = v3.simulate_case(0.25, 1.00, 600.0, params)

    sens_specs = [
        ("L_OVER_D_CRUISE", 0.90), ("L_OVER_D_CRUISE", 1.10),
        ("SFC_BASE_KG_KWH", 0.90), ("SFC_BASE_KG_KWH", 1.10),
        ("MOTOR_INV_KG_PER_KW", 0.90), ("MOTOR_INV_KG_PER_KW", 1.10),
        ("TMS_KG_PER_KW_HEAT", 0.90), ("TMS_KG_PER_KW_HEAT", 1.10),
        ("BATTERY_LOSS_FRACTION", 0.90), ("BATTERY_LOSS_FRACTION", 1.10),
    ]

    rows = []
    for key, mult in sens_specs:
        p_mod = dict(params)
        p_mod[key] = params[key] * mult
        r_mod = v3.simulate_case(0.25, 1.00, 600.0, p_mod)
        rows.append({
            "parameter": key,
            "mult": mult,
            "m_TO_kg": r_mod["m_TO_kg"],
            "fuel_kg": r_mod["fuel_kg"],
            "MJ_t_km": r_mod["MJ_t_km"],
            "MJ_delta_vs_unperturbed_hyb_%": round(
                ((r_mod["MJ_t_km"] - hyb_ref["MJ_t_km"]) / hyb_ref["MJ_t_km"]) * 100.0, 2
            ),
            "MJ_delta_vs_zero_bat_base_%": round(
                ((r_mod["MJ_t_km"] - zero_bat_base["MJ_t_km"]) / zero_bat_base["MJ_t_km"]) * 100.0, 2
            ),
        })

    out_csv = out_dir / "oat_sensitivity_locked.csv"
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    print(f"Wrote {out_csv}")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
