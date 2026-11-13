"""Deploy wrappers for a packaged policy: command calibration (inverse of the measured
response) under the it24 deceleration ramp.

    .venv/bin/python iterations/it26_allin/deploy_wrap.py <src_pkg> <out_pkg> --calib c2499 [--ramp 3.0]

Stick -> ramp (|vx| may only shrink at --ramp m/s^2) -> calibration (stick -> internal
command) -> policy. Knots are (measured steady response, internal command) from
scripts/scorecard_dhav1w.py episodes (results/research_loop/pr14_hw/sweep.py), flat, nominal.

vx: calibrated up to the walking gait's top (2.08 m/s), identity from 3.0 m/s up, so the
    sprint and full stick are untouched; negative vx is identity.
wz, vy: in-place dead zones (no turn below ~0.6 rad/s, no side-step below ~0.55 m/s
    internal), mapped only when standing (the heading integrator's 0.3-0.8 m/s gate), so
    commands at speed are untouched.
"""

import argparse
import shutil
import sys
from pathlib import Path

import torch
import yaml
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from iterations.it24_brake.ramp import CommandRamp  # noqa: E402

KNOTS = {
    # it23_c m2499 (collect/sweep_c2499.json)
    "c2499": {
        "vx": [(0.0, 0.0), (0.52, 0.5), (0.96, 1.0), (1.42, 1.5), (1.73, 2.0), (1.95, 2.5), (2.08, 3.0),
               (3.0, 3.0), (10.0, 10.0)],
        "wz": [(0.0, 0.0), (0.12, 0.5), (0.48, 0.75), (0.86, 1.0), (1.15, 1.25), (1.44, 1.5), (2.0, 2.06)],
        "vy": [(0.0, 0.0), (0.05, 0.55), (0.27, 0.6), (0.47, 0.7), (0.68, 0.8), (0.96, 1.0), (1.18, 1.2), (2.0, 2.03)],
    },
    # PR #12 champion it21_b m1600: the c5 map (results/research_loop/pr14_hw/make_calib.py, scorecard
    # 91.50 -> 91.92). Its forward map also corrects the 3.5-6.6 m/s overshoot; full stick (>= 7) is
    # identity. The champion never side-steps (lateral response 0 at every command), so vy is identity.
    "champion": {
        "vx": [(0.0, 0.0), (1.0, 1.0), (1.46, 1.75), (2.0, 2.4), (2.6, 2.55), (2.7, 2.9), (3.56, 2.95), (4.37, 3.5), (4.82, 4.0), (5.58, 4.5), (6.20, 5.0), (6.63, 5.5), (7.0, 7.0), (10.0, 10.0)],
        "wz": [(0.0, 0.0), (0.13, 0.75), (0.43, 1.0), (0.69, 1.2), (0.83, 1.3), (0.98, 1.4), (1.13, 1.5), (1.27, 1.6), (1.65, 2.0)],
        "vy": [(0.0, 0.0), (10.0, 10.0)],
    },
    # it26_i model_300 (adversarial/pkgs/sweep_i300*.json): walking tops out at 1.67 m/s (cmd 3.0),
    # lateral is dead below cmd 1.1 and an internal 2.5 self-collides, so vy is capped at 2.0.
    "i300": {
        "vx": [(0.0, 0.0), (0.53, 0.5), (0.94, 1.0), (1.30, 1.5), (1.50, 2.0), (1.61, 2.5), (1.67, 3.0),
               (3.0, 3.0), (10.0, 10.0)],
        "wz": [(0.0, 0.0), (0.03, 0.5), (0.29, 0.75), (0.62, 1.0), (1.06, 1.25), (1.41, 1.5), (2.0, 2.1)],
        "vy": [(0.0, 0.0), (0.05, 1.15), (0.39, 1.2), (0.66, 1.4), (0.84, 1.6), (1.0, 1.8), (1.15, 2.0), (2.0, 2.0)],
    },
}


def _interp(x, knots):
    xs, ys = knots[:, 0], knots[:, 1]
    x = x.clamp(float(xs[0]), float(xs[-1]))
    idx = torch.searchsorted(xs.contiguous(), x.contiguous().reshape(-1), right=True).reshape(x.shape).clamp(1, xs.numel() - 1)
    x0, x1, y0, y1 = xs[idx - 1], xs[idx], ys[idx - 1], ys[idx]
    return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


class CmdCalib(nn.Module):
    def __init__(self, policy, knots):
        super().__init__()
        self.policy = policy
        self.register_buffer("kvx", torch.tensor(knots["vx"]))
        self.register_buffer("kwz", torch.tensor(knots["wz"]))
        self.register_buffer("kvy", torch.tensor(knots["vy"]))

    @torch.jit.export
    def reset(self):
        self.policy.reset()

    def forward(self, obs):
        o = obs.clone()
        vx, vy, wz = obs[:, 0:18:3], obs[:, 1:18:3], obs[:, 2:18:3]  # term-major, 6 frames
        o[:, 0:18:3] = torch.where(vx > 0, _interp(vx, self.kvx), vx)
        g = ((vx.abs() - 0.3) / 0.5).clamp(0.0, 1.0)
        o[:, 1:18:3] = (1.0 - g) * torch.sign(vy) * _interp(vy.abs(), self.kvy) + g * vy
        o[:, 2:18:3] = (1.0 - g) * torch.sign(wz) * _interp(wz.abs(), self.kwz) + g * wz
        return self.policy(o)


class HeadingHold(nn.Module):
    """Outer heading loop for straight driving: e integrates (heading rate - commanded) yaw rate
    while the stick is straight (|wz| < 0.05) and moving (|vx| > 0.5); otherwise e resets.
    The policy sees wz - k*e (clamped to +-max_corr). Slow drift (a 5 kg payload at y +-5 cm
    turns the champion 8-11 deg per 100 m, ~0.1-0.2 deg/s) is far below the policy's yaw
    bandwidth, unlike the in-stride wobble that yaw-rate damping failed on."""

    def __init__(self, policy, k: float, max_corr: float = 0.3):
        super().__init__()
        self.policy = policy
        self.k, self.max_corr, self.dt, self.hist = float(k), float(max_corr), 0.02, 6
        self.register_buffer("e", torch.zeros(1))
        self.register_buffer("corr", torch.zeros(6))

    @torch.jit.export
    def reset(self):
        self.e.zero_(); self.corr.zero_()
        self.policy.reset()

    def forward(self, obs):
        blk = obs[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        if bool((blk - blk[-1:]).abs().max() == 0.0):
            self.e.zero_(); self.corr.zero_()
        vx, wz_cmd = obs[0, 3 * (self.hist - 1)], obs[0, 3 * (self.hist - 1) + 2]
        # HEADING rate, not body z-rate: psi_dot = (wy sin(phi) + wz cos(phi)) / cos(theta), from the
        # projected gravity g = (sin th, -sin ph cos th, -cos ph cos th). At a bounding gait the
        # roll-pitch oscillation turns the robot with ~zero mean body z-rate (2026-11-13: 9 deg of
        # heading in 100 m while the body-z integral stayed at 0.2 deg).
        a = 18 + 3 * (self.hist - 1)
        g = 2 * 3 * self.hist + 3 * (self.hist - 1)                 # projected_gravity (after cmd, ang_vel), newest frame
        wy, wzb = obs[0, a + 1] / 0.25, obs[0, a + 2] / 0.25       # base_ang_vel scale 0.25
        gx, gy, gz = obs[0, g], obs[0, g + 1], obs[0, g + 2]
        wz = -(wy * gy + wzb * gz) / (1.0 - gx * gx).clamp(min=1e-3)
        if bool(wz_cmd.abs() < 0.05) and bool(vx.abs() > 0.5):
            self.e.add_((wz - wz_cmd) * self.dt)   # heading deviation from the stick
        else:
            self.e.zero_()
        c = (-self.k * self.e).clamp(-self.max_corr, self.max_corr)
        self.corr.copy_(torch.cat([self.corr[1:], c]))
        o = obs.clone()
        o[:, 2:18:3] = obs[:, 2:18:3] + self.corr
        return self.policy(o)


class WheelFloor(nn.Module):
    """Wheel-speed floor at high stick. Gait analysis (results/research_loop/gait, 2026-11-13): at
    7 m/s each wheel touches down for only ~12% of the stride at 29-31 rad/s rim speed (2.5-2.65 m/s)
    while its centre moves over the ground at 3.3-4.0 m/s, so every touchdown drags a slow wheel and
    friction brakes the body. The wheels never reach their 40 rad/s operator limit in stance. When
    the stick asks >= v_on, each wheel velocity target is raised to at least `floor` rad/s
    (action = target / 10); larger policy targets pass through."""

    def __init__(self, policy, floor: float, v_on: float = 5.0):
        super().__init__()
        self.policy = policy
        self.a_floor, self.v_on, self.hist = float(floor) / 10.0, float(v_on), 6

    @torch.jit.export
    def reset(self):
        self.policy.reset()

    def forward(self, obs):
        a = self.policy(obs)
        if bool(obs[0, 3 * (self.hist - 1)] >= self.v_on):
            a = a.clone()
            a[:, 3:16:4] = torch.clamp(a[:, 3:16:4], min=self.a_floor)
        return a


def _selfcheck(mod, knots):
    k = {a: torch.tensor(v) for a, v in knots.items()}
    for s in (0.0, 1.0, 7.0, 3.0, 8.5):
        want = s if s >= 7.0 or s == 0.0 else None   # full stick and standstill must be identity
        got = float(_interp(torch.tensor([[s]]), k["vx"]))
        assert want is None or abs(got - want) < 1e-5, (s, got)
    if len(knots["vy"]) > 2:   # maps with a lateral dead-zone fix: stick 0.5 must leave the dead zone
        assert float(_interp(torch.tensor([[0.5]]), k["vy"])) > 0.7
    mod.reset()
    x = torch.zeros(1, 360)
    x[0, 18:36] = torch.arange(18.0) * 1e-3
    a = mod(x)
    assert a.shape == (1, 16) and torch.isfinite(a).all()
    mod.reset()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--calib", choices=sorted(KNOTS), required=True)
    ap.add_argument("--ramp", type=float, default=0.0, help="decel limit m/s^2 (0 = no ramp)")
    ap.add_argument("--hold", type=float, default=0.0, help="heading-hold gain k [1/s] (0 = off)")
    ap.add_argument("--wheel_floor", type=float, default=0.0, help="wheel target floor [rad/s] at stick >= 5 m/s (0 = off; <= 40)")
    ap.add_argument("--hold_max", type=float, default=0.3,
                    help="cap on the corrective yaw command [rad/s]; drift needs ~0.01, and a large cap makes the\n"
                         "hold yank after pushes and rocks (gate r6: push margin 550 -> 350 N, rocks 15 -> 6 cm at 0.3)")
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    shutil.copytree(src, out)
    knots = KNOTS[a.calib]
    inner = torch.jit.load(str(src / "policy.pt"))
    if a.hold:
        inner = torch.jit.script(HeadingHold(inner, a.hold, a.hold_max))
    mod = CmdCalib(inner, knots)
    if a.wheel_floor:
        assert a.wheel_floor <= 40.0, "the operator wheel limit is 40 rad/s"
        mod = WheelFloor(torch.jit.script(mod), a.wheel_floor)
    if a.ramp:
        mod = CommandRamp(torch.jit.script(mod), a.ramp)
    mod = torch.jit.script(mod.eval())
    _selfcheck(mod, knots)
    mod.save(str(out / "policy.pt"))
    d = yaml.safe_load(open(out / "deploy.yaml"))
    st = d.setdefault("policy_state", {})
    st["command_calibration"] = {"knots": a.calib, "source": "iterations/it26_allin/deploy_wrap.py"}
    if a.wheel_floor:
        st["wheel_floor"] = {"rad_s": a.wheel_floor, "active": "stick vx >= 5 m/s", "op_limit_rad_s": 40}
    if a.hold:
        st["heading_hold"] = {"k_per_s": a.hold, "max_corr_radps": a.hold_max,
                              "active": "|wz stick| < 0.05 and |vx| > 0.5; resets otherwise"}
    if a.ramp:
        st["command_ramp"] = {"decel_mps2": a.ramp, "applies_to": "lin_vel_x when |vx| shrinks or crosses 0",
                              "reset": "same as heading_integrator (backfilled history)"}
    yaml.safe_dump(d, open(out / "deploy.yaml", "w"), sort_keys=False)
    print(f"[wrap] {out}/policy.pt calib {a.calib} ramp {a.ramp}")
