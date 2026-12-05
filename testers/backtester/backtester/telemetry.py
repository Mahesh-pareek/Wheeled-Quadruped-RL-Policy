import csv
import json
import math
import time
from collections import deque
from pathlib import Path

import numpy as np


# Overtravel past a joint's range that strict mode still accepts. Held at
# 80 N.m against the stiff stop strict mode installs, the knee sinks 0.0007 rad
# (0.059 rad on the default stop), so more than this means the leg hit the stop
# with momentum: a 15 rad/s impact still overshoots ~0.03 rad.
HW_STOP_TOLERANCE_RAD = 0.01


class MissionMonitor:
    def __init__(self, model, data, base_id, root_dof, dof_ids, qpos_ids, scenario, output,
                 hw_limits=None):
        self.model = model
        self.base_id = base_id
        self.root_dof = root_dof
        self.root_qpos = int(model.jnt_qposadr[model.dof_jntid[root_dof]])
        self.dof_ids = dof_ids
        self.qpos_ids = qpos_ids
        self.scenario = scenario
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=True)
        self.wall_start = time.perf_counter()
        self.file = (self.output / "mission.csv").open("w", newline="")
        self.writer = csv.writer(self.file)
        import mujoco
        self.payload_body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "eval_payload")
        self.spring_body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "eval_spring_mass")
        self.dynamic_payload_body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "eval_dynamic_payload")
        self.spring_joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "eval_spring_mass_slide")
        self.moving_object_body_id = next(
            (body_id for body_id in (self.dynamic_payload_body_id, self.spring_body_id,
                                     self.payload_body_id) if body_id >= 0), -1)
        self.dynamic_payload_qpos_adrs = []
        for axis in "xyz":
            joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT,
                                         f"eval_dynamic_payload_{axis}_slide")
            self.dynamic_payload_qpos_adrs.append(
                int(model.jnt_qposadr[joint_id]) if joint_id >= 0 else -1)
        self.spring_qpos_adr = (int(model.jnt_qposadr[self.spring_joint_id])
                                if self.spring_joint_id >= 0 else -1)
        self.writer.writerow(["time_s", "world_x_m", "world_y_m", "vx_body_mps", "vy_body_mps", "yaw_rate_radps", "cmd_vx_mps", "cmd_vy_mps", "cmd_yaw_radps", "tilt_deg", "roll_deg", "pitch_deg", "progress_m", "power_abs_W", "friction_scale", "payload_com_y_m", "moving_object_com_x_m", "moving_object_com_y_m", "moving_object_com_z_m", "spring_displacement_m", "dynamic_payload_dx_m", "dynamic_payload_dy_m", "dynamic_payload_dz_m"])
        self.start = data.xpos[base_id, :2].copy()
        rotation = data.xmat[base_id].reshape(3, 3)
        self.forward = rotation[:2, 0].copy()
        self.left = np.array([-self.forward[1], self.forward[0]])
        self.last_t = float(data.time)
        self.last_pos = self.start.copy()
        self.previous_velocity = data.qvel[root_dof:root_dof + 2].copy()
        self.mass = float(model.body_mass.sum())
        self.policy_dt = float(scenario.get("policy_dt_s", 0.02))
        self.physics_timestep = float(scenario.get("physics_timestep_s", model.opt.timestep))
        self.elapsed = 0.0
        self.velocity_integral = np.zeros(3)
        self.expected_distance = 0.0
        self.useful_progress = 0.0
        self.path = 0.0
        self.error2 = np.zeros(3)
        self.command2 = np.zeros(3)
        self.energy_abs = 0.0
        self.energy_positive = 0.0
        self.energy_signed = 0.0
        self.first_failure = None
        self.failure_reasons = set()
        self.tilt_max = 0.0
        self.roll_abs_max = 0.0
        self.pitch_abs_max = 0.0
        self.fell_at_s = None
        # Two readings of "70 degrees": the problem statement's |roll| or |pitch|
        # (default) and total tilt of the body z axis. Both are always measured;
        # scenario["fall_rule"] picks which one fails the run.
        self.fall_rule = str(scenario.get("fall_rule", "roll_pitch"))
        if self.fall_rule not in ("roll_pitch", "tilt", "either"):
            raise ValueError("fall_rule must be roll_pitch, tilt or either")
        self.fell_roll_pitch_rule_at_s = None
        self.fell_tilt_rule_at_s = None
        self.extra = {}
        self.lateral_max = 0.0
        self.speed_max = 0.0
        self.sustained_forward = 0.0
        self.speed_window = deque()
        self.window_duration = 0.0
        self.window_distance = 0.0
        self.acceleration_max = 0.0
        self.angular_rate_max = 0.0
        self.joint_violation_max = 0.0
        self.wheel_overload_time = 0.0
        self.standing_drift_max = 0.0
        self.finish_time = None
        self.terrain_exit = None
        self.finish_energy = None
        self.finish_energy_signed = None
        self.last_log = -1.0
        self.response = []
        self.last_command = None
        self.samples = 0
        self.latencies = deque(maxlen=10000)
        self.latency_count = 0
        self.deadline_misses = 0
        self.latency_max = 0.0
        self.previous_action = None
        self.action_delta_max = 0.0
        self.command_overspeed_max = 0.0
        self.push_recorded = False
        self.impulses_recorded = set()
        self.joint_ids = [int(model.dof_jntid[i]) for i in dof_ids]
        # hw_limits: {"strict": bool, "no_load_speed_radps": [per dof_ids]};
        # NaN marks a joint with no measured no-load speed.
        hw_limits = hw_limits or {}
        self.hw_strict = bool(hw_limits.get("strict", False))
        self.no_load_speed = np.asarray(
            hw_limits.get("no_load_speed_radps", [np.nan] * len(dof_ids)), dtype=float)
        names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j) or str(j)
                 for j in self.joint_ids]
        self.joint_names = names
        self.joint_kinds = [n.split("_", 1)[1].replace("_joint", "") if "_" in n else n
                            for n in names]
        self.no_load_ratio_max = {}
        self.overspeed_time = 0.0

    def record_inference(self, seconds, actions):
        self.latencies.append(seconds)
        self.latency_count += 1
        self.latency_max = max(self.latency_max, seconds)
        self.deadline_misses += seconds > float(self.scenario.get("policy_dt_s", 0.02))
        if self.previous_action is not None:
            self.action_delta_max = max(self.action_delta_max, float(np.max(np.abs(actions - self.previous_action))))
        self.previous_action = actions.copy()

    def _new_response(self, now, command, position, event=None, push_end=None):
        response = {
            "command_time_s": now, "command": np.asarray(command).tolist(),
            "settled_at_s": None, "stopping_distance_m": None,
            "start": position.tolist(), "_elapsed_s": 0.0,
            "_velocity_integral": [0.0, 0.0, 0.0],
            "_error2_integral": [0.0, 0.0, 0.0],
            "_command_aligned_distance_m": 0.0, "_path_distance_m": 0.0,
            "_peak_command_aligned_speed_mps": 0.0, "_max_overspeed_mps": 0.0,
            "_time_to_80pct_command_s": None, "_energy_abs_J": 0.0,
            "_energy_signed_J": 0.0,
        }
        if event:
            response["event"] = event
            response["_push_end_time_s"] = push_end
        return response

    def fail(self, reason, now, details=None):
        if reason not in self.failure_reasons:
            with (self.output / "mission_events.jsonl").open("a") as f:
                f.write(json.dumps({"time_s": now, "event": reason, "severity": "failure", "evidence": "mission.csv", "details": details}) + "\n")
        self.failure_reasons.add(reason)
        self.first_failure = self.first_failure if self.first_failure is not None else now

    def observe(self, data, command, friction_scale=None, payload_com_y=None):
        now = float(data.time)
        dt = now - self.last_t
        if dt <= 0:
            return
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
            self.fail("non_finite_state", now)
            return
        import mujoco
        rotation = np.empty(9)
        mujoco.mju_quat2Mat(rotation, data.qpos[self.root_qpos + 3:self.root_qpos + 7])
        rotation = rotation.reshape(3, 3)
        velocity = rotation.T @ data.qvel[self.root_dof:self.root_dof + 3]
        angular = data.qvel[self.root_dof + 3:self.root_dof + 6]
        measured = np.array([velocity[0], velocity[1], angular[2]])
        tilt = math.degrees(math.acos(float(np.clip(rotation[2, 2], -1, 1))))
        roll = math.degrees(math.atan2(float(rotation[2, 1]), float(rotation[2, 2])))
        pitch = math.degrees(math.asin(float(np.clip(-rotation[2, 0], -1, 1))))
        self.tilt_max = max(self.tilt_max, tilt)
        self.roll_abs_max = max(self.roll_abs_max, abs(roll))
        self.pitch_abs_max = max(self.pitch_abs_max, abs(pitch))
        reasons = []
        contact_pair = None
        over_roll_pitch = abs(roll) > 70.0 + 1e-9 or abs(pitch) > 70.0 + 1e-9
        over_tilt = tilt > 70.0 + 1e-9
        if over_roll_pitch and self.fell_roll_pitch_rule_at_s is None:
            self.fell_roll_pitch_rule_at_s = now
        if over_tilt and self.fell_tilt_rule_at_s is None:
            self.fell_tilt_rule_at_s = now
        fallen = {"roll_pitch": over_roll_pitch, "tilt": over_tilt,
                  "either": over_roll_pitch or over_tilt}[self.fall_rule]
        if fallen:
            reasons.append("tilt_over_70_deg")
            if self.fell_at_s is None:
                self.fell_at_s = now
        # Vectorised over the contact arrays (a Python loop over data.contact
        # cost ~10x more per physics step); the first hit is the same contact.
        if data.ncon:
            contacts = data.contact
            pairs = contacts.geom
            bodies = self.model.geom_bodyid
            hit = (contacts.dist <= 0) & (bodies[pairs[:, 0]] != 0) & (bodies[pairs[:, 1]] != 0)
            if hit.any():
                first = pairs[int(np.argmax(hit))]
                reasons.append("self_collision")
                contact_pair = [mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_GEOM, int(i)) or str(i) for i in first]
        if reasons:
            for reason in reasons:
                details = ({"geom_pair": contact_pair} if reason == "self_collision" else
                           {"roll_deg": roll, "pitch_deg": pitch, "total_tilt_deg": tilt})
                self.fail(reason, now, details)
        position = data.qpos[self.root_qpos:self.root_qpos + 2].copy()
        bounds = self.scenario.get("coverage_bounds_m")
        if bounds and self.terrain_exit is None and not (bounds[0] <= position[0] <= bounds[1] and bounds[2] <= position[1] <= bounds[3]):
            self.terrain_exit = now
            with (self.output / "mission_events.jsonl").open("a") as f:
                f.write(json.dumps({"time_s": now, "event": "terrain_coverage_exit", "severity": "mission_failure"}) + "\n")
        displacement = position - self.start
        progress = float(displacement @ self.forward)
        self.lateral_max = max(self.lateral_max, abs(float(displacement @ self.left)))
        power = data.qfrc_actuator[self.dof_ids] * data.qvel[self.dof_ids]
        self.path += float(np.linalg.norm(position - self.last_pos))
        self.elapsed += dt
        self.error2 += (measured - command) ** 2 * dt
        self.command2 += np.asarray(command) ** 2 * dt
        self.velocity_integral += measured * dt
        magnitude = float(np.linalg.norm(command[:2]))
        self.expected_distance += magnitude * dt
        if magnitude > 0.05:
            self.useful_progress += float(velocity[:2] @ (command[:2] / magnitude)) * dt
        else:
            self.standing_drift_max = max(self.standing_drift_max, float(np.linalg.norm(position - self.last_pos)))
        previous_energy = self.energy_abs
        previous_signed_energy = self.energy_signed
        if self.first_failure is None:
            self.energy_abs += float(np.abs(power).sum()) * dt
            self.energy_positive += float(np.maximum(power, 0).sum()) * dt
            self.energy_signed += float(power.sum()) * dt
        self.speed_max = max(self.speed_max, float(np.linalg.norm(velocity[:2])))
        self.speed_window.append([dt, float(velocity[0])])
        self.window_duration += dt
        self.window_distance += float(velocity[0]) * dt
        while self.window_duration > 2.0 + 1e-10:
            excess = min(self.window_duration - 2.0, self.speed_window[0][0])
            self.window_distance -= excess * self.speed_window[0][1]
            self.window_duration -= excess
            self.speed_window[0][0] -= excess
            if self.speed_window[0][0] < 1e-10:
                self.speed_window.popleft()
        if self.window_duration >= 2.0 - 1e-8 and self.first_failure is None:
            self.sustained_forward = max(self.sustained_forward, self.window_distance / self.window_duration)
        self.angular_rate_max = max(self.angular_rate_max, float(np.linalg.norm(angular)))
        world_velocity = data.qvel[self.root_dof:self.root_dof + 2]
        self.acceleration_max = max(self.acceleration_max, float(np.linalg.norm(world_velocity - self.previous_velocity) / dt))
        self.previous_velocity = world_velocity.copy()
        if not hasattr(self, "_limited"):
            # Constant model data, read once instead of every physics step.
            self._limited = self.model.jnt_limited[self.joint_ids].astype(bool)
            self._ranges = self.model.jnt_range[self.joint_ids].copy()
            self._kind_index = {}
            for index, kind in enumerate(self.joint_kinds):
                self._kind_index.setdefault(kind, []).append(index)
            self._kind_index = {k: np.asarray(v) for k, v in self._kind_index.items()}
        limited = self._limited
        ranges = self._ranges
        q = data.qpos[self.qpos_ids]
        violations = np.maximum(ranges[:, 0] - q, q - ranges[:, 1])
        self.joint_violation_max = max(self.joint_violation_max, float(np.maximum(violations[limited], 0).max(initial=0)))
        dq = data.qvel[self.dof_ids]
        measured_limit = np.isfinite(self.no_load_speed)
        if measured_limit.any():
            ratio = np.where(measured_limit, np.abs(dq) / np.where(measured_limit, self.no_load_speed, 1.0), 0.0)
            for kind, index in self._kind_index.items():
                value = float(ratio[index].max())
                if value > self.no_load_ratio_max.get(kind, 0.0):
                    self.no_load_ratio_max[kind] = value
            over = ratio > 1.0
            if over.any():
                self.overspeed_time += dt
                if self.hw_strict:
                    worst = int(np.argmax(ratio))
                    self.fail("hw_joint_over_no_load_speed", now, {
                        "joint": self.joint_names[worst], "speed_radps": float(dq[worst]),
                        "no_load_speed_radps": float(self.no_load_speed[worst])})
        if self.hw_strict:
            overtravel = np.where(limited, violations, -np.inf)
            if overtravel.max(initial=-np.inf) > HW_STOP_TOLERANCE_RAD:
                worst = int(np.argmax(overtravel))
                self.fail("hw_joint_past_stop", now, {
                    "joint": self.joint_names[worst], "q_rad": float(q[worst]),
                    "range_rad": [float(v) for v in ranges[worst]],
                    "overtravel_rad": float(overtravel[worst]),
                    "tolerance_rad": HW_STOP_TOLERANCE_RAD})
        if np.any(np.abs(data.qvel[self.dof_ids][3::4]) > 40.0):
            self.wheel_overload_time += dt
        if self.last_command is None or not np.array_equal(command, self.last_command):
            self.response.append(self._new_response(now, command, position))
            self.last_command = np.asarray(command).copy()
        push_end = float(self.scenario.get("push_start_s", 2)) + float(self.scenario.get("push_dur_s", 0.1))
        if self.scenario.get("push_force_n") and not self.push_recorded and now >= push_end:
            self.response.append(self._new_response(now, command, position, "push_recovery", push_end))
            self.push_recorded = True
        for index, impulse in enumerate(self.scenario.get("impulses", [])):
            impulse_end = float(impulse["start_s"]) + float(impulse["duration_s"])
            if index not in self.impulses_recorded and now >= impulse_end:
                self.response.append(self._new_response(
                    now, command, position, f"impulse_{index + 1}_recovery", impulse_end))
                self.impulses_recorded.add(index)
        current = self.response[-1]
        command_magnitude = float(np.linalg.norm(command[:2]))
        command_aligned_speed = float(velocity[:2] @ (command[:2] / command_magnitude)) if command_magnitude > 0.05 else 0.0
        current["_elapsed_s"] += dt
        current["_velocity_integral"] = [value + float(component) * dt for value, component in zip(current["_velocity_integral"], measured)]
        current["_error2_integral"] = [value + float(component) ** 2 * dt for value, component in zip(current["_error2_integral"], measured - command)]
        current["_command_aligned_distance_m"] += command_aligned_speed * dt
        current["_path_distance_m"] += float(np.linalg.norm(position - self.last_pos))
        if self.first_failure is None:
            current["_energy_abs_J"] += float(np.abs(power).sum()) * dt
            current["_energy_signed_J"] += float(power.sum()) * dt
        current["_peak_command_aligned_speed_mps"] = max(current["_peak_command_aligned_speed_mps"], command_aligned_speed)
        overspeed = max(0.0, command_aligned_speed - command_magnitude) if command_magnitude > 0.05 else 0.0
        current["_max_overspeed_mps"] = max(current["_max_overspeed_mps"], overspeed)
        self.command_overspeed_max = max(self.command_overspeed_max, overspeed)
        if command_magnitude > 0.05 and current["_time_to_80pct_command_s"] is None and command_aligned_speed >= 0.8 * command_magnitude:
            current["_time_to_80pct_command_s"] = now - current["command_time_s"]
        tolerance = np.array([0.1, 0.1, 0.15]) + 0.1 * np.abs(command)
        if np.all(np.abs(measured - command) <= tolerance):
            current.setdefault("within_since_s", now)
            if now - current["within_since_s"] >= 0.3 and current["settled_at_s"] is None:
                current["settled_at_s"] = now
                current["settling_time_s"] = now - current["command_time_s"]
                if current.get("event") == "push_recovery" or str(current.get("event", "")).startswith("impulse_"):
                    current["recovery_time_s"] = now - current["_push_end_time_s"]
                if np.linalg.norm(command) < 0.05:
                    current["stopping_distance_m"] = float(np.linalg.norm(position - current["start"]))
        else:
            current.pop("within_since_s", None)
        target = self.scenario.get("target_distance_m")
        previous_progress = float((self.last_pos - self.start) @ self.forward)
        if target is not None and self.finish_time is None and progress >= target and self.first_failure is None:
            fraction = np.clip((target - previous_progress) / max(progress - previous_progress, 1e-9), 0, 1)
            self.finish_time = self.last_t + float(fraction) * dt
            self.finish_energy = previous_energy + float(fraction) * (self.energy_abs - previous_energy)
            self.finish_energy_signed = previous_signed_energy + float(fraction) * (self.energy_signed - previous_signed_energy)
        if now - self.last_log >= 0.02 - 1e-8:
            grip = friction_scale if friction_scale is not None else self.scenario.get("friction_scale", 1.0)
            com_y = payload_com_y if payload_com_y is not None else self.scenario.get("payload_com_y", 0.0)
            object_com = (data.xipos[self.moving_object_body_id].copy()
                          if self.moving_object_body_id >= 0 else [math.nan] * 3)
            spring_displacement = (
                float(data.qpos[self.spring_qpos_adr] - self.model.qpos_spring[self.spring_qpos_adr])
                if self.spring_qpos_adr >= 0 else math.nan
            )
            dynamic_displacement = [
                float(data.qpos[address] - self.model.qpos0[address])
                if address >= 0 else math.nan
                for address in self.dynamic_payload_qpos_adrs
            ]
            self.writer.writerow([now, *position, *measured, *command, tilt, roll, pitch, progress,
                                  float(np.abs(power).sum()), grip, com_y,
                                  *object_com, spring_displacement, *dynamic_displacement])
            self.last_log = now
            self.samples += 1
            if self.samples % 50 == 0:
                self.file.flush()
        self.last_pos = position
        self.last_t = now

    @property
    def done(self):
        return (
            self.finish_time is not None
            or self.terrain_exit is not None
            or (bool(self.failure_reasons) and self.scenario.get("terminate_on_safety", True))
        )

    def write(self):
        self.file.close()
        elapsed = max(self.elapsed, 1e-9)
        rmse = np.sqrt(self.error2 / elapsed)
        command_rms = np.sqrt(self.command2 / elapsed)
        progress = max(0.0, self.useful_progress)
        cot = self.energy_abs / (self.mass * 9.81 * progress) if progress >= 0.1 and not self.failure_reasons else None
        standing = self.expected_distance < 0.1
        actual_displacement = float(np.linalg.norm(self.last_pos - self.start))
        fraction = min(1.0, progress / max(self.expected_distance, 0.1))
        if standing:
            fraction = math.exp(-actual_displacement / 0.25)
        if self.scenario.get("target_distance_m"):
            fraction = min(1.0, max(0.0, float((self.last_pos - self.start) @ self.forward)) / self.scenario["target_distance_m"])
        safe = not self.failure_reasons
        coverage = self.terrain_exit is None
        mission_failure_reasons = [f"safety:{reason}" for reason in sorted(self.failure_reasons)]
        if self.terrain_exit is not None:
            mission_failure_reasons.append("terrain_coverage_exit")
        minimum_progress = float(self.scenario.get("min_progress_fraction", 0.65))
        if fraction < minimum_progress:
            mission_failure_reasons.append("excessive_standing_drift" if standing else "insufficient_progress")
        tracking_tolerance = np.array([0.2, 0.15, 0.2]) + 0.35 * command_rms
        if not np.all(rmse <= tracking_tolerance):
            mission_failure_reasons.append("tracking_tolerance_exceeded")
        if standing and self.push_recorded:
            recovery = next((r for r in self.response if r.get("event") == "push_recovery"), None)
            if recovery is None or recovery["settled_at_s"] is None:
                mission_failure_reasons.append("push_recovery_not_settled")
        if self.scenario.get("target_distance_m"):
            if self.finish_time is None:
                mission_failure_reasons.append("100m_not_finished")
        success = not mission_failure_reasons
        responses = []
        for index, response in enumerate(self.response):
            item = {key: value for key, value in response.items()
                    if not key.startswith("_") and key != "within_since_s"}
            duration = response["_elapsed_s"]
            velocity_integral = response["_velocity_integral"]
            error2_integral = response["_error2_integral"]
            item["duration_s"] = duration
            item["end_time_s"] = response["command_time_s"] + duration
            item["end_position_m"] = self.response[index + 1]["start"] if index + 1 < len(self.response) else self.last_pos.tolist()
            item["mean_body_twist_vx_vy_yaw"] = [value / duration for value in velocity_integral] if duration else None
            item["tracking_rmse_vx_vy_yaw"] = [math.sqrt(value / duration) for value in error2_integral] if duration else None
            item["command_aligned_distance_m"] = response["_command_aligned_distance_m"]
            item["path_distance_m"] = response["_path_distance_m"]
            item["mechanical_energy_abs_J"] = response["_energy_abs_J"]
            item["mechanical_energy_signed_J"] = response["_energy_signed_J"]
            aligned_distance = response["_command_aligned_distance_m"]
            item["cot_abs"] = response["_energy_abs_J"] / (self.mass * 9.81 * aligned_distance) if aligned_distance >= 0.1 else None
            item["cot_signed"] = response["_energy_signed_J"] / (self.mass * 9.81 * aligned_distance) if aligned_distance >= 0.1 else None
            item["peak_command_aligned_speed_mps"] = response["_peak_command_aligned_speed_mps"]
            item["max_overspeed_mps"] = response["_max_overspeed_mps"]
            item["time_to_80pct_command_s"] = response["_time_to_80pct_command_s"]
            if ((item.get("event") == "push_recovery" or
                 str(item.get("event", "")).startswith("impulse_")) and
                    item.get("settled_at_s") is None):
                item["recovery_time_s"] = None
            responses.append(item)
        mean_velocity = self.velocity_integral / elapsed
        first_moving_response = next((r for r in responses if np.linalg.norm(r["command"][:2]) > 0.05), None)
        result = {
            "schema_version": 2, "safety_pass": safe, "mission_success": bool(success),
            "safety_scope": {"roll_pitch": "absolute roll or pitch over 70 degrees",
                             "tilt": "total body tilt over 70 degrees",
                             "either": "absolute roll or pitch, or total tilt, over 70 degrees"}[self.fall_rule]
                            + ", modeled robot self-contact, non-finite states/outputs and execution errors; subjective erratic-motion judging requires review"
                            + ("; hw-strict: any joint above its measured no-load speed or more than "
                               f"{HW_STOP_TOLERANCE_RAD} rad past its range" if self.hw_strict else ""),
            "hw_strict": self.hw_strict,
            "no_load_speed_ratio_max": dict(sorted(self.no_load_ratio_max.items())),
            "calf_no_load_ratio_max": self.no_load_ratio_max.get("calf"),
            "no_load_overspeed_fraction": self.overspeed_time / elapsed,
            "failure_reasons": sorted(self.failure_reasons),
            "mission_failure_reasons": mission_failure_reasons,
            "first_failure_s": self.first_failure,
            "coverage_pass": self.terrain_exit is None, "terrain_exit_s": self.terrain_exit,
            "fell": self.fell_at_s is not None, "fell_at_s": self.fell_at_s,
            "fall_rule": self.fall_rule,
            "fell_roll_pitch_rule_at_s": self.fell_roll_pitch_rule_at_s,
            "fell_tilt_rule_at_s": self.fell_tilt_rule_at_s,
            "measured_duration_s": self.elapsed, "finish_100m_s": self.finish_time if self.scenario.get("target_distance_m") == 100 else None,
            "finish_time_s": self.finish_time, "progress_fraction": fraction,
            "useful_progress_m": progress, "path_distance_m": self.path,
            "vx_rmse_mps": float(rmse[0]), "vy_rmse_mps": float(rmse[1]), "yaw_rmse_radps": float(rmse[2]),
            "lateral_excursion_m": self.lateral_max, "max_tilt_deg": self.tilt_max,
            "max_roll_abs_deg": self.roll_abs_max, "max_pitch_abs_deg": self.pitch_abs_max,
            "max_speed_mps": self.speed_max, "max_acceleration_mps2": self.acceleration_max,
            "max_sustained_forward_2s_mps": self.sustained_forward,
            "mean_vx_body_mps": float(mean_velocity[0]), "mean_vy_body_mps": float(mean_velocity[1]),
            "mean_yaw_rate_radps": float(mean_velocity[2]),
            "max_angular_rate_radps": self.angular_rate_max,
            "joint_limit_violation_max_rad": self.joint_violation_max,
            "wheel_over_40_radps_fraction": self.wheel_overload_time / elapsed,
            "mechanical_energy_abs_J": self.energy_abs, "mechanical_energy_positive_J": self.energy_positive,
            "mechanical_energy_signed_J": self.energy_signed, "mass_kg": self.mass,
            "cot_abs": cot, "energy_per_progress_Jpm": self.energy_abs / progress if progress >= 0.1 else None,
            "cot_positive": self.energy_positive / (self.mass * 9.81 * progress) if cot is not None else None,
            "cot_signed": self.energy_signed / (self.mass * 9.81 * progress) if cot is not None else None,
            "organizer_cot_signed": self.energy_signed / (self.mass * 9.81 * progress) if cot is not None else None,
            "cot_abs_path": self.energy_abs / (self.mass * 9.81 * self.path) if cot is not None else None,
            "finish_cot_abs": self.finish_energy / (self.mass * 9.81 * self.scenario["target_distance_m"]) if self.finish_time is not None else None,
            "finish_cot_signed": self.finish_energy_signed / (self.mass * 9.81 * self.scenario["target_distance_m"]) if self.finish_time is not None else None,
            "responses": responses,
            "time_to_80pct_command_s": first_moving_response.get("time_to_80pct_command_s") if first_moving_response else None,
            "max_command_overspeed_mps": self.command_overspeed_max,
            "policy_dt_s": self.policy_dt, "physics_timestep_s": self.physics_timestep,
            "physics_impratio": float(self.model.opt.impratio),
            "effective_terrain_contact_geoms": self.scenario.get("effective_terrain_contact_geoms"),
            "policy_rate_deadline_ms": self.policy_dt * 1000,
            "sim_to_wall_time_factor": self.elapsed / max(time.perf_counter() - self.wall_start, 1e-9),
            "inference_latency_p95_ms": float(np.percentile(self.latencies, 95) * 1000) if self.latencies else None,
            "inference_latency_max_ms": self.latency_max * 1000,
            "inference_deadline_miss_fraction": self.deadline_misses / self.latency_count if self.latency_count else None,
            "inference_latency_window_samples": len(self.latencies),
            "raw_action_delta_max": self.action_delta_max,
            "payload_motion_model": (
                "dynamic_xyz_spring_payload" if self.scenario.get("dynamic_payload") else
                "spring_mass_slide" if self.scenario.get("spring_mass") else
                "quasi_static_com_proxy" if self.scenario.get("payload_motion") else
                "rigid"
            ),
        }
        result.update(self.extra)
        (self.output / "mission_metrics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        return result
