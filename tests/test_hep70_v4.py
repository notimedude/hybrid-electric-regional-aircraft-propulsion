from pathlib import Path
import pandas as pd
import hep70_study_v4 as mod
from hep70_study_v4 import simulate_case, bisect_breakeven_wh_kg


def _params():
    p = {k: getattr(mod, k) for k in dir(mod) if k.isupper() and not k.startswith("_")}
    p.setdefault("CHARGE_GRID_EFF", 1.00)
    p.setdefault("MAX_PACK_KW_PER_KG", 2.0)
    return p


def test_baseline_and_power_check():
    p = _params()
    base = simulate_case(0.0, 1.00, 600.0, p)
    assert abs(base["m_TO_kg"] - 21734.6) < 0.5
    assert base["converged"] is True
    assert base["bat_power_ok"] is True


def test_breakeven_near_594():
    p = _params()
    be = bisect_breakeven_wh_kg(p, 0.25)
    assert abs(be - 594.1) <= 5.0


def test_gross_displaced_fuel_order_of_magnitude():
    p = _params()
    b0 = simulate_case(0.0, 1.00, 600.0, p)
    h25 = simulate_case(0.25, 1.00, 600.0, p)
    gross_saved_mj = (b0["fuel_kg_exact"] - h25["fuel_kg_exact"]) * 43.0
    assert gross_saved_mj > 0.0


def test_charging_loss_shifts_breakeven_upward():
    p = _params()
    be_100 = bisect_breakeven_wh_kg(p, 0.25)
    p_85 = dict(p)
    p_85["CHARGE_GRID_EFF"] = 0.85
    be_85 = bisect_breakeven_wh_kg(p_85, 0.25)
    assert be_85 > be_100


def test_readme_matches_sweep_csv():
    readme = Path("README.md").read_text(encoding="utf-8")
    df = pd.read_csv("se_outputs_v4/sweep_v4.csv")
    f_df = df[df["feasible"] == True]
    val_800 = f_df[f_df["pack_Wh_kg"] == 800.0]["MJ_delta_%"].min()
    assert f"{val_800:.3f}" in readme
    be_df = pd.read_csv("se_outputs_v4/breakeven_by_split.csv")
    be_25 = be_df[be_df["split_%"] == 25.0]["breakeven_Wh_kg"].iloc[0]
    assert abs(be_25 - 594.1) <= 1.0
