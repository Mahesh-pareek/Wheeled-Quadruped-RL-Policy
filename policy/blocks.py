"""The switching blocks of final.pt. No block holds a trained network of its own; each wraps the networks in nets/.

Observation layout (deploy.yaml): 360 values, term-major, oldest frame first, 6 frames per term:
    velocity_commands 0-17, base_ang_vel 18-35 (x0.25), projected_gravity 36-53, joint_pos_rel 54-149,
    joint_vel_rel 150-245 (x0.05), last_action 246-341, pose_commands 342-359.  Policy step 0.02 s.
Every block runs all of its children on every call (their heading filters stay in step) and keeps its own state;
reset() resets the block and its children.

    PoseControl  Stride's pose control: nominal, blended toward the pose expert as a pose is requested
    StrideV3     Stride v3's arbitration over its own nets (pose control + robust/sprint/recovery experts)
    StrideRetry  Stride v3 with a 75-step warm-up and a 1.5 s sprint retry
    SlowOrStride slow net below 2.0 m/s, Stride above 2.5 m/s; Stride always for reverse < -0.5 and pose commands
    InputClip    clips every input to the deploy ranges
    CommandRamp  the forward command the policy sees moves toward the request at <= 3 m/s^2 when slowing
                 (5 m/s^2 when speeding up)

PoseControl, StrideV3, StrideRetry, SlowOrStride and InputClip are the blocks of PR #28's policy/blocks.py, unchanged;
CommandRamp is PR #27's ramp (riskfix keeps it), written out from the TorchScript it shipped as.
"""
from typing import Dict, List

import torch
from torch import nn

H = 6
DT = 0.02
CMD = 3 * (H - 1)                    # newest forward command (obs[15]); +1 sideways, +2 turn
ANG = 3 * H + 3 * (H - 1)            # newest base_ang_vel frame (obs[33:36])
JP0, JP1 = 9 * H, 9 * H + 16 * H     # joint_pos_rel block
JV_NEW = 25 * H + 16 * (H - 1)       # newest joint_vel_rel frame
POSE = 57 * H + 3 * (H - 1)          # newest pose_commands frame (obs[357:360])
ANG_SCALE = 0.25
JV_SCALE = 0.05


def backfilled(obs: torch.Tensor) -> bool:
    """Episode start: the simulator backfills the history, so all 6 joint_pos frames are identical."""
    blk = obs[:, 54:150].reshape(-1, 6, 16)
    return bool(torch.max(torch.abs(blk - blk[:, -1:, :])) == 0)


class PoseControl(nn.Module):
    """Stride's pose control: nominal, blended toward the pose expert as a pose is requested (crouch only for height)."""

    def __init__(self, nominal, pose, scales: List[float], crouch_only: bool = True):
        super().__init__()
        self.nominal, self.pose = nominal, pose
        self.crouch_only = bool(crouch_only)
        self.register_buffer("pose_scales", torch.tensor(scales))

    def forward(self, observation: torch.Tensor) -> torch.Tensor:
        nominal_action = self.nominal(observation)
        pose_action = self.pose(observation)
        requested_pose = observation[:, 357:360].abs()
        if self.crouch_only:
            requested_pose[:, 0] = (-observation[:, 357]).clamp(min=0.0)
        amount = torch.amax(requested_pose / self.pose_scales, dim=1, keepdim=True).clamp(0.0, 1.0)
        weight = amount.square() * (3.0 - 2.0 * amount)
        return (1.0 - weight) * nominal_action + weight * pose_action

    @torch.jit.export
    def reset(self):
        self.nominal.reset(); self.pose.reset()


class StrideV3(nn.Module):
    """Stride v3's arbitration (its own TractionPolicy, with the options it was released with, unused ones removed).
      base   = PoseControl(nominal, pose), forward command capped at 7 (3 while guarded above 7 m/s, 5.5 while noisy)
      fast   = robust, blended into sprint from 7 to 7.5 m/s once sprint confidence (min of the sprint classifiers,
               filtered) has stayed > threshold for 25 ticks with the tilt / gyro / gravity-innovation guard quiet
      result = base, blended into fast between terrain_low and terrain_high (no pose command), then recovery above
               recovery_min_speed while guarded or after sprint confidence stays < 0.35 for 10 ticks (held 3 s)
    The grip classifiers (min, filtered) lower robust's forward ceiling to low_grip_cap on low grip."""

    def __init__(self, base, robust, sprint, recovery, sprint_conf: List[nn.Module], grip: List[nn.Module],
                 threshold: float = 0.9, warmup_s: float = 1.5, terrain_low: float = 7.0, terrain_high: float = 7.5,
                 low_grip_cap: float = 5.5, sprint_rise: float = 0.05, sprint_guard_tilt: float = 0.4,
                 sprint_guard_rate: float = 10.5, sprint_guard_innovation: float = 0.095,
                 recovery_forward_cap: float = 3.0, recovery_min_speed: float = 7.0,
                 recovery_confidence_threshold: float = 0.35):
        super().__init__()
        self.baseline, self.robust, self.sprint, self.recovery = base, robust, sprint, recovery
        self.classifiers = nn.ModuleList(sprint_conf)
        self.grip_classifiers = nn.ModuleList(grip)
        self.threshold, self.warmup_ticks = float(threshold), int(warmup_s / .02)
        self.terrain_low, self.terrain_high, self.low_grip_cap = float(terrain_low), float(terrain_high), float(low_grip_cap)
        self.sprint_rise = float(sprint_rise)
        self.sprint_guard_tilt, self.sprint_guard_rate = float(sprint_guard_tilt), float(sprint_guard_rate)
        self.sprint_guard_innovation = float(sprint_guard_innovation)
        self.recovery_forward_cap, self.recovery_min_speed = float(recovery_forward_cap), float(recovery_min_speed)
        self.recovery_confidence_threshold = float(recovery_confidence_threshold)
        for b in ("age", "confidence_ticks", "sprint_weight", "guard_ticks", "noisy_ticks", "traction_score",
                  "sprint_score", "recovery_score_ticks", "recovery_hold_ticks"):
            self.register_buffer(b, torch.zeros(1))

    @torch.jit.export
    def reset(self):
        self.baseline.reset(); self.robust.reset(); self.sprint.reset(); self.recovery.reset()
        self.age.zero_(); self.confidence_ticks.zero_(); self.sprint_weight.zero_(); self.guard_ticks.zero_()
        self.noisy_ticks.zero_(); self.traction_score.zero_(); self.sprint_score.zero_()
        self.recovery_score_ticks.zero_(); self.recovery_hold_ticks.zero_()

    def forward(self, obs):
        backfill = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            block = obs[:, offset:offset + 6 * width].reshape(6, width)
            backfill = backfill and bool(torch.all(block == block[-1:]))
            offset += 6 * width
        if backfill:
            self.reset()
        self.age.add_(1.)
        confidence = torch.ones_like(self.age)
        for classifier in self.classifiers:
            confidence = torch.minimum(confidence, classifier(obs).reshape(-1))
        grip_confidence = torch.ones_like(self.age)
        for grip_classifier in self.grip_classifiers:
            grip_confidence = torch.minimum(grip_confidence, grip_classifier(obs).reshape(-1))
        self.traction_score.mul_(.96).add_(.04 * grip_confidence)
        self.sprint_score.mul_(.96).add_(.04 * confidence)
        gate_confidence = self.sprint_score
        self.confidence_ticks.copy_(torch.where(gate_confidence > self.threshold, self.confidence_ticks + 1., 0.))
        gravity = obs[:, 36:54].reshape(-1, 6, 3)
        gyro = obs[:, 18:36].reshape(-1, 6, 3) / .25
        pred = gravity[:, :-1] + .02 * torch.cross(gravity[:, :-1], gyro[:, :-1], dim=2)
        innovation = (pred - gravity[:, 1:]).square().sum(2).sqrt().amax(1)
        tilt = gravity[:, -1, :2].square().sum(1).sqrt()
        rate = gyro[:, -1, :2].square().sum(1).sqrt()
        active_sprint = (self.sprint_weight > .5) & (gate_confidence > self.threshold) & (obs[:, 15] >= 7.5)
        tilt_limit = torch.where(active_sprint, self.sprint_guard_tilt, .3)
        rate_limit = torch.where(active_sprint, self.sprint_guard_rate, 8.)
        innovation_limit = torch.where(active_sprint, self.sprint_guard_innovation, .085)
        unsafe = (innovation > innovation_limit) | (tilt > tilt_limit) | (rate > rate_limit)
        self.noisy_ticks.copy_(torch.where(innovation > .10, 150., (self.noisy_ticks - 1.).clamp(min=0.)))
        self.guard_ticks.copy_(torch.where(unsafe, 150., (self.guard_ticks - 1.).clamp(min=0.)))
        rejected = (self.age > self.warmup_ticks) & (self.sprint_score < self.recovery_confidence_threshold) & (obs[:, 15] > self.recovery_min_speed)
        self.recovery_score_ticks.copy_(torch.where(rejected, self.recovery_score_ticks + 1., 0.))
        self.recovery_hold_ticks.copy_(torch.where(self.recovery_score_ticks >= 10., 150., (self.recovery_hold_ticks - 1.).clamp(min=0.)))
        eligible = (self.age > self.warmup_ticks) & (self.confidence_ticks >= 25.) & (self.guard_ticks == 0.) & (self.recovery_hold_ticks == 0.)
        self.sprint_weight.copy_(torch.where(eligible, (self.sprint_weight + self.sprint_rise).clamp(max=1.),
                                             (self.sprint_weight - .2).clamp(min=0.)))
        guarded = self.guard_ticks > 0.
        base_obs = obs.clone(); base_obs[:, :18:3].clamp_(max=7.)
        recovery_baseline = guarded & (obs[:, 15] > 7.)
        base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3],
                                           torch.where(recovery_baseline, self.recovery_forward_cap, 7.).reshape(-1, 1))
        base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3], torch.where(self.noisy_ticks > 0., 5.5, 7.).reshape(-1, 1))
        robust_obs = obs.clone()
        grip_ceiling = torch.where(self.traction_score > .6, 8., self.low_grip_cap)
        ceiling = torch.minimum(grip_ceiling, torch.where(guarded, self.recovery_forward_cap, 8.))
        robust_obs[:, :18:3] = torch.minimum(robust_obs[:, :18:3], ceiling.reshape(-1, 1))
        base = self.baseline(base_obs)
        robust = self.robust(robust_obs)
        sprint = self.sprint(obs)
        speed = obs[:, 15:16]
        terrain_fraction = ((speed - self.terrain_low) / (self.terrain_high - self.terrain_low)).clamp(0., 1.)
        terrain_fraction = terrain_fraction.square() * (3. - 2. * terrain_fraction)
        fast_fraction = ((speed - 7.) / .5).clamp(0., 1.)
        fast_fraction = fast_fraction.square() * (3. - 2. * fast_fraction) * self.sprint_weight.reshape(-1, 1)
        pose_fraction = (1. - obs[:, 357:360].abs().amax(1, keepdim=True) / .03).clamp(0., 1.)
        fast = (1. - fast_fraction) * robust + fast_fraction * sprint
        w = terrain_fraction * pose_fraction
        w = w * (~recovery_baseline).float().reshape(-1, 1)
        w = w * (self.noisy_ticks == 0.).float().reshape(-1, 1)
        result = (1. - w) * base + w * fast
        recovery_obs = obs.clone()
        recovery_obs[:, :18:3].clamp_(max=self.recovery_forward_cap)
        recovery_action = self.recovery(recovery_obs)
        recovery_selected = guarded | (self.recovery_hold_ticks > 0.)
        recovery_weight = (recovery_selected & (speed.reshape(-1) > self.recovery_min_speed)).float().reshape(-1, 1)
        recovery_weight = recovery_weight * pose_fraction
        recovery_weight = recovery_weight * (self.noisy_ticks == 0.).float().reshape(-1, 1)
        result = (1. - recovery_weight) * result + recovery_weight * recovery_action
        return result


class StrideRetry(nn.Module):
    """Stride with a warm-up: when the command rises past recovery_min_speed, the recovery trigger is held off for
    warmup ticks; after retry_s calmly locked in recovery, the sprint is retried."""

    def __init__(self, m: StrideV3, warmup: int = 75, retry_s: float = 1.5):
        super().__init__()
        self.m = m
        self.vmin = float(m.recovery_min_speed)
        self.win = float(warmup)
        self.retry = int(round(retry_s / DT))
        for b in ("prev_cmd", "supp", "calm_lock", "retries"):
            self.register_buffer(b, torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        c = float(obs[0, 15].item())
        if c > self.vmin and float(self.prev_cmd.item()) <= self.vmin:
            self.supp.fill_(self.win)
        self.prev_cmd.fill_(c)
        locked = float(self.m.recovery_hold_ticks.item()) > 0.0
        quiet = float(self.m.guard_ticks.item()) == 0.0
        if locked and quiet and c > self.vmin:
            self.calm_lock.add_(1.0)
        else:
            self.calm_lock.zero_()
        if self.retry > 0 and float(self.calm_lock.item()) >= float(self.retry):
            self.m.recovery_hold_ticks.zero_()
            self.supp.fill_(self.win)
            self.calm_lock.zero_()
            self.retries.add_(1.0)
        if float(self.supp.item()) > 0.0:
            self.m.recovery_score_ticks.zero_()
            self.supp.sub_(1.0)
        return self.m(obs)

    @torch.jit.export
    def reset(self):
        self.m.reset()
        self.prev_cmd.zero_(); self.supp.zero_(); self.calm_lock.zero_(); self.retries.zero_()


class SlowOrStride(nn.Module):
    """Hard switch on a speed memory: Stride at >= sw_hi, slow at <= sw_lo, 0.2 s crossfade.
    Memory = max(command, decaying memory), held up by the wheel speed. Reverse below rev_min and any pose command
    force Stride (the slow net never trained on them)."""

    def __init__(self, slow, fast, sw_lo: float = 2.0, sw_hi: float = 2.5, fade_s: float = 0.2,
                 wheel_gain: float = 2.0, decay: float = 3.0, rev_min: float = -0.5):
        super().__init__()
        self.slow, self.fast = slow, fast
        self.wg = wheel_gain * 0.086 / JV_SCALE
        self.dec = decay * DT
        self.cmd = CMD
        self.force_c = max(1.0, 0.8 + 0.2, sw_hi + 0.2)
        self.rev_min = rev_min
        self.pose0 = POSE
        self.sw_lo, self.sw_hi = sw_lo, sw_hi
        self.fade = DT / max(fade_s, DT)
        jv0 = 25 * H + 16 * (H - 1)
        self.register_buffer("sel", torch.zeros(1))
        self.register_buffer("widx", torch.tensor([jv0 + 3, jv0 + 7, jv0 + 11, jv0 + 15], dtype=torch.long))
        self.register_buffer("smem", torch.zeros(1))
        self.register_buffer("started", torch.zeros(1))
        self.register_buffer("w_last", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_s = self.slow(obs)
        a_f = self.fast(obs)
        c = obs[0, self.cmd].reshape(1)
        pose_on = bool(torch.max(torch.abs(obs[0, self.pose0:self.pose0 + 3])) > 1e-3)
        if pose_on or float(c.item()) < self.rev_min:
            c = torch.full_like(c, self.force_c)
        vw = (self.wg * obs[0, self.widx].abs().mean()).reshape(1)
        backfill = backfilled(obs)
        if backfill or float(self.started.item()) == 0.0:
            self.smem.copy_(c)
        else:
            self.smem.copy_(torch.maximum(c, torch.minimum(self.smem, torch.maximum(vw, self.smem - self.dec))))
        self.started.fill_(1.0)
        sm = float(self.smem.item())
        if backfill or float(self.w_last.item()) < 0.0:
            self.sel.fill_(1.0 if sm >= self.sw_hi else 0.0)
            self.w_last.copy_(self.sel)
        elif sm >= self.sw_hi:
            self.sel.fill_(1.0)
        elif sm <= self.sw_lo:
            self.sel.fill_(0.0)
        step = (self.sel - self.w_last).clamp(-self.fade, self.fade)
        w = (self.w_last + step).clamp(0.0, 1.0)
        self.w_last.copy_(w)
        return (1.0 - w) * a_s + w * a_f

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.w_last.fill_(-1.0)
        self.slow.reset(); self.fast.reset()


class InputClip(nn.Module):
    """NaN -> 0, each input clipped to its deploy range; with a pose command the forward command is held to the
    deploy's crouch/pitch/roll range."""

    def __init__(self, m, lo: torch.Tensor, hi: torch.Tensor, obs_clip: float, c0: int, p0: int,
                 cvx_lo: float, cvx_hi: float):
        super().__init__()
        self.m = m
        self.register_buffer("lo", lo.clone())
        self.register_buffer("hi", hi.clone())
        self.obs_clip, self.h, self.c0, self.p0 = obs_clip, H, c0, p0
        self.cvx_lo, self.cvx_hi = cvx_lo, cvx_hi

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        x = torch.nan_to_num(obs, nan=0.0, posinf=self.obs_clip, neginf=-self.obs_clip)
        x = torch.maximum(torch.minimum(x, self.hi), self.lo)
        pose = x[:, self.p0:self.p0 + 3 * self.h].reshape(-1, self.h, 3)
        posed = (pose != 0.0).any(dim=-1)
        vx = x[:, self.c0:self.c0 + 3 * self.h:3]
        vx = torch.where(posed, torch.clamp(vx, self.cvx_lo, self.cvx_hi), vx)
        x = x.clone()
        x[:, self.c0:self.c0 + 3 * self.h:3] = vx
        return self.m(x)

    @torch.jit.export
    def reset(self):
        self.m.reset()


def input_clip_ranges(d: Dict) -> Dict:
    """lo / hi per input from deploy.yaml (term clips, then the command and pose ranges)."""
    widths = {"velocity_commands": 3, "base_ang_vel": 3, "projected_gravity": 3, "joint_pos_rel": 16,
              "joint_vel_rel": 16, "last_action": 16, "pose_commands": 3}
    names = [o["name"] for o in d["observations"]]
    assert names == list(widths) and int(d["history_size"]) == H and d["history_layout"] == "term_major_oldest_first"
    n = H * sum(widths.values())
    start, s = {}, 0
    for k in names:
        start[k] = s
        s += H * widths[k]
    lo, hi = torch.empty(n), torch.empty(n)
    for o in d["observations"]:
        b = start[o["name"]]
        lo[b:b + H * widths[o["name"]]] = float(o["clip"][0])
        hi[b:b + H * widths[o["name"]]] = float(o["clip"][1])
    tw, pc = d["twist_command"], d["pose_command"]
    for k, rng in enumerate([tw["lin_vel_x"], tw["lin_vel_y"], tw["ang_vel_z"]]):
        lo[start["velocity_commands"] + k:start["velocity_commands"] + 3 * H:3] = float(rng[0])
        hi[start["velocity_commands"] + k:start["velocity_commands"] + 3 * H:3] = float(rng[1])
    for k, rng in enumerate([pc["height_range"], pc["pitch_range"], pc["roll_range"]]):
        lo[start["pose_commands"] + k:start["pose_commands"] + 3 * H:3] = float(rng[0])
        hi[start["pose_commands"] + k:start["pose_commands"] + 3 * H:3] = float(rng[1])
    cvx = d["conditional_command_limits"]["crouch_pitch_roll"]["lin_vel_x"]
    return {"lo": lo, "hi": hi, "obs_clip": float(hi.max()), "c0": start["velocity_commands"],
            "p0": start["pose_commands"], "cvx_lo": float(cvx[0]), "cvx_hi": float(cvx[1])}



class CommandRamp(nn.Module):
    """Forward command ramp. cf, the command the inner policy sees, follows the request by at most step_max per tick
    when slowing or reversing and step_up per tick when speeding up (step_up <= 0: speed-ups pass at once); it starts
    from rest at the first call (or from the request itself when step_up <= 0). The six-frame command history the inner
    policy sees is rebuilt from cf. Episode start = all six base_ang_vel frames identical (backfilled history)."""

    def __init__(self, inner, step_up: float = 0.1, step_max: float = 0.06):
        super().__init__()
        self.inner = inner
        self.hist = H
        self.step_up, self.step_max = float(step_up), float(step_max)
        self.register_buffer("cf", torch.zeros(1))
        self.register_buffer("h", torch.zeros(H))
        self.register_buffer("started", torch.zeros(1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        blk = x[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        backfill = bool(torch.max(torch.abs(blk - blk[-1:])) == 0)
        raw = x[0, 3 * (self.hist - 1)].reshape(1)
        first = backfill or bool(self.started.item() == 0.0)
        if first and self.step_up <= 0.0:
            self.cf.copy_(raw)
            self.h.copy_(x[0, 0:3 * self.hist:3])
        else:
            if first:
                self.cf.zero_(); self.h.zero_()
            cf = self.cf
            if bool(torch.all(raw * cf >= 0.0)) and bool(torch.all(torch.abs(raw) >= torch.abs(cf))):
                nxt = raw if self.step_up <= 0.0 else cf + torch.clamp(raw - cf, -self.step_up, self.step_up)
            else:
                nxt = cf + torch.clamp(raw - cf, -self.step_max, self.step_max)
            self.cf.copy_(nxt)
            self.h.copy_(torch.cat([self.h[1:], nxt]))
        self.started.fill_(1.0)
        y = x.clone()
        y[:, 0:3 * self.hist:3] = self.h
        return self.inner(y)

    @torch.jit.export
    def reset(self):
        self.cf.zero_(); self.h.zero_(); self.started.zero_()
        self.inner.reset()
