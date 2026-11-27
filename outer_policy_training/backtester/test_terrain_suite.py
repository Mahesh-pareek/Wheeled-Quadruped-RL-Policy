import json
import tempfile
import unittest
from pathlib import Path

import mujoco

from backtester.runner import _write_aggregate, load_suite
from backtester.terrain_catalog import surface_names, surface_profile
from backtester.terrain_suite import build_suite
from scripts._scene_builder import (
    ROBOTS, build_sloped_surface_scene, build_surface_scene, build_transition_scene,
)


class TerrainSuiteTests(unittest.TestCase):
    def test_catalog_covers_requested_outdoor_surfaces_and_returns_copies(self):
        names = set(surface_names())
        self.assertTrue({"gravel", "grass", "wood", "pavement", "dirt", "sand", "mud", "wet_grass"} <= names)
        first = surface_profile("gravel")
        first["friction"][0] = 100
        self.assertNotEqual(surface_profile("gravel")["friction"][0], 100)
        with self.assertRaises(ValueError):
            surface_profile("ice")

    def test_surface_and_transition_scene_models_compile(self):
        xml_dir, _ = ROBOTS["dhav1w"]
        for content in (build_surface_scene("grass", seed=17),
                        build_transition_scene("pavement", "gravel", seed=19),
                        build_sloped_surface_scene("grass", 10)):
            with tempfile.NamedTemporaryFile(mode="w", suffix=".xml", dir=xml_dir,
                                             delete=False, encoding="utf-8") as handle:
                handle.write(content)
                path = Path(handle.name)
            try:
                model = mujoco.MjModel.from_xml_path(str(path))
                self.assertGreater(model.ngeom, 1)
            finally:
                path.unlink(missing_ok=True)

    def test_smoke_tier_builds_three_labeled_scenarios(self):
        suite = build_suite("smoke", "tune")
        self.assertEqual({case["terrain_family"] for case in suite["scenarios"]},
                         {"pavement", "grass", "gravel"})
        self.assertTrue(all(case["surface_types"] for case in suite["scenarios"]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "suite.json"
            path.write_text(json.dumps(suite), encoding="utf-8")
            loaded = load_suite(path)
        self.assertEqual(loaded["terrain_gate_min_pass_rate"], 0.90)

    def test_holdout_uses_different_surface_seed_and_suite_families(self):
        tune = build_suite("smoke", "tune")
        holdout = build_suite("smoke", "holdout")
        self.assertNotEqual(tune["scenarios"][0]["model"], holdout["scenarios"][0]["model"])
        self.assertEqual(tune["scenarios"][0]["terrain_family"],
                         holdout["scenarios"][0]["terrain_family"])

    def test_regression_tier_covers_all_materials_transitions_slopes_and_shapes(self):
        suite = build_suite("regression", "tune")
        families = {case["terrain_family"] for case in suite["scenarios"]}
        surfaces = {surface for case in suite["scenarios"] for surface in case["surface_types"]}
        self.assertTrue({"pavement", "wood", "grass", "dirt", "gravel", "sand", "mud", "wet_grass"} <= surfaces)
        self.assertIn("transition", families)
        self.assertIn("slope", families)
        self.assertIn("uneven", families)
        self.assertIn("stairs", families)
        self.assertIn("concave_potholes", families)
        self.assertGreater(len(suite["scenarios"]), 20)

    def test_stress_suite_has_no_aggregate_score_configuration(self):
        suite = build_suite("stress", "tune")
        self.assertNotIn("score_weights", suite)
        self.assertNotIn("score_name", suite)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stress.json"
            legacy = {**suite, "score_weights": {"stress": 1.0},
                      "score_name": "retired local score", "score_note": "ignored"}
            path.write_text(json.dumps(legacy), encoding="utf-8")
            loaded = load_suite(path)
        self.assertNotIn("score_weights", loaded)
        self.assertNotIn("score_name", loaded)
        self.assertNotIn("score_note", loaded)

    def test_terrain_gate_counts_failures_and_waits_for_expected_trials(self):
        base = {
            "case_id": "case", "scenario_id": "gravel", "mode": "robustness",
            "trial": 1, "seed": 1, "status": "completed", "return_code": 0,
            "fell": False, "terrain_family": "gravel", "terrain_gate_pass": True,
            "mission_success": True, "safety_pass": True,
            "category": "terrain", "vx_err_rms": None,
            "mission_failure_reasons": [], "failure_reasons": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            manifest = {
                "mode": "robustness", "expected_case_ids": ["case", "missing"],
                "expected_terrain_trials": {"gravel": 2},
                "terrain_gate_min_pass_rate": 0.9,
                "run_id": "test", "started_at_utc": "now",
            }
            _write_aggregate(out, manifest, [base])
            metrics = json.loads((out / "metrics.json").read_text())
            self.assertEqual(metrics["terrain_families"]["gravel"]["gate_status"], "pending")
            failed = {**base, "case_id": "missing", "trial": 2,
                      "terrain_gate_pass": False, "mission_success": False}
            _write_aggregate(out, manifest, [base, failed])
            metrics = json.loads((out / "metrics.json").read_text())
            self.assertEqual(metrics["terrain_families"]["gravel"]["gate_pass_rate"], 0.5)
            self.assertEqual(metrics["terrain_families"]["gravel"]["gate_status"], "fail")
            self.assertIn("Terrain-family gates", (out / "summary.md").read_text())


if __name__ == "__main__":
    unittest.main()
