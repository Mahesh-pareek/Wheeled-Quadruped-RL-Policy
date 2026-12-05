import json
import tempfile
import unittest
from pathlib import Path

import mujoco
import numpy as np

from backtester.runner import load_suite, realize_scenario, stable_seed
from backtester.scenario import ScenarioRuntime, validate_scenario
from backtester.telemetry import MissionMonitor
from scripts._scene_builder import resolve_scene
from scripts._scene_load import load_model, prioritize_terrain_contacts


class FrameworkTests(unittest.TestCase):
    def run_motion(self, velocity=0.0, duration=3.0, command=None, extra=None,
                   tilt=0.0, tilt_axis="roll"):
        scenario = {"duration_s": duration, "cmd_vel": command or [1, 0, 0], **(extra or {})}
        model = mujoco.MjModel.from_xml_string('<mujoco><option timestep="0.01" gravity="0 0 0"/><worldbody><body name="base"><freejoint/><geom type="box" size="0.1 0.1 0.1" mass="1"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        if tilt_axis == "roll":
            data.qpos[3:7] = [np.cos(tilt / 2), np.sin(tilt / 2), 0, 0]
        else:
            data.qpos[3:7] = [np.cos(tilt / 2), 0, np.sin(tilt / 2), 0]
        data.qvel[0] = velocity
        mujoco.mj_forward(model, data)
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [], [], scenario, tmp)
            for _ in range(round(duration / model.opt.timestep)):
                mujoco.mj_step(model, data)
                monitor.observe(data, np.array(scenario["cmd_vel"], dtype=float))
                if monitor.done:
                    break
            result = monitor.write()
            json.dumps(result, allow_nan=False)
        return result

    def test_stationary_policy_cannot_pass_moving_task(self):
        result = self.run_motion()
        self.assertTrue(result["safety_pass"])
        self.assertFalse(result["mission_success"])
        self.assertNotIn("demo_score", result)
        self.assertIsNone(result["cot_abs"])

    def test_dash_requires_actual_finish(self):
        result = self.run_motion(velocity=1, duration=3, extra={"target_distance_m": 100})
        self.assertIsNone(result["finish_100m_s"])
        self.assertFalse(result["mission_success"])
        self.assertAlmostEqual(result["max_sustained_forward_2s_mps"], 1, places=5)

    def test_leaving_terrain_cannot_pass_on_flat_ground(self):
        result = self.run_motion(velocity=1, extra={"coverage_bounds_m": [-1, 1, -1, 1]})
        self.assertTrue(result["safety_pass"])
        self.assertFalse(result["coverage_pass"])
        self.assertFalse(result["mission_success"])

    def test_finish_crossing_is_measured(self):
        result = self.run_motion(velocity=40, duration=3, command=[40, 0, 0], extra={"target_distance_m": 100})
        self.assertAlmostEqual(result["finish_100m_s"], 2.5, places=5)
        self.assertTrue(result["mission_success"])

    def test_pitch_or_roll_over_70_fails_safety(self):
        for axis in ("roll", "pitch"):
            result = self.run_motion(velocity=1, tilt=np.radians(71), tilt_axis=axis)
            self.assertFalse(result["safety_pass"])
            self.assertTrue(result["fell"])
            self.assertIn("tilt_over_70_deg", result["failure_reasons"])

    def test_exact_70_degree_axis_tilt_is_not_over_limit(self):
        result = self.run_motion(velocity=1, tilt=np.radians(70))
        self.assertTrue(result["safety_pass"])
        self.assertFalse(result["fell"])

    def test_yaw_stall_fails_control(self):
        result = self.run_motion(command=[0, 0, 0.6])
        self.assertFalse(result["mission_success"])

    def test_invalid_timeline_is_rejected(self):
        for timeline in ([{"time_s": 1, "cmd_vel": [1, 0, 0]}],
                         [{"time_s": 0, "cmd_vel": [1, 0, 0]}, {"time_s": 0, "cmd_vel": [0, 0, 0]}]):
            with self.assertRaises(ValueError):
                validate_scenario({"command_timeline": timeline})

    def test_nominal_validates_unused_randomization(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "suite.json"
            path.write_text(json.dumps({"scenarios": [{"id": "bad", "randomize": {"friction_scale": [-1, 1]}}]}))
            with self.assertRaises(ValueError):
                load_suite(path)

    def test_scenario_seed_does_not_depend_on_order(self):
        first = {name: stable_seed(42, name, 0) for name in ["fast", "loaded"]}
        second = {name: stable_seed(42, name, 0) for name in ["loaded", "fast"]}
        self.assertEqual(first, second)
        scenario = {"id": "loaded", "randomize": {"payload_kg": [0, 5]}}
        a = realize_scenario(scenario, "robustness", 0, first["loaded"])
        b = realize_scenario(scenario, "robustness", 0, second["loaded"])
        self.assertEqual(a, b)

    def test_timeline_changes_commands_without_reset(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><geom type="plane" size="1 1 0.1"/></worldbody></mujoco>')
        data = mujoco.MjData(model)
        scenario = {"command_timeline": [{"time_s": 0, "cmd_vel": [1, 0, 0]}, {"time_s": 1, "cmd_vel": [0, 0, 0]}]}
        runtime = ScenarioRuntime(model, data, scenario)
        command = np.zeros(3)
        runtime.update(data, command)
        np.testing.assert_array_equal(command, [1, 0, 0])
        data.time = 1.0
        runtime.update(data, command)
        np.testing.assert_array_equal(command, [0, 0, 0])
        self.assertEqual(data.time, 1.0)

    def test_negative_work_does_not_create_free_efficiency(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="1" contype="0" conaffinity="0"/><body><joint name="spin" type="hinge"/><geom type="sphere" size="0.1" mass="1" contype="0" conaffinity="0"/></body></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [6], [7], {}, tmp)
            data.time = 1.0
            data.qpos[0] = 1.0
            data.qvel[0] = 1.0
            data.qvel[6] = 3.0
            data.qfrc_actuator[6] = -2.0
            monitor.observe(data, np.array([1, 0, 0]))
            result = monitor.write()
        self.assertAlmostEqual(result["mechanical_energy_abs_J"], 6)
        self.assertAlmostEqual(result["mechanical_energy_signed_J"], -6)
        self.assertEqual(result["mechanical_energy_positive_J"], 0)
        self.assertAlmostEqual(result["cot_abs"], 6 / (2 * 9.81))

    def test_self_collision_fails_safety_and_stops_by_default(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.2" mass="1"/></body><body pos="0.1 0 0"><freejoint/><geom type="sphere" size="0.2" mass="1"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [], [], {}, tmp)
            data.time = 0.01
            monitor.observe(data, np.array([0, 0, 0]))
            self.assertTrue(monitor.done)
            result = monitor.write()
        self.assertIn("self_collision", result["failure_reasons"])
        self.assertFalse(result["safety_pass"])
        self.assertFalse(result["fell"])

    def test_self_collision_can_continue_for_diagnostic_capture(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.2" mass="1"/></body><body pos="0.1 0 0"><freejoint/><geom type="sphere" size="0.2" mass="1"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [], [],
                                     {"terminate_on_safety": False}, tmp)
            data.time = 0.01
            monitor.observe(data, np.array([0, 0, 0]))
            self.assertFalse(monitor.done)
            monitor.write()

    def test_moving_com_preserves_integrated_state(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="1"/><body name="eval_payload"><geom type="sphere" size="0.1" mass="2" contype="0" conaffinity="0"/></body></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        data.qpos[0] = 1.2
        data.qvel[0] = 0.4
        data.time = 1
        mujoco.mj_forward(model, data)
        runtime = ScenarioRuntime(model, data, {"payload_kg": 2, "payload_motion": {"amplitude_y_m": 0.02, "period_s": 1.5}})
        before_q, before_v = data.qpos.copy(), data.qvel.copy()
        runtime.update(data, np.zeros(3))
        np.testing.assert_array_equal(data.qpos, before_q)
        np.testing.assert_array_equal(data.qvel, before_v)
        self.assertEqual(data.time, 1)

    def test_moving_payload_xyz_changes_position_without_resetting_state(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="1"/><body name="eval_payload"><geom type="sphere" size="0.1" mass="2" contype="0" conaffinity="0"/></body></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        data.qpos[0] = 1.2
        data.qvel[0] = 0.4
        data.time = 0.375
        mujoco.mj_forward(model, data)
        scenario = {"payload_kg": 2, "payload_motion": {
            "amplitude_x_m": 0.02, "amplitude_y_m": 0.03,
            "amplitude_z_m": 0.01, "period_s": 1.5}}
        runtime = ScenarioRuntime(model, data, scenario)
        before_q, before_v = data.qpos.copy(), data.qvel.copy()
        runtime.update(data, np.zeros(3))
        np.testing.assert_array_equal(data.qpos, before_q)
        np.testing.assert_array_equal(data.qvel, before_v)
        np.testing.assert_allclose(model.body_pos[runtime.payload_id], [0.02, 0.03, 0.01], atol=1e-10)

    def test_two_consecutive_impulses_are_summed_in_their_windows(self):
        scenario = {"duration_s": 1.0, "impulses": [
            {"start_s": 0.2, "duration_s": 0.1, "force_n": 250,
             "direction": [0, 2, 0], "frame": "world"},
            {"start_s": 0.35, "duration_s": 0.1, "force_n": 250,
             "direction": [0, 1, 0], "frame": "world"},
        ]}
        validate_scenario(scenario)
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><geom type="plane" size="1 1 0.1"/></worldbody></mujoco>')
        data = mujoco.MjData(model)
        runtime = ScenarioRuntime(model, data, scenario)
        data.time = 0.2
        np.testing.assert_allclose(runtime.external_force(data), [0, 250, 0])
        data.time = 0.31
        np.testing.assert_allclose(runtime.external_force(data), [0, 0, 0])
        data.time = 0.35
        np.testing.assert_allclose(runtime.external_force(data), [0, 250, 0])
        data.time = 0.45
        np.testing.assert_allclose(runtime.external_force(data), [0, 0, 0])
        with self.assertRaises(ValueError):
            validate_scenario({"duration_s": 1.0, "impulses": [
                {"start_s": 0.2, "duration_s": 0.2, "force_n": 250, "direction": [0, 1, 0]},
                {"start_s": 0.3, "duration_s": 0.1, "force_n": 250, "direction": [0, 1, 0]},
            ]})

    def test_off_center_impulse_adds_base_frame_moment(self):
        model = mujoco.MjModel.from_xml_string('<mujoco><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="1"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        runtime = ScenarioRuntime(model, data, {"duration_s": 1.0, "impulses": [
            {"start_s": 0.0, "duration_s": 0.1, "force_n": 250,
             "direction": [0, 1, 0], "point_base_m": [0, 0, 0.12]},
        ]})
        data.time = 0.05
        force, torque = runtime.external_wrench(data, np.eye(3))
        np.testing.assert_allclose(force, [0, 250, 0])
        np.testing.assert_allclose(torque, [-30, 0, 0])

    def test_friction_timeline_scales_world_terrain_only(self):
        model = mujoco.MjModel.from_xml_string(
            '<mujoco><worldbody><geom name="ground" type="plane" size="1 1 0.1" friction="0.8 0.02 0.01"/>'
            '<body name="base"><freejoint/><geom name="robot" type="sphere" size="0.1" mass="1" friction="0.6 0.03 0.02"/></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        runtime = ScenarioRuntime(model, data, {"friction_scale": 1.0,
            "friction_timeline": [{"time_s": 0, "scale": 0.5}]})
        ground = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "ground")
        robot = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "robot")
        robot_friction = model.geom_friction[robot].copy()
        data.time = 0.01
        runtime.update(data, np.zeros(3))
        np.testing.assert_allclose(model.geom_friction[ground], [0.4, 0.01, 0.005])
        np.testing.assert_array_equal(model.geom_friction[robot], robot_friction)

    def test_generated_surface_priority_applies_wet_marble_friction(self):
        path = resolve_scene("surface:wet_marble:0", robot="dhav1w")
        model = mujoco.MjModel.from_xml_path(str(path))
        ground = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM,
                                   "surface_wet_marble")
        wheel = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM,
                                  "FL_wheel_collision")
        self.assertEqual(int(model.geom_priority[ground]), 2)
        self.assertEqual(int(model.geom_priority[wheel]), 1)
        self.assertEqual(float(model.geom_friction[ground, 0]), 0.25)
        data = mujoco.MjData(model)
        for _ in range(1000):
            mujoco.mj_step(model, data)
            if data.ncon:
                break
        wheel_ground = [c for c in data.contact
                        if ground in (c.geom1, c.geom2) and
                        wheel in (c.geom1, c.geom2)]
        self.assertTrue(wheel_ground)
        self.assertAlmostEqual(float(wheel_ground[0].friction[0]), 0.25, places=5)

    def test_legacy_baseline_scene_gets_terrain_contact_priority_at_load(self):
        scene = Path(__file__).resolve().parents[3] / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_pavement_plane.xml"
        model = mujoco.MjModel.from_xml_path(str(scene))
        ground = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM,
                                   "surface_pavement")
        wheel = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM,
                                  "FL_wheel_collision")
        changed = prioritize_terrain_contacts(model,
                                               ("FL_wheel_collision", "FR_wheel_collision",
                                                "RL_wheel_collision", "RR_wheel_collision"))
        self.assertGreater(changed, 0)
        self.assertGreater(int(model.geom_priority[ground]),
                           int(model.geom_priority[wheel]))
        self.assertEqual(int(model.geom_condim[ground]),
                         int(model.geom_condim[wheel]))
        data = mujoco.MjData(model)
        for _ in range(1000):
            mujoco.mj_step(model, data)
            if any(ground in (c.geom1, c.geom2) and wheel in (c.geom1, c.geom2)
                   for c in data.contact):
                break
        wheel_ground = [c for c in data.contact
                        if ground in (c.geom1, c.geom2) and
                        wheel in (c.geom1, c.geom2)]
        self.assertTrue(wheel_ground)
        self.assertAlmostEqual(float(wheel_ground[0].friction[0]), 0.9, places=5)

    def test_spring_mass_load_is_a_dynamic_slide_joint(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scene.xml"
            path.write_text('<mujoco><option timestep="0.001"/><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="10"/></body></worldbody></mujoco>')
            model = load_model(str(path), spring_mass={
                "mass_kg": 0.8, "stiffness_n_m": 180, "damping_n_s_m": 4.5,
                "initial_displacement_m": 0.06, "travel_m": 0.15})
            joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT,
                                      "eval_spring_mass_slide")
            qpos = int(model.jnt_qposadr[joint])
            data = mujoco.MjData(model)
            start = float(data.qpos[qpos])
            for _ in range(100):
                mujoco.mj_step(model, data)
            self.assertGreater(abs(float(data.qpos[qpos]) - start), 1e-3)
            self.assertAlmostEqual(float(model.jnt_stiffness[joint]), 180.0)

    def test_dynamic_xyz_payload_uses_three_coupled_slide_joints(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scene.xml"
            path.write_text('<mujoco><option timestep="0.001"/><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="10"/></body></worldbody></mujoco>')
            model = load_model(str(path), dynamic_payload={
                "mass_kg": 0.8,
                "stiffness_n_m": [140, 100, 180],
                "damping_n_s_m": [5, 4, 4.5],
                "travel_m": [0.06, 0.08, 0.12],
                "initial_displacement_m": [0.025, -0.05, 0.06],
            })
            data = mujoco.MjData(model)
            addresses = []
            for axis in "xyz":
                joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT,
                                          f"eval_dynamic_payload_{axis}_slide")
                self.assertGreaterEqual(joint, 0)
                addresses.append(int(model.jnt_qposadr[joint]))
            before = data.qpos[addresses].copy()
            for _ in range(300):
                mujoco.mj_step(model, data)
            self.assertTrue(np.any(np.abs(data.qpos[addresses] - before) > 1e-3))
            self.assertAlmostEqual(float(model.body_mass.sum()), 10.8, places=5)

    def observe_knee(self, speed, q, hw_strict):
        model = mujoco.MjModel.from_xml_string('<mujoco><compiler angle="radian"/><worldbody><body name="base"><freejoint/><geom type="sphere" size="0.1" mass="1" contype="0" conaffinity="0"/><body><joint name="FL_calf_joint" type="hinge" limited="true" range="-2.8 -0.86"/><geom type="sphere" size="0.1" mass="1" contype="0" conaffinity="0"/></body></body></worldbody></mujoco>')
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        with tempfile.TemporaryDirectory() as tmp:
            monitor = MissionMonitor(model, data, 1, 0, [6], [7], {}, tmp,
                                     hw_limits={"strict": hw_strict, "no_load_speed_radps": [9.52]})
            data.time = 0.01
            data.qpos[7] = q
            data.qvel[6] = speed
            monitor.observe(data, np.array([0, 0, 0]))
            return monitor.write()

    def test_knee_over_no_load_speed_is_measured_but_passes_by_default(self):
        result = self.observe_knee(11.9, -1.4, hw_strict=False)
        self.assertTrue(result["safety_pass"])
        self.assertAlmostEqual(result["calf_no_load_ratio_max"], 11.9 / 9.52)
        self.assertAlmostEqual(result["no_load_overspeed_fraction"], 1.0)

    def test_hw_strict_fails_knee_over_no_load_speed(self):
        result = self.observe_knee(-9.6, -1.4, hw_strict=True)
        self.assertFalse(result["safety_pass"])
        self.assertEqual(result["failure_reasons"], ["hw_joint_over_no_load_speed"])
        self.assertTrue(self.observe_knee(9.5, -1.4, hw_strict=True)["safety_pass"])

    def test_hw_strict_fails_knee_past_stop_beyond_tolerance(self):
        self.assertTrue(self.observe_knee(0.0, -0.855, hw_strict=True)["safety_pass"])
        self.assertTrue(self.observe_knee(0.0, -0.80, hw_strict=False)["safety_pass"])
        result = self.observe_knee(0.0, -0.80, hw_strict=True)
        self.assertEqual(result["failure_reasons"], ["hw_joint_past_stop"])

    def test_coast_removes_torque_only_above_no_load_speed(self):
        from types import SimpleNamespace
        from scripts._actuator import ActuatorModel
        names = ["FL_calf_joint"]
        brake = ActuatorModel(names, [80.0], None, SimpleNamespace(actuator_model="auto"))
        coast = ActuatorModel(names, [80.0], None,
                              SimpleNamespace(actuator_model="auto", overspeed_torque="coast"))
        # Above no-load speed the training law forces braking (back-EMF exceeds supply).
        lo, hi = brake.limits([11.0])
        self.assertLess(hi[0], 0.0)
        self.assertEqual(lo[0], -80.0)
        np.testing.assert_array_equal(coast.limits([11.0]), ([0.0], [0.0]))
        np.testing.assert_array_equal(coast.limits([-11.0]), ([0.0], [0.0]))
        np.testing.assert_array_equal(coast.limits([5.0]), brake.limits([5.0]))
        clamp = ActuatorModel(names, [80.0], None,
                              SimpleNamespace(actuator_model="auto", overspeed_torque="clamp"))
        np.testing.assert_array_equal(clamp.limits([11.0]), ([-80.0], [-80.0]))
        np.testing.assert_array_equal(clamp.limits([-11.0]), ([80.0], [80.0]))

    def test_hw_scenario_fields_are_validated(self):
        for field, value in (("overspeed_torque", "trip"), ("wheel_loss_scale", 0),
                             ("hw_strict", "yes")):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "suite.json"
                path.write_text(json.dumps({"scenarios": [{"id": "bad", field: value}]}))
                with self.assertRaises(ValueError):
                    load_suite(path)

    def test_voltage_scale_scales_stall_and_no_load(self):
        from types import SimpleNamespace
        from scripts._actuator import ActuatorModel
        names = ["FL_hip_joint"]
        full = ActuatorModel(names, [40.0], None, SimpleNamespace(actuator_model="auto"))
        sag = ActuatorModel(names, [40.0], None, SimpleNamespace(actuator_model="auto"))
        sag.scale_voltage(0.85)
        np.testing.assert_allclose(sag.sat, full.sat * 0.85)
        np.testing.assert_allclose(sag.v_nl, full.v_nl * 0.85)
        np.testing.assert_allclose(sag.effort, full.effort)   # current cap unchanged
        self.assertLess(sag.limits([10.0])[1][0], full.limits([10.0])[1][0])
        with self.assertRaises(ValueError):
            sag.scale_voltage(0.0)

    def test_bench_leg_curve(self):
        from types import SimpleNamespace
        from scripts._actuator import ActuatorModel
        names = ["FL_hip_joint", "FL_calf_joint", "FL_wheel_joint"]
        dc = ActuatorModel(names, [40.0, 80.0, 14.0], None, SimpleNamespace(actuator_model="auto"))
        bench = ActuatorModel(names, [40.0, 80.0, 14.0], None,
                              SimpleNamespace(actuator_model="auto", leg_curve="bench"))
        lo, hi = bench.limits([0.0, 0.0, 0.0])
        np.testing.assert_allclose(hi[:2], [38.71, 77.42])           # plateau, knee x2
        lo, hi = bench.limits([20.0, 10.0, 30.0])
        drive = 53.34 - 0.9759 * 20.0 - 0.04997 * 400.0
        np.testing.assert_allclose(hi[:2], [drive, 2.0 * drive])      # driving side follows the fit
        np.testing.assert_allclose(lo[:2], [-38.71, -77.42])         # braking side flat
        self.assertGreater(hi[0], dc.limits([20.0, 10.0, 30.0])[1][0])  # stronger at speed than the DC line
        np.testing.assert_allclose(lo[2], dc.limits([20.0, 10.0, 30.0])[0][2])  # wheel unchanged
        np.testing.assert_allclose(hi[2], dc.limits([20.0, 10.0, 30.0])[1][2])
        self.assertEqual(bench.limits([25.0, 0.0, 0.0])[1][0], 0.0)  # past 24.3 rad/s no drive
        self.assertEqual(bench.limits([-20.0, 0.0, 0.0])[1][0], 38.71)  # opposite sign: braking side
        with self.assertRaises(ValueError):
            ActuatorModel(names, [40.0, 80.0, 14.0], None,
                          SimpleNamespace(actuator_model="auto", leg_curve="x"))

    def test_voltage_scale_field_and_randomization(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "suite.json"
            path.write_text(json.dumps({"scenarios": [{"id": "bad", "voltage_scale": 0}]}))
            with self.assertRaises(ValueError):
                load_suite(path)
            path.write_text(json.dumps({"scenarios": [{"id": "bad", "randomize": {"voltage_scale": [0.0, 1.0]}}]}))
            with self.assertRaises(ValueError):
                load_suite(path)
            path.write_text(json.dumps({"scenarios": [{"id": "ok", "randomize": {"voltage_scale": [0.85, 1.0]}}]}))
            scenario = load_suite(path)["scenarios"][0]
            value = realize_scenario(scenario, "stress", 0, 42)[0]["voltage_scale"]
            self.assertTrue(0.85 <= value <= 1.0)


if __name__ == "__main__":
    unittest.main()
