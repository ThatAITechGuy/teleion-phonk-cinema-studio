#!/usr/bin/env python3
"""Teleion Kinematic Rig, Pivot-Invariance, Joint-DOF & Rain-Fluid Coupling Critic (D08).

Audits `motion_rig_learning_report.json` + `rain_fluid_state.json` + `rig_spec.json` and emits
deterministic PASS/FAIL decisions and prescriptive mutation feedback edges back to D04/D05.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List


def evaluate_rig_motion_and_fluid(
    rig_spec: Dict[str, Any],
    motion_report: Dict[str, Any],
    fluid_state: Dict[str, Any],
) -> Dict[str, Any]:
    flags: List[str] = []
    prescriptions: List[Dict[str, Any]] = []

    bones = rig_spec.get("mechanical_rig", {}).get("bones", [])
    mech = motion_report.get("final_mechanical_metrics", {})
    quad = motion_report.get("final_quadruped_lovo_ik", {})
    dh = fluid_state.get("droplet_hysteresis", {})
    sw = fluid_state.get("shallow_water_wake", {})

    checks = {
        "bone_count_ge_24": len(bones) >= 24,
        "pivot_drift_zero_mm": float(mech.get("max_pivot_drift_mm", 99.0)) <= 0.05,
        "dof_violations_zero": int(mech.get("dof_violations", 99)) == 0,
        "contact_penetration_sub_mm": float(mech.get("mean_contact_penetration_mm", 99.0)) <= 0.5,
        "wheel_skate_sub_mm": float(mech.get("mean_wheel_skate_mm", 99.0)) <= 0.5,
        "wishbone_articulation_live": float(mech.get("wishbone_range_deg", 0.0)) >= 4.0,
        "gimbal_stabilized_sub_1deg": float(mech.get("gimbal_horizon_err_deg", 99.0)) <= 1.0,
        "quadruped_lovo_ik_sub_5mm": float(quad.get("lovo_mean_paw_ik_err_mm", 99.0)) <= 5.0,
        "ratchet_rollback_verified": int(motion_report.get("rollbacks_triggered", 0)) >= 1,
        "rain_weber_splash_active": int(dh.get("splash_crown_impacts", 0)) >= 20,
        "droplet_hysteresis_both_states": int(dh.get("pinned_beads", 0)) > 0 and int(dh.get("sliding_streaks", 0)) > 0,
        "shallow_water_wake_coupled": float(sw.get("final_wave_rms_m", 0.0)) >= 0.001 and float(sw.get("foam_coverage_pct", 0.0)) >= 1.0,
    }

    for k, ok in checks.items():
        if not ok:
            flags.append(f"FAIL_{k.upper()}")
            target = "D05_RAIN_FLUID_INTERACTION" if ("rain" in k or "droplet" in k or "water" in k) else "D04_MULTISTEP_MOTION_LEARN"
            prescriptions.append({"target_node": target, "check": k, "action": f"Re-tune parameters to satisfy {k}"})

    passed = sum(1 for v in checks.values() if v)
    score = round(100.0 * passed / len(checks), 2)
    return {
        "status": "PASS" if not flags else "REJECT",
        "score": score,
        "passed_checks": passed,
        "total_checks": len(checks),
        "checks": checks,
        "flags": flags,
        "prescriptions": prescriptions,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Rig/Pivot/Motion & Rain-Fluid Coupling")
    parser.add_argument("--rig-spec", type=Path, required=True)
    parser.add_argument("--motion-report", type=Path, required=True)
    parser.add_argument("--fluid-state", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    res = evaluate_rig_motion_and_fluid(
        json.loads(args.rig_spec.read_text(encoding="utf-8")),
        json.loads(args.motion_report.read_text(encoding="utf-8")),
        json.loads(args.fluid_state.read_text(encoding="utf-8")),
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"[RIG/FLUID CRITIC] {res['status']} {res['score']}/100 ({res['passed_checks']}/{res['total_checks']}) flags={res['flags']}")
    return 0 if res["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
