"""Batched torch version of the stride-probe trot, emitting policy actions.

Mirrors ``stride_probe.leg_targets`` term for term (same gait, same calf
stabiliser), so a behaviour proven in the probe is the behaviour labelled here.
Two additions for distillation:

* a per-env clock ``phase`` instead of ``freq * t``, so envs start trotting at
  different times;
* a phase-locked loop: once fully blended in, the clock is pulled toward the
  phase whose reference leg pose (trot_reference.json) is nearest the measured
  one. When the student drives, labels then follow the student's own stride
  instead of an external clock it cannot observe.

Actions use the deploy contract: leg target = default + scale * a, wheel
velocity target = 5 * a.
"""

import json
import math
import os

import torch

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trot_reference.json")
LEGS = ("FL", "FR", "RL", "RR")
FRONT = (1.0, 1.0, -1.0, -1.0)
LEFT = (1.0, -1.0, 1.0, -1.0)
LEG_SCALE = {"hip": 0.125, "thigh": 0.25, "calf": 0.25}
WHEEL_SCALE = 5.0
STAB_CLIP = 0.5


class TrotTeacher:
    def __init__(self, joint_names, num_envs, device, policy_dt=0.02, pll_gain=0.3, ref_path=REF):
        with open(ref_path) as f:
            ref = json.load(f)
        self.p = {k: torch.full((num_envs,), float(v), device=device) for k, v in ref["params"].items()}
        self.p.setdefault("k_yaw", torch.zeros(num_envs, device=device))
        self.stab = ref["stab"]
        if self.stab["k_z"] != 0.0:
            raise ValueError("height feedback needs base z, which the teacher does not read")
        self.wheel_target = float(ref["wheel_target"])
        self.dt = policy_dt
        self.pll_gain = pll_gain
        self.device = device
        names = list(joint_names)
        self.idx = {(leg, part): names.index(f"{leg}_{part}_joint")
                    for leg in LEGS for part in ("hip", "thigh", "calf", "wheel")}
        self.n_joints = len(names)
        self.d_thigh = torch.tensor(ref["default"]["thigh"], device=device)
        self.d_calf = torch.tensor(ref["default"]["calf"], device=device)
        self.offsets = torch.tensor(ref["phase_offsets"], device=device)
        self.front = torch.tensor(FRONT, device=device)
        self.left = torch.tensor(LEFT, device=device)
        table = torch.tensor(ref["table"], device=device)
        self.ref_phase = table[:, 0]
        self.ref_pose = table[:, 1:]  # (N, 8): per leg (thigh, calf), LEGS order
        self.pose_cols = [self.idx[leg, part] for leg in LEGS for part in ("thigh", "calf")]
        self.thigh_cols = [self.idx[leg, "thigh"] for leg in LEGS]
        self.calf_cols = [self.idx[leg, "calf"] for leg in LEGS]
        self.hip_cols = [self.idx[leg, "hip"] for leg in LEGS]
        self.wheel_cols = [self.idx[leg, "wheel"] for leg in LEGS]
        self.phase = torch.zeros(num_envs, device=device)

    def set_params(self, params, env_ids=None):
        """Per-env gait parameters: ``params[k]`` is a scalar or a tensor over ``env_ids``."""
        ids = slice(None) if env_ids is None else env_ids
        for k, v in params.items():
            self.p[k][ids] = torch.as_tensor(v, dtype=torch.float32, device=self.device)

    def reset(self, env_ids=None):
        if env_ids is None:
            self.phase.zero_()
        else:
            self.phase[env_ids] = 0.0

    @staticmethod
    def attitude(projected_gravity, ang_vel_b):
        g = projected_gravity
        pitch = torch.asin(g[:, 0].clamp(-1.0, 1.0))
        roll = torch.atan2(-g[:, 1], -g[:, 2])
        return pitch, ang_vel_b[:, 1], roll, ang_vel_b[:, 0]

    def measured_phase(self, joint_pos):
        pose = joint_pos[:, self.pose_cols]
        d = torch.cdist(pose, self.ref_pose)
        return self.ref_phase[d.argmin(dim=1)]

    def sync(self, joint_pos, mask):
        """Pull the clock toward the measured stride phase where ``mask``."""
        err = self.measured_phase(joint_pos) - self.phase
        err = torch.remainder(err + 0.5, 1.0) - 0.5
        self.phase = torch.where(mask, torch.remainder(self.phase + self.pll_gain * err, 1.0), self.phase)

    def targets(self, blend, pitch, pitch_rate, roll, roll_rate, wheel_cap=None, yaw_rate=None):
        """Joint targets (E, 4) per part, exactly as stride_probe.leg_targets.

        ``k_yaw`` (0 in the probe) splits wheel speed left/right against yaw rate.
        """
        p = {k: v[:, None] for k, v in self.p.items()}
        s = self.stab
        b = blend[:, None]
        w_cap = torch.full_like(blend, self.wheel_target) if wheel_cap is None else wheel_cap
        w_cap = w_cap[:, None]
        dp = s["k_pitch"] * pitch + s["d_pitch"] * pitch_rate
        dr = s["k_roll"] * roll + s["d_roll"] * roll_rate
        stab = (self.front * dp[:, None] - self.left * dr[:, None]).clamp(-STAB_CLIP, STAB_CLIP)
        gait_pitch = torch.where(blend > 0, pitch, torch.zeros_like(pitch))[:, None]
        thigh0 = self.d_thigh + b * p["thigh_off"] + p["k_pitch"] * gait_pitch
        calf0 = self.d_calf + stab
        ph = torch.remainder(self.phase[:, None] + self.offsets, 1.0)
        if yaw_rate is not None:
            w_cap = w_cap - b * p["k_yaw"] * yaw_rate[:, None] * self.left
        stance = ph < p["duty"]
        s_st = ph / p["duty"]
        s_sw = ((ph - p["duty"]) / (1.0 - p["duty"])).clamp(0.0, 1.0)
        smooth = s_sw * s_sw * (3.0 - 2.0 * s_sw)
        thigh = torch.where(stance, thigh0 + b * p["amp"] * (2.0 * s_st - 1.0),
                            thigh0 + b * p["amp"] * (1.0 - 2.0 * smooth))
        calf = torch.where(stance, calf0, calf0 - b * p["lift"] * torch.sin(math.pi * s_sw))
        wheel = torch.where(stance, w_cap.expand_as(ph), w_cap + b * (p["swing_wheel"] - w_cap))
        return thigh, calf, wheel

    def act(self, blend, joint_pos, projected_gravity, ang_vel_b, wheel_cap=None, sync=True):
        """Policy-space actions (E, n_joints) for this step, then advance the clock."""
        if sync:
            self.sync(joint_pos, blend >= 1.0)
        pitch, pitch_rate, roll, roll_rate = self.attitude(projected_gravity, ang_vel_b)
        thigh, calf, wheel = self.targets(blend, pitch, pitch_rate, roll, roll_rate, wheel_cap,
                                          yaw_rate=ang_vel_b[:, 2])
        a = torch.zeros(blend.shape[0], self.n_joints, device=self.device)
        a[:, self.thigh_cols] = (thigh - self.d_thigh) / LEG_SCALE["thigh"]
        a[:, self.calf_cols] = (calf - self.d_calf) / LEG_SCALE["calf"]
        a[:, self.hip_cols] = 0.0
        a[:, self.wheel_cols] = wheel / WHEEL_SCALE
        self.phase = torch.remainder(self.phase + self.p["freq"] * self.dt, 1.0)
        return a
