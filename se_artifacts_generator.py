import json
from pathlib import Path
import pandas as pd


def generate_se_artifacts(out_dir: str = "se_outputs") -> None:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Requirements (derived/tentative placeholders until sweep & OEI checks finish)
    requirements = [
        {
            "req_id": "SYS-REQ-001",
            "level": "System",
            "statement": "The aircraft shall carry fixed payload over the 400 NM mission without exceeding MTOW.",
            "metric": "m_TO <= MTOW; payload fixed",
            "status": "Draft - Verify against baseline run",
            "verification": "Analysis & Simulation",
        },
        {
            "req_id": "SYS-REQ-002",
            "level": "System",
            "statement": "The propulsion architecture shall be evaluated on block fuel and total energy per payload-km at equal payload.",
            "metric": "g_fuel/(payload*km) & MJ/(payload*km)",
            "status": "Draft - Baseline reference",
            "verification": "Analysis",
        },
        {
            "req_id": "SUB-PROP-001",
            "level": "Subsystem",
            "statement": "Turboshaft engines shall satisfy One-Engine-Inoperative (OEI) climb gradient without relying on non-redundant electric boost.",
            "metric": "OEI climb met with electric credit = 0",
            "status": "Draft - Needs certification/AFM check",
            "verification": "Analysis & Flight/Sim Check",
        },
        {
            "req_id": "SUB-BAT-001",
            "level": "Subsystem",
            "statement": "Battery State of Charge shall remain at or above the minimum reserve floor across the mission.",
            "metric": "min(SoC) >= SoC_min (EoL derated)",
            "status": "Draft - Set from simulated energy",
            "verification": "Simulation & HIL",
        },
        {
            "req_id": "SUB-TMS-001",
            "level": "Subsystem",
            "statement": "Thermal management shall reject peak electrical/battery losses during active boost without exceeding cell temperature limits.",
            "metric": "T_cell <= T_max during active cooling",
            "status": "Draft - Needs I^2R + motor/inv thermal model",
            "verification": "Analysis & Ground Test",
        },
    ]

    # 2. FMEA table
    fmea = [
        {
            "fmea_id": "FMEA-01",
            "item": "HV Battery / Electric Boost Path",
            "failure_mode": "Loss of electric boost or battery thermal fault",
            "local_effect": "Electric assist unavailable; cooling demand or isolation triggered",
            "aircraft_effect": "Higher turbine load or loss of boost; must not violate OEI/mission safety",
            "mitigation": "Size turbine for independent OEI requirement; isolate faulted branch",
        },
        {
            "fmea_id": "FMEA-02",
            "item": "Power-Combining Coupling",
            "failure_mode": "Seized electric drive or clutch fault",
            "local_effect": "Mechanical drag or torque transfer disturbance",
            "aircraft_effect": "Increased shaft drag or loss of propulsive margin",
            "mitigation": "Mechanical decoupling / disconnect provision & fault detection",
        },
        {
            "fmea_id": "FMEA-03",
            "item": "Thermal Management Loop",
            "failure_mode": "Coolant flow loss or actuator jam",
            "local_effect": "Reduced heat rejection during high-load phase",
            "aircraft_effect": "Overheating risk if hybrid power is not derated",
            "mitigation": "Derate hybrid power on thermal warning; gate cooling drag to active state",
        },
    ]

    # 3. Verification & Validation matrix
    vv_matrix = [
        {
            "vv_id": "VV-01",
            "req_id": "SYS-REQ-001",
            "method": "Simulation",
            "artifact": "phase1_baseline.py mass-closure log",
            "pass_criteria": "Converged fuel burn and m_TO <= MTOW",
        },
        {
            "vv_id": "VV-02",
            "req_id": "SUB-PROP-001",
            "method": "Analysis",
            "artifact": "engine_sizing_oei_check.md",
            "pass_criteria": "OEI climb satisfied without unverified electric credit",
        },
        {
            "vv_id": "VV-03",
            "req_id": "SUB-BAT-001",
            "method": "Simulation",
            "artifact": "soc_trajectory.csv",
            "pass_criteria": "SoC stays >= reserve floor including EoL factor",
        },
    ]

    # 4. Architecture & Interface JSON (for programmatic Capella / SysML import scripts)
    arch_spec = {
        "project": "HEP-70",
        "mission_range_nm": 400.0,
        "subsystems": [
            {"id": "SUB-TURB", "name": "Turboshaft Propulsion", "interfaces": ["Mechanical Shaft", "Fuel Feed"]},
            {"id": "SUB-ELEC", "name": "Electric Drive & Battery", "interfaces": ["HV DC Bus", "Mechanical Shaft", "Cooling Loop"]},
            {"id": "SUB-TMS", "name": "Thermal Management System", "interfaces": ["Coolant Loop", "Ram Air / Exhaust"]},
            {"id": "SUB-EMC", "name": "Energy Management Controller", "interfaces": ["Control / Telemetry Bus"]},
        ],
    }

    pd.DataFrame(requirements).to_csv(out_path / "requirements.csv", index=False)
    pd.DataFrame(fmea).to_csv(out_path / "fmea.csv", index=False)
    pd.DataFrame(vv_matrix).to_csv(out_path / "vv_matrix.csv", index=False)
    (out_path / "architecture_spec.json").write_text(json.dumps(arch_spec, indent=2), encoding="utf-8")

    print(f"Generated artifacts in: {out_path.resolve()}")


if __name__ == "__main__":
    generate_se_artifacts()