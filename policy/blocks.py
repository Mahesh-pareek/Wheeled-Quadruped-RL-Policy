"""The switching blocks of final.pt. No block holds a trained network of its own; each wraps the networks in nets/.

Observation layout (deploy.yaml): 360 values, term-major, oldest frame first, 6 frames per term:
    velocity_commands 0-17, base_ang_vel 18-35 (x0.25), projected_gravity 36-53, joint_pos_rel 54-149,
    joint_vel_rel 150-245 (x0.05), last_action 246-341, pose_commands 342-359.  Policy step 0.02 s.
Every block runs all of its children on every call (their heading filters stay in step) and keeps its own state;
reset() resets the block and its children.

    SlowNet      calm net, plus a shove net that drives only while the gyro reports a shove
    StrideV3     Stride v3's arbitration over its own nets (pose control + robust/sprint/recovery experts)
    StrideRetry  Stride v3 with a 75-step warm-up and a 1.5 s sprint retry
    SlowOrStride slow net below 2.0 m/s, Stride above 2.5 m/s; Stride always for reverse < -0.5 and pose commands
    InputClip    clips every input to the deploy ranges
    BrakeRamp    a brake that starts above 2.5 m/s lowers the forward command at <= decel m/s^2 (6 in this build)
    SpeedBands   gallop between 1.5 and 6.5 m/s, the rest (the "outer" policy) elsewhere
    Unstick      hole escape: when the wheels stall under a forward command with the body still, back up, then
                 charge with the shove net until the wheels turn freely
    TiltFix      replaces the projected-gravity frames with a learned tilt estimate (nets/tilt_est.pt, a small GRU that
                 corrects the IMU filter's tilt from the observation history), blended in over a forward-command band
    GyroCal      standstill gyro-bias calibration: averages the gyro while the robot stands still and subtracts it
    Clamp        moves each leg's PD target so its torque fits the measured actuator curve; feeds the inner
                 policy its own raw past actions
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


class SlowNet(nn.Module):
    """calm drives; shove takes over while dist = max(|wz - wz_cmd|, roll_k |wx|) is high.
    Weight: smoothstep of dist over [on_lo, on_hi], latched at >= 0.5 until dist has stayed <= on_lo for hold_s;
    the latch rises at 1/in_s and falls at 1/out_s per second."""

    def __init__(self, calm, shove, on_lo: float = 1.4, on_hi: float = 2.2, roll_k: float = 0.7,
                 hold_s: float = 1.0, in_s: float = 0.1, out_s: float = 0.4):
        super().__init__()
        self.calm, self.shove = calm, shove
        self.lo, self.hi, self.rk = on_lo, on_hi, roll_k
        self.hold_n = int(round(hold_s / DT))
        self.up, self.dn = DT / max(in_s, DT), DT / max(out_s, DT)
        self.w0, self.wzc, self.avs = ANG, CMD + 2, ANG_SCALE
        for b in ("u", "cnt", "started", "lat"):
            self.register_buffer(b, torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_c = self.calm(obs)
        a_s = self.shove(obs)
        w = obs[0, self.w0:self.w0 + 3] / self.avs
        dist = max(abs(float(w[2]) - float(obs[0, self.wzc])), self.rk * abs(float(w[0])))
        if backfilled(obs) or float(self.started.item()) == 0.0:
            self.u.fill_(0.0); self.cnt.fill_(0.0); self.lat.fill_(0.0)
        self.started.fill_(1.0)
        f = min(max((dist - self.lo) / (self.hi - self.lo), 0.0), 1.0)
        s = f * f * (3.0 - 2.0 * f)
        if s >= 0.5:
            self.lat.fill_(1.0)
        if dist > self.lo:
            self.cnt.fill_(float(self.hold_n))
        elif float(self.cnt.item()) > 0.0:
            self.cnt.sub_(1.0)
        if float(self.cnt.item()) <= 0.0:
            self.lat.fill_(0.0)
        tgt = float(self.lat.item())
        u = float(self.u.item())
        u = min(u + self.up, tgt) if tgt > u else max(u - self.dn, tgt)
        u = max(u, s) if s > 0.0 else u
        self.u.fill_(u)
        if u <= 0.0:
            return a_c
        return (1.0 - u) * a_c + u * a_s

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0); self.u.fill_(0.0); self.cnt.fill_(0.0); self.lat.fill_(0.0)
        self.calm.reset(); self.shove.reset()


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
    The grip classifiers (min, filtered) lower robust's forward ceiling to low_grip_cap on low grip.
    sprint_from: at forward commands >= sprint_from with no pose command, the sprint net alone drives (default 99 = off)."""

    def __init__(self, base, robust, sprint, recovery, sprint_conf: List[nn.Module], grip: List[nn.Module],
                 threshold: float = 0.9, warmup_s: float = 1.5, terrain_low: float = 7.0, terrain_high: float = 7.5,
                 low_grip_cap: float = 5.5, sprint_rise: float = 0.05, sprint_guard_tilt: float = 0.4,
                 sprint_guard_rate: float = 10.5, sprint_guard_innovation: float = 0.095,
                 recovery_forward_cap: float = 3.0, recovery_min_speed: float = 7.0,
                 recovery_confidence_threshold: float = 0.35, sprint_from: float = 99.0):
        super().__init__()
        self.baseline, self.robust, self.sprint, self.recovery = base, robust, sprint, recovery
        self.sprint_from = float(sprint_from)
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
        sprint_only = ((speed >= self.sprint_from) & (pose_fraction >= 1.)).float()
        return (1. - sprint_only) * result + sprint_only * sprint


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


class BrakeRamp(nn.Module):
    """A brake that starts above gate lowers the forward command the inner policy sees at <= decel m/s^2, never more
    than span above the real command. Rises, and brakes starting at or below gate, pass unchanged."""

    def __init__(self, inner, vx_lo: float, vx_hi: float, decel: float = 3.0, span: float = 2.4, gate: float = 2.5):
        super().__init__()
        self.inner = inner
        self.dv, self.span, self.floor, self.gate = decel * DT, span, -1e9, gate
        self.vlo, self.vhi = vx_lo, vx_hi
        self.H = H
        self.register_buffer("rampon", torch.ones(1))
        self.register_buffer("hist", torch.zeros(H))
        self.register_buffer("started", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        raw = obs[0, 0:3 * self.H:3]
        c = float(raw[-1].item())
        finite = bool(torch.isfinite(raw).all()) and self.vlo <= c <= self.vhi
        if backfilled(obs) or float(self.started.item()) == 0.0 or not finite:
            self.hist.copy_(raw if finite else torch.full_like(self.hist, c if finite else 0.0))
            self.started.fill_(1.0 if finite else 0.0)
            return self.inner(obs)
        prev = float(self.hist[-1].item())
        last_raw = float(raw[-2].item())
        if c < prev and abs(prev - last_raw) < 1e-6:
            self.rampon.fill_(1.0 if prev > self.gate else 0.0)
        s = c if c >= prev else max(c, min(prev - self.dv, c + self.span))
        if s <= self.floor or float(self.rampon.item()) == 0.0:
            s = c
        self.hist.copy_(torch.cat([self.hist[1:], torch.full_like(self.hist[:1], s)]))
        if bool(torch.equal(self.hist, raw)):
            return self.inner(obs)
        o = obs.clone()
        o[0, 0:3 * self.H:3] = self.hist
        return self.inner(o)

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0); self.rampon.fill_(1.0)
        self.inner.reset()


class SpeedBands(nn.Module):
    """Band speed s = command, falling at <= decel m/s^2. The gallop (mid) takes over at s >= lo_up and gives back
    below lo_dn; the outer policy takes over at s >= hi_up and gives back below hi_dn. 0.2 s crossfade.
    Reverse and pose commands always go to the outer policy."""

    def __init__(self, outer, mid, lo_up: float = 1.5, lo_dn: float = 1.2, hi_up: float = 6.5, hi_dn: float = 6.0,
                 decel: float = 3.0, fade_s: float = 0.2):
        super().__init__()
        assert lo_dn < lo_up < hi_dn < hi_up
        self.outer, self.mid = outer, mid
        self.cmd, self.pose0 = CMD, POSE
        self.lo_up, self.lo_dn, self.hi_up, self.hi_dn = lo_up, lo_dn, hi_up, hi_dn
        self.dv = decel * DT
        self.fade = DT / max(fade_s, DT)
        for b in ("s", "sel", "w", "started"):
            self.register_buffer(b, torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_o = self.outer(obs)
        a_m = self.mid(obs)
        c = float(obs[0, self.cmd].item())
        first = backfilled(obs) or float(self.started.item()) == 0.0
        s = c if first else max(c, float(self.s.item()) - self.dv)
        self.s.fill_(s)
        self.started.fill_(1.0)
        pose_on = bool(torch.max(torch.abs(obs[0, self.pose0:self.pose0 + 3])) > 1e-3)
        if pose_on or c < 0.0 or s >= self.hi_up:
            self.sel.fill_(0.0)
        elif s < self.lo_dn:
            self.sel.fill_(0.0)
        elif self.lo_up <= s < self.hi_dn:
            self.sel.fill_(1.0)
        elif first:
            self.sel.fill_(1.0 if s >= self.lo_up and s < self.hi_up else 0.0)
        if first:
            self.w.copy_(self.sel)
        else:
            self.w.copy_((self.w + (self.sel - self.w).clamp(-self.fade, self.fade)).clamp(0.0, 1.0))
        return (1.0 - self.w) * a_o + self.w * a_m

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.outer.reset(); self.mid.reset()


class Unstick(nn.Module):
    """Hole escape around the whole tree.
    stuck  = forward command > 0.3 (no pose command), the body calm (|gyro| < calm_w rad/s, newest frame) and the wheel
             rim speed (mean |wheel dq| x 0.086 m, newest frame) below max(stuck_v, stuck_frac x min(command, 2)),
             for stuck_s seconds in a row; any other step resets the count. A robot jammed in a hole sits still and
             its wheels barely turn; one being shoved or crossing rough ground rotates.
    escape = back up (inner tree, forward command back_v) for back_s, then charge (escape net, forward command
             charge_v) until the rim speed stays above free_v for free_s, or charge_s pass; then the inner tree again
             (0.1 s fade in, 0.2 s fade out). Sideways and turn commands are kept; only forward commands are replaced.
    Both nets run every step, so their observation histories stay current."""

    def __init__(self, inner, esc, stuck_v: float = 0.15, stuck_s: float = 2.0, back_v: float = -1.5,
                 back_s: float = 0.8, charge_v: float = 4.0, charge_s: float = 4.0, free_v: float = 1.2,
                 free_s: float = 0.5, stuck_frac: float = 0.5, calm_w: float = 0.5):
        super().__init__()
        self.inner, self.esc = inner, esc
        self.stuck_v, self.back_v, self.charge_v, self.free_v = stuck_v, back_v, charge_v, free_v
        self.stuck_n = float(round(stuck_s / DT)); self.back_n = float(round(back_s / DT))
        self.charge_n = float(round(charge_s / DT)); self.free_n = float(round(free_s / DT))
        self.fade = DT / 0.2
        self.stuck_frac = stuck_frac
        self.calm_w = calm_w
        self.register_buffer("widx", torch.tensor([JV_NEW + 3, JV_NEW + 7, JV_NEW + 11, JV_NEW + 15], dtype=torch.long))
        for b in ("slow", "phase", "t", "free", "w", "events"):
            self.register_buffer(b, torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        c = float(obs[0, 15].item())
        pose_on = bool(torch.max(torch.abs(obs[0, 357:360])) > 1e-3)
        v = float((obs[0, self.widx].abs().mean() * (0.086 / 0.05)).item())
        ph = float(self.phase.item())
        if c <= 0.3 or pose_on:
            self.phase.zero_(); self.slow.zero_(); ph = 0.0
        elif ph == 0.0:
            gyro = float((obs[0, 33:36] / 0.25).norm().item())
            calm = self.calm_w <= 0.0 or gyro < self.calm_w
            if calm and v < max(self.stuck_v, self.stuck_frac * min(c, 2.0)):
                self.slow.add_(1.0)
            else:
                self.slow.zero_()
            if float(self.slow.item()) >= self.stuck_n:
                self.phase.fill_(1.0); self.t.zero_(); self.slow.zero_(); self.events.add_(1.0); ph = 1.0
        elif ph == 1.0:
            self.t.add_(1.0)
            if float(self.t.item()) >= self.back_n:
                self.phase.fill_(2.0); self.t.zero_(); self.free.zero_(); ph = 2.0
        else:
            self.t.add_(1.0)
            if v > self.free_v:
                self.free.add_(1.0)
            else:
                self.free.zero_()
            if float(self.free.item()) >= self.free_n or float(self.t.item()) >= self.charge_n:
                self.phase.zero_(); ph = 0.0
        oi = obs.clone()
        if ph == 1.0:
            oi[:, 0:18:3] = self.back_v
        oe = obs.clone()
        oe[:, 0:18:3] = self.charge_v
        a_in = self.inner(oi)
        a_es = self.esc(oe)
        tgt = 1.0 if ph == 2.0 else 0.0
        w = float(self.w.item())
        w = min(w + self.fade * 2.0, tgt) if tgt > w else max(w - self.fade, tgt)
        self.w.fill_(w)
        return (1.0 - w) * a_in + w * a_es

    @torch.jit.export
    def reset(self):
        self.slow.zero_(); self.phase.zero_(); self.t.zero_(); self.free.zero_(); self.w.zero_(); self.events.zero_()
        self.inner.reset(); self.esc.reset()


class TiltFix(nn.Module):
    """Learned tilt estimate in place of the IMU filter's. Every step the newest 60-value frame is rebuilt from the
    term-major history and fed to the estimator, which keeps its last six estimates. The six projected-gravity frames
    obs[36:54] become w * estimates + (1 - w) * incoming frames, w ramping from 0 at forward command gate_lo to 1 at
    gate_hi, before the inner policy runs. On the first step after reset() the six slots start as the incoming gravity
    frames; the estimator's own state starts at zero. The estimator runs every step, so its state is warm when w rises."""

    def __init__(self, inner, est, gate_lo: float = 7.0, gate_hi: float = 7.5):
        super().__init__()
        self.inner, self.est = inner, est
        self.gate_lo, self.gate_hi = float(gate_lo), float(gate_hi)
        self.register_buffer("ring", torch.zeros(1, 18))
        self.register_buffer("fresh", torch.ones(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        o = torch.cat([obs[:, 15:18], obs[:, 33:36], obs[:, 51:54], obs[:, 134:150], obs[:, 230:246],
                       obs[:, 326:342], obs[:, 357:360]], 1)
        g = self.est(o)
        if float(self.fresh.item()) > 0.5:
            self.ring.copy_(obs[:, 36:54]); self.fresh.zero_()
        self.ring.copy_(torch.cat([self.ring[:, 3:], g], 1))
        w = min(max((float(obs[0, 15].item()) - self.gate_lo) / (self.gate_hi - self.gate_lo), 0.0), 1.0)
        oi = obs.clone()
        oi[:, 36:54] = w * self.ring + (1.0 - w) * obs[:, 36:54]
        return self.inner(oi)

    @torch.jit.export
    def reset(self):
        self.ring.zero_(); self.fresh.fill_(1.0)
        self.est.reset(); self.inner.reset()


class GyroCal(nn.Module):
    """Standstill gyro-bias calibration. A real gyro reads a small rate at rest; the heading filters inside the networks
    integrate it into a false heading error (the robust and sprint nets' filters, time constant 20 s, settle at 20 x the
    bias). While the robot stands still (all commands within cmd_eps, no pose command, mean |leg joint velocity| of the
    newest frame below still_jv rad/s, |gyro| below still_w rad/s) the bias is an exponential mean of the raw gyro with time
    constant tau_s (the first still step seeds it); otherwise it is held. The inner policy sees all six gyro frames
    (obs[18:36], scale 0.25) minus the bias. The bias survives reset(): it belongs to the sensor, not to an episode."""

    def __init__(self, inner, tau_s: float = 1.0, still_jv: float = 0.5, still_w: float = 0.3, cmd_eps: float = 0.05):
        super().__init__()
        self.inner = inner
        self.alpha = 0.02 / max(tau_s, 0.02)
        self.still_jv, self.still_w, self.cmd_eps = float(still_jv), float(still_w), float(cmd_eps)
        jv_new = 25 * 6 + 16 * 5                       # newest joint-velocity frame in the term-major history
        self.register_buffer("legs", torch.tensor([jv_new + i for i in range(16) if i % 4 != 3], dtype=torch.long))
        self.register_buffer("bias", torch.zeros(1, 3))
        self.register_buffer("n", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        cmd = obs[0, 15:18].abs().max()
        pose = obs[0, 357:360].abs().max()
        jv = obs[0, self.legs].abs().mean() / 0.05
        g = obs[:, 33:36] / 0.25
        still = bool(cmd < self.cmd_eps) and bool(pose < 1e-3) and bool(jv < self.still_jv) and bool(g.norm() < self.still_w)
        if still:
            if float(self.n.item()) == 0.0:
                self.bias.copy_(g)
            else:
                self.bias.copy_(self.bias + self.alpha * (g - self.bias))
            self.n.add_(1.0)
        oi = obs.clone()
        oi[:, 18:36] = obs[:, 18:36] - (0.25 * self.bias).repeat(1, 6)
        return self.inner(oi)

    @torch.jit.export
    def reset(self):
        self.inner.reset()


class Clamp(nn.Module):
    """Torque clamp on the measured actuator curve, around an isolated inner policy.
    Isolation: the simulator writes the clamped action into last_action; the inner policy is fed its own last 6 raw
    outputs there instead. Clamp: for each leg joint the PD target t is held so kp (t - q) - kd dq, at the newest
    q and dq, stays inside the window:
        hip/thigh driving side  min(38.71, 53.34 - 0.9759 w - 0.04997 w^2), 0 above 24.3 rad/s (w = |dq|)
        calf                    the same with torque x2, speed /2 (2:1 knee linkage)
        braking side            the driving curve mirrored     wheels: wheel_cap x the simulator's straight-line law
    margin = (1 - cap) x plateau."""

    def __init__(self, inner, c: Dict, cap: float = 1.0, wheel_cap: float = 1.0):
        super().__init__()
        assert c["history_layout"] == "term_major_oldest_first" and c["num_obs_history"] == 360
        assert c["action_to_joint"] == list(range(16))
        f = lambda k: torch.tensor(c[k], dtype=torch.float32)
        self.inner = inner
        self.o_act, self.o_end = 246, 246 + 16 * H
        self.register_buffer("hist", torch.zeros(H, 16))
        for k in ("kp", "kd", "default", "scale", "sat", "effort"):
            self.register_buffer(k, f(k))
        self.register_buffer("tlo", f("target_lo")); self.register_buffer("thi", f("target_hi"))
        self.register_buffer("vnl", f("v_nl"))
        self.register_buffer("vcorner", f("v_nl") * (1.0 + f("effort") / f("sat")))
        self.register_buffer("is_pos", torch.tensor([k == "position" for k in c["kind"]]))
        self.register_buffer("margin", (1.0 - cap) * f("sat"))
        kn = torch.tensor([2.0 if "calf" in n else 1.0 for n in c["joint_names"]])
        self.register_buffer("kn", kn)
        self.register_buffer("legs", torch.tensor(["wheel" not in n for n in c["joint_names"]]))
        self.register_buffer("bmargin", (1.0 - cap) * 38.71 * kn)
        self.jv_scale = float(c["joint_vel_scale"])
        self.wheel_cap = float(wheel_cap)

    def window(self, dq: torch.Tensor):
        v = torch.maximum(torch.minimum(dq, self.vcorner), -self.vcorner)
        hi_s = torch.minimum(self.sat * (1.0 - v / self.vnl), self.effort) - self.margin
        lo_s = torch.maximum(self.sat * (-1.0 - v / self.vnl), -self.effort) + self.margin
        hi_s = torch.where(self.legs, hi_s, self.wheel_cap * hi_s)
        lo_s = torch.where(self.legs, lo_s, self.wheel_cap * lo_s)
        w = torch.abs(dq) * self.kn
        drive = torch.clamp(torch.minimum(torch.full_like(w, 38.71), 53.34 - 0.9759 * w - 0.04997 * w * w), min=0.0)
        drive = torch.where(w > 24.3, torch.zeros_like(w), drive) * self.kn
        hi = torch.clamp(drive - self.bmargin, min=0.0)
        lo = -hi
        return torch.where(self.legs, lo, lo_s), torch.where(self.legs, hi, hi_s)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        o = obs.clone()
        o[:, self.o_act:self.o_end] = self.hist.reshape(1, -1)
        a = self.inner(o)
        a = torch.where(torch.isfinite(a), a, torch.zeros_like(a))
        self.hist.copy_(torch.cat([self.hist[1:], torch.clamp(a[0:1], -100.0, 100.0)], 0))
        q = self.default + obs[:, 134:150]
        dq = obs[:, 230:246] / self.jv_scale
        lo, hi = self.window(dq)
        t = torch.where(self.is_pos, self.default + a * self.scale, a * self.scale)
        t = torch.maximum(torch.minimum(t, self.thi), self.tlo)
        kp = torch.clamp(self.kp, min=1e-6)
        kd = torch.clamp(self.kd, min=1e-6)
        tmin = torch.where(self.is_pos, q + (lo + self.kd * dq) / kp, dq + lo / kd)
        tmax = torch.where(self.is_pos, q + (hi + self.kd * dq) / kp, dq + hi / kd)
        t = torch.maximum(torch.minimum(t, tmax), tmin)
        b = torch.where(self.is_pos, (t - self.default) / self.scale, t / self.scale)
        return a + 1.0 * (b - a)

    @torch.jit.export
    def reset(self):
        self.hist.zero_()
        self.inner.reset()
