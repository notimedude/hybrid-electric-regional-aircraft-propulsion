from pathlib import Path

path = Path("hep70_study_v4.py")
text = path.read_text(encoding="utf-8")

old_pack_loop = """    for key in sens_keys:
        p_lo = dict(params)
        p_hi = dict(params)
        p_lo[key] = params[key] * 0.90
        p_hi[key] = params[key] * 1.10
        d_lo = paired_hybrid_delta_pct(p_lo, split=0.25, pack_wh_kg=600.0)
        d_hi = paired_hybrid_delta_pct(p_hi, split=0.25, pack_wh_kg=600.0)
        be_lo = bisect_breakeven_wh_kg(p_lo, split=0.25)
        be_hi = bisect_breakeven_wh_kg(p_hi, split=0.25)"""

new_pack_loop = """    for key in sens_keys:
        p_lo = dict(params)
        p_hi = dict(params)
        p_lo[key] = params[key] * 0.90
        p_hi[key] = params[key] * 1.10
        pack_lo = p_lo["PACK_WH_KG"]
        pack_hi = p_hi["PACK_WH_KG"]
        d_lo = paired_hybrid_delta_pct(p_lo, split=0.25, pack_wh_kg=pack_lo)
        d_hi = paired_hybrid_delta_pct(p_hi, split=0.25, pack_wh_kg=pack_hi)
        be_lo = pack_lo if key == "PACK_WH_KG" else bisect_breakeven_wh_kg(p_lo, split=0.25)
        be_hi = pack_hi if key == "PACK_WH_KG" else bisect_breakeven_wh_kg(p_hi, split=0.25)"""

assert old_pack_loop in text, "Expected sensitivity block not found."
text = text.replace(old_pack_loop, new_pack_loop, 1)

old_plot_block = """    infeas_x = sub.loc[~sub["feasible"], "bat_kWh"]
    if not infeas_x.empty:
        ax.axvspan(float(infeas_x.min()), float(infeas_x.max()), alpha=0.12, color="red", label="MTOW-infeasible region")
    for pack_wh, grp in sub.groupby("pack_Wh_kg"):
        grp = grp.sort_values("bat_kWh")
        ax.plot(grp["bat_kWh"], grp["MJ_delta_%"], marker="o", label=f"{int(pack_wh)} Wh/kg")
        bad = grp[~grp["feasible"]]
        if not bad.empty:
            ax.scatter(bad["bat_kWh"], bad["MJ_delta_%"], marker="x", s=70, zorder=5)"""

new_plot_block = """    infeas_labeled = False
    for pack_wh, grp in sub.groupby("pack_Wh_kg"):
        grp = grp.sort_values("bat_kWh")
        ax.plot(grp["bat_kWh"], grp["MJ_delta_%"], marker="o", label=f"{int(pack_wh)} Wh/kg")
        bad = grp[~grp["feasible"]]
        if not bad.empty:
            lbl = "Infeasible (MTOW / OEI)" if not infeas_labeled else None
            ax.scatter(bad["bat_kWh"], bad["MJ_delta_%"], marker="x", color="crimson", s=75, zorder=5, label=lbl)
            infeas_labeled = True"""

assert old_plot_block in text, "Expected plot block not found."
text = text.replace(old_plot_block, new_plot_block, 1)

path.write_text(text, encoding="utf-8")
print("Patched hep70_study_v4.py successfully.")
