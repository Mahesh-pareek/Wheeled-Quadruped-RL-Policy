import hashlib
import json
import os
from pathlib import Path
import shutil
import torch
from iterations.actuator_control.runner import ActuatorRunner
from iterations.constraint_control.runner import ConstraintRunner
from .config import experiment_arm, motor_objective, settings_from_environment
from .math import lane_mask
from . import rewards


# The motor objective is chosen once after the v54 result review, then kept
# identical across the two motion arms. Severity uses ordinary PPO, with no
# additional cost critic or its actor-frozen calibration period.
BaseRunner = ConstraintRunner if motor_objective() == "frequency" else ActuatorRunner


class MotionRunner(BaseRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        arm, objective = experiment_arm(), motor_objective()
        if any(os.environ.get(k) != v for k, v in {
                "ACTUATOR_ARM": "static", "ALIGNED_ARM": "aligned", "DELIVERY_ARM": "cost"}.items()):
            raise ValueError("Motion comparison preserves the static governor, reflected mean and v50 severity")
        if objective == "frequency" and os.environ.get("FREQUENCY_ARM") != "frequency":
            raise ValueError("Selected frequency motor objective must be enabled in both motion arms")
        parent = Path(os.environ["XTERRA_WARM_START"])
        sha = hashlib.sha256(parent.read_bytes()).hexdigest()
        if sha != os.environ.get("MOTION_PARENT_SHA256"):
            raise ValueError("Motion warm-start hash differs from the reviewed parent")
        if not os.environ.get("MOTION_PARENT_LABEL"):
            raise ValueError("Explicit reviewed parent label required")
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self.motion_settings = settings_from_environment()
        self.motion_arm = arm
        self._motion_log_dir = Path(log_dir) if log_dir else None
        if int(train_cfg["num_steps_per_env"]) != self.motion_settings.rollout_steps:
            raise ValueError("Push curriculum is defined for the pinned 24-step PPO rollout")
        if os.environ.get("MOTION_VERIFY") == "1":
            self._verify_payload_after_reset(env.unwrapped)
        if log_dir:
            source = Path(__file__).parent
            shutil.copytree(source, Path(log_dir) / "source_snapshot/motion_control",
                ignore=shutil.ignore_patterns("__pycache__"))
            contract = dict(arm=arm, motor_objective=objective,
                training_parent=os.environ["MOTION_PARENT_LABEL"], parent_sha256=sha,
                settings=self.motion_settings.dictionary(),
                only_arm_difference="replace flat_orientation and ang_vel_xy with body_motion_corridor",
                curriculum_shared=True, randomized_initial_episode_age=False,
                clocks="per-environment reset stamps using common_step_counter; never rewrite observation history",
                command_timing="next command after rewards and before current observation-history append",
                push="once per loaded episode, positive world-x delta velocity, not a force; ordinary pushes excluded on those lanes",
                training_actor="standalone sprint PPO actor, with existing reflected mean and static governor",
                deployment_limit="3->8.5 training ramp does not reproduce frozen nominal->sprint router switching; evaluate full composition",
                retained_heading_limit="legacy stride heading stream unchanged from frequency_runtime; public/deployed heading-source parity not established by this comparison",
                telemetry="true projected gravity and body angular rates, policy-endpoint sampling; derived quantities can lag by one 2.5ms substep before final forward; cap/activation per component",
                terrain_scope="same 72% flat / 28% low rough mix; no terrain-aligned attitude or stair claim",
                hardware_certified=False,
                source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.glob("*.py")})
            contract["stop_training"] = os.environ.get("STOP_TRAINING") == "1"
            if contract["stop_training"]:
                contract["additional_curriculum"] = "26s episodes, zero command22-26s, fixed loaded transition lanes10/11 at5kg andCOMz.17"
            (Path(log_dir) / "motion_experiment.json").write_text(json.dumps(contract, indent=2) + "\n")
            for filename in ("governor_experiment.json", "frequency_experiment.json"):
                path = Path(log_dir) / filename
                if path.exists():
                    details = json.loads(path.read_text())
                    details.update(training_parent=contract["training_parent"], continuation_definition="motion_experiment.json")
                    path.write_text(json.dumps(details, indent=2) + "\n")

    def _verify_payload_after_reset(self, env):
        from mjlab.envs.mdp.dr._core import _get_entity_indices, _select_default_values
        env.reset()
        motion = self.motion_settings
        ids = torch.arange(env.num_envs, device=env.device)
        ids = ids[lane_mask(ids, motion.loaded_push_lanes + (motion.transition_lanes[2:] if os.environ.get("STOP_TRAINING") == "1" else ()))]
        if not ids.numel():
            raise ValueError("Motion smoke requires loaded lanes (at least 14 environments)")
        term = env.event_manager.get_term_cfg("base_inertia")
        cfg = term.params["asset_cfg"]
        bodies = _get_entity_indices(env.scene[cfg.name].indexing, cfg, "body", False).long()
        if len(bodies) != 1:
            raise RuntimeError("Loaded-lane payload must attach to exactly one body")
        base_mass = _select_default_values(env, "body_mass", ids, bodies)
        base_com = _select_default_values(env, "body_ipos", ids, bodies)
        eg, bg = torch.meshgrid(ids, bodies, indexing="ij")
        mass = env.sim.model.body_mass[eg, bg]
        com = env.sim.model.body_ipos[eg, bg]
        torch.testing.assert_close(mass - base_mass, torch.full_like(mass, 5.), atol=1e-5, rtol=0.)
        payload_com = (mass[..., None] * com - base_mass[..., None] * base_com) / 5.
        torch.testing.assert_close(payload_com[..., :2].abs(), torch.full_like(payload_com[..., :2], .07), atol=1e-5, rtol=0.)
        torch.testing.assert_close(payload_com[..., 2], torch.full_like(payload_com[..., 2], .17 if os.environ.get("STOP_TRAINING") == "1" else .14), atol=1e-5, rtol=0.)
        pose = env.command_manager.get_command("base_pose")
        torch.testing.assert_close(pose, torch.zeros_like(pose), atol=0., rtol=0.)
        print(f"[motion] verified {len(ids)} dedicated lanes: +5kg, payload COM xy=+/-0.07m, z={.17 if os.environ.get('STOP_TRAINING') == '1' else .14}m after all reset events", flush=True)
        terrain = env.scene.terrain
        if hasattr(terrain, "terrain_types"):
            all_ids = torch.arange(env.num_envs, device=env.device)
            exposure = {}
            for label, lanes in (("transition", motion.transition_lanes), ("loaded_push", motion.loaded_push_lanes),
                                 ("ordinary", tuple(x for x in range(20) if x not in motion.transition_lanes + motion.loaded_push_lanes))):
                selected = all_ids[lane_mask(all_ids, lanes)]
                types, counts = terrain.terrain_types[selected].unique(return_counts=True)
                exposure[label] = dict(zip(types.tolist(), counts.tolist()))
            print("[motion] initial terrain column exposure by lane " + json.dumps(exposure), flush=True)

    def learn(self, num_learning_iterations, init_at_random_ep_len=False):
        env = self.env.unwrapped
        # The upstream launch script normally randomizes episode_length_buf.
        # A fresh, explicit reset avoids starting a ramp halfway through it.
        env._motion_training_start = env.common_step_counter
        env.reset()
        command = env.command_manager.get_term("twist")
        command.reset_audit()
        if hasattr(env, "_motion_push"):
            env._motion_push["total_count"].zero_()
            env._motion_push["total_delta"].zero_()
        print("[motion] both arms start at episode age 0; randomized episode-age initialization disabled", flush=True)
        result = super().learn(num_learning_iterations, init_at_random_ep_len=False)
        physical, costs, active, capped = rewards.values(env, self.motion_settings)
        state = env._motion_push
        summary = dict(arm=self.motion_arm, updates=num_learning_iterations,
            note="End-of-run state diagnostic, not a performance evaluation; episodic distributions are in metrics",
            final_true_motion_mean_units=["roll_rad", "pitch_rad", "body_wx_rad_s", "body_wy_rad_s"],
            final_true_motion_mean=physical.mean(0).tolist(), final_cost_component_mean=costs.mean(0).tolist(),
            final_component_active_fraction=active.float().mean(0).tolist(),
            final_component_cap_fraction=capped.float().mean(0).tolist(),
            actual_loaded_kicks=int(state["total_count"].sum()),
            sum_actual_loaded_delta_v_mps=float(state["total_delta"].sum()),
            transition_phase_env_counts=command.motion_phase_seen.sum(0).tolist(),
            transition_program_phases=["hold3", "ramp3to5.5", "hold5.5", "ramp5.5to8.5", "hold8.5", "ramp8.5to3", "hold3_return"],
            actual_transition_resets=int(command.motion_transition_resets.sum()))
        if os.environ.get("STOP_TRAINING") == "1":
            counts = command.stop_steps_seen
            ids = torch.arange(env.num_envs, device=env.device)
            loaded = lane_mask(ids, self.motion_settings.transition_lanes[2:])
            summary["stop_22_to_26_policy_steps"] = int(counts.sum())
            summary["loaded_stop_policy_steps"] = int(counts[loaded].sum())
            summary["stop_curriculum"] = "Same ramp through22s, then zero command until26s; lanes10/11 fixed5kg COM xy corners +/-7cm, z17cm"
            if int(counts[loaded].sum()) == 0:
                raise RuntimeError("No loaded stop exposure: do not promote this training run")
        print("[motion] " + json.dumps(summary), flush=True)
        if self._motion_log_dir:
            (self._motion_log_dir / "motion_training_diagnostics.json").write_text(json.dumps(summary, indent=2) + "\n")
        return result
