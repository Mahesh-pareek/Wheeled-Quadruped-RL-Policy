from dataclasses import dataclass, field
import torch
import os
from iterations.stride_control.commands import StrideCommand, StrideCommandCfg
from .config import MotionSettings
from .math import lane_mask, transition_velocity


class MotionCommand(StrideCommand):
    def _resample_command(self, env_ids):
        super()._resample_command(env_ids)
        # The command manager calls this on reset and after ordinary resampling.
        # Dedicated transition lanes are held for the complete episode, so their
        # clocks reset here only when that environment resets.
        if not hasattr(self, "_motion_command_start"):
            self._motion_command_start = torch.zeros(self.num_envs, device=self.device, dtype=torch.long)
            self.motion_phase_seen = torch.zeros(self.num_envs, 7, device=self.device, dtype=torch.bool)
            self.motion_transition_resets = torch.zeros(self.num_envs, device=self.device, dtype=torch.long)
        ids = env_ids[lane_mask(env_ids, self.cfg.motion.transition_lanes)]
        self._motion_command_start[ids] = self._env.common_step_counter
        self.motion_transition_resets[ids] += 1
        self.time_left[ids] = self._env.cfg.episode_length_s + 1.
        self.is_standing_env[ids] = False
        self.is_heading_env[ids] = False
        self.is_world_env[ids] = False
        self.is_forward_env[ids] = True
        self.is_atcap_env[ids] = False
        self.is_lowspeed_env[ids] = False
        self._set_transition_command(ids)

    def _set_transition_command(self, env_ids):
        age = (self._env.common_step_counter - self._motion_command_start[env_ids]).float() * self._env.step_dt
        self.vel_command_b[env_ids, 0] = transition_velocity(age, self.cfg.ranges.lin_vel_x[1], self.cfg.motion)
        if os.environ.get("STOP_TRAINING") == "1":
            stopped = age >= 22.
            self.vel_command_b[env_ids, 0] = torch.where(stopped, torch.zeros_like(age), self.vel_command_b[env_ids, 0])
            if not hasattr(self, "stop_steps_seen"):
                self.stop_steps_seen = torch.zeros(self.num_envs, device=self.device, dtype=torch.long)
            self.stop_steps_seen[env_ids] += stopped.long()
        self.vel_command_b[env_ids, 1:] = 0.
        self.vel_command_w[env_ids] = self.vel_command_b[env_ids]
        edges = age.new_tensor(self.cfg.motion.transition_knots_s[1:-1])
        phase = torch.bucketize(age, edges, right=True)
        self.motion_phase_seen[env_ids, phase] = True

    def reset_audit(self):
        """Reset diagnostics only after the runner's fresh training reset."""
        if hasattr(self, "stop_steps_seen"):
            self.stop_steps_seen.zero_()
        self.motion_phase_seen.zero_()
        self.motion_transition_resets.zero_()
        ids = torch.arange(self.num_envs, device=self.device)
        ids = ids[lane_mask(ids, self.cfg.motion.transition_lanes)]
        self._set_transition_command(ids)

    def _update_command(self):
        super()._update_command()
        if hasattr(self, "_motion_command_start"):
            ids = torch.arange(self.num_envs, device=self.device)
            self._set_transition_command(ids[lane_mask(ids, self.cfg.motion.transition_lanes)])
        # ManagerBasedRlEnv calls command.compute after rewards and before
        # observation_manager.compute(update_history=True). Only this step's
        # command is changed; older observation frames remain untouched.


@dataclass(kw_only=True)
class MotionCommandCfg(StrideCommandCfg):
    motion: MotionSettings = field(default_factory=MotionSettings)

    def build(self, env):
        if self.profile != "fast" or self.fast_straight_lanes != 14:
            raise ValueError("Reviewed motion comparison requires fast profile / 14 straight lanes")
        if env.cfg.episode_length_s < self.motion.transition_knots_s[-1]:
            raise ValueError("Episode must cover the full transition program")
        return MotionCommand(self, env)
