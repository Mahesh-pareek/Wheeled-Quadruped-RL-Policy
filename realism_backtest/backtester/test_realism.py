"""Tests for the physics presets, delays, IMU attitude filter, bias drift and fall rules."""

import argparse
import sys
import tempfile
import unittest
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from _hw_realism import MahonyAttitude, SensorDelay, TargetDelay, tilt_error_deg  # noqa: E402
from backtester.noise_model import ObservationNoiseModel  # noqa: E402
from backtester.runner import parser, resolve_physics  # noqa: E402
from backtester.telemetry import MissionMonitor  # noqa: E402


def _quat_axis(axis, angle):
    axis = np.asarray(axis, dtype=float) / np.linalg.norm(axis)
    return np.array([np.cos(angle / 2), *(np.sin(angle / 2) * axis)])


def _quat_mul(a, b):
    out = np.zeros(4)
    mujoco.mju_mulQuat(out, a, b)
    return out


def _proj_grav(q):
    mat = np.zeros(9)
    mujoco.mju_quat2Mat(mat, q)
    return mat.reshape(3, 3).T @ np.array([0.0, 0.0, -1.0])


class PhysicsPresetTests(unittest.TestCase):
    def _args(self, *argv):
        return parser().parse_args(["--policy", "p.pt", "--suite", "s.json", *argv])

    def test_default_is_organisers_solver(self):
        physics = resolve_physics(self._args())
        self.assertEqual((physics["sim_timestep"], physics["impratio"], physics["integrator"]),
                         (0.0005, 100.0, "rk4"))
        self.assertTrue(physics["forced"])

    def test_team_and_training_presets(self):
        team = resolve_physics(self._args("--physics", "team"))
        self.assertEqual((team["sim_timestep"], team["impratio"], team["integrator"]),
                         (0.005, 10.0, "rk4"))
        train = resolve_physics(self._args("--physics", "training"))
        self.assertEqual(train["integrator"], "implicitfast")

    def test_explicit_flags_override_preset(self):
        physics = resolve_physics(self._args("--sim-timestep", "0.0025", "--impratio", "50"))
        self.assertEqual((physics["sim_timestep"], physics["impratio"]), (0.0025, 50.0))
        self.assertEqual(physics["integrator"], "rk4")

    def test_scenario_mode_keeps_legacy_defaults_unforced(self):
        physics = resolve_physics(self._args("--physics", "scenario"))
        self.assertFalse(physics["forced"])
        self.assertEqual((physics["sim_timestep"], physics["impratio"]), (0.005, 10.0))

    def test_rejects_coarse_step(self):
        with self.assertRaises(ValueError):
            resolve_physics(self._args("--sim-timestep", "0.02"))


class DelayTests(unittest.TestCase):
    def test_zero_delay_is_passthrough(self):
        delay = TargetDelay([0.0, 0.0], [0.0, 0.0])
        delay.push(0.0, [1.0, 2.0])
        np.testing.assert_array_equal(delay.current(0.0, [1.0, 2.0]), [1.0, 2.0])

    def test_per_joint_delay_in_seconds(self):
        delay = TargetDelay([0.015, 0.0], [0.0, 0.0])
        delay.push(0.0, [1.0, 1.0])
        delay.push(0.02, [2.0, 2.0])
        np.testing.assert_allclose(delay.current(0.0, [1.0, 1.0]), [0.0, 1.0])
        np.testing.assert_allclose(delay.current(0.0145, [1.0, 1.0]), [0.0, 1.0])
        np.testing.assert_allclose(delay.current(0.015, [1.0, 1.0]), [1.0, 1.0])
        np.testing.assert_allclose(delay.current(0.02, [2.0, 2.0]), [1.0, 2.0])
        np.testing.assert_allclose(delay.current(0.035, [2.0, 2.0]), [2.0, 2.0])

    def test_delay_is_independent_of_physics_step(self):
        # The same 15 ms delay releases at the same time at 5 ms and 0.5 ms steps.
        for dt in (0.005, 0.0005):
            delay = TargetDelay([0.015], [0.0])
            released_at = None
            for step in range(int(0.1 / dt)):
                t = step * dt
                if step % round(0.02 / dt) == 0:
                    delay.push(t, [t + 1.0])
                if released_at is None and delay.current(t, [t + 1.0])[0] > 0:
                    released_at = t
            self.assertAlmostEqual(released_at, 0.015, places=6)

    def test_queue_stays_bounded(self):
        delay = TargetDelay([0.02], [0.0])
        for step in range(10000):
            t = step * 0.0005
            if step % 40 == 0:
                delay.push(t, [float(step)])
            delay.current(t, [0.0])
        self.assertLessEqual(len(delay.entries), 3)

    def test_sensor_delay_reads_old_sample(self):
        delay = SensorDelay(0.005)
        for step in range(100):
            delay.record(step * 0.0005, {"v": step})
        self.assertEqual(delay.read(99 * 0.0005, {"v": -1})["v"], 89)
        self.assertEqual(SensorDelay(0.0).read(1.0, {"v": 7})["v"], 7)


class MahonyTests(unittest.TestCase):
    def test_static_error_converges(self):
        truth = _quat_axis([1, 0, 0], np.radians(20))
        start = _quat_axis([1, 0, 0], np.radians(30))   # 10 degrees off
        filt = MahonyAttitude(start, kp=1.0, ki=0.0)
        accel = -9.81 * _proj_grav(truth)               # specific force at rest: up
        for _ in range(int(8.0 / 0.0005)):
            filt.update(np.zeros(3), accel, 0.0005)
        self.assertLess(tilt_error_deg(_proj_grav(truth), filt.projected_gravity()), 0.05)

    def test_tracks_pure_rotation_from_gyro(self):
        q = _quat_axis([0, 1, 0], 0.0)
        filt = MahonyAttitude(q, kp=1.0, ki=0.0)
        omega = np.array([0.0, 0.8, 0.0])               # body-frame pitch rate
        dt = 0.0005
        for _ in range(int(0.5 / dt)):
            q = _quat_mul(q, _quat_axis(omega, np.linalg.norm(omega) * dt))
            filt.update(omega, -9.81 * _proj_grav(q), dt)
        self.assertLess(tilt_error_deg(_proj_grav(q), filt.projected_gravity()), 0.1)

    def test_forward_acceleration_tilts_the_estimate(self):
        # The physical effect this filter exists to expose: 4 m/s^2 of forward
        # acceleration on a level body looks like ~22 degrees of pitch.
        q = _quat_axis([0, 0, 1], 0.0)
        filt = MahonyAttitude(q, kp=1.0, ki=0.0)
        accel = np.array([4.0, 0.0, 9.81])
        for _ in range(int(2.0 / 0.0005)):
            filt.update(np.zeros(3), accel, 0.0005)
        err = tilt_error_deg(_proj_grav(q), filt.projected_gravity())
        self.assertGreater(err, 15.0)
        self.assertLess(err, 23.0)


class NoiseWalkTests(unittest.TestCase):
    def test_walk_grows_with_time_and_feeds_bias(self):
        finals = []
        for seed in range(200):
            model = ObservationNoiseModel({"seed": seed, "channels": {
                "base_ang_vel": {"walk": 0.01}}})
            model.dt = 0.02
            for _ in range(500):                       # 10 s
                model.apply("base_ang_vel", np.zeros(3))
            finals.append(model.bias_for("base_ang_vel")[2])
        # Random-walk std after 10 s = 0.01 * sqrt(10) = 0.0316.
        self.assertAlmostEqual(float(np.std(finals)), 0.0316, delta=0.006)

    def test_fixed_bias_reported(self):
        model = ObservationNoiseModel({"channels": {"base_ang_vel": {"bias": [0, 0, 0.02]}}})
        np.testing.assert_allclose(model.bias_for("base_ang_vel"), [0, 0, 0.02])
        np.testing.assert_allclose(model.bias_for("joint_vel_rel"), np.zeros(16))

    def test_unknown_key_rejected(self):
        with self.assertRaises(ValueError):
            ObservationNoiseModel({"channels": {"base_ang_vel": {"drift": 0.1}}})


class FallRuleTests(unittest.TestCase):
    # roll 65 deg then pitch 40 deg: both under 70, but total tilt is ~71 deg.
    def _run(self, rule):
        model = mujoco.MjModel.from_xml_string(
            '<mujoco><option timestep="0.01" gravity="0 0 0"/><worldbody><body name="base">'
            '<freejoint/><geom type="box" size="0.1 0.1 0.1" mass="1"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        data.qpos[3:7] = _quat_mul(_quat_axis([0, 1, 0], np.radians(40)),
                                   _quat_axis([1, 0, 0], np.radians(65)))
        mujoco.mj_forward(model, data)
        scenario = {"cmd_vel": [0, 0, 0], "terminate_on_safety": False}
        if rule:
            scenario["fall_rule"] = rule
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [], [], scenario, tmp)
            for _ in range(5):
                mujoco.mj_step(model, data)
                monitor.observe(data, np.zeros(3))
            return monitor.write()

    def test_default_rule_is_roll_pitch_and_tilt_is_still_reported(self):
        result = self._run(None)
        self.assertEqual(result["fall_rule"], "roll_pitch")
        self.assertTrue(result["safety_pass"])
        self.assertIsNone(result["fell_roll_pitch_rule_at_s"])
        self.assertIsNotNone(result["fell_tilt_rule_at_s"])
        self.assertGreater(result["max_tilt_deg"], 70)

    def test_tilt_and_either_rules_fail(self):
        for rule in ("tilt", "either"):
            result = self._run(rule)
            self.assertFalse(result["safety_pass"], rule)
            self.assertTrue(result["fell"], rule)

    def test_bad_rule_rejected(self):
        with self.assertRaises(ValueError):
            self._run("yaw")



class ConvergenceCompareTests(unittest.TestCase):
    TOL = {"speed_rel": 0.05, "progress_abs": 0.05, "angle_deg": 10.0, "yaw_rmse_abs": 0.1}
    REF = {"status": "completed", "safety_pass": "True", "max_sustained_forward_2s_mps": "8.5",
           "progress_fraction": "1.0", "finish_100m_s": "13.5", "max_roll_abs_deg": "5",
           "max_pitch_abs_deg": "20", "max_tilt_deg": "21", "yaw_rmse_radps": "0.3"}

    def test_identical_case_converges(self):
        from backtester.convergence import compare_case
        self.assertEqual(compare_case(self.REF, dict(self.REF), self.TOL), [])

    def test_speed_and_safety_divergence_reported(self):
        from backtester.convergence import compare_case
        other = {**self.REF, "max_sustained_forward_2s_mps": "6.4", "safety_pass": "False"}
        reasons = compare_case(self.REF, other, self.TOL)
        self.assertTrue(any("speed" in r for r in reasons))
        self.assertTrue(any("safety" in r for r in reasons))

    def test_finish_only_at_one_step_is_divergence(self):
        from backtester.convergence import compare_case
        reasons = compare_case(self.REF, {**self.REF, "finish_100m_s": ""}, self.TOL)
        self.assertTrue(any("finish" in r for r in reasons))



class TerrainRealismTests(unittest.TestCase):
    def test_soft_ground_never_rolls_easier_than_pavement(self):
        from backtester.terrain_catalog import SURFACE_CATALOG
        pavement = SURFACE_CATALOG["pavement"]["friction"][2]
        self.assertAlmostEqual(pavement, 0.01)   # the organisers' wheel value
        for name in ("grass", "wet_grass", "dirt", "gravel", "sand", "mud"):
            self.assertGreater(SURFACE_CATALOG[name]["friction"][2], pavement, name)

    def test_committed_scenes_have_no_low_rolling_value(self):
        xmls = ROOT / "xterra_loco/mjlab/assets/dhav1w/xmls"
        stale = [f.name for f in xmls.glob("scene_*.xml") if '0.02 0.002"' in f.read_text()]
        self.assertEqual(stale, [])

    def test_soft_scene_pushes_a_sunk_wheel_up(self):
        from types import SimpleNamespace
        from _media import Media
        from _scene_builder import build_soft_scene
        # Next to the robot so its include and meshdir resolve; removed afterwards.
        path = ROOT / "xterra_loco/mjlab/assets/dhav1w/xmls/_test_soft_tmp.xml"
        try:
            path.write_text(build_soft_scene("dry_sand", seed=1, length=10.0))
            model = mujoco.MjModel.from_xml_path(str(path))
        finally:
            path.unlink(missing_ok=True)
        data = mujoco.MjData(model)
        base = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "base")
        data.qpos[0] = 6.0                     # over the soil strip
        data.qpos[2] = 0.40                    # wheels below the ~0.44 m stance: sunk
        mujoco.mj_forward(model, data)
        root = int(model.body_rootid[base])
        media = Media.from_model(SimpleNamespace(
            model=model, data=data, base_id=base,
            smod=SimpleNamespace(FOOT_GEOM_NAMES=["FL_wheel_collision", "FR_wheel_collision",
                                                  "RL_wheel_collision", "RR_wheel_collision"]),
            robot_geom=model.body_rootid[model.geom_bodyid] == root))
        self.assertIsNotNone(media)
        wrench = media.wrench()
        self.assertGreater(float(media.sink.max()), 0.0)
        self.assertGreater(float(wrench[:, 2].sum()), 0.0)   # net upward soil force

    def test_organisers_battery_matches_their_sweep(self):
        from backtester.organisers_battery import build_suite
        suite = build_suite({"height_range": [-0.12, 0.03], "pitch_range": [-0.15, 0.15],
                             "roll_range": [-0.12, 0.12]})
        cats = [s["category"] for s in suite["scenarios"]]
        self.assertEqual(cats.count("organisers_flat"), 10 + 7 + 9)
        self.assertEqual(cats.count("organisers_terrain"), 3 * (7 + 5 + 5))
        self.assertEqual(cats.count("organisers_pose"), 15)
        stairs_lateral = next(s for s in suite["scenarios"]
                              if s["id"] == "org_stairs_t_vy_m100")
        # Spawn turned so a rightward body command drives toward +x, into the stairs.
        self.assertAlmostEqual(stairs_lateral["spawn_yaw"], np.pi / 2)


if __name__ == "__main__":
    unittest.main()
