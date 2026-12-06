"""The switching blocks of final.pt. No block holds a trained network of its own; each wraps the networks in nets/.

Observation layout (deploy.yaml): 360 values, term-major, oldest frame first, 6 frames per term:
    velocity_commands 0-17, base_ang_vel 18-35 (x0.25), projected_gravity 36-53, joint_pos_rel 54-149,
    joint_vel_rel 150-245 (x0.05), last_action 246-341, pose_commands 342-359.  Policy step 0.02 s.
Every child net advances its heading filter on every call; a net whose output is unused this step only ticks its filter
(Lazy* wrappers, exact) instead of running its MLP. Each block keeps its own state;
reset() resets the block and its children.

    SlowNet      calm net, plus a shove net that drives only while the gyro reports a shove
    FastMixer    high-speed expert mixer: nominal / robust / sprint / recovery experts and grip classifiers, arbitrated
                 with Stride v3's switching logic (only recovery and grip are Stride v3's own nets; the others are ours)
    FastMixerRetry  FastMixer with a 75-step warm-up and a 1.5 s sprint retry
    SlowOrFast   slow nets at or below 3.05 m/s, FastMixer from 3.5 m/s (tree.py settings); FastMixer always for reverse < -0.5 and pose commands
    InputClip    clips every input to the deploy ranges
    BrakeRamp    a brake that starts above 2.5 m/s lowers the forward command at <= decel m/s^2 (6 in this build)
    SpeedBands   gallop between 3.05 and 6.5 m/s (tree.py settings), the rest (the "outer" policy) elsewhere; on a steep
                 uphill the gallop drives at low speed too, and below 3.5 m/s the body is held parallel to the ramp
    HeadHold     heading and sideways hold with no leak, added to the turn command from 0.5 to 7.25 m/s
    Unstick      hole escape: when the wheels stall under a forward command with the body still, back up, then
                 charge with the shove net until the wheels turn freely
    TiltFix      replaces the projected-gravity frames with a learned tilt estimate (nets/tilt_est.pt, a small GRU that
                 corrects the IMU filter's tilt from the observation history), blended in over a forward-command band
    RiseRamp     a rising forward command climbs at 2.5 m/s^2 to 3 m/s and holds 0.5 s before going on
    GyroCal      standstill gyro-bias calibration: averages the gyro while the robot stands still and subtracts it
    Clamp        moves each leg's PD target so its torque fits the measured actuator curve; feeds the inner
                 policy its own raw past actions
"""
from typing import Dict, List, Tuple

import math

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
    xl = torch.jit.annotate(List[float], obs[0, 54:150].tolist())
    return _const_frames(xl, 0, 6, 16)


def _speed_gate(v: torch.Tensor, v0: float, v1: float) -> torch.Tensor:
    if v0 <= 0.0:
        return torch.ones_like(v)
    return ((v - v0) / max(v1 - v0, 1e-6)).clamp(0.0, 1.0)


def _push_history(fh: torch.Tensor, f: torch.Tensor, started: torch.Tensor, hist: int):
    if float(started.item()) == 0.0:
        fh.copy_(f.repeat(1, hist))
    else:
        fh.copy_(torch.cat([fh[:, 2:], f], 1))
    started.fill_(1.0)


def _const_frames(xl: List[float], off: int, hist: int, width: int) -> bool:
    """True when all `hist` frames of a term are identical (episode start backfill); same test as max|blk - last| == 0."""
    n = off + width * (hist - 1)
    for f in range(hist - 1):
        for j in range(width):
            if xl[off + f * width + j] != xl[n + j]:
                return False
    return True


def _speed_gate_f(v: float, v0: float, v1: float) -> float:
    if v0 <= 0.0:
        return 1.0
    return min(max((v - v0) / max(v1 - v0, 1e-6), 0.0), 1.0)


def _push_history_f(fh: torch.Tensor, a: float, b: float, started: float, hist: int):
    f = torch.tensor([[a, b]])
    if started == 0.0:
        fh.copy_(f.repeat(1, hist))
    else:
        fh.copy_(torch.cat([fh[:, 2:], f], 1))


# a skipped net's output is replaced by zeros(1, 16) (16 = action width; its blend weight is 0)


class LazyEuler(nn.Module):
    """A gallop-lineage net (clamp wrapper around EulerHeading). forward = the net; tick = only its heading-filter update
    (a copy of EulerHeading.forward up to the MLP), for steps where its output is not used. The filter state never
    depends on the MLP's output, so ticking leaves the net exactly where running it would."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, x: torch.Tensor):
        m = self.net.m
        xl = torch.jit.annotate(List[float], x[0].tolist())
        st = torch.jit.annotate(List[float], torch.cat([m.i, m.e, m.started]).tolist())
        if _const_frames(xl, 18, m.hist, 3) or st[2] == 0.0:
            m.reset()
            st = torch.jit.annotate(List[float], torch.cat([m.i, m.e, m.started]).tolist())
        w0, w1, w2 = xl[33] / m.ang_scale, xl[34] / m.ang_scale, xl[35] / m.ang_scale
        wz = w2
        if m.blend > 0.0:
            g1, g2 = xl[52], xl[53]
            rate = -(w1 * g1 + w2 * g2) / max(g1 * g1 + g2 * g2, 0.25)
            wz = wz + (rate - wz) * m.blend
        cmd = xl[m.cmd_z]
        v = math.sqrt(xl[m.cmd_x] * xl[m.cmd_x] + xl[m.cmd_x + 1] * xl[m.cmd_x + 1])
        err = _speed_gate_f(v, m.gate_v0, m.gate_v1) * (wz - cmd)
        i0 = min(max(st[0] * (1.0 - m.dt / m.tau_i) + err * m.dt, -m.clip_i), m.clip_i)
        e1 = st[1] + (err - st[1]) * (m.dt / m.tau_e)
        m.i.fill_(i0)
        m.e.fill_(e1)
        _push_history_f(m.fh, i0 * m.si, e1 * m.se, st[2], m.hist)
        m.started.fill_(1.0)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyHW(nn.Module):
    """A slow-lineage net (clamp wrapper around it10's HeadingWrapper); as LazyEuler."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, x: torch.Tensor):
        m = self.net.m
        xl = torch.jit.annotate(List[float], x[0].tolist())
        st = torch.jit.annotate(List[float], torch.cat([m.i, m.e, m.started]).tolist())
        if _const_frames(xl, 18, m.hist, 3) or st[2] == 0.0:
            m.reset()
            st = torch.jit.annotate(List[float], torch.cat([m.i, m.e, m.started]).tolist())
        wz = xl[m.ang_z] / m.ang_scale
        cmd = xl[m.cmd_z]
        v = math.sqrt(xl[m.cmd_x] * xl[m.cmd_x] + xl[m.cmd_x + 1] * xl[m.cmd_x + 1])
        err = _speed_gate_f(v, m.gate_v0, m.gate_v1) * (wz - cmd)
        i0 = min(max(st[0] * (1.0 - m.dt / m.tau_i) + err * m.dt, -1.5), 1.5)
        e0 = st[1] + (m.dt / m.tau_e) * (err - st[1])
        m.i.fill_(i0)
        m.e.fill_(e0)
        _push_history_f(m.fh, i0 * m.si, e0 * m.se, st[2], m.hist)
        m.started.fill_(1.0)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyHA(nn.Module):
    """A net in Stride v3's HeadingActor format (stride_control code, no clamp wrapper), as used by FastMixer; as LazyEuler."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, observation: torch.Tensor):
        m = self.net
        xl = torch.jit.annotate(List[float], observation[0].tolist())
        started = bool(int(m.started.item()))
        backfill = True
        off = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            if backfill:
                backfill = _const_frames(xl, off, 6, width)
            off += 6 * width
        if m.legacy_reset:
            backfill = _const_frames(xl, 18, 6, 3)
        if backfill or not started:
            m.reset()
            started = False
        st = torch.jit.annotate(List[float], torch.cat([m.integral, m.filtered]).tolist())
        speed = math.sqrt(xl[15] * xl[15] + xl[16] * xl[16])
        gate = min(max((speed - m.gate_start) / (0.8 - m.gate_start), 0.0), 1.0)
        measured = xl[35] / 0.25
        if m.yaw_rate_blend > 0.0:
            g1, g2 = xl[52], xl[53]
            den = max(g1 * g1 + g2 * g2, 0.25)
            yaw_rate = -((xl[34] / 0.25) * g1 + (xl[35] / 0.25) * g2) / den
            straight = -min(max(abs(xl[17]) / 0.3, 0.0), 1.0) + 1.0
            measured = measured + straight * m.yaw_rate_blend * (yaw_rate - measured)
        error = gate * (measured - xl[17])
        decay = 1.0 - 0.02 / m.tau_i if m.tau_i > 0.0 else 1.0
        integral = min(max(decay * st[0] + 0.02 * error, -1.5), 1.5)
        filtered = st[1] + (0.02 / m.tau_e) * (error - st[1])
        if m.reset_when_stopped:
            if not speed > m.gate_start:
                integral = 0.0
                filtered = 0.0
        m.integral.fill_(integral)
        m.filtered.fill_(filtered)
        feature = torch.tensor([[integral * 2.0, filtered * 2.0]])
        if started:
            m.feature_history.copy_(torch.cat([m.feature_history[:, 2:], feature], 1))
        else:
            m.feature_history.copy_(feature.repeat(1, 6))
        m.started.fill_(1)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyHAW(nn.Module):
    """A net in Stride v3's HeadingActor format (stride_control code, no clamp wrapper), as used by FastMixer; as LazyEuler."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, observation: torch.Tensor):
        m = self.net.m
        xl = torch.jit.annotate(List[float], observation[0].tolist())
        started = bool(int(m.started.item()))
        backfill = True
        off = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            if backfill:
                backfill = _const_frames(xl, off, 6, width)
            off += 6 * width
        if m.legacy_reset:
            backfill = _const_frames(xl, 18, 6, 3)
        if backfill or not started:
            m.reset()
            started = False
        st = torch.jit.annotate(List[float], torch.cat([m.integral, m.filtered]).tolist())
        speed = math.sqrt(xl[15] * xl[15] + xl[16] * xl[16])
        gate = min(max((speed - m.gate_start) / (0.8 - m.gate_start), 0.0), 1.0)
        measured = xl[35] / 0.25
        if m.yaw_rate_blend > 0.0:
            g1, g2 = xl[52], xl[53]
            den = max(g1 * g1 + g2 * g2, 0.25)
            yaw_rate = -((xl[34] / 0.25) * g1 + (xl[35] / 0.25) * g2) / den
            straight = -min(max(abs(xl[17]) / 0.3, 0.0), 1.0) + 1.0
            measured = measured + straight * m.yaw_rate_blend * (yaw_rate - measured)
        error = gate * (measured - xl[17])
        decay = 1.0 - 0.02 / m.tau_i if m.tau_i > 0.0 else 1.0
        integral = min(max(decay * st[0] + 0.02 * error, -1.5), 1.5)
        filtered = st[1] + (0.02 / m.tau_e) * (error - st[1])
        if m.reset_when_stopped:
            if not speed > m.gate_start:
                integral = 0.0
                filtered = 0.0
        m.integral.fill_(integral)
        m.filtered.fill_(filtered)
        feature = torch.tensor([[integral * 2.0, filtered * 2.0]])
        if started:
            m.feature_history.copy_(torch.cat([m.feature_history[:, 2:], feature], 1))
        else:
            m.feature_history.copy_(feature.repeat(1, 6))
        m.started.fill_(1)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyAny(nn.Module):
    """Any other net: tick runs it and drops the output (no saving, always exact)."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, x: torch.Tensor):
        self.net(x)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyHAT(nn.Module):
    """5 Dec: exact filter-only tick for a HeadingActor (Stride's stride_control code) in TENSOR math, a copy of its forward
    without the final core(...) call. LazyHA does the same update in Python doubles, which differs in the last float32 bit
    when yaw_rate_blend > 0 (the experts inside a TractionPolicy); this one matches bit for bit."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @torch.jit.export
    def tick(self, observation: torch.Tensor):
        m = self.net
        backfilled = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            block = observation[:, offset:offset + 6 * width].reshape(6, width)
            backfilled = backfilled and bool(torch.all(block == block[-1:]))
            offset += 6 * width
        if m.legacy_reset:
            gyro0 = observation[:, 18:36].reshape(6, 3)
            backfilled = bool(torch.all(gyro0 == gyro0[-1:]))
        if backfilled or not bool(int(m.started.item())):
            m.reset()
        speed = torch.linalg.vector_norm(observation[:, 15:17], 2, [1])
        gate = ((speed - m.gate_start) / (0.8 - m.gate_start)).clamp(0., 1.)
        measured = observation[:, 35] / 0.25
        if m.yaw_rate_blend > 0.:
            gyro = observation[:, 33:36] / 0.25
            gravity = observation[:, 51:54]
            denominator = gravity[:, 1:].square().sum(dim=1).clamp(min=0.25)
            yaw_rate = -(gyro[:, 1:] * gravity[:, 1:]).sum(dim=1) / denominator
            straight_fraction = -(observation[:, 17].abs() / 0.3).clamp(0., 1.) + 1.
            measured = measured + straight_fraction * m.yaw_rate_blend * (yaw_rate - measured)
        error = gate * (measured - observation[:, 17])
        dt = 0.02
        decay = 1.0 - dt / m.tau_i if m.tau_i > 0.0 else 1.0
        integral = (decay * m.integral + dt * error).clamp(-1.5, 1.5)
        filtered = m.filtered + (dt / m.tau_e) * (error - m.filtered)
        if m.reset_when_stopped:
            moving = speed > m.gate_start
            integral = torch.where(moving, integral, torch.zeros_like(integral))
            filtered = torch.where(moving, filtered, torch.zeros_like(filtered))
        m.integral.copy_(integral)
        m.filtered.copy_(filtered)
        feature = torch.stack([integral, filtered], -1) * 2.
        if bool(int(m.started.item())):
            m.feature_history.copy_(torch.cat([m.feature_history[:, 2:], feature], 1))
        else:
            m.feature_history.copy_(feature.repeat(1, 6))
        m.started.fill_(1)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class LazyTP(nn.Module):
    """5 Dec: a net in Stride's TractionPolicy format (build_candidate.py's wrapper: our actor as baseline.nominal, plus Stride's
    pose / robust / sprint / recovery experts and six small classifiers). forward runs it unchanged. tick, on steps where its
    output is unused, does everything forward does EXCEPT the experts' matrix multiplies: the wrapper's own state (age, scores,
    ticks, sprint weight; it reads only obs and the small classifiers, never an expert's output), then each expert's
    filter-only tick (LazyHAT) on exactly the observation forward would give it (base / robust / recovery command clamps,
    the sprint adapter's observation changes). Exact: the next forward sees the same state as if the net had run."""

    def __init__(self, net):
        super().__init__()
        self.net = net
        self.bn = LazyHAT(net.baseline.nominal)
        self.bp = LazyHAT(net.baseline.pose)
        self.rb = LazyHAT(net.robust)
        self.sp = LazyHAT(net.sprint.expert)
        self.rc = nn.ModuleList([LazyHAT(r) for _, r in net.recovery_experts.named_children()])
        self.cls = nn.ModuleList([c for _, c in net.classifiers.named_children()])
        self.gcls = nn.ModuleList([c for _, c in net.grip_classifiers.named_children()])
        self.n_rec = len(self.rc)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        """TractionPolicy.forward, with every expert whose blend weight is exactly 0 this step replaced by its filter-only
        tick (its action by zeros, multiplied by that 0 weight): pose without a pose command, robust / sprint below the
        7 m/s terrain band, recovery unless selected. The state updates and the used experts are computed as before."""
        m = self.net
        base_obs, robust_obs, guarded, recovery_baseline = self._state(obs)
        bpol = m.baseline
        requested_pose = base_obs[:, 357:360].abs()
        if bpol.crouch_only:
            requested_pose[:, 0] = (-base_obs[:, 357]).clamp(min=0.0)
        amount = torch.amax(requested_pose / bpol.pose_scales, dim=1, keepdim=True).clamp(0.0, 1.0)
        pweight = amount.square() * (3.0 - 2.0 * amount)
        nominal_action = self.bn.net(base_obs)
        if bool((pweight > 0.0).any()):
            pose_action = self.bp.net(base_obs)
        else:
            self.bp.tick(base_obs)
            pose_action = torch.zeros_like(nominal_action)
        base = (1.0 - pweight) * nominal_action + pweight * pose_action
        speed = obs[:, 15:16]
        terrain_fraction = ((speed - m.terrain_low) / (m.terrain_high - m.terrain_low)).clamp(0., 1.)
        terrain_fraction = terrain_fraction.square() * (3. - 2. * terrain_fraction)
        fast_fraction = ((speed - 7.) / .5).clamp(0., 1.)
        fast_fraction = fast_fraction.square() * (3. - 2. * fast_fraction) * m.sprint_weight.reshape(-1, 1)
        pose_fraction = (1. - obs[:, 357:360].abs().amax(1, keepdim=True) / .03).clamp(0., 1.)
        w = terrain_fraction * pose_fraction
        if m.recovery_use_baseline:
            w = w * (~recovery_baseline).float().reshape(-1, 1)
        if m.noise_fallback:
            w = w * (m.noisy_ticks == 0.).float().reshape(-1, 1)
        use_fast = bool((w > 0.0).any())
        if use_fast:
            robust = self.rb.net(robust_obs)
        else:
            self.rb.tick(robust_obs)
            robust = torch.zeros_like(base)
        if use_fast and bool((fast_fraction > 0.0).any()):
            sprint = m.sprint(obs)
        else:
            self.sp.tick(self._sprint_obs(obs))
            sprint = torch.zeros_like(base)
        fast = (1. - fast_fraction) * robust + fast_fraction * sprint
        result = (1. - w) * base + w * fast
        for rc in self.rc:
            recovery_obs = obs.clone()
            recovery_obs[:, :18:3].clamp_(max=m.recovery_forward_cap)
            recovery_selected = guarded | (m.recovery_hold_ticks > 0.)
            recovery_weight = (recovery_selected & (speed.reshape(-1) > m.recovery_min_speed)).float().reshape(-1, 1)
            recovery_weight = recovery_weight * pose_fraction
            if m.noise_fallback:
                recovery_weight = recovery_weight * (m.noisy_ticks == 0.).float().reshape(-1, 1)
            if bool((recovery_weight > 0.0).any()):
                recovery_action = rc.net(recovery_obs)
            else:
                rc.tick(recovery_obs)
                recovery_action = torch.zeros_like(base)
            result = (1. - recovery_weight) * result + recovery_weight * recovery_action
        return result

    def _sprint_obs(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.net.sprint
        adjusted = obs.clone()
        if a.history_time_scale != 1.0:
            offset = 18
            for width in [3, 3, 16, 16, 16]:
                block = obs[:, offset:offset + 6 * width].reshape(-1, 6, width)
                mixed = ((1.0 - a.history_fraction) * block[:, a.history_lo] + a.history_fraction * block[:, a.history_hi])
                adjusted[:, offset:offset + 6 * width] = mixed.flatten(1)
                offset += 6 * width
        if a.command_ceiling > 0.0:
            adjusted[:, :18:3].clamp_(max=a.command_ceiling)
        if a.command_calibration.shape[0] > 0:
            command = adjusted[:, :18:3]
            knots = a.command_calibration
            slopes = (knots[1:, 1] - knots[:-1, 1]) / (knots[1:, 0] - knots[:-1, 0])
            mapped = knots[0, 1] + (command - knots[0, 0]) * slopes[0]
            for i in range(1, knots.shape[0] - 1):
                mapped = mapped + (slopes[i] - slopes[i - 1]) * (command - knots[i, 0]).clamp(min=0.)
            adjusted[:, :18:3] = torch.where(command >= knots[-1, 0], knots[-1, 1], mapped)
        adjusted[:, :18:3] *= a.command_gain
        adjusted[:, 150:246] *= a.velocity_scale.repeat(6)
        adjusted[:, 246:342] *= a.action_history_gain
        return adjusted

    def _state(self, obs: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        m = self.net
        if m.reset_on_backfill:
            backfilled = True
            offset = 0
            for width in [3, 3, 3, 16, 16, 16, 3]:
                block = obs[:, offset:offset + 6 * width].reshape(6, width)
                backfilled = backfilled and bool(torch.all(block == block[-1:]))
                offset += 6 * width
            if backfilled:
                m.reset()
        m.age.add_(1.)
        confidence = torch.ones_like(m.age)
        for classifier in self.cls:
            confidence = torch.minimum(confidence, classifier(obs).reshape(-1))
        grip_confidence = confidence
        if len(self.gcls) > 0:
            grip_confidence = torch.ones_like(m.age)
            for grip_classifier in self.gcls:
                grip_confidence = torch.minimum(grip_confidence, grip_classifier(obs).reshape(-1))
        m.traction_score.mul_(.96).add_(.04 * grip_confidence)
        m.sprint_score.mul_(.96).add_(.04 * confidence)
        gate_confidence = m.sprint_score if m.filtered_confidence else confidence
        m.confidence_ticks.copy_(torch.where(gate_confidence > m.threshold, m.confidence_ticks + 1., 0.))
        gravity = obs[:, 36:54].reshape(-1, 6, 3)
        gyro = obs[:, 18:36].reshape(-1, 6, 3) / .25
        pred = gravity[:, :-1] + .02 * torch.cross(gravity[:, :-1], gyro[:, :-1], dim=2)
        innovation = (pred - gravity[:, 1:]).square().sum(2).sqrt().amax(1)
        tilt = gravity[:, -1, :2].square().sum(1).sqrt()
        rate = gyro[:, -1, :2].square().sum(1).sqrt()
        active_sprint = (m.sprint_weight > .5) & (gate_confidence > m.threshold) & (obs[:, 15] >= 7.5)
        tilt_limit = torch.where(active_sprint, m.sprint_guard_tilt, .3)
        rate_limit = torch.where(active_sprint, m.sprint_guard_rate, 8.)
        innovation_limit = torch.where(active_sprint, m.sprint_guard_innovation, .085)
        unsafe = (innovation > innovation_limit) | (tilt > tilt_limit) | (rate > rate_limit)
        m.noisy_ticks.copy_(torch.where(innovation > .10, 150., (m.noisy_ticks - 1.).clamp(min=0.)))
        m.guard_ticks.copy_(torch.where(unsafe, 150., (m.guard_ticks - 1.).clamp(min=0.)))
        if self.n_rec > 0 and m.recovery_confidence_threshold > 0.:
            rejected = (m.age > m.warmup_ticks) & (m.sprint_score < m.recovery_confidence_threshold) & (obs[:, 15] > m.recovery_min_speed)
            m.recovery_score_ticks.copy_(torch.where(rejected, m.recovery_score_ticks + 1., 0.))
            m.recovery_hold_ticks.copy_(torch.where(m.recovery_score_ticks >= 10., 150., (m.recovery_hold_ticks - 1.).clamp(min=0.)))
        eligible = (m.age > m.warmup_ticks) & (m.confidence_ticks >= 25.) & (m.guard_ticks == 0.) & (m.recovery_hold_ticks == 0.)
        m.sprint_weight.copy_(torch.where(eligible, (m.sprint_weight + m.sprint_rise).clamp(max=1.), (m.sprint_weight - .2).clamp(min=0.)))
        guarded = m.guard_ticks > 0.
        base_obs = obs.clone()
        base_obs[:, :18:3].clamp_(max=7.)
        recovery_baseline = guarded & (obs[:, 15] > 7.)
        if m.recovery_use_baseline:
            base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3], torch.where(recovery_baseline, m.recovery_forward_cap, 7.).reshape(-1, 1))
        if m.noise_fallback:
            base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3], torch.where(m.noisy_ticks > 0., 5.5, 7.).reshape(-1, 1))
        robust_obs = obs.clone()
        grip_ceiling = torch.where(m.traction_score > .6, 8., m.low_grip_cap)
        ceiling = torch.minimum(grip_ceiling, torch.where(guarded, m.recovery_forward_cap, 8.))
        robust_obs[:, :18:3] = torch.minimum(robust_obs[:, :18:3], ceiling.reshape(-1, 1))
        return base_obs, robust_obs, guarded, recovery_baseline

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        m = self.net
        base_obs, robust_obs, guarded, recovery_baseline = self._state(obs)
        self.bn.tick(base_obs)
        self.bp.tick(base_obs)
        self.rb.tick(robust_obs)
        self.sp.tick(self._sprint_obs(obs))
        for rc in self.rc:
            recovery_obs = obs.clone()
            recovery_obs[:, :18:3].clamp_(max=m.recovery_forward_cap)
            rc.tick(recovery_obs)

    @torch.jit.export
    def reset(self):
        self.net.reset()


class StripTP(nn.Module):
    """6 Dec: a TractionPolicy net with only its baseline kept (nominal + pose); robust, sprint, recovery and the six classifiers
    are dropped. Below a 7 m/s forward command those experts get blend weight exactly 0 (terrain band 7-7.5, sprint from 7,
    recovery above recovery_min_speed 7) and the classifiers only steer them, so this gives LazyTP's output bit for bit. It keeps
    the state the baseline path reads: the backfill reset, the noisy-IMU fallback (command <= 5.5 for 150 ticks after an
    innovation > 0.1) and the tilt/rate guard (recovery_baseline: command <= recovery_forward_cap while guarded above 7).
    Above 7 m/s it still drives the baseline alone (LazyTP would blend in robust / sprint / recovery); policy/eqcheck.py and the
    tree's own command limits decide whether a slot ever sees that."""

    def __init__(self, net):
        super().__init__()
        self.bn = LazyHAT(net.baseline.nominal)
        self.bp = LazyHAT(net.baseline.pose)
        self.crouch_only = bool(net.baseline.crouch_only)
        self.register_buffer("pose_scales", net.baseline.pose_scales.detach().clone())
        self.reset_on_backfill = bool(net.reset_on_backfill)
        self.noise_fallback = bool(net.noise_fallback)
        self.recovery_use_baseline = bool(net.recovery_use_baseline)
        self.recovery_forward_cap = float(net.recovery_forward_cap)
        self.register_buffer("noisy_ticks", torch.zeros(1))
        self.register_buffer("guard_ticks", torch.zeros(1))

    def _state(self, obs: torch.Tensor) -> torch.Tensor:
        if self.reset_on_backfill:
            backfilled = True
            offset = 0
            for width in [3, 3, 3, 16, 16, 16, 3]:
                block = obs[:, offset:offset + 6 * width].reshape(6, width)
                backfilled = backfilled and bool(torch.all(block == block[-1:]))
                offset += 6 * width
            if backfilled:
                self.reset()
        gravity = obs[:, 36:54].reshape(-1, 6, 3)
        gyro = obs[:, 18:36].reshape(-1, 6, 3) / .25
        pred = gravity[:, :-1] + .02 * torch.cross(gravity[:, :-1], gyro[:, :-1], dim=2)
        innovation = (pred - gravity[:, 1:]).square().sum(2).sqrt().amax(1)
        tilt = gravity[:, -1, :2].square().sum(1).sqrt()
        rate = gyro[:, -1, :2].square().sum(1).sqrt()
        unsafe = (innovation > .085) | (tilt > .3) | (rate > 8.)   # the sprint's wider limits apply only at >= 7.5 m/s
        self.noisy_ticks.copy_(torch.where(innovation > .10, 150., (self.noisy_ticks - 1.).clamp(min=0.)))
        self.guard_ticks.copy_(torch.where(unsafe, 150., (self.guard_ticks - 1.).clamp(min=0.)))
        guarded = self.guard_ticks > 0.
        base_obs = obs.clone()
        base_obs[:, :18:3].clamp_(max=7.)
        recovery_baseline = guarded & (obs[:, 15] > 7.)
        if self.recovery_use_baseline:
            base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3],
                                               torch.where(recovery_baseline, self.recovery_forward_cap, 7.).reshape(-1, 1))
        if self.noise_fallback:
            base_obs[:, :18:3] = torch.minimum(base_obs[:, :18:3], torch.where(self.noisy_ticks > 0., 5.5, 7.).reshape(-1, 1))
        return base_obs

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        base_obs = self._state(obs)
        requested_pose = base_obs[:, 357:360].abs()
        if self.crouch_only:
            requested_pose[:, 0] = (-base_obs[:, 357]).clamp(min=0.0)
        amount = torch.amax(requested_pose / self.pose_scales, dim=1, keepdim=True).clamp(0.0, 1.0)
        pweight = amount.square() * (3.0 - 2.0 * amount)
        nominal_action = self.bn.net(base_obs)
        if bool((pweight > 0.0).any()):
            pose_action = self.bp.net(base_obs)
        else:
            self.bp.tick(base_obs)
            pose_action = torch.zeros_like(nominal_action)
        return (1.0 - pweight) * nominal_action + pweight * pose_action

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        base_obs = self._state(obs)
        self.bn.tick(base_obs)
        self.bp.tick(base_obs)

    @torch.jit.export
    def reset(self):
        self.bn.net.reset()
        self.bp.net.reset()
        self.noisy_ticks.zero_()
        self.guard_ticks.zero_()


def lazy(net) -> nn.Module:
    """Wrap a loaded net so its parent can skip it (tick) on steps where its output is unused."""
    inner = net.m if hasattr(net, "m") else net
    kind = getattr(inner, "original_name", "")
    if kind == "TractionPolicy" and not hasattr(net, "m"):
        return LazyTP(net)
    if kind == "EulerHeading" and hasattr(net, "m"):
        return LazyEuler(net)
    if kind == "HeadingWrapper" and hasattr(net, "m"):
        return LazyHW(net)
    if kind == "HeadingActor" and not hasattr(net, "m"):
        return LazyHA(net)
    if kind == "HeadingActor":
        return LazyHAW(net)
    return LazyAny(net)


class SlowNet(nn.Module):
    """calm drives; shove takes over while dist = max(|wz - wz_cmd|, roll_k |wx|) is high.
    Weight: smoothstep of dist over [on_lo, on_hi], latched at >= 0.5 until dist has stayed <= on_lo for hold_s;
    the latch rises at 1/in_s and falls at 1/out_s per second."""

    def __init__(self, calm, shove, on_lo: float = 1.4, on_hi: float = 2.2, roll_k: float = 0.7,
                 hold_s: float = 1.0, in_s: float = 0.1, out_s: float = 0.4, idle_reset: bool = False,
                 brake_calm: bool = False):
        super().__init__()
        self.calm, self.shove = calm, shove
        # idle_reset (6 Dec, braking nose dive): while the slow nets' output is unused (need 0: the gallop slot or the fast
        #   path drives) the shove latch is held clear, so it starts fresh when the slow nets take over. Before, the gait's
        #   roll rate at 5-8 m/s kept the latch set, and a brake handed down at ~4.5 m/s went to the shove net, which stops
        #   hard on a 0 command and pitched the nose down ~34 deg (phone sim). False: unchanged.
        self.idle_reset = bool(idle_reset)
        # brake_calm (6 Dec): while the forward command falls over the 6-frame history (a ramped brake, e.g. SpeedBands'
        #   band speed with mb_outer_below) and is >= 0, the shove latch is held clear: the stop itself pitches and rolls the
        #   body enough to trip the detector, and the shove net stops hard. False: unchanged.
        self.brake_calm = bool(brake_calm)
        self.lo, self.hi, self.rk = on_lo, on_hi, roll_k
        self.hold_n = int(round(hold_s / DT))
        self.up, self.dn = DT / max(in_s, DT), DT / max(out_s, DT)
        self.w0, self.wzc, self.avs = ANG, CMD + 2, ANG_SCALE
        for b in ("u", "cnt", "started", "lat"):
            self.register_buffer(b, torch.zeros(1))
        self.register_buffer("need", torch.ones(1))   # set by the parent router: 0 = output unused this step

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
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
        need = float(self.need.item()) >= 0.5
        brk = False
        if self.brake_calm:
            c_new, c_old = float(obs[0, self.wzc - 2]), float(obs[0, 0])
            brk = c_new >= 0.0 and c_new < c_old - 1e-4
        if (self.idle_reset and not need) or brk:
            u = 0.0
            self.cnt.fill_(0.0); self.lat.fill_(0.0)
        self.u.fill_(u)
        run_c = need and u < 1.0
        run_s = need and u > 0.0
        if run_c:
            a_c = self.calm(obs)
        else:
            self.calm.tick(obs); a_c = torch.zeros(1, 16)
        if run_s:
            a_s = self.shove(obs)
        else:
            self.shove.tick(obs); a_s = torch.zeros(1, 16)
        if not run_s:
            return a_c
        if not run_c:
            return a_s
        return (1.0 - u) * a_c + u * a_s

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0); self.u.fill_(0.0); self.cnt.fill_(0.0); self.lat.fill_(0.0)
        self.calm.reset(); self.shove.reset()


class FastMixer(nn.Module):
    """High-speed expert mixer. The arbitration is Stride v3's (its TractionPolicy, with the options it was released with,
    unused ones removed); the experts it mixes are the gallop (nominal), our robust and sprint nets and Stride v3's own
    recovery expert and grip classifiers.
      base   = the nominal net (the gallop), forward command capped at 7 (3 while guarded above 7 m/s, 5.5 while noisy)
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
                 recovery_confidence_threshold: float = 0.35, sprint_from: float = 99.0,
                 guard_sprint_w: float = 99.0, guard_persist: int = 1, guard_release_tilt: float = -1.0):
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
        # state: 0 age, 1 confidence_ticks, 2 sprint_weight, 3 guard_ticks, 4 noisy_ticks, 5 traction_score,
        #        6 sprint_score, 7 recovery_score_ticks, 8 recovery_hold_ticks   (one tensor: read/written with 1-2 ops)
        # tilt-guard options: a lurch at the hand-over to the sprint tripped the 0.3 rad tilt limit and parked the robot on the
        # gallop at <= 5.5 m/s for 3 s. guard_sprint_w < 99: the sprint limits apply whenever sprint_w > guard_sprint_w (not
        # only at v >= 7.5); guard_persist > 1: the limit must be exceeded on that many consecutive ticks; guard_release_tilt >= 0:
        # a running guard ends as soon as tilt, rate and innovation are back inside the limits and tilt < guard_release_tilt.
        self.g_sw, self.g_persist, self.g_rel = float(guard_sprint_w), int(guard_persist), float(guard_release_tilt)
        self.register_buffer("gcnt", torch.zeros(1))
        self.register_buffer("st", torch.zeros(9))
        self.register_buffer("need", torch.ones(1))   # set by the parent router: 0 = output unused this step
        # the sprint-confidence score is only compared with threshold and recovery_confidence_threshold; with both < 0
        # every comparison has a fixed outcome, so the classifiers are not run
        self.conf_used = self.threshold >= 0.0 or self.recovery_confidence_threshold >= 0.0

    @torch.jit.export
    def reset(self):
        self.baseline.reset(); self.robust.reset(); self.sprint.reset(); self.recovery.reset()
        self.st.zero_(); self.gcnt.zero_()

    def forward(self, obs):
        backfill = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            if backfill:
                block = obs[:, offset:offset + 6 * width].reshape(6, width)
                backfill = torch.equal(block, block[-1:].expand_as(block))
            offset += 6 * width
        if backfill:
            self.reset()
        confidence = 1.0
        if self.conf_used:
            c = torch.ones(1)
            for classifier in self.classifiers:
                c = torch.minimum(c, classifier(obs).reshape(-1))
            confidence = float(c.item())
        gc = torch.ones(1)
        for grip_classifier in self.grip_classifiers:
            gc = torch.minimum(gc, grip_classifier(obs).reshape(-1))
        # observation features in Python floats (batch is 1): one tolist, then scalar maths
        xl = torch.jit.annotate(List[float], obs[0].tolist())
        innovation = 0.0
        for fr in range(5):
            o1 = 36 + 3 * fr
            o2 = 18 + 3 * fr
            gx, gy, gz = xl[o1], xl[o1 + 1], xl[o1 + 2]
            wx, wy, wz = xl[o2] / .25, xl[o2 + 1] / .25, xl[o2 + 2] / .25
            px = gx + .02 * (gy * wz - gz * wy)
            py = gy + .02 * (gz * wx - gx * wz)
            pz = gz + .02 * (gx * wy - gy * wx)
            dx, dy, dz = px - xl[o1 + 3], py - xl[o1 + 4], pz - xl[o1 + 5]
            innovation = max(innovation, math.sqrt(dx * dx + dy * dy + dz * dz))
        tilt = math.sqrt(xl[51] * xl[51] + xl[52] * xl[52])
        rate = math.sqrt((xl[33] / .25) * (xl[33] / .25) + (xl[34] / .25) * (xl[34] / .25))
        pose_max = max(abs(xl[357]), abs(xl[358]), abs(xl[359]))
        v = xl[15]
        grip_conf = float(gc.item())
        need = float(self.need.item()) >= 0.5
        st = torch.jit.annotate(List[float], self.st.tolist())
        age = st[0] + 1.
        traction = st[5] * .96 + .04 * grip_conf
        sprint_score = st[6] * .96 + .04 * confidence
        conf_ticks = st[1] + 1. if sprint_score > self.threshold else 0.
        active_sprint = (st[2] > .5 and sprint_score > self.threshold and v >= 7.5) or st[2] > self.g_sw
        tilt_limit = self.sprint_guard_tilt if active_sprint else .3
        rate_limit = self.sprint_guard_rate if active_sprint else 8.
        innovation_limit = self.sprint_guard_innovation if active_sprint else .085
        unsafe = innovation > innovation_limit or tilt > tilt_limit or rate > rate_limit
        noisy = 150. if innovation > .10 else max(st[4] - 1., 0.)
        if self.g_persist > 1:
            gpc = float(self.gcnt.item()) + 1. if unsafe else 0.
            self.gcnt.fill_(gpc)
            unsafe = gpc >= float(self.g_persist)
        guard = 150. if unsafe else max(st[3] - 1., 0.)
        if self.g_rel >= 0. and guard > 0. and not unsafe and tilt < self.g_rel:
            guard = 0.
        rejected = age > float(self.warmup_ticks) and sprint_score < self.recovery_confidence_threshold and v > self.recovery_min_speed
        rec_score = st[7] + 1. if rejected else 0.
        rec_hold = 150. if rec_score >= 10. else max(st[8] - 1., 0.)
        eligible = age > float(self.warmup_ticks) and conf_ticks >= 25. and guard == 0. and rec_hold == 0.
        sprint_w = min(st[2] + self.sprint_rise, 1.) if eligible else max(st[2] - .2, 0.)
        self.st.copy_(torch.tensor([age, conf_ticks, sprint_w, guard, noisy, traction, sprint_score, rec_score, rec_hold]))
        guarded = guard > 0.
        recovery_baseline = guarded and v > 7.
        # forward-command caps of the three paths (each is a min over the same command, so one clamp per path)
        base_cap = min(7., self.recovery_forward_cap if recovery_baseline else 7., 5.5 if noisy > 0. else 7.)
        base_obs = obs.clone(); base_obs[:, :18:3].clamp_(max=base_cap)
        grip_ceiling = 8. if traction > .6 else self.low_grip_cap
        ceiling = min(grip_ceiling, self.recovery_forward_cap if guarded else 8.)
        robust_obs = obs.clone(); robust_obs[:, :18:3].clamp_(max=ceiling)
        tf = min(max((v - self.terrain_low) / (self.terrain_high - self.terrain_low), 0.), 1.)
        tf = tf * tf * (3. - 2. * tf)
        ff = min(max((v - 7.) / .5, 0.), 1.)
        ff = ff * ff * (3. - 2. * ff) * sprint_w
        pose_fraction = min(max(1. - pose_max / .03, 0.), 1.)
        w = tf * pose_fraction
        if recovery_baseline:
            w = 0.
        if noisy > 0.:
            w = 0.
        sprint_only = 1. if (v >= self.sprint_from and pose_fraction >= 1.) else 0.
        # robust / sprint outputs are only read where their weight is nonzero; otherwise only their filters tick
        zero_action = obs[:, :16] * 0.
        use_fast = need and w > 0.
        if use_fast or sprint_only > 0.:
            robust = self.robust(robust_obs)
        else:
            self.robust.tick(robust_obs)
            robust = zero_action
        if (use_fast and ff > 0.) or sprint_only > 0.:
            sprint = self.sprint(obs)
        else:
            self.sprint.tick(obs)
            sprint = zero_action
        fast = (1. - ff) * robust + ff * sprint
        if need and w < 1.0:
            base = self.baseline(base_obs)
        else:
            self.baseline.tick(base_obs); base = zero_action
        result = (1. - w) * base + w * fast
        recovery_selected = guarded or rec_hold > 0.
        recovery_weight = 1. if (recovery_selected and v > self.recovery_min_speed) else 0.
        recovery_weight = recovery_weight * pose_fraction
        if noisy > 0.:
            recovery_weight = 0.
        recovery_obs = obs.clone()
        recovery_obs[:, :18:3].clamp_(max=self.recovery_forward_cap)
        if need and recovery_weight > 0.:
            recovery_action = self.recovery(recovery_obs)
            result = (1. - recovery_weight) * result + recovery_weight * recovery_action
        else:
            self.recovery.tick(recovery_obs)
        if sprint_only > 0.:
            result = (1. - sprint_only) * result + sprint_only * sprint
        return result


class FastMixerRetry(nn.Module):
    """FastMixer with a warm-up: when the command rises past recovery_min_speed, the recovery trigger is held off for
    warmup ticks; after retry_s calmly locked in recovery, the sprint is retried."""

    def __init__(self, m: FastMixer, warmup: int = 75, retry_s: float = 1.5):
        super().__init__()
        self.m = m
        self.vmin = float(m.recovery_min_speed)
        self.win = float(warmup)
        self.retry = int(round(retry_s / DT))
        for b in ("prev_cmd", "supp", "calm_lock", "retries"):
            self.register_buffer(b, torch.zeros(1))
        self.register_buffer("need", torch.ones(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        self.m.need.copy_(self.need)
        c = float(obs[0, 15].item())
        if c > self.vmin and float(self.prev_cmd.item()) <= self.vmin:
            self.supp.fill_(self.win)
        self.prev_cmd.fill_(c)
        locked = float(self.m.st[8].item()) > 0.0
        quiet = float(self.m.st[3].item()) == 0.0
        if locked and quiet and c > self.vmin:
            self.calm_lock.add_(1.0)
        else:
            self.calm_lock.zero_()
        if self.retry > 0 and float(self.calm_lock.item()) >= float(self.retry):
            self.m.st[8] = 0.0
            self.supp.fill_(self.win)
            self.calm_lock.zero_()
            self.retries.add_(1.0)
        if float(self.supp.item()) > 0.0:
            self.m.st[7] = 0.0
            self.supp.sub_(1.0)
        return self.m(obs)

    @torch.jit.export
    def reset(self):
        self.m.reset()
        self.prev_cmd.zero_(); self.supp.zero_(); self.calm_lock.zero_(); self.retries.zero_()


class SlowOrFast(nn.Module):
    """Hard switch on a speed memory: FastMixer at >= sw_hi, slow nets at <= sw_lo, 0.2 s crossfade.
    Memory = max(command, decaying memory), held up by the wheel speed. Reverse below rev_min and any pose command
    force FastMixer (the slow nets never trained on them)."""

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
        self.register_buffer("need", torch.ones(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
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
        need = float(self.need.item()) >= 0.5
        wf = float(w.item())
        self.slow.need.fill_(1.0 if need and wf < 1.0 else 0.0)   # both branches run; each only ticks the filters of
        self.fast.need.fill_(1.0 if need and wf > 0.0 else 0.0)   # nets whose output is unused
        a_s = self.slow(obs)
        a_f = self.fast(obs)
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
        self.register_buffer("need", torch.ones(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        self.m.need.copy_(self.need)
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
        self.register_buffer("need", torch.ones(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        self.inner.need.copy_(self.need)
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
                 decel: float = 3.0, decel_hi: float = -1.0, decel_split: float = 99.0, fade_s: float = 0.2, turn_wz: float = 99.0, turn_vx: float = 1.0,
                 turn_ki: float = 0.0, turn_max: float = 1.0, turn_hold_s: float = 0.0,
                 slope_on_deg: float = 99.0, slope_off_deg: float = 8.0, slope_on_s: float = 0.5, slope_off_s: float = 1.0,
                 slope_vmin: float = 0.3, slope_tau_s: float = 0.5, level_lo_deg: float = 99.0, level_hi_deg: float = 99.5,
                 slope_cmd_min: float = 0.0, level_vmax: float = 99.0, riser_cm: float = 99.0, riser_hold_s: float = 2.0,
                 riser_mem_s: float = 0.0, slope_wheel_min: float = 0.0, level_in_slope: bool = False,
                 slope_cmd_max: float = 99.0,
                 shove_turn_release: bool = False, sh_lo: float = 1.0, sh_hi: float = 1.8, sh_rk: float = 0.7,
                 sh_hold_s: float = 1.0, sh_release_max_s: float = 2.0, sh_rev_ignore_s: float = 0.0,
                 load_gate: bool = False, load_decel: float = 2.0, load_outer: bool = False, load_settle: int = 0, load_thr_add: float = 0.0,
                 load_wheel_margin: float = -1.0, load_outer_below: float = 99.0, load_spec: str = "",
                 load_spec2: str = "", load_min_cmd2: float = 5.0, mid_brake: bool = False,
                 handup_lag: float = 99.0, handup_s: float = 1.5, handup_vmin: float = 3.5, handup_flag: bool = True,
                 handup_stage1_s: float = 0.0, handup_direct_lo: float = 99.0, handup_direct_hi: float = 99.0,
                 dn_vmax: float = 99.0, mb_outer_below: float = -1.0, decel_lo: float = -1.0, mb_gate: float = -1.0,
                 gal_keep_s: float = 0.0, gal_lag: float = 1.0, gal_try_s: float = 3.0, gal_margin: float = 0.3):
        super().__init__()
        assert lo_dn < lo_up < hi_dn < hi_up
        # gal_keep (6 Dec, user: "handover to the outer net after some time if it is not able to manage velocity in the
        #   gallop part of the net under payloads"): above hi_up the middle (gallop-band) net keeps driving for gal_keep_s.
        #   Speed = stance-leg odometry (two lowest wheels by leg kinematics: r (wheel + thigh + calf rate) minus the wheel
        #   centre's sagittal velocity in the body), low-passed over 0.5 s; it reads ~0.6-1.1 m/s low at 12 kg, so it is
        #   used as a relative signal. After gal_keep_s, if it is >= command - gal_lag the middle net stays (latched); else
        #   the outer path is tried for gal_try_s and, if its odometry speed is below the middle net's by more than
        #   gal_margin, control goes back to the middle net (latched), otherwise the outer path stays (latched). Re-armed when
        #   the command moves by > 0.5 m/s, falls below hi_dn, a pose command, or reset. gal_keep_s 0: off.
        self.gk_on = gal_keep_s > 0.0
        self.gk_n, self.gk_tn = int(round(gal_keep_s / DT)), int(round(gal_try_s / DT))
        self.gk_lag, self.gk_mg = float(gal_lag), float(gal_margin)
        for b_ in ("gk", "gkcnt", "gkv", "gkva", "gkc"):
            self.register_buffer(b_, torch.zeros(1))
        # mb_outer_below (6 Dec, braking nose dive): during a brake (band speed above a forward command >= 0, no steep climb)
        #   the outer policy also sees the band speed as its forward command while the band speed is below this (99: at
        #   every speed), as mid_brake does for the gallop slot. Before, the outer path saw its own 6 m/s^2 ramp (sprint
        #   nets) and, after the hand-down below lo_dn, a raw 0 that the slow nets stop on hard from ~4 m/s. -1: off.
        self.mbo = float(mb_outer_below)
        # decel_lo >= 0: below lo_dn the band speed falls at decel_lo instead of decel (the slow nets' stop ramp). -1: off.
        self.dv_lo = float(decel_lo) * DT if decel_lo >= 0.0 else -1.0
        # mb_gate >= 0: mb_outer_below and decel_lo act only in a brake that started at a band speed >= mb_gate (latched at
        #   the brake's first step, cleared when the band speed meets the command), so low-speed stops are unchanged. -1: always.
        self.mb_gate = float(mb_gate)
        self.register_buffer("mbl", torch.zeros(1))   # 0 not braking, 1 gated brake (ramps act), 2 brake below the gate
        # dn_vmax (6 Dec, braking nose dive): the gallop slot gives back to the outer (slow) branch below lo_dn only once the
        #   wheel-speed estimate (wheel joint velocities x 0.086 m, low-passed over 0.5 s) is also below dn_vmax; before, a full
        #   brake from 8.5 handed the robot to the slow net at ~4.5 m/s (band speed falls faster than the robot). 99: off.
        self.dn_vmax = float(dn_vmax)
        self.dn_a = DT / 0.5
        self.register_buffer("dnv", torch.zeros(1))
        # mid_brake (5 Dec, trot in the gallop slot): during a brake (band speed above the command) the gallop slot sees the
        #   band speed as its forward command (falling at decel / decel_hi) instead of the raw command. The version 6 gallop nets
        #   brake gently by themselves on a raw 0; the trot net stops hard. Off: unchanged.
        self.mb_on = bool(mid_brake)
        # handup (5 Dec, user: "use it to send control to a higher net if it doesnt reach commanded vel"): while the gallop
        #   slot drives (sel 1) at a forward command >= handup_vmin, if the wheel-speed estimate (newest wheel joint
        #   velocities x 0.086 m, low-passed over 0.5 s) stays more than handup_lag below the command for handup_s, or the
        #   load flag is set (handup_flag), control is handed to the outer policy (its fast path) with the usual crossfade.
        #   Latched until the command moves by > 0.5 m/s, falls below handup_vmin, reverses, a pose command, or reset.
        #   handup_lag 99: off.
        self.hu_on = handup_lag < 90.0
        self.hu_lag, self.hu_n, self.hu_vmin, self.hu_flag = float(handup_lag), int(round(handup_s / DT)), float(handup_vmin), bool(handup_flag)
        self.hu_a = DT / 0.5
        # staged (handup_stage1_s > 0, the gallop slot is a CmdSplit): stage 1 = the CmdSplit's hi net (gallop-trot) drives
        #   for handup_stage1_s, then stage 2 = the outer fast path (gallop sprint) if still short of the command; reaching it
        #   on stage 1 keeps stage 1. Commands in [handup_direct_lo, handup_direct_hi) go to stage 2 after stage1_s on the hi
        #   net without the shortfall test (6-6.5: the gallop-trot net drives first, then the sprint path).
        self.hu_s1 = int(round(handup_stage1_s / DT)); self.hu_dlo, self.hu_dhi = float(handup_direct_lo), float(handup_direct_hi)
        self.register_buffer("hus1", torch.zeros(1))
        for b_ in ("hu", "hucnt", "huv", "huc"):
            self.register_buffer(b_, torch.zeros(1))
        # shove_turn_release (version 6): the slow net's own shove detector (SlowNet: dist = max(|wz - wz_cmd|, sh_rk |wx|), latched
        #   once dist reaches the middle of [sh_lo, sh_hi], cleared after sh_hold_s with dist <= sh_lo) is copied here; while it
        #   is latched the turn-in-place latch is released and cannot re-arm (tcnt held at 0), so a shoved in-place turn goes
        #   to the slow nets and their shove net; after the detector clears, the turn needs turn_hold_s of calm to re-latch.
        self.tr_on = bool(shove_turn_release)
        self.sh_lo, self.sh_mid, self.sh_rk = float(sh_lo), 0.5 * (float(sh_lo) + float(sh_hi)), float(sh_rk)
        self.sh_hold = int(round(float(sh_hold_s) / DT))
        # at most sh_release_max_s of release after the last reading at or above the latch level: the slow nets barely turn in place, so with a turn command near 1 rad/s
        # |wz - wz_cmd| stays about 1.0 and sensor noise keeps refilling the latch's calm counter (synthetic: never re-armed);
        # after the cap the turn may re-arm (turn_hold_s) even with the latch still set; the cap resets once the latch clears
        self.sh_rmax = int(round(float(sh_release_max_s) / DT))
        # sh_rev_ignore_s > 0: for this long after the turn command changes sign (|wz_cmd| >= turn_wz / 2 on both sides) the
        #   detector's yaw term is ignored (roll-rate term only): on a clean in-place reversal the gyro lags the command and
        #   |wz - wz_cmd| reaches about 2 |wz_cmd| (> latch level at |wz_cmd| >= 0.8). 0: off
        self.sh_rev = int(round(float(sh_rev_ignore_s) / DT))
        self.register_buffer("shsg", torch.zeros(1))
        self.register_buffer("shrc", torch.zeros(1))
        for b in ("shl", "shc", "shr"):
            self.register_buffer(b, torch.zeros(1))
        # Ground slope phi (nose-up > 0) = body pitch (newest gravity frame) + the ground's pitch in the body frame, from the
        # four wheel centres (sagittal leg kinematics on the newest joint angles: thigh 0.25 m, calf-to-wheel 0.2209 m, hips at
        # x = +-0.2235 m), low-passed over slope_tau_s. The nets learned on flat ground to keep gravity straight down, so on a
        # slope they hold the body level with the world and the nose drops toward the plane.
        # level (uphill only): the gravity frames both children see are rotated by phi about the body y axis (weight ramping
        #   from level_lo_deg to level_hi_deg of phi), so the nets hold the body parallel to the ground. 99: off. Downhill
        #   (1 Dec ramp tests) levelling made the nets stop braking against gravity: falls at 3 m/s on 20 and 25 deg.
        # steep climb: phi above slope_on_deg for slope_on_s under a forward command >= slope_vmin -> the gallop drives below
        #   lo_up too; released after slope_off_s below slope_off_deg (or at a command below slope_vmin, reverse or a pose
        #   command). slope_on_deg 99: off.
        self.lv_lo, self.lv_hi = math.radians(level_lo_deg), math.radians(level_hi_deg)
        # slope_cmd_max: while the steep climb is on, a forward command above this is handed to the gallop capped at it
        # (the outer sprint nets above hi_up were never trained on ramps); 99 = off
        self.sl_cmax = float(slope_cmd_max)
        self.sl_cmin = slope_cmd_min   # steep climb: the gallop's forward command is raised to at least this
        # levelling only at band speeds below level_vmax (faded out over 0.5 m/s): with the real attitude filter the gravity
        # leans nose-up while the gallop accelerates, and on flat ground the estimate then passed level_lo_deg (gate, 4-7 m/s)
        self.lv_vmax = level_vmax
        # stairs guard (riser_cm, 99 = off): a riser event is any leg's wheel height in the body frame (leg kinematics, mean of
        #   the 4 legs removed) changing by more than riser_cm over 0.1 s (oldest vs newest joint frame). Rolling up a smooth
        #   ramp gives none (realistic 15-20 deg ramps: at most 1.3 cm), 10 cm stairs give one per riser. For riser_hold_s after
        #   an event the steep climb may not start; once it is on it stays on (its gallop's own steps would read as risers).
        self.riser = riser_cm / 100.0
        self.riser_on = riser_cm < 90.0
        self.riser_n = int(round(riser_hold_s / DT))
        # rolling guard (slope_wheel_min > 0): within riser_mem_s of the last riser event the steep climb starts only while
        #   the wheels turn forward (mean wheel joint velocity observation over the 6-frame history >= slope_wheel_min, about
        #   0.9 per m/s). Stuck nose-up against a step the wheels stand still, so the riser hold running out cannot start a
        #   gallop into the step; on a smooth ramp (no riser events) a stalled climb may still start it.
        self.sl_wmin = slope_wheel_min
        self.riser_mem = int(round(riser_mem_s / DT))
        # level_in_slope: the body is held parallel to the ramp only while the steep climb is on, so the attitude filter's
        #   short nose-up lean when the gallop accelerates on flat ground never levels (flat ground as without the block)
        self.lv_slope = bool(level_in_slope)
        for b in ("shold", "rmem"):
            self.register_buffer(b, torch.zeros(1))
        self.need_phi = slope_on_deg < 90.0 or level_lo_deg < 90.0
        self.sl_on = math.sin(math.radians(slope_on_deg)) if slope_on_deg < 90.0 else 2.0
        self.sl_off = math.sin(math.radians(slope_off_deg))
        self.sl_non, self.sl_noff = int(round(slope_on_s / DT)), int(round(slope_off_s / DT))
        self.sl_vmin, self.sl_a = slope_vmin, DT / max(slope_tau_s, DT)
        for b in ("slope", "scnt", "spf"):
            self.register_buffer(b, torch.zeros(1))
        self.register_buffer("q0", torch.tensor([0.0, 0.65, -1.44, 0.0] * 2 + [0.0, 0.87, -1.37528, 0.0] * 2))
        self.register_buffer("hx", torch.tensor([0.2235, 0.2235, -0.2235, -0.2235]))
        self.q0l = [0.0, 0.65, -1.44, 0.0] * 2 + [0.0, 0.87, -1.37528, 0.0] * 2   # q0 / hx as Python floats (no tensor ops)
        self.hxl = [0.2235, 0.2235, -0.2235, -0.2235]
        # turn in place: |yaw cmd| >= turn_wz at |vx cmd| < turn_vx -> gallop, whose yaw command is raised by an integral of the
        # gyro's yaw-rate error (gain turn_ki, command capped at +-turn_max); released below turn_wz/2 or at |vx| >= turn_vx + 0.5
        self.turn_wz, self.turn_vx, self.turn_ki, self.turn_max = turn_wz, turn_vx, turn_ki, turn_max
        self.register_buffer("turn", torch.zeros(1))
        self.register_buffer("ti", torch.zeros(1))
        self.turn_hold = int(round(turn_hold_s / 0.02))   # the turn condition must hold this long before the gallop takes over
        self.register_buffer("tcnt", torch.zeros(1))
        self.outer, self.mid = outer, mid
        self.cmd, self.pose0 = CMD, POSE
        self.lo_up, self.lo_dn, self.hi_up, self.hi_dn = lo_up, lo_dn, hi_up, hi_dn
        self.dv = decel * DT
        # decel_hi >= 0: above band speed decel_split the band speed falls at decel_hi instead (version 6: a brake from sprint
        # speed with a top-heavy payload tipped nose-down far more often at 3 m/s^2; below the split decel keeps its faster hand-back)
        self.dv_hi = (decel_hi if decel_hi >= 0.0 else decel) * DT
        self.dv_split = float(decel_split)
        self.fade = DT / max(fade_s, DT)
        for b in ("s", "sel", "w", "started"):
            self.register_buffer(b, torch.zeros(1))
        self.register_buffer("shist", torch.zeros(6))   # band-speed history (six command frames) for the gentle brake
        # load_gate (version 6): heavy-load detector (observation only; fitted on the shipped v6: 10 kg flagged in 120/160 held-out
        #   runs, unloaded 0/152 incl. shoves, low grip, weak motors, holes, steps and brakes). Over the last 100 steps at a constant
        #   forward command >= 4 m/s: thigh-velocity sign share, calf mean and extension share, wheel-speed ripple, thigh and calf
        #   speed RMS, gravity x, pitch-rate RMS; each z-scored against the unloaded per-command baseline, weighted and summed;
        #   flagged above the threshold and latched until reset. While flagged, the band speed falls at load_decel and the gallop
        #   slot sees it (mid_band_cmd); unflagged, nothing changes.
        self.lg_on = bool(load_gate)
        self.dv_load = float(load_decel) * DT
        self.lg_outer_below = float(load_outer_below)   # outer ramp only while the band speed is below this (slow side)
        self.lg_outer = bool(load_outer)   # flagged: the outer policy also brakes along the band ramp (no hard stop after hand-back)
        self.lg_cmd = [4.0, 5.0, 6.0, 7.0, 8.5]
        self.lg_base = [[0.630632, 0.568667, 0.526347, 0.510194, 0.522326], [-0.165379, -0.040502, 0.013707, 0.037467, 0.035276], [0.357868, 0.40575, 0.564021, 0.593153, 0.52134], [2.764854, 3.088416, 2.721806, 2.922095, 3.162333], [3.722797, 4.950511, 5.637094, 5.695381, 7.584181], [3.271682, 4.252749, 4.581227, 4.855415, 6.22764], [0.052774, 0.044964, 0.039729, 0.038841, -0.009146], [1.552179, 1.13619, 0.949014, 0.81946, 2.144071]]
        self.lg_sd = [[0.029923, 0.025415, 0.017221, 0.015646, 0.029441], [0.021078, 0.028041, 0.027082, 0.034827, 0.020666], [0.049169, 0.060174, 0.03223, 0.03997, 0.040042], [0.323234, 0.524727, 0.882995, 0.960501, 0.709574], [1.125075, 0.96761, 1.19014, 1.390596, 0.949162], [0.782042, 0.588383, 0.652902, 0.857089, 0.754721], [0.0086, 0.013779, 0.008906, 0.007586, 0.008663], [0.471289, 0.128595, 0.091056, 0.154249, 0.580936]]
        self.lg_w = [1.005346, -0.764214, -0.66963, 0.180134, 2.825029, -1.525278, -0.42258, -1.441256]
        self.lg_bias = -3.269134
        self.lg_wm = float(load_wheel_margin)   # >= 0: a flagged brake's ramp starts at wheel speed + this (if lower)
        self.lg_settle = int(load_settle)   # v1.1: steps after a command change before rows enter the window
        self.lg_thr = float(load_thr_add) + 5.4069
        # load_spec: a detector JSON (v2, fitted on the build's own inputs) replacing the v1 constants above: window_steps,
        #   cmd_table, base / sd / weights per feature, bias, threshold (+ load_thr_add)
        self.lg_win = 100
        if load_spec:
            import json as _json
            sp = _json.load(open(load_spec))
            order = ["thigh_pos_share", "calf_mean", "calf_ext_share", "wheel_ripple", "thigh_rms", "calf_rms", "grav_x", "gyro_y_rms"]
            self.lg_win = int(sp["window_steps"])
            self.lg_cmd = [float(v) for v in sp["cmd_table"]]
            self.lg_base = [[float(v) for v in sp["base"][k]] for k in order]
            self.lg_sd = [[float(v) for v in sp["sd"][k]] for k in order]
            self.lg_w = [float(sp["weights"][k]) for k in order]
            self.lg_bias = float(sp["bias"])
            self.lg_thr = float(load_thr_add) + float(sp["threshold"])
        self.register_buffer("lgbuf", torch.zeros(self.lg_win, 11, dtype=torch.float64))
        # load_spec2: a second detector (e.g. v2's 1.5 s window) run in parallel from load_min_cmd2 up; either flag latches
        self.lg2_on = bool(load_spec2)
        self.lg2_win = 1
        self.lg2_minc = float(load_min_cmd2)
        self.lg2_cmd = [4.0, 5.0]
        self.lg2_base = [[0.0, 0.0]]
        self.lg2_sd = [[1.0, 1.0]]
        self.lg2_w = [0.0]
        self.lg2_bias = 0.0
        self.lg2_thr = 1e9
        if load_spec2:
            import json as _json
            sp2 = _json.load(open(load_spec2))
            order2 = ["thigh_pos_share", "calf_mean", "calf_ext_share", "wheel_ripple", "thigh_rms", "calf_rms", "grav_x", "gyro_y_rms"]
            self.lg2_win = int(sp2["window_steps"])
            self.lg2_cmd = [float(v) for v in sp2["cmd_table"]]
            self.lg2_base = [[float(v) for v in sp2["base"][k]] for k in order2]
            self.lg2_sd = [[float(v) for v in sp2["sd"][k]] for k in order2]
            self.lg2_w = [float(sp2["weights"][k]) for k in order2]
            self.lg2_bias = float(sp2["bias"])
            self.lg2_thr = float(sp2["threshold"])
        self.register_buffer("lg2buf", torch.zeros(self.lg2_win, 11, dtype=torch.float64))
        for b2 in ("lg2n", "lg2i", "lg2c"):
            self.register_buffer(b2, torch.zeros(1))
        for b in ("lgn", "lgi", "lgflag", "lgc", "lgs", "lgb"):
            self.register_buffer(b, torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        xl = torch.jit.annotate(List[float], obs[0].tolist())
        st = torch.jit.annotate(List[float], torch.cat([self.started, self.turn, self.ti, self.s, self.spf, self.shold,
                                                         self.rmem, self.slope, self.scnt]).tolist())
        c = xl[self.cmd]
        first = _const_frames(xl, 54, 6, 16) or st[0] == 0.0
        wzc = xl[self.cmd + 2]
        mid_obs = obs
        tmod = False
        if st[1] > 0.0 and self.turn_ki > 0.0 and not first:
            tmod = True
            lim = self.turn_max / self.turn_ki
            ti = min(max(st[2] + 0.02 * (wzc - xl[35] / 0.25), -lim), lim)   # DT, newest gyro z (ANG + 2), ANG_SCALE
            self.ti.fill_(ti)
            mid_obs = obs.clone()
            mid_obs[0, 2:18:3] = (obs[0, 2:18:3] + self.turn_ki * ti).clamp(-self.turn_max, self.turn_max)
        else:
            self.ti.fill_(0.0)
        if self.lg_on:
            self.load_update(xl, c, first)
        dvs = self.dv_hi if st[3] > self.dv_split else self.dv
        mb_act = self.mb_gate < 0.0 or float(self.mbl.item()) == 1.0
        if self.dv_lo >= 0.0 and st[3] < self.lo_dn and mb_act:
            dvs = self.dv_lo
        if self.lg_on and float(self.lgflag.item()) > 0.0:
            dvs = self.dv_load
        s = c if first else max(c, st[3] - dvs)
        if self.lg_on and self.lg_wm >= 0.0 and float(self.lgflag.item()) > 0.0 and not first:
            if s > c + 1e-6:
                if float(self.lgb.item()) == 0.0:          # brake starts: ramp from the rolling speed, not the command
                    vw = (xl[233] + xl[237] + xl[241] + xl[245]) / 4.0 / 0.05 * 0.086
                    s = max(c, min(s, vw + self.lg_wm))
                    self.lgb.fill_(1.0)
            else:
                self.lgb.fill_(0.0)
        if self.mb_gate >= 0.0:
            if first or not (s > c + 1e-6):
                self.mbl.fill_(0.0)
            elif float(self.mbl.item()) == 0.0:
                self.mbl.fill_(1.0 if st[3] >= self.mb_gate else 2.0)
            mb_act = float(self.mbl.item()) == 1.0
        self.s.fill_(s)
        if self.lg_on or self.mb_on or self.mbo > 0.0:
            if first:
                self.shist.copy_(obs[0, 0:18:3])
            else:
                self.shist.copy_(torch.cat([self.shist[1:], torch.full_like(self.shist[:1], s)]))
        self.started.fill_(1.0)
        pose_on = max(abs(xl[self.pose0]), abs(xl[self.pose0 + 1]), abs(xl[self.pose0 + 2])) > 1e-3
        wz = abs(wzc)
        if first:
            self.turn.fill_(0.0); self.tcnt.fill_(0.0)
        phi = 0.0
        shold = st[5]
        rmem = st[6]
        if self.need_phi:
            sx = 0.0
            sz = 0.0
            zn = [0.0, 0.0, 0.0, 0.0]
            for l in range(4):
                t1 = self.q0l[4 * l + 1] + xl[134 + 4 * l + 1]
                t12 = t1 + self.q0l[4 * l + 2] + xl[134 + 4 * l + 2]
                sg = 1.0 if l < 2 else -1.0
                zl = -0.25 * math.cos(t1) - 0.22088 * math.cos(t12)
                zn[l] = zl
                sx += sg * (self.hxl[l] - 0.25 * math.sin(t1) - 0.22088 * math.sin(t12))
                sz += sg * zl
            rel = math.atan2(sz * 0.5, sx * 0.5)
            body = math.asin(max(-1.0, min(1.0, -xl[51])))   # newest gravity x = -sin(nose-up pitch)
            raw = body + rel
            phi = raw if first else st[4] + self.sl_a * (raw - st[4])
            self.spf.fill_(phi)
            if self.riser_on:
                zo = [0.0, 0.0, 0.0, 0.0]                         # oldest joint frame, 0.1 s before the newest
                for l in range(4):
                    t1 = self.q0l[4 * l + 1] + xl[54 + 4 * l + 1]
                    zo[l] = -0.25 * math.cos(t1) - 0.22088 * math.cos(t1 + self.q0l[4 * l + 2] + xl[54 + 4 * l + 2])
                mn = (zn[0] + zn[1] + zn[2] + zn[3]) * 0.25
                mo = (zo[0] + zo[1] + zo[2] + zo[3]) * 0.25
                dz = 0.0
                for l in range(4):
                    dz = max(dz, abs((zn[l] - mn) - (zo[l] - mo)))
                if first:
                    shold = 0.0
                    rmem = 0.0
                elif dz > self.riser:
                    shold = float(self.riser_n)
                    rmem = float(self.riser_mem)
                else:
                    shold = max(0.0, shold - 1.0)
                    rmem = max(0.0, rmem - 1.0)
                self.shold.fill_(shold)
                self.rmem.fill_(rmem)
        smooth = (not self.riser_on) or shold == 0.0
        slope = st[7]
        if self.sl_on <= 1.0:
            pf = math.sin(phi)
            scnt = st[8]
            if first or pose_on or c < self.sl_vmin:
                slope = 0.0
                scnt = 0.0
            elif slope == 0.0:
                rolling = self.sl_wmin <= 0.0 or (self.riser_mem > 0 and rmem == 0.0)
                if not rolling:
                    wsum = 0.0
                    for k in range(24):
                        wsum += xl[153 + 4 * k]
                    rolling = wsum / 24.0 >= self.sl_wmin
                scnt = scnt + 1.0 if (pf > self.sl_on and smooth and rolling) else 0.0
                if scnt >= float(self.sl_non):
                    slope = 1.0
                    scnt = 0.0
            else:
                scnt = scnt + 1.0 if pf < self.sl_off else 0.0
                if scnt >= float(self.sl_noff):
                    slope = 0.0
                    scnt = 0.0
            self.slope.fill_(slope)
            self.scnt.fill_(scnt)
        capm = self.sl_cmax < 90.0 and slope > 0.0 and s > self.sl_cmax and not pose_on
        if capm:
            s = self.sl_cmax                              # local only: self.s keeps the commanded decel state
        shv = False
        if self.tr_on:   # copy of SlowNet's shove latch on the same inputs (newest gyro, newest turn command)
            wx, wzr = xl[33] / 0.25, xl[35] / 0.25   # newest gyro x / z (ANG, ANG + 2; ANG_SCALE)
            yterm = abs(wzr - wzc)
            if self.sh_rev > 0:
                if first:
                    self.shsg.fill_(0.0); self.shrc.fill_(0.0)
                sg = 0.0
                if wzc >= 0.5 * self.turn_wz:
                    sg = 1.0
                elif wzc <= -0.5 * self.turn_wz:
                    sg = -1.0
                if sg != 0.0:
                    if float(self.shsg.item()) * sg < 0.0:
                        self.shrc.fill_(float(self.sh_rev))
                    self.shsg.fill_(sg)
                if float(self.shrc.item()) > 0.0:
                    self.shrc.sub_(1.0)
                    yterm = 0.0
            dsh = max(yterm, self.sh_rk * abs(wx))
            if first:
                self.shl.fill_(0.0); self.shc.fill_(0.0); self.shr.fill_(0.0)
            if dsh >= self.sh_mid:
                self.shl.fill_(1.0)
                self.shr.fill_(0.0)                       # the release cap counts from the last strong reading
            if dsh > self.sh_lo:
                self.shc.fill_(float(self.sh_hold))
            elif float(self.shc.item()) > 0.0:
                self.shc.sub_(1.0)
            if float(self.shc.item()) <= 0.0:
                self.shl.fill_(0.0)
            shv = float(self.shl.item()) > 0.0
            if not shv:
                self.shr.fill_(0.0)
            elif float(self.shr.item()) < float(self.sh_rmax):
                self.shr.add_(1.0)
            else:
                shv = False
        if shv:
            self.tcnt.fill_(0.0)
            self.turn.fill_(0.0)
        elif wz >= self.turn_wz and abs(c) < self.turn_vx:
            self.tcnt.add_(1.0)
            if float(self.tcnt.item()) > float(self.turn_hold):
                self.turn.fill_(1.0)
        else:
            self.tcnt.fill_(0.0)
            if wz < 0.5 * self.turn_wz or abs(c) >= self.turn_vx + 0.5:
                self.turn.fill_(0.0)
        if self.dn_vmax < 90.0:
            vd = (xl[233] + xl[237] + xl[241] + xl[245]) / 4.0 / 0.05 * 0.086
            self.dnv.fill_(vd if first else float(self.dnv.item()) + self.dn_a * (vd - float(self.dnv.item())))
        if self.hu_on:
            vw = (xl[233] + xl[237] + xl[241] + xl[245]) / 4.0 / 0.05 * 0.086
            hv = vw if first else float(self.huv.item()) + self.hu_a * (vw - float(self.huv.item()))
            self.huv.fill_(hv)
            st1 = self.hu_s1 > 0
            if first or pose_on or c < self.hu_vmin or abs(c - float(self.huc.item())) > 0.5:
                self.hu.fill_(0.0); self.hucnt.fill_(0.0); self.huc.fill_(c); self.hus1.fill_(0.0)
            elif float(self.hu.item()) == 0.0 and float(self.sel.item()) > 0.0 and self.lo_up <= s < self.hi_up:
                flagged = self.hu_flag and self.lg_on and float(self.lgflag.item()) > 0.0
                direct = st1 and self.hu_dlo <= c < self.hu_dhi
                if hv < c - self.hu_lag or flagged or direct:
                    self.hucnt.add_(1.0)
                else:
                    self.hucnt.fill_(0.0)
                if flagged or direct or float(self.hucnt.item()) >= float(self.hu_n):
                    self.hu.fill_(1.0 if st1 else 2.0)
                    self.hucnt.fill_(0.0); self.hus1.fill_(0.0)
            elif float(self.hu.item()) == 1.0:
                self.hus1.add_(1.0)
                if float(self.hus1.item()) >= float(self.hu_s1):
                    if (self.hu_dlo <= c < self.hu_dhi) or hv < c - self.hu_lag:
                        self.hu.fill_(2.0)
                    else:
                        self.hus1.fill_(float(self.hu_s1))   # reached the command on stage 1: stay
            if hasattr(self.mid, "force"):
                self.mid.force.fill_(1.0 if float(self.hu.item()) == 1.0 else 0.0)
        gk_mid = False
        if self.gk_on:
            vsum = [0.0, 0.0, 0.0, 0.0]
            zs = [0.0, 0.0, 0.0, 0.0]
            for l in range(4):
                t1 = self.q0l[4 * l + 1] + xl[134 + 4 * l + 1]
                t12 = t1 + self.q0l[4 * l + 2] + xl[134 + 4 * l + 2]
                d1 = xl[230 + 4 * l + 1] / 0.05
                d2 = xl[230 + 4 * l + 2] / 0.05
                dw = xl[230 + 4 * l + 3] / 0.05
                zs[l] = -0.25 * math.cos(t1) - 0.22088 * math.cos(t12)
                vl = -(0.25 * math.cos(t1) * d1 + 0.22088 * math.cos(t12) * (d1 + d2))
                vsum[l] = 0.086 * (dw + d1 + d2) - vl
            i0 = 0
            for l in range(1, 4):
                if zs[l] < zs[i0]:
                    i0 = l
            i1 = 1 if i0 == 0 else 0
            for l in range(4):
                if l != i0 and zs[l] < zs[i1]:
                    i1 = l
            vo = 0.5 * (vsum[i0] + vsum[i1])
            gv = vo if first else float(self.gkv.item()) + self.hu_a * (vo - float(self.gkv.item()))
            self.gkv.fill_(gv)
            ph = float(self.gk.item())
            if first or pose_on or c < self.hi_dn or abs(c - float(self.gkc.item())) > 0.5:
                self.gk.fill_(0.0); self.gkcnt.fill_(0.0); self.gkc.fill_(c)
                ph = 0.0
            if s >= self.hi_up and c >= self.hi_dn and not pose_on:
                if ph == 0.0:
                    self.gk.fill_(1.0); self.gkcnt.fill_(0.0); self.gkc.fill_(c)
                elif ph == 1.0:
                    self.gkcnt.add_(1.0)
                    if float(self.gkcnt.item()) >= float(self.gk_n):
                        if gv >= c - self.gk_lag:
                            self.gk.fill_(3.0)
                        else:
                            self.gkva.fill_(gv); self.gk.fill_(2.0); self.gkcnt.fill_(0.0)
                elif ph == 2.0:
                    self.gkcnt.add_(1.0)
                    if float(self.gkcnt.item()) >= float(self.gk_tn):
                        self.gk.fill_(3.0 if gv < float(self.gkva.item()) - self.gk_mg else 4.0)
            ph = float(self.gk.item())
            gk_mid = ph == 1.0 or ph == 3.0
        if pose_on or (s >= self.hi_up and not gk_mid) or (self.hu_on and float(self.hu.item()) >= 2.0 and c >= 0.0):
            self.sel.fill_(0.0)
        elif gk_mid and c >= 0.0:
            self.sel.fill_(1.0)
        elif float(self.turn.item()) > 0.0 and s < self.lo_up:
            self.sel.fill_(1.0)
        elif slope > 0.0 and s < self.lo_up:
            self.sel.fill_(1.0)
        elif c < 0.0:
            self.sel.fill_(0.0)
        elif s < self.lo_dn and float(self.dnv.item()) < self.dn_vmax:
            self.sel.fill_(0.0)
        elif self.lo_up <= s < self.hi_dn:
            self.sel.fill_(1.0)
        elif first:
            self.sel.fill_(1.0 if s >= self.lo_up and s < self.hi_up else 0.0)
        if first:
            self.w.copy_(self.sel)
        else:
            self.w.copy_((self.w + (self.sel - self.w).clamp(-self.fade, self.fade)).clamp(0.0, 1.0))
        lv_ok = (not self.lv_slope) or slope > 0.0
        if self.lv_lo < 1.5 and phi > self.lv_lo and s < self.lv_vmax + 0.5 and lv_ok:   # uphill only: downhill the nets' level posture brakes better
            k = min(1.0, (phi - self.lv_lo) / max(self.lv_hi - self.lv_lo, 1e-6))
            kv = min(1.0, max(0.0, (self.lv_vmax + 0.5 - s) / 0.5))
            f = phi * k * k * (3.0 - 2.0 * k) * kv
            cf, sf = math.cos(f), math.sin(f)
            obs = obs.clone()
            gx, gz = obs[0, 36:54:3].clone(), obs[0, 38:54:3].clone()   # frames x,y,z interleaved, oldest first
            obs[0, 36:54:3] = gx * cf - gz * sf
            obs[0, 38:54:3] = gz * cf + gx * sf
            if tmod:
                mid_obs = mid_obs.clone()
                mid_obs[0, 36:54] = obs[0, 36:54]
            else:
                mid_obs = obs
        if capm:
            mid_obs = mid_obs.clone()
            mid_obs[0, 0:18:3] = mid_obs[0, 0:18:3].clamp(max=self.sl_cmax)
        if self.sl_cmin > 0.0 and slope > 0.0 and c < self.sl_cmin:
            mid_obs = mid_obs.clone()
            mid_obs[0, 0:18:3] = mid_obs[0, 0:18:3].clamp(min=self.sl_cmin)
        wv = float(self.w.item())
        self.outer.need.fill_(1.0 if wv < 1.0 else 0.0)   # the outer tree always runs; it only ticks nets whose output is unused
        o_obs = obs
        if self.lg_outer and float(self.lgflag.item()) > 0.0 and s > c + 1e-6 and s < self.lg_outer_below and slope == 0.0 and not first:
            o_obs = obs.clone()
            o_obs[0, 0:18:3] = torch.maximum(self.shist, obs[0, 0:18:3])
        if self.mbo > 0.0 and mb_act and s > c + 1e-6 and s < self.mbo and slope == 0.0 and not first and c >= 0.0 and not pose_on:
            o_obs = o_obs.clone()                         # mb_outer_below: the outer path brakes along the band ramp
            o_obs[0, 0:18:3] = torch.maximum(self.shist, o_obs[0, 0:18:3])
        a_o = self.outer(o_obs)
        if self.lg_on and float(self.lgflag.item()) > 0.0 and s > c + 1e-6 and slope == 0.0 and not first:
            mid_obs = mid_obs.clone()                     # flagged load: the gallop slot brakes along the band ramp
            mid_obs[0, 0:18:3] = torch.maximum(self.shist, mid_obs[0, 0:18:3])
        if self.mb_on and s > c + 1e-6 and slope == 0.0 and not first and c >= 0.0:
            mid_obs = mid_obs.clone()                     # mid_brake: the gallop slot brakes along the band ramp
            mid_obs[0, 0:18:3] = torch.maximum(self.shist, mid_obs[0, 0:18:3])
        if wv <= 0.0:                                     # gallop unused: filter tick only
            self.mid.tick(mid_obs)
            return a_o
        a_m = self.mid(mid_obs)
        return (1.0 - self.w) * a_o + self.w * a_m

    def load_update(self, xl: List[float], c: float, first: bool):
        if first or c < 4.0 or abs(c - float(self.lgc.item())) > 1e-6:
            self.lgn.fill_(0.0)
            self.lgs.fill_(0.0)
        self.lgc.fill_(c)
        if c < 4.0:
            return
        if float(self.lgs.item()) < float(self.lg_settle):
            self.lgs.add_(1.0)
            return
        th = [xl[231], xl[235], xl[239], xl[243]]
        ca = [xl[136], xl[140], xl[144], xl[148]]
        cv = [xl[232], xl[236], xl[240], xl[244]]
        wv = [20.0 * xl[233], 20.0 * xl[237], 20.0 * xl[241], 20.0 * xl[245]]
        tps = 0.0
        ce = 0.0
        tsq = 0.0
        csq = 0.0
        for j in range(4):
            tps += 1.0 if th[j] > 0.0 else 0.0
            ce += 1.0 if ca[j] > 0.0 else 0.0
            tsq += (20.0 * th[j]) * (20.0 * th[j])
            csq += (20.0 * cv[j]) * (20.0 * cv[j])
        gy = 4.0 * xl[34]
        row = torch.tensor([tps / 4.0, (ca[0] + ca[1] + ca[2] + ca[3]) / 4.0, ce / 4.0, wv[0], wv[1], wv[2], wv[3],
                            tsq / 4.0, csq / 4.0, xl[51], gy * gy], dtype=torch.float64)
        if self.lg2_on:
            self.load_update2(row, c, first)
        i = int(self.lgi.item())
        self.lgbuf[i] = row
        self.lgi.fill_(float((i + 1) % self.lg_win))
        n = min(int(self.lgn.item()) + 1, self.lg_win)
        self.lgn.fill_(float(n))
        if n < self.lg_win or float(self.lgflag.item()) > 0.0:
            return
        m = self.lgbuf.mean(0)
        wstd = self.lgbuf[:, 3:7].std(0, unbiased=False).mean()
        f = [float(m[0]), float(m[1]), float(m[2]), float(wstd), math.sqrt(float(m[7])), math.sqrt(float(m[8])),
             float(m[9]), math.sqrt(float(m[10]))]
        tab = self.lg_cmd
        cc = min(max(c, tab[0]), tab[-1])
        k = 0
        while k < len(tab) - 2 and cc > tab[k + 1]:
            k += 1
        a = (cc - tab[k]) / (tab[k + 1] - tab[k])
        score = self.lg_bias
        for j in range(8):
            bj = self.lg_base[j][k] + a * (self.lg_base[j][k + 1] - self.lg_base[j][k])
            sj = self.lg_sd[j][k] + a * (self.lg_sd[j][k + 1] - self.lg_sd[j][k])
            score += self.lg_w[j] * (f[j] - bj) / max(sj, 1e-9)
        if score > self.lg_thr:
            self.lgflag.fill_(1.0)

    def load_update2(self, row: torch.Tensor, c: float, first: bool):
        if first or c < self.lg2_minc or abs(c - float(self.lg2c.item())) > 1e-6:
            self.lg2n.fill_(0.0)
        self.lg2c.fill_(c)
        if c < self.lg2_minc or float(self.lgflag.item()) > 0.0:
            return
        i = int(self.lg2i.item())
        self.lg2buf[i] = row
        self.lg2i.fill_(float((i + 1) % self.lg2_win))
        n = min(int(self.lg2n.item()) + 1, self.lg2_win)
        self.lg2n.fill_(float(n))
        if n < self.lg2_win:
            return
        m = self.lg2buf.mean(0)
        wstd = self.lg2buf[:, 3:7].std(0, unbiased=False).mean()
        f = [float(m[0]), float(m[1]), float(m[2]), float(wstd), math.sqrt(float(m[7])), math.sqrt(float(m[8])),
             float(m[9]), math.sqrt(float(m[10]))]
        tab = self.lg2_cmd
        cc = min(max(c, tab[0]), tab[-1])
        k = 0
        while k < len(tab) - 2 and cc > tab[k + 1]:
            k += 1
        a = (cc - tab[k]) / (tab[k + 1] - tab[k])
        score = self.lg2_bias
        for j in range(8):
            bj = self.lg2_base[j][k] + a * (self.lg2_base[j][k + 1] - self.lg2_base[j][k])
            sj = self.lg2_sd[j][k] + a * (self.lg2_sd[j][k + 1] - self.lg2_sd[j][k])
            score += self.lg2_w[j] * (f[j] - bj) / max(sj, 1e-9)
        if score > self.lg2_thr:
            self.lgflag.fill_(1.0)

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0); self.slope.fill_(0.0); self.scnt.fill_(0.0); self.shold.fill_(0.0); self.rmem.fill_(0.0)
        self.shl.fill_(0.0); self.shc.fill_(0.0); self.shr.fill_(0.0); self.shsg.fill_(0.0); self.shrc.fill_(0.0)
        self.lgflag.fill_(0.0); self.lgn.fill_(0.0); self.lgi.fill_(0.0); self.lgc.fill_(0.0); self.lgs.fill_(0.0); self.lgb.fill_(0.0); self.lg2n.fill_(0.0); self.lg2i.fill_(0.0); self.lg2c.fill_(0.0); self.shist.zero_()
        self.hu.zero_(); self.hucnt.zero_(); self.huv.zero_(); self.huc.zero_(); self.hus1.zero_(); self.mbl.zero_()
        self.gk.zero_(); self.gkcnt.zero_(); self.gkv.zero_(); self.gkva.zero_(); self.gkc.zero_()
        self.outer.reset(); self.mid.reset()


class CmdMap(nn.Module):
    """Forward-command map for one net (5 Dec trot band): the net sees each of its six forward-command frames through a
    piecewise-linear map xs -> ys (the command that gives the wanted speed for a net that overshoots); commands <= 0 and
    >= the last knot pass unchanged. Stateless; reset and tick pass through."""

    def __init__(self, net, xs: List[float], ys: List[float]):
        super().__init__()
        self.net = net
        self.register_buffer("xs", torch.tensor([float(v) for v in xs]))
        self.register_buffer("ys", torch.tensor([float(v) for v in ys]))

    def f(self, c: torch.Tensor) -> torch.Tensor:
        if float(c) <= 0.0 or float(c) >= float(self.xs[-1]):
            return c
        i = int(torch.searchsorted(self.xs, c.reshape(1), right=True)[0]) - 1
        i = max(0, min(i, self.xs.shape[0] - 2))
        x0, x1, y0, y1 = self.xs[i], self.xs[i + 1], self.ys[i], self.ys[i + 1]
        return y0 + (c - x0) * (y1 - y0) / (x1 - x0)

    def mapped(self, obs: torch.Tensor) -> torch.Tensor:
        o = obs.clone()
        for i in range(6):
            o[0, 3 * i] = self.f(o[0, 3 * i])
        return o

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return self.net(self.mapped(obs))

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        self.net.tick(self.mapped(obs))

    @torch.jit.export
    def reset(self):
        self.net.reset()


class HandKick(nn.Module):
    """6 Dec: hand-over kick for the trot slot. When the net's output is used again after steps where it was only ticked
    (the slow nets drove), its six forward-command frames are raised to at least `v` for `s` seconds, but only while the
    newest forward command is >= `cmin`, so a trot net that would keep rolling at a command it can meet by rolling (under
    the 33 rad/s wheel clip rolling tops out near 2.7 m/s) breaks into its trot. Stateless otherwise; tick/reset pass through."""

    def __init__(self, net, v: float = 3.2, s: float = 0.5, cmin: float = 2.6):
        super().__init__()
        self.net = net
        self.v, self.cmin = float(v), float(cmin)
        self.n = int(round(s / DT))
        self.c0 = CMD
        self.register_buffer("left", torch.zeros(1))
        self.register_buffer("idle", torch.ones(1))   # 1 = the previous step only ticked this net (or start)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        if float(self.idle.item()) > 0.5:
            self.left.fill_(float(self.n))
        self.idle.fill_(0.0)
        o = obs
        if float(self.left.item()) > 0.0:
            self.left.sub_(1.0)
            if float(obs[0, self.c0]) >= self.cmin:
                o = obs.clone()
                o[0, 0:18:3] = o[0, 0:18:3].clamp(min=self.v)
        return self.net(o)

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        self.idle.fill_(1.0)
        self.left.fill_(0.0)
        self.net.tick(obs)

    @torch.jit.export
    def reset(self):
        self.idle.fill_(1.0)
        self.left.fill_(0.0)
        self.net.reset()

    @torch.jit.export
    def reset(self):
        self.net.reset()


class CmdSplit(nn.Module):
    """Version 6: recovery (the gallop-band recovery net, nets/gallop_recovery.pt) and gallop (nets/gallop.pt) share the
    gallop slot by forward command.

    switch=False (first v6 build): smoothstep blend of the two over c_lo..c_hi on the newest forward command, so between
      them both nets run every step.
    switch=True: one net drives at a time. The gallop is selected when the command reaches c_hi, the recovery net when it falls to c_lo; in
      between the current choice is kept (hysteresis). With g_hi > 0 the gallop also drives at low band speeds: gallop below
      g_lo, recovery again from g_hi. With brake_drop > 0, a command below its six-frame maximum by more than brake_drop (a brake)
      selects the gallop for brake_hold_s after the last such step (at once with brake_instant). A change of choice cross-fades over fade_s; only then do both
      nets run. The net whose output is unused only ticks its heading filter."""

    def __init__(self, recovery, gallop, c_lo: float = 5.75, c_hi: float = 6.25, g_lo: float = 0.0, g_hi: float = 0.0,
                 brake_drop: float = 0.0, brake_hold_s: float = 1.5, switch: bool = False, fade_s: float = 0.2,
                 brake_instant: bool = False, v_min_hi: float = 0.0):
        super().__init__()
        self.recovery, self.gallop = recovery, gallop
        # v_min_hi (6 Dec, user: "the handover to the 6-6.5 net only when its velocity is above 5.5"): switch=True only; the hi
        #   net is selected at c >= c_hi only once the wheel-speed estimate (wheel joint velocities x 0.086 m, low-passed over
        #   0.5 s) is >= v_min_hi. Hand-back, brakes and SpeedBands' forced hand-up are unchanged. 0: off.
        self.vmh = float(v_min_hi)
        self.va = DT / 0.5
        self.register_buffer("vest", torch.zeros(1))
        self.c0, self.c1 = float(c_lo), float(c_hi)
        self.ci = CMD
        self.g0, self.g1 = float(g_lo), float(g_hi)
        self.bd = float(brake_drop)
        self.bh = int(round(float(brake_hold_s) / DT))
        self.sw = bool(switch)
        self.fade = DT / max(float(fade_s), DT)
        self.bi = bool(brake_instant)   # a brake jumps straight to hi, no cross-fade (a shove often acts during the brake)
        for name in ("bcnt", "sel", "w", "started"):
            self.register_buffer(name, torch.zeros(1))
        self.register_buffer("force", torch.zeros(1))   # set by SpeedBands' staged hand-up: 1 = the gallop (hi) net drives

    def braking(self, obs: torch.Tensor, c: float) -> bool:
        if self.bd <= 0.0:
            return False
        cm = float(obs[0, 0:18:3].max())
        if cm - c > self.bd:
            self.bcnt.fill_(float(self.bh))
        elif float(self.bcnt.item()) > 0.0:
            self.bcnt.sub_(1.0)
        return float(self.bcnt.item()) > 0.0

    def weight(self, obs: torch.Tensor) -> float:
        c = float(obs[0, self.ci])
        if not self.sw:
            f = min(max((c - self.c0) / max(self.c1 - self.c0, 1e-6), 0.0), 1.0)
            w = f * f * (3.0 - 2.0 * f)
            if self.g1 > 0.0:
                g = min(max((c - self.g0) / max(self.g1 - self.g0, 1e-6), 0.0), 1.0)
                w = max(w, 1.0 - g * g * (3.0 - 2.0 * g))
            if self.braking(obs, c):
                w = 1.0
            return w
        first = backfilled(obs) or float(self.started.item()) == 0.0
        self.started.fill_(1.0)
        s = float(self.sel.item())
        v_ok = True
        if self.vmh > 0.0:
            vd = float((obs[0, 233] + obs[0, 237] + obs[0, 241] + obs[0, 245]) / 4.0 / 0.05 * 0.086)
            self.vest.fill_(vd if first else float(self.vest.item()) + self.va * (vd - float(self.vest.item())))
            v_ok = float(self.vest.item()) >= self.vmh
        if (c >= self.c1 and v_ok) or (self.g1 > 0.0 and c <= self.g0):
            s = 1.0
        elif c <= self.c0 and (self.g1 <= 0.0 or c >= self.g1):
            s = 0.0
        if first:
            s = 1.0 if ((c >= 0.5 * (self.c0 + self.c1) and v_ok) or (self.g1 > 0.0 and c < 0.5 * (self.g0 + self.g1))) else 0.0
        self.sel.fill_(s)
        brk = self.braking(obs, c)
        if brk or float(self.force.item()) > 0.0:
            s = 1.0
        w = float(self.w.item())
        if first or (brk and self.bi):
            w = s
        elif s > w:
            w = min(s, w + self.fade)
        elif s < w:
            w = max(s, w - self.fade)
        self.w.fill_(w)
        return w

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        w = self.weight(obs)
        if w <= 0.0:
            self.gallop.tick(obs)
            return self.recovery(obs)
        if w >= 1.0:
            self.recovery.tick(obs)
            return self.gallop(obs)
        return (1.0 - w) * self.recovery(obs) + w * self.gallop(obs)

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        if self.sw:
            self.weight(obs)
        self.recovery.tick(obs); self.gallop.tick(obs)

    @torch.jit.export
    def reset(self):
        self.bcnt.fill_(0.0); self.sel.fill_(0.0); self.w.fill_(0.0); self.started.fill_(0.0); self.vest.fill_(0.0)
        self.recovery.reset(); self.gallop.reset()


class Unstick(nn.Module):
    """Hole escape around the whole tree.
    stuck  = forward command > 0.3 (no pose command), the body calm (|gyro| < calm_w rad/s, newest frame) and the wheel
             rim speed (mean |wheel dq| x 0.086 m, newest frame) below max(stuck_v, stuck_frac x min(command, 2)),
             for stuck_s seconds in a row; any other step resets the count. A robot jammed in a hole sits still and
             its wheels barely turn; one being shoved or crossing rough ground rotates.
    escape = back up (inner tree, forward command back_v) for back_s, then charge (escape net, forward command
             charge_v) until the rim speed stays above free_v for free_s, or charge_s pass; then the inner tree again
             (0.1 s fade in, 0.2 s fade out). Sideways and turn commands are kept; only forward commands are replaced.
    The escape net only ticks its heading filter while unused."""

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
        tgt = 1.0 if ph == 2.0 else 0.0
        w = float(self.w.item())
        w = min(w + self.fade * 2.0, tgt) if tgt > w else max(w - self.fade, tgt)
        self.w.fill_(w)
        if w <= 0.0:   # escape net unused: filter tick only
            self.esc.tick(oe)
            return a_in
        a_es = self.esc(oe)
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
    constant tau_s, preceded by an exact running mean over the first tau_s of standing (a single noisy first sample no
    longer weighs 36 % after 1 s); otherwise it is held. The inner policy sees all six gyro frames
    (obs[18:36], scale 0.25) minus the bias. The bias survives reset(): it belongs to the sensor, not to an episode."""

    def __init__(self, inner, tau_s: float = 1.0, still_jv: float = 0.5, still_w: float = 0.3, cmd_eps: float = 0.05,
                 odo_k: float = 0.0, odo_tau: float = 10.0, odo_vmax: float = 3.05, odo_jv: float = 1.5, odo_wmin: float = 3.0, odo_agree: float = 0.15,
                 tilt_kp: float = 0.0, tilt_off_lo: float = 99.0, tilt_off_hi: float = 100.0):
        super().__init__()
        self.inner = inner
        self.alpha = 0.02 / max(tau_s, 0.02)
        self.odo_k, self.odo_a = float(odo_k), 0.02 / max(odo_tau, 0.02)
        self.odo_vmax, self.odo_jv, self.odo_wmin, self.odo_agree = float(odo_vmax), float(odo_jv), float(odo_wmin), float(odo_agree)
        self.register_buffer("wheels", torch.tensor([25 * 6 + 16 * 5 + i for i in (3, 7, 11, 15)], dtype=torch.long))
        self.wheels_l = [25 * 6 + 16 * 5 + i for i in (3, 7, 11, 15)]
        self.still_jv, self.still_w, self.cmd_eps = float(still_jv), float(still_w), float(cmd_eps)
        jv_new = 25 * 6 + 16 * 5                       # newest joint-velocity frame in the term-major history
        self.register_buffer("legs", torch.tensor([jv_new + i for i in range(16) if i % 4 != 3], dtype=torch.long))
        self.legs_l = [jv_new + i for i in range(16) if i % 4 != 3]
        self.register_buffer("bias", torch.zeros(1, 3))
        self.register_buffer("n", torch.zeros(1))
        # Tilt correction (30 Nov): a Mahony filter (gain tilt_kp, no integral term) fed a gyro with bias b settles with its
        # estimated gravity rotated by b/kp: g_est = g + g x (b / kp). With the calibrated bias the block undoes it,
        # g = g_est - g_est x e, e following b / kp with the filter's own time constant 1/kp. 0 = off.
        self.tilt_kp = float(tilt_kp)
        self.tilt_off_lo, self.tilt_off_hi = float(tilt_off_lo), float(tilt_off_hi)   # TiltFix band: its estimate is already bias-free
        self.register_buffer("tilt_e", torch.zeros(1, 3))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        xl = torch.jit.annotate(List[float], obs[0].tolist())   # scalar logic in Python floats (batch is 1)
        cmd = max(abs(xl[15]), abs(xl[16]), abs(xl[17]))
        pose = max(abs(xl[357]), abs(xl[358]), abs(xl[359]))
        jsum = 0.0
        for i in self.legs_l:
            jsum += abs(xl[i])
        jv = jsum / float(len(self.legs_l)) / 0.05
        g0, g1, g2 = xl[33] / 0.25, xl[34] / 0.25, xl[35] / 0.25
        still = cmd < self.cmd_eps and pose < 1e-3 and jv < self.still_jv and math.sqrt(g0 * g0 + g1 * g1 + g2 * g2) < self.still_w
        bs = torch.jit.annotate(List[float], torch.cat([self.bias.reshape(3), self.n, self.tilt_e.reshape(3)]).tolist())
        b0, b1, b2, n = bs[0], bs[1], bs[2], bs[3]
        if still:
            a = max(1.0 / (n + 1.0), self.alpha)   # running mean until n = 1/alpha, then the exponential mean
            b0 = b0 + a * (g0 - b0)
            b1 = b1 + a * (g1 - b1)
            b2 = b2 + a * (g2 - b2)
            self.bias.copy_(torch.tensor([[b0, b1, b2]]))
            self.n.add_(1.0)
        elif self.odo_k > 0.0:
            # Rolling (slow-net band, legs still, all wheels turning forward): the wheels' left-right speed difference is a
            # bias-free yaw rate, so the z bias follows gyro_z - wheel yaw rate with time constant odo_tau.
            vx = xl[15]
            w0, w1, w2, w3 = xl[self.wheels_l[0]] / 0.05, xl[self.wheels_l[1]] / 0.05, xl[self.wheels_l[2]] / 0.05, xl[self.wheels_l[3]] / 0.05
            rolling = 0.3 < vx <= self.odo_vmax and pose < 1e-3 and jv < self.odo_jv and min(w0, w1, w2, w3) > self.odo_wmin
            yf = 2.0 * self.odo_k * (w1 - w0)               # front-axle and rear-axle yaw rates; a slipping wheel
            yr = 2.0 * self.odo_k * (w3 - w2)               # makes them disagree, and that step is skipped
            if rolling and abs(yf - yr) < self.odo_agree:
                yaw_w = 0.5 * (yf + yr)
                b2 = b2 + self.odo_a * (g2 - yaw_w - b2)
                self.bias.copy_(torch.tensor([[b0, b1, b2]]))
        oi = obs.clone()
        oi[:, 18:36].sub_(torch.tensor([0.25 * b0, 0.25 * b1, 0.25 * b2]).repeat(6))
        if self.tilt_kp > 0.0:
            c = min(0.02 * self.tilt_kp, 1.0)
            t0 = bs[4] + c * (b0 / self.tilt_kp - bs[4])
            t1 = bs[5] + c * (b1 / self.tilt_kp - bs[5])
            t2 = bs[6] + c * (b2 / self.tilt_kp - bs[6])
            te = torch.tensor([[t0, t1, t2]])
            self.tilt_e.copy_(te)
            gr = obs[:, 36:54].reshape(6, 3)
            k = 1.0 - min(max((xl[15] - self.tilt_off_lo) / max(self.tilt_off_hi - self.tilt_off_lo, 1e-6), 0.0), 1.0)
            gc = gr - k * torch.cross(gr, te.expand(6, 3), dim=1)
            gc = gc / torch.linalg.vector_norm(gc, dim=1, keepdim=True).clamp(min=1e-6) * torch.linalg.vector_norm(gr, dim=1, keepdim=True)
            oi[:, 36:54] = gc.reshape(1, 18)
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

    def __init__(self, inner, c: Dict, cap: float = 1.0, wheel_cap: float = 1.0, predict: float = 0.0):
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
        # predict > 0 (1 Dec): the window and the target bound use the joint speed extrapolated predict policy steps ahead from
        # the newest two frames (5 ms action delay + 20 ms step = 1.25). Clamping at the newest observed speed starved an
        # accelerating wheel: the bound kd (t - dq) shrinks as dq rises over the step, so it sat below the limit most of the step.
        self.predict = float(predict)

    def window(self, dq: torch.Tensor):
        v = torch.maximum(torch.minimum(dq, self.vcorner), -self.vcorner)
        hi_s = torch.minimum(self.sat * (1.0 - v / self.vnl), self.effort)     # wheels: wheel_cap alone sets the window (1 Dec;
        lo_s = torch.maximum(self.sat * (-1.0 - v / self.vnl), -self.effort)    # cap's margin used to widen it too)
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
        if self.predict > 0.0:
            dq = torch.where(self.legs, dq, dq + self.predict * (dq - obs[:, 214:230] / self.jv_scale))   # wheels only: leg speeds
            # swing too sharply within a gait cycle for a straight-line extrapolation (all-joint prediction: 8.4 -> 4.6 m/s)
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


class HeadHold(nn.Module):
    """Heading and lateral hold (1 Dec). While driving forward (command above v_on) with no sideways or turn command, the
    block integrates the heading error psi = integral of (Euler yaw rate - 0) and a lateral estimate y = integral of
    v_cmd sin(psi), and adds u = -k_psi psi - k_y y (clipped to +-u_max rad/s) to the turn command in all six frames.
    The gallop and FastMixer's nets carry their own heading filters, but those leak (a 20 s or shorter time constant), so a
    slow heading wander is forgotten and the robot keeps the new heading; this loop has no leak. A sideways or turn
    command, a stop or an episode start resets it. Euler yaw rate (sin(roll) w_y + cos(roll) w_z) / cos(pitch) from the
    newest gyro and gravity frames, because the gait rocks in pitch and roll together."""

    def __init__(self, inner, v_on: float = 0.5, k_psi: float = 1.5, k_y: float = 0.05, u_max: float = 0.6, cmd_eps: float = 0.05,
                 euler: float = 1.0, euler_hi: float = -1.0, hi_v: float = 6.5, hi_scale: float = 1.0,
                 slip_v: List[float] = [0.0, 1.0], slip_deg: List[float] = [0.0, 0.0],
                 dist_on: bool = False, dist_roll_deg: float = 13.0, dist_wx: float = 4.5, dist_wz: float = 0.8,
                 dist_hold_s: float = 1.0, dist_ramp_s: float = 1.0, dist_reset: bool = False):
        super().__init__()
        self.inner = inner
        # Disturbance gate (1 Dec, arena: the hold's corrections during shoves and recovery doubled self-collisions). Disturbed =
        # roll above dist_roll_deg (from gravity), |roll rate| above dist_wx, or |yaw rate - commanded turn| above dist_wz rad/s
        # (clean running up to 7 m/s: roll <= 9.3 deg, roll rate <= 3.3, yaw rate <= 0.56). While disturbed the hold's output is
        # zero; it returns after dist_hold_s calm, ramping in over dist_ramp_s. dist_reset: also forget the heading and sideways
        # estimates (keep the new heading) instead of steering back after the disturbance.
        self.dist_on, self.dist_reset = bool(dist_on), bool(dist_reset)
        self.d_g = math.sin(math.radians(float(dist_roll_deg))); self.d_wx, self.d_wz = float(dist_wx), float(dist_wz)
        self.d_hold = int(round(float(dist_hold_s) / 0.02)); self.d_up = 0.02 / max(float(dist_ramp_s), 0.02)
        self.register_buffer("gw", torch.ones(1))
        self.register_buffer("gcnt", torch.zeros(1))
        self.register_buffer("u_last", torch.zeros(1))
        # Slip compensation (1 Dec): the gallop's measured mean sideslip angle (course - heading) versus forward command,
        # interpolated in (slip_v, slip_deg). The loop aims the heading at -slip and integrates the sideways estimate along
        # the course (heading + slip), so a systematic slide is steered out instead of accumulating.
        self.slip_v = [float(v) for v in slip_v]; self.slip_r = [float(d) * 0.0174533 for d in slip_deg]
        self.hi_scale = float(hi_scale)   # gain multiplier above hi_v (FastMixer band; its nets hold heading themselves); 0 = off there
        self.euler_hi, self.hi_v = float(euler_hi), float(hi_v)   # euler_hi >= 0: that blend above hi_v (FastMixer band)
        self.euler = float(euler)   # 1: Euler yaw rate; 0: body-z gyro (1 Dec replay: body z follows the true yaw better at 9 m/s)
        self.v_on, self.k_psi, self.k_y, self.u_max, self.cmd_eps = float(v_on), float(k_psi), float(k_y), float(u_max), float(cmd_eps)
        self.register_buffer("psi", torch.zeros(1))
        self.register_buffer("y", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        vx = float(obs[0, 15].item())
        side = max(abs(float(obs[0, 16].item())), abs(float(obs[0, 17].item())), float(obs[0, 357:360].abs().max().item()))
        if backfilled(obs) or vx < self.v_on or side > self.cmd_eps or not bool(torch.isfinite(obs[0, 15:18]).all()):
            self.psi.zero_(); self.y.zero_(); self.gw.fill_(1.0); self.gcnt.zero_(); self.u_last.zero_()
            return self.inner(obs)
        w = obs[0, 33:36] / 0.25
        g = obs[0, 51:54]
        if self.dist_on:
            dist = abs(float(g[1].item())) > self.d_g or abs(float(w[0].item())) > self.d_wx or \
                abs(float(w[2].item()) - float(self.u_last.item())) > self.d_wz
            if dist:
                self.gw.zero_(); self.gcnt.fill_(float(self.d_hold))
                if self.dist_reset:
                    self.psi.zero_(); self.y.zero_()
            elif float(self.gcnt.item()) > 0.0:
                self.gcnt.sub_(1.0)
            else:
                self.gw.add_(self.d_up).clamp_(max=1.0)
        rate = -(w[1] * g[1] + w[2] * g[2]) / (g[1] * g[1] + g[2] * g[2]).clamp(min=0.25)
        e = self.euler_hi if (self.euler_hi >= 0.0 and vx > self.hi_v) else self.euler
        rate = w[2] + e * (rate - w[2])
        self.psi.add_(0.02 * rate)
        sl = self.slip(vx)
        self.y.add_(0.02 * vx * torch.sin(self.psi + sl))
        sc = self.hi_scale if vx > self.hi_v else 1.0
        if sc <= 0.0:
            self.psi.zero_(); self.y.zero_()
            return self.inner(obs)
        u = (sc * (-self.k_psi * (self.psi + sl) - self.k_y * self.y)).clamp(-self.u_max, self.u_max)
        if self.dist_on:
            if self.dist_reset and float(self.gcnt.item()) > 0.0:
                self.psi.zero_(); self.y.zero_()   # keep forgetting through the calm hold; the ramp starts from the new heading
            u = u * self.gw
            self.u_last.copy_(u.reshape(1))
        o = obs.clone()
        o[0, 2:18:3] = obs[0, 2:18:3] + u
        return self.inner(o)

    def slip(self, v: float) -> float:
        n = len(self.slip_v)
        if v <= self.slip_v[0]:
            return self.slip_r[0]
        for i in range(1, n):
            if v <= self.slip_v[i]:
                a = (v - self.slip_v[i - 1]) / max(self.slip_v[i] - self.slip_v[i - 1], 1e-6)
                return self.slip_r[i - 1] + a * (self.slip_r[i] - self.slip_r[i - 1])
        return self.slip_r[n - 1]

    @torch.jit.export
    def reset(self):
        self.psi.zero_(); self.y.zero_(); self.gw.fill_(1.0); self.gcnt.zero_(); self.u_last.zero_()
        self.inner.reset()


class RiseRamp(nn.Module):
    """Speed-up ramp on the forward command: a rising command reaches the inner policy at <= rate_lo m/s^2 up to
    hold_v, stays at hold_v for hold_s (the slow net settles at hold_v before the gallop's band starts just above it),
    then rises at <= rate_hi m/s^2 to the real command. Falls, reverse and out-of-range commands pass unchanged
    (BrakeRamp shapes brakes). The episode starts from 0, so a command already set at the first step is ramped too."""

    def __init__(self, inner, vx_lo: float, vx_hi: float, rate_lo: float = 2.5, hold_v: float = 3.0,
                 hold_s: float = 0.5, rate_hi: float = 4.0, mid_v: float = 99.0, rate_mid: float = 4.0):
        super().__init__()
        self.inner = inner
        self.H = H
        self.up_lo, self.up_hi, self.hold_v, self.hold_n = rate_lo * DT, rate_hi * DT, hold_v, int(round(hold_s / DT))
        # 5 Dec (trot stage): between hold_v and mid_v the command rises at rate_mid (the trot's own pace), above at rate_hi
        self.mid_v, self.up_mid = float(mid_v), float(rate_mid) * DT
        self.vlo, self.vhi = vx_lo, vx_hi
        self.register_buffer("hist", torch.zeros(H))
        self.register_buffer("held", torch.zeros(1))
        self.register_buffer("started", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        raw = obs[0, 0:3 * self.H:3]
        c = float(raw[-1].item())
        finite = bool(torch.isfinite(raw).all()) and self.vlo <= c <= self.vhi
        if not finite:
            self.started.fill_(0.0)
            return self.inner(obs)
        if backfilled(obs) or float(self.started.item()) == 0.0:
            self.hist.copy_(torch.clamp(raw, max=0.0)); self.held.zero_(); self.started.fill_(1.0)
        prev = float(self.hist[-1].item())
        if c <= prev:
            s = c
        elif prev < self.hold_v:
            s = min(c, prev + self.up_lo, self.hold_v)
        elif float(self.held.item()) < self.hold_n:
            s = prev
        elif prev < self.mid_v:
            s = min(c, prev + self.up_mid)
        else:
            s = min(c, prev + self.up_hi)
        if s >= self.hold_v - 1e-6 and c > self.hold_v:
            self.held.add_(1.0)
        elif s < self.hold_v - 1e-6:
            self.held.zero_()
        self.hist.copy_(torch.cat([self.hist[1:], torch.full_like(self.hist[:1], s)]))
        if bool(torch.equal(self.hist, raw)):
            return self.inner(obs)
        o = obs.clone()
        o[0, 0:3 * self.H:3] = self.hist
        return self.inner(o)

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0); self.held.zero_()
        self.inner.reset()


class HipTuckOut(nn.Module):
    """5 Dec: clamp a slot net's hip side-joint actions so no hip target tucks inward past t rad (left legs tuck at negative
    angle, right at positive), as the training knob GATE_HIP_TUCK_MAX that net was trained under. lo / hi per action index."""

    def __init__(self, inner, lo: List[float], hi: List[float]):
        super().__init__()
        self.inner = inner
        self.register_buffer("lo", torch.tensor(lo).view(1, -1))
        self.register_buffer("hi", torch.tensor(hi).view(1, -1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return torch.maximum(torch.minimum(self.inner(obs), self.hi), self.lo)

    @torch.jit.export
    def tick(self, obs: torch.Tensor):
        self.inner.tick(obs)

    @torch.jit.export
    def reset(self):
        self.inner.reset()


class HipTuckAll(nn.Module):
    """6 Dec (arena loop, user: hip tuck-in p95 <= 0.20 rad is a gate in every band): clamp the whole speed-band tree's hip
    side-joint actions so no hip target tucks inward past t rad (left legs tuck at negative angle, right at positive), like
    HipTuckOut but around SpeedBands (no tick: nothing outside SpeedBands ticks it). Tree option "hip_tuck_all"; off: absent."""

    def __init__(self, inner, lo: List[float], hi: List[float]):
        super().__init__()
        self.inner = inner
        self.register_buffer("lo", torch.tensor(lo).view(1, -1))
        self.register_buffer("hi", torch.tensor(hi).view(1, -1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return torch.maximum(torch.minimum(self.inner(obs), self.hi), self.lo)

    @torch.jit.export
    def reset(self):
        self.inner.reset()
