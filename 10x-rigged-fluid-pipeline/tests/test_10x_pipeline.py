#!/usr/bin/env python3
"""Unit tests for Teleion 10X Formalized DAG, Motion/Rig Learner, Rain/Fluid Engine & Critic."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dag_engine
import motion_rig_fluid_critic
import motion_rig_learner
import rain_fluid_physics


class TestTeleion10XPipeline(unittest.TestCase):
    def test_01_dag_topological_order_and_cycle_guard(self) -> None:
        order = dag_engine.topological_sort(dag_engine.DEFAULT_10_NODE_DAG)
        self.assertEqual(len(order), 10)
        self.assertEqual(order[0].node_id, "D01_REFERENCE_GROUNDING")
        self.assertEqual(order[-1].node_id, "D10_SHOWCASE_AND_DELIVERY")
        cyclic = [
            dag_engine.DagNodeSpec("A", "L1", "A", depends_on=["B"]),
            dag_engine.DagNodeSpec("B", "L2", "B", depends_on=["A"]),
        ]
        with self.assertRaises(ValueError):
            dag_engine.topological_sort(cyclic)

    def test_02_wishbone_and_quadruped_ik_zero_pivot_drift(self) -> None:
        ang, dy, drift = motion_rig_learner.solve_wishbone_pivot_ik(0.11, arm_length=0.50, dof_deg=(-24.0, 24.0))
        self.assertGreater(ang, 10.0)
        self.assertLessEqual(abs(ang), 24.0)
        self.assertGreater(dy, 0.0)
        self.assertAlmostEqual(drift, 0.0, places=5)

        q = motion_rig_learner.solve_dls_3bone_quadruped_ik(
            motion_rig_learner.np.array([0.06, -0.33]), damping=0.02
        )
        self.assertLess(q["target_err_mm"], 2.0)
        self.assertAlmostEqual(q["max_pivot_drift_mm"], 0.0, places=5)

    def test_03_5stage_motion_learner_improves_and_triggers_rollback(self) -> None:
        spec = json.loads((ROOT / "rig_spec.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            rep = motion_rig_learner.run_5stage_ratchet_learning(spec, Path(td))
            self.assertGreater(rep["best_score"], rep["pass1_score"])
            self.assertGreaterEqual(rep["rollbacks_triggered"], 1)
            self.assertEqual(rep["final_mechanical_metrics"]["dof_violations"], 0)
            self.assertAlmostEqual(rep["final_mechanical_metrics"]["max_pivot_drift_mm"], 0.0, places=5)
            self.assertAlmostEqual(rep["final_mechanical_metrics"]["mean_wheel_skate_mm"], 0.0, places=5)

    def test_04_rain_fluid_physics_weber_hysteresis_and_wake_maps(self) -> None:
        vt_small = rain_fluid_physics.raindrop_terminal_velocity(1.0)
        vt_large = rain_fluid_physics.raindrop_terminal_velocity(4.0)
        self.assertGreater(vt_large, vt_small)
        we_large = rain_fluid_physics.impact_weber_number(4.0, vt_large)
        self.assertGreater(we_large, 80.0)

        spec = json.loads((ROOT / "rig_spec.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            motion_rig_learner.run_5stage_ratchet_learning(spec, out)
            fl = rain_fluid_physics.run_rain_fluid_engine(out / "learned_rig_motion.json", out)
            self.assertGreater(fl["droplet_hysteresis"]["pinned_beads"], 0)
            self.assertGreater(fl["droplet_hysteresis"]["sliding_streaks"], 0)
            self.assertGreater(fl["shallow_water_wake"]["final_wave_rms_m"], 0.001)
            self.assertTrue((out / "fluid_wake_height_foam.png").is_file())
            self.assertTrue((out / "fluid_wake_normal.png").is_file())

            crit = motion_rig_fluid_critic.evaluate_rig_motion_and_fluid(
                spec,
                json.loads((out / "motion_rig_learning_report.json").read_text(encoding="utf-8")),
                fl,
            )
            self.assertEqual(crit["status"], "PASS", f"Critic failed: {crit}")
            self.assertEqual(crit["score"], 100.0)


if __name__ == "__main__":
    unittest.main()
