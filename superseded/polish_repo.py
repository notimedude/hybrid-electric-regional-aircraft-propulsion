from pathlib import Path
import pandas as pd


def build_verification_csv(out_dir: Path) -> Path:
    items = [
        ("ASM-01", "Aircraft & Payload", "MTOW_KG", "23000.0 kg", "Pending source check", "ATR 72-600 / PW127XT-M datasheet"),
        ("ASM-02", "Aircraft & Payload", "OEW_BASE_KG", "13500.0 kg", "Assumed baseline", "ATR 72-600 manufacturer empty weight"),
        ("ASM-03", "Aircraft & Payload", "PAYLOAD_FIXED_KG", "6650.0 kg", "Assumed fixed payload", "Mission payload definition (70 pax basis)"),
        ("ASM-04", "Aircraft & Payload", "RESERVE_FRACTION", "0.25", "Assumed reserve rule", "Regional IFR reserve policy / fuel model"),
        ("ASM-05", "Aircraft & Payload", "TARGET_BLOCK_FUEL_KG", "1115.0 kg", "Reference target (-4.5% vs run)", "400 NM regional turboprop reference"),
        ("ASM-06", "Mission & Aero", "CRUISE_ALT_FT / CRUISE_KTAS", "20000 ft / 270 KTAS", "Assumed / typical cruise", "Regional turboprop cruise envelope"),
        ("ASM-07", "Mission & Aero", "MEAN_ROC_FPM / CLIMB_KTAS", "970 fpm / 190 KTAS", "Assumed climb profile", "Climb performance chart / POH"),
        ("ASM-08", "Mission & Aero", "L_OVER_D_CRUISE / ETA_P_CRUISE", "15.0 / 0.85", "Assumed aero/prop efficiency", "Turboprop aerodynamic & propulsive model"),
        ("ASM-09", "Turboshaft & OEI", "BASE_ENG_TOTAL_KW / SFC_BASE_KG_KWH", "2x2750 shp / 0.305 kg/kWh", "Assumed engine baseline", "PW127 / PW127XT-M rated power & BSFC"),
        ("ASM-10", "Turboshaft & OEI", "MIN_OEI_CLIMB_FPM", "450 fpm @ 140 KTAS", "Assumed OEI gate", "CS-25 / FAR 25 / AFM OEI climb criteria"),
        ("ASM-11", "Hybrid & Thermal", "PACK_WH_KG / MIN_SOC_LIMIT / EOL", "250-600 Wh/kg / 0.20 / 0.80", "Assumed battery & aging", "Aviation battery roadmap & EoL limits"),
        ("ASM-12", "Hybrid & Thermal", "MOTOR_INV_KG_PER_KW / TMS_KG_PER_KW_HEAT", "0.25 / 0.60", "Assumed powertrain/TMS mass", "Electric motor/inverter & cooling loop data"),
        ("ASM-13", "Hybrid & Thermal", "COOLING_POWER_PENALTY_PER_KW", "2.0e-5", "Assumed cooling power drag", "Active thermal rejection drag model"),
    ]
    df = pd.DataFrame(items, columns=["id", "category", "parameter", "current_value", "status", "source_to_verify"])
    csv_path = out_dir / "assumptions_verification.csv"
    df.to_csv(csv_path, index=False)
    return csv_path


def update_readme_license_and_audit() -> None:
    readme = Path("README.md")
    if readme.exists():
        text = readme.read_text(encoding="utf-8")
        additions = []
        if "assumptions_verification.csv" not in text:
            additions.append("\n## Assumptions & Verification\n\nSee `se_outputs/assumptions_audit.md` and `se_outputs/assumptions_verification.csv` for provisional inputs awaiting source confirmation.")
        if "## License" not in text:
            additions.append("\n## License\n\nReleased under the [MIT License](LICENSE).")
        if additions:
            readme.write_text(text + "\n".join(additions) + "\n", encoding="utf-8")


def main() -> None:
    out_dir = Path("se_outputs")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = build_verification_csv(out_dir)
    update_readme_license_and_audit()
    print(f"Updated README.md and generated {csv_path}")


if __name__ == "__main__":
    main()
