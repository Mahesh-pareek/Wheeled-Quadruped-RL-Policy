"""Clamp core: observation layout, the torque backstop and the isolation wrapper used by clamp.py.

Everything is read from the 360-value deploy observation (term-major, oldest frame first) plus the policy's action;
no simulator state is used. ActCore also carries a small learned-correction head (features, delta_mean, gate) from an
actuator-net experiment; the shipped policy does not use it (clamp.py replaces the net with an empty module).

Backstop: per joint, the PD target is clamped so the torque requested at the current joint speed
stays inside the motor's speed-torque window shrunk by a margin m = (1 - cap) * stall torque:
    lo(dq) + m <= tau <= hi(dq) - m
    hi = min(sat * (1 - dq/v_nl), effort),  lo = max(sat * (-1 - dq/v_nl), -effort)   (dq clipped to +-v_corner)
    position joint:  tau = kp (t - q) - kd dq        velocity joint (wheel):  tau = kd (t - dq)
(clamp.BenchCore replaces this window with the measured actuator curve for the leg joints.)
It holds at the tick it is computed; within the 40 physics substeps (0.5 ms each) q and dq move.
"""
from typing import List

import torch
from torch import nn

TERMS = [("cmd", 3), ("ang", 3), ("grav", 3), ("jp", 16), ("jv", 16), ("act", 16), ("pose", 3)]
FRAMES = 6
N_FEAT = 3 + 3 + 3 + 16 + 16 + 16 + 16 + 16 + 16   # cmd ang grav jp jv jv_prev a_base a_last tau_ratio = 121


def term_slices():
    out, o = {}, 0
    for name, w in TERMS:
        out[name] = (o, w)
        o += w * FRAMES
    assert o == 360
    return out


class ActCore(nn.Module):
    def __init__(self, c: dict, cap: float, d_max: float = 1.0, hidden: List[int] = [128, 128],
                 calf_cap: float = -1.0, gate_cmd: float = 0.0):
        super().__init__()
        assert c["history_layout"] == "term_major_oldest_first" and c["num_obs_history"] == 360
        assert c["action_to_joint"] == list(range(16)) and not c["legacy_jvel_perm"]
        assert c["overspeed"] == "brake"
        f = lambda k: torch.tensor(c[k], dtype=torch.float32)
        self.register_buffer("kp", f("kp")); self.register_buffer("kd", f("kd"))
        self.register_buffer("default", f("default")); self.register_buffer("scale", f("scale"))
        self.register_buffer("tlo", f("target_lo")); self.register_buffer("thi", f("target_hi"))
        self.register_buffer("sat", f("sat")); self.register_buffer("vnl", f("v_nl"))
        self.register_buffer("effort", f("effort"))
        self.register_buffer("vcorner", f("v_nl") * (1.0 + f("effort") / f("sat")))
        self.register_buffer("is_pos", torch.tensor([k == "position" for k in c["kind"]]))
        caps = torch.tensor([calf_cap if (calf_cap >= 0 and "calf" in n) else cap for n in c["joint_names"]])
        self.register_buffer("margin", (1.0 - caps) * f("sat"))   # calf_cap >= 0: own cap for the calf (knee) joints
        self.gate_cmd = float(gate_cmd)   # > 0: the net acts only when forward command >= gate_cmd (ramp over 0.5 m/s)
        self.register_buffer("feat_mean", torch.zeros(N_FEAT)); self.register_buffer("feat_std", torch.ones(N_FEAT))
        self.jv_scale = float(c["joint_vel_scale"])
        self.d_max = float(d_max)
        self.cap = float(cap)
        s = term_slices()
        self.o_cmd, self.o_ang, self.o_grav = s["cmd"][0], s["ang"][0], s["grav"][0]
        self.o_jp, self.o_jv, self.o_act = s["jp"][0], s["jv"][0], s["act"][0]
        layers: List[nn.Module] = []
        d = N_FEAT
        for h in hidden:
            layers += [nn.Linear(d, h), nn.ELU()]
            d = h
        last = nn.Linear(d, 16)
        nn.init.zeros_(last.weight); nn.init.zeros_(last.bias)     # starts as the identity: delta = 0
        layers.append(last)
        self.mlp = nn.Sequential(*layers)

    def _newest(self, obs: torch.Tensor, off: int, w: int, back: int = 0) -> torch.Tensor:
        s = off + w * (5 - back)          # FRAMES - 1: newest of the 6 frames
        return obs[:, s:s + w]

    def state(self, obs: torch.Tensor):
        q = self.default + self._newest(obs, self.o_jp, 16)
        dq = self._newest(obs, self.o_jv, 16) / self.jv_scale
        return q, dq

    def window(self, dq: torch.Tensor):
        v = torch.maximum(torch.minimum(dq, self.vcorner), -self.vcorner)
        hi = torch.minimum(self.sat * (1.0 - v / self.vnl), self.effort) - self.margin
        lo = torch.maximum(self.sat * (-1.0 - v / self.vnl), -self.effort) + self.margin
        return lo, hi

    def target(self, act: torch.Tensor) -> torch.Tensor:
        t = torch.where(self.is_pos, self.default + act * self.scale, act * self.scale)
        return torch.maximum(torch.minimum(t, self.thi), self.tlo)

    def torque(self, t: torch.Tensor, q: torch.Tensor, dq: torch.Tensor) -> torch.Tensor:
        return torch.where(self.is_pos, self.kp * (t - q) - self.kd * dq, self.kd * (t - dq))

    def features(self, obs: torch.Tensor, a: torch.Tensor) -> torch.Tensor:
        q, dq = self.state(obs)
        lo, hi = self.window(dq)
        tau = self.torque(self.target(a), q, dq)
        # where the base action's torque sits in the window: -1 = at lo, +1 = at hi, beyond = over
        ratio = (2.0 * tau - (hi + lo)) / torch.clamp(hi - lo, min=1e-3)
        f = torch.cat([
            self._newest(obs, self.o_cmd, 3), self._newest(obs, self.o_ang, 3), self._newest(obs, self.o_grav, 3),
            self._newest(obs, self.o_jp, 16), self._newest(obs, self.o_jv, 16), self._newest(obs, self.o_jv, 16, 1),
            a, self._newest(obs, self.o_act, 16), torch.clamp(ratio, -5.0, 5.0)], dim=1)
        return (f - self.feat_mean) / self.feat_std

    def gate(self, obs: torch.Tensor) -> torch.Tensor:
        if self.gate_cmd <= 0:
            return torch.ones(obs.shape[0], 1)
        vx = self._newest(obs, self.o_cmd, 3)[:, 0:1]
        return torch.clamp((vx - self.gate_cmd) / 0.5 + 1.0, 0.0, 1.0)

    def delta_mean(self, feat: torch.Tensor) -> torch.Tensor:
        return self.d_max * torch.tanh(self.mlp(feat))

    def backstop(self, obs: torch.Tensor, act: torch.Tensor) -> torch.Tensor:
        q, dq = self.state(obs)
        lo, hi = self.window(dq)
        t = self.target(act)
        kp = torch.clamp(self.kp, min=1e-6)
        kd = torch.clamp(self.kd, min=1e-6)
        tmin = torch.where(self.is_pos, q + (lo + self.kd * dq) / kp, dq + lo / kd)
        tmax = torch.where(self.is_pos, q + (hi + self.kd * dq) / kp, dq + hi / kd)
        t = torch.maximum(torch.minimum(t, tmax), tmin)
        return torch.where(self.is_pos, (t - self.default) / self.scale, t / self.scale)


class Isolate(nn.Module):
    """Feeds the base policy its OWN past outputs in the last_action slots of the observation.

    The simulator (and a real robot) writes the action actually sent, i.e. after the actuator net and the
    backstop, into last_action. Without this the base policy sees a history it did not produce. Isolate
    keeps the base's last 6 raw outputs (clipped to +-100 like the simulator does) and overwrites the
    last_action term (term-major, oldest frame first) before calling the base. With no net and no
    backstop the result is identical to the base alone."""

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.o_act = term_slices()["act"][0]
        self.o_end = self.o_act + 16 * FRAMES
        self.register_buffer("hist", torch.zeros(FRAMES, 16))
        self.register_buffer("last_in", torch.zeros(1, 360))   # the isolated observation the base last saw

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        o = obs.clone()
        o[:, self.o_act:self.o_end] = self.hist.reshape(1, -1)
        self.last_in = o
        a = self.base(o)
        a = torch.where(torch.isfinite(a), a, torch.zeros_like(a))
        self.hist.copy_(torch.cat([self.hist[1:], torch.clamp(a[0:1], -100.0, 100.0)], 0))
        return a

    @torch.jit.export
    def reset(self):
        self.hist.zero_()
        self.last_in.zero_()
        self.base.reset()


class ActWrap(nn.Module):
    """Deployed policy: base policy -> actuator net mean -> backstop. reset() resets the base."""

    def __init__(self, base, core: ActCore, use_net: bool = True):
        super().__init__()
        self.base = base
        self.core = core
        self.use_net = use_net

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.base(obs)
        if self.use_net:
            a = a + self.core.gate(obs) * self.core.delta_mean(self.core.features(obs, a))
        return self.core.backstop(obs, a)

    @torch.jit.export
    def reset(self):
        self.base.reset()


class ActWrapIso(nn.Module):
    """Fully isolated: the base AND the actuator net see the base's own raw outputs as last_action
    (the net's features come from the same isolated observation as the base); the backstop uses the
    real joint state (it reads only q and dq, which isolation does not touch)."""

    def __init__(self, base: Isolate, core: ActCore):
        super().__init__()
        self.base = base
        self.core = core

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a = self.base(obs)
        a = a + self.core.gate(obs) * self.core.delta_mean(self.core.features(self.base.last_in, a))
        return self.core.backstop(obs, a)

    @torch.jit.export
    def reset(self):
        self.base.reset()
