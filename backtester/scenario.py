import math

import numpy as np


def validate_scenario(item):
    duration = float(item.get("duration_s", 6.0))
    for name, value_name in (("command_timeline", "cmd_vel"), ("friction_timeline", "scale")):
        timeline = item.get(name, [])
        previous = -1.0
        if not isinstance(timeline, list):
            raise ValueError(f"{name} must be a list")
        for entry in timeline:
            if not isinstance(entry, dict):
                raise ValueError(f"{name} entries must be objects")
            if set(entry) != {"time_s", value_name}:
                raise ValueError(f"invalid fields in {name}")
            time_s = float(entry["time_s"])
            if not math.isfinite(time_s) or time_s <= previous or not 0 <= time_s < duration:
                raise ValueError(f"{name} times must increase within the rollout")
            if previous < 0 and time_s != 0:
                raise ValueError(f"{name} must begin at zero")
            previous = time_s
            values = entry[value_name] if value_name == "cmd_vel" else [entry[value_name]]
            if len(values) != (3 if value_name == "cmd_vel" else 1):
                raise ValueError(f"invalid {value_name} width")
            if not all(math.isfinite(float(v)) for v in values):
                raise ValueError(f"non-finite {value_name}")
            if value_name == "scale" and float(values[0]) <= 0:
                raise ValueError("friction scale must be positive")
    for name in ("payload_com_x", "payload_com_y", "payload_com_z",
                 "target_distance_m", "min_progress_fraction"):
        if name in item and not math.isfinite(float(item[name])):
            raise ValueError(f"{name} must be finite")
    if float(item.get("target_distance_m", 100.0)) <= 0:
        raise ValueError("target_distance_m must be positive")
    if not 0 <= float(item.get("min_progress_fraction", 0.65)) <= 1:
        raise ValueError("min_progress_fraction must be between zero and one")
    if "terminate_on_safety" in item and not isinstance(item["terminate_on_safety"], bool):
        raise ValueError("terminate_on_safety must be boolean")
    moving = item.get("payload_motion")
    bounds = item.get("coverage_bounds_m")
    if bounds is not None:
        if not isinstance(bounds, list) or len(bounds) != 4 or not all(math.isfinite(float(v)) for v in bounds):
            raise ValueError("coverage_bounds_m must contain four finite coordinates")
        if bounds[0] >= bounds[1] or bounds[2] >= bounds[3]:
            raise ValueError("coverage bounds must be [xmin, xmax, ymin, ymax]")
    for field, magnitude in (("push_dir", "push_force_n"), ("push_vel_dir", "push_vel_mps")):
        if item.get(magnitude) and field in item and np.linalg.norm(item[field]) < 1e-9:
            raise ValueError(f"{field} must have nonzero direction")
    impulses = item.get("impulses", [])
    if not isinstance(impulses, list):
        raise ValueError("impulses must be a list")
    previous_end = -1.0
    for impulse in impulses:
        required = {"start_s", "duration_s", "force_n", "direction"}
        allowed = required | {"frame", "point_base_m"}
        if not isinstance(impulse, dict) or not required <= set(impulse) or set(impulse) - allowed:
            raise ValueError("each impulse needs start_s, duration_s, force_n, direction, and optional frame")
        start, width, force = (float(impulse[k]) for k in ("start_s", "duration_s", "force_n"))
        direction = np.asarray(impulse["direction"], dtype=float)
        if (not all(math.isfinite(v) for v in (start, width, force)) or
                not 0 <= start < duration or width <= 0 or start + width > duration or
                force < 0 or direction.shape != (3,) or not np.isfinite(direction).all() or
                np.linalg.norm(direction) < 1e-9):
            raise ValueError("impulse times, force, and three-axis direction must be finite and in range")
        if start < previous_end - 1e-9:
            raise ValueError("impulses must be ordered and non-overlapping")
        if impulse.get("frame", "world") not in ("world", "base"):
            raise ValueError("impulse frame must be world or base")
        if "point_base_m" in impulse:
            point = np.asarray(impulse["point_base_m"], dtype=float)
            if point.shape != (3,) or not np.isfinite(point).all():
                raise ValueError("impulse point_base_m must be a finite 3-vector")
        previous_end = start + width
    if not isinstance(item.get("category", "legacy"), str):
        raise ValueError("category must be a string")
    if moving is not None:
        allowed = {"amplitude_x_m", "amplitude_y_m", "amplitude_z_m", "period_s", "phase_rad"}
        if not isinstance(moving, dict) or set(moving) - allowed or "period_s" not in moving:
            raise ValueError("payload_motion requires period_s and optional x/y/z amplitudes and phase")
        if not all(math.isfinite(float(v)) for v in moving.values()):
            raise ValueError("payload_motion values must be finite")
        amplitudes = [float(moving.get(f"amplitude_{axis}_m", 0.0)) for axis in "xyz"]
        if (float(moving["period_s"]) <= 0 or not any(amplitudes) or
                any(value < 0 for value in amplitudes)):
            raise ValueError("payload motion period must be positive and amplitude non-negative")
        if float(item.get("payload_kg", 0)) <= 0:
            raise ValueError("payload_motion requires positive payload mass")
    spring = item.get("spring_mass")
    if spring is not None:
        required = {"mass_kg", "stiffness_n_m", "damping_n_s_m"}
        optional = {"initial_displacement_m", "travel_m"}
        if not isinstance(spring, dict) or not required <= set(spring) or set(spring) - required - optional:
            raise ValueError("spring_mass requires mass_kg, stiffness_n_m, damping_n_s_m, and optional displacement/travel")
        values = {key: float(value) for key, value in spring.items()}
        if not all(math.isfinite(value) for value in values.values()):
            raise ValueError("spring_mass values must be finite")
        mass, stiffness, damping = (values[k] for k in ("mass_kg", "stiffness_n_m", "damping_n_s_m"))
        travel, initial = values.get("travel_m", 0.15), values.get("initial_displacement_m", 0.05)
        if mass <= 0 or stiffness <= 0 or damping < 0 or travel <= 0 or abs(initial) >= travel:
            raise ValueError("spring_mass needs positive mass/stiffness/travel, non-negative damping, and |initial displacement| < travel")
    dynamic = item.get("dynamic_payload")
    if dynamic is not None:
        required = {"mass_kg", "stiffness_n_m", "damping_n_s_m"}
        optional = {"travel_m", "initial_displacement_m"}
        if not isinstance(dynamic, dict) or not required <= set(dynamic) or set(dynamic) - required - optional:
            raise ValueError("dynamic_payload requires mass_kg, stiffness_n_m, damping_n_s_m, and optional travel/initial displacement")
        if not math.isfinite(float(dynamic["mass_kg"])) or float(dynamic["mass_kg"]) <= 0:
            raise ValueError("dynamic_payload mass_kg must be positive and finite")

        def _xyz(value, label):
            values = [float(value)] * 3 if np.asarray(value).ndim == 0 else list(map(float, value))
            if len(values) != 3 or not all(math.isfinite(v) for v in values):
                raise ValueError(f"dynamic_payload {label} must be a finite scalar or 3-vector")
            return values

        stiffness = _xyz(dynamic["stiffness_n_m"], "stiffness_n_m")
        damping = _xyz(dynamic["damping_n_s_m"], "damping_n_s_m")
        travel = _xyz(dynamic.get("travel_m", 0.10), "travel_m")
        initial = _xyz(dynamic.get("initial_displacement_m", [0.02, -0.03, 0.05]),
                       "initial_displacement_m")
        if (any(value <= 0 for value in stiffness) or any(value < 0 for value in damping) or
                any(value <= 0 for value in travel) or
                any(abs(offset) >= bound for offset, bound in zip(initial, travel))):
            raise ValueError("dynamic_payload needs positive stiffness/travel, non-negative damping, and initial displacements inside travel")


class ScenarioRuntime:
    def __init__(self, model, data, scenario):
        self.model = model
        self.scenario = scenario
        self.commands = scenario.get("command_timeline", [])
        self.friction = scenario.get("friction_timeline", [])
        self.command_index = -1
        self.friction_index = -1
        self.reference_friction = model.geom_friction.copy()
        self.terrain_geom_mask = model.geom_bodyid == 0
        self.initial_scale = float(scenario.get("friction_scale", 1.0))
        self.current_friction_scale = self.initial_scale
        self.current_payload_y = float(scenario.get("payload_com_y", 0.0))
        self.current_payload_position = np.array([
            float(scenario.get("payload_com_x", 0.0)),
            float(scenario.get("payload_com_y", 0.0)),
            float(scenario.get("payload_com_z", 0.10)),
        ], dtype=float)
        self.payload_id = -1
        self.payload_motion = scenario.get("payload_motion")
        if self.payload_motion:
            import mujoco
            self.payload_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "eval_payload")
            if self.payload_id < 0:
                raise ValueError("payload_motion requires an eval_payload body")
            self.payload_origin = model.body_pos[self.payload_id].copy()
            self.current_payload_position = self.payload_origin.copy()
            self.next_payload_update = 0.0
            self.state_spec = mujoco.mjtState.mjSTATE_INTEGRATION
            self.integration_state = np.empty(mujoco.mj_stateSize(model, self.state_spec))
        self.impulses = []
        for event in scenario.get("impulses", []):
            direction = np.asarray(event["direction"], dtype=float)
            direction /= np.linalg.norm(direction)
            self.impulses.append({
                "start_s": float(event["start_s"]),
                "end_s": float(event["start_s"] + event["duration_s"]),
                "force": direction * float(event["force_n"]),
                "direction": direction.tolist(),
                "frame": event.get("frame", "world"),
                "point_base_m": np.asarray(event.get("point_base_m", [0.0, 0.0, 0.0]), dtype=np.float64),
            })

    def update(self, data, command):
        now = float(data.time)
        while self.command_index + 1 < len(self.commands) and self.commands[self.command_index + 1]["time_s"] <= now + 1e-9:
            self.command_index += 1
            command[:] = self.commands[self.command_index]["cmd_vel"]
        while self.friction_index + 1 < len(self.friction) and self.friction[self.friction_index + 1]["time_s"] <= now + 1e-9:
            self.friction_index += 1
            scale = self.friction[self.friction_index]["scale"]
            self.model.geom_friction[self.terrain_geom_mask] = (
                self.reference_friction[self.terrain_geom_mask] *
                (scale / self.initial_scale)
            )
            self.current_friction_scale = float(scale)
        if self.payload_motion and now >= self.next_payload_update:
            import mujoco
            period = float(self.payload_motion["period_s"])
            phase = float(self.payload_motion.get("phase_rad", 0.0))
            offset = np.array([
                float(self.payload_motion.get(f"amplitude_{axis}_m", 0.0))
                * math.sin(2 * math.pi * now / period + phase)
                for axis in "xyz"
            ])
            self.model.body_pos[self.payload_id] = self.payload_origin
            self.model.body_pos[self.payload_id] += offset
            self.current_payload_position = self.model.body_pos[self.payload_id].copy()
            self.current_payload_y = float(self.current_payload_position[1])
            mujoco.mj_getState(self.model, data, self.integration_state, self.state_spec)
            mujoco.mj_setConst(self.model, data)
            mujoco.mj_setState(self.model, data, self.integration_state, self.state_spec)
            mujoco.mj_forward(self.model, data)
            self.next_payload_update = now + 0.02

    def external_wrench(self, data, base_rotation=None):
        """Sum active scenario impulse forces and torques in world coordinates."""
        total = np.zeros(3, dtype=np.float64)
        total_torque = np.zeros(3, dtype=np.float64)
        now = float(data.time)
        for event in self.impulses:
            if event["start_s"] <= now < event["end_s"]:
                force = np.asarray(event["force"], dtype=np.float64)
                if event["frame"] == "base":
                    if base_rotation is None:
                        raise ValueError("base-frame impulses require the current base rotation")
                    force = base_rotation @ force
                point = event["point_base_m"]
                if np.any(point):
                    if base_rotation is None:
                        raise ValueError("off-center impulses require the current base rotation")
                    total_torque += np.cross(base_rotation @ point, force)
                total += force
        return total, total_torque

    def external_force(self, data, base_rotation=None):
        """Compatibility helper returning only the active force vector."""
        return self.external_wrench(data, base_rotation)[0]
