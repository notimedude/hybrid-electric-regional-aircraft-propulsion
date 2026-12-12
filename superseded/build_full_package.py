from pathlib import Path
import json
import shutil
import subprocess
import matplotlib.pyplot as plt
import pandas as pd


def make_plot(out_dir: Path) -> Path:
    df = pd.read_csv(out_dir / "trade_sweep_results.csv")
    plot_path = out_dir / "trade_study_overview.png"

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))

    # Panel A: Fuel delta % vs Total Energy delta % across cases
    x_idx = range(len(df))
    axes[0].plot(x_idx, df["fuel_delta_%"], marker="o", label="Block Fuel Delta (%)")
    axes[0].plot(x_idx, df["MJ_delta_%"], marker="s", label="Total Energy Delta (%)")
    axes[0].axhline(0.0, linestyle="--", linewidth=1.0, color="gray")
    axes[0].set_title("Fuel vs. Total Energy Delta Across Sweep")
    axes[0].set_xlabel("Sweep Case Index (0..26)")
    axes[0].set_ylabel("Change vs. Baseline (%)")
    axes[0].legend()
    axes[0].grid(True, linestyle=":", alpha=0.5)

    # Panel B: Takeoff mass vs MTOW limit, colored by feasible flag
    feas = df[df["feasible"] == True]
    infeas = df[df["feasible"] == False]
    axes[1].scatter(feas["split_%"], feas["m_TO_kg"], marker="o", label="Feasible (MTOW & OEI)")
    axes[1].scatter(infeas["split_%"], infeas["m_TO_kg"], marker="x", label="Infeasible (OEI or MTOW)")
    axes[1].axhline(23000.0, linestyle="--", linewidth=1.2, color="red", label="MTOW Limit (23,000 kg)")
    axes[1].set_title("Takeoff Mass & Feasibility vs. Power Split")
    axes[1].set_xlabel("Electric Power Split (%)")
    axes[1].set_ylabel("Takeoff Mass m_TO (kg)")
    axes[1].legend()
    axes[1].grid(True, linestyle=":", alpha=0.5)

    fig.tight_layout()
    fig.savefig(plot_path, dpi=250)
    plt.close(fig)
    return plot_path


def make_dot_architecture(out_dir: Path) -> Path:
    arch = json.loads((out_dir / "architecture_model.json").read_text(encoding="utf-8"))
    reqs = pd.read_csv(out_dir / "derived_requirements.csv")
    dot_path = out_dir / "hep70_architecture.dot"

    lines = [
        "digraph HEP70_Architecture {",
        "  rankdir=LR;",
        '  node [shape=box, style="rounded,filled", fillcolor="#eef4ff", fontname="Arial"];',
    ]
    for node in arch["nodes"]:
        iface_str = "\\n".join(node["interfaces"])
        lines.append(f'  "{node["id"]}" [label="{node["name"]}\\n[{iface_str}]"];')

    lines.append('  "N-TURB" -> "N-ELEC" [label="Mechanical Shaft / Coupling"];')
    lines.append('  "N-ELEC" -> "N-TMS" [label="Waste Heat (I2R + Drive)"];')
    lines.append('  "N-TMS" -> "N-ELEC" [label="Coolant Flow"];')
    lines.append('  "N-EMC" -> "N-TURB" [label="Throttle / Split Cmd"];')
    lines.append('  "N-EMC" -> "N-ELEC" [label="Boost / SoC Limit Cmd"];')
    lines.append('  "N-EMC" -> "N-TMS" [label="Cooling / Derate Cmd"];')

    for _, r in reqs.iterrows():
        rid = r["req_id"]
        lines.append(f'  "{rid}" [shape=note, fillcolor="#fffbe6", label="{rid}: {r["metric"]}"];')
        if rid.startswith("SYS"):
            lines.append(f'  "{rid}" -> "N-EMC" [style=dashed];')
        elif "PROP" in rid:
            lines.append(f'  "{rid}" -> "N-TURB" [style=dashed];')
        elif "BAT" in rid:
            lines.append(f'  "{rid}" -> "N-ELEC" [style=dashed];')
        elif "TMS" in rid:
            lines.append(f'  "{rid}" -> "N-TMS" [style=dashed];')

    lines.append("}")
    dot_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if shutil.which("dot"):
        subprocess.run(["dot", "-Tpng", str(dot_path), "-o", str(out_dir / "hep70_architecture.png")], check=False)

    return dot_path


def make_assumptions_audit(out_dir: Path) -> Path:
    audit_md = """# HEP-70 Assumptions Audit Checklist (Verify Before Thesis / Final Sign-Off)

Replace or verify every provisional parameter below against primary aircraft/engine/battery sources:

1. **Aircraft & Payload Baseline:** `MTOW_KG = 23000.0`, `OEW_BASE_KG = 13500.0`, `PAYLOAD_FIXED_KG = 6650.0`, `RESERVE_FRACTION = 0.25`, `TARGET_BLOCK_FUEL_KG = 1115.0`.
2. **Mission & Aerodynamics:** `CRUISE_ALT_FT = 20000.0`, `CRUISE_KTAS = 270.0`, `CLIMB_KTAS = 190.0`, `MEAN_ROC_FPM = 970.0`, `DESCENT_NM_PER_1000FT = 3.0`, `L_OVER_D_CRUISE = 15.0`, `ETA_P_CRUISE = 0.85`, `ETA_P_CLIMB = 0.78`.
3. **Turboshaft & OEI Limits:** `BASE_ENG_TOTAL_KW` (`2 * 2750 shp`), `BASE_ENG_MASS_KG = 960.0`, `ENG_MASS_EXP = 0.82`, `SFC_BASE_KG_KWH = 0.305`, `MIN_OEI_CLIMB_FPM = 450.0` at `MIN_OEI_CLIMB_KTAS = 140.0`.
4. **Hybrid Drive, Battery & Thermal:** `ELEC_DRIVE_EFF = 0.90`, `MIN_SOC_LIMIT = 0.20`, `EOL_CAPACITY_RETENTION = 0.80`, `MOTOR_INV_KG_PER_KW = 0.25`, `TMS_KG_PER_KW_HEAT = 0.60`, `COOLING_POWER_PENALTY_PER_KW = 2.0e-5`, `BATTERY_LOSS_FRACTION = 0.06`.
"""
    audit_path = out_dir / "assumptions_audit.md"
    audit_path.write_text(audit_md, encoding="utf-8")
    return audit_path


def update_readme_plot_link() -> None:
    readme = Path("README.md")
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        if "trade_study_overview.png" not in text:
            text += "\n## Trade Study Visualization\n\n![Trade Study Overview](se_outputs/trade_study_overview.png)\n"
            readme.write_text(text, encoding="utf-8")


def main() -> None:
    out_dir = Path("se_outputs")
    out_dir.mkdir(parents=True, exist_ok=True)
    plot_path = make_plot(out_dir)
    dot_path = make_dot_architecture(out_dir)
    audit_path = make_assumptions_audit(out_dir)
    update_readme_plot_link()
    print(f"Created: {plot_path}, {dot_path}, {audit_path} and updated README.md")


if __name__ == "__main__":
    main()
