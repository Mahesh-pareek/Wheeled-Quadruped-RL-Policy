"""Two slow nets in one TorchScript module (method C, arena r6): old push600 when calm, new-XML push600 during a shove.

    python -I slow_pair.py <calm_dir> <shove_policy.pt> <out_dir> [--on 1.4,2.2] [--roll_k 0.7] [--hold_s 1.0] [--in_s 0.1] [--out_s 0.4]

The result is a slow-net policy dir (calm net's deploy.yaml) to be passed to lowspeed_router.py as the slow input, so
the champion's router, Stride branch, switch 2.0/2.5 and input clip are unchanged.

Cause (arena results of the new-XML slow net against the champion router): the new-XML slow net takes
shoves at ~2 m/s better (L3 handover_up_300N_10kg falls 8 -> 0 over both seeds, L3 falls 9/12 -> 3/5) but is deflected
off the commanded heading afterwards (seam_cross_up_shove progress 1.00 -> 0.53/0.44, noswitch_ctrl 0.90 -> 0.47/0.38)
and falls on wet marble in calm low-grip running (holdout_wet_marble_low_grip 0 -> 4/8 on both seeds). Both nets run
every tick (their heading filters stay in step); the new one gets the controls only while body rates say "shove".

    dist = max(|w_z - wz_cmd|, roll_k * |w_x|)    rad/s, newest frame (obs ang_vel / scale; wz_cmd = obs[17])
           pitch rate is left out on purpose: starts/brakes reach |w_y| 1.4-2.0 and |w_z - c| <= 1.11, |w_x| <= 1.48
           (r6 smoke traces, 10 kg), arena shoves give |w_z - c| 2.4-5.6 and |w_x| 2.0-3.0 within 0.2 s
    s    = smoothstep(dist, on_lo, on_hi)
    latch on when s >= 0.5 (dist >= mid-band); stays latched until dist has stayed below on_lo for hold_s
    u rises toward the latch at 1/in_s per second, falls at 1/out_s; u = max(u, s) (soft early start inside the band)
    action = (1 - u) * calm(obs) + u * shove(obs)
On backfill / first call / reset() the weight restarts at 0. reset() forwards to both nets.
"""
import argparse
import shutil
from pathlib import Path

import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("calm"); ap.add_argument("shove"); ap.add_argument("out")
ap.add_argument("--on", default="1.4,2.2"); ap.add_argument("--roll_k", type=float, default=0.7); ap.add_argument("--hold_s", type=float, default=1.0)
ap.add_argument("--in_s", type=float, default=0.1); ap.add_argument("--out_s", type=float, default=0.4)
a = ap.parse_args()
calm_dir, out = Path(a.calm), Path(a.out)
d = yaml.safe_load(open(calm_dir / "deploy.yaml"))
H = int(d["history_size"])
assert H == 6 and d["history_layout"] == "term_major_oldest_first" and int(d["num_one_step_obs"]) == 60
names = [o["name"] for o in d["observations"]]
assert names[:3] == ["velocity_commands", "base_ang_vel", "projected_gravity"], names
avs = float([o for o in d["observations"] if o["name"] == "base_ang_vel"][0]["scale"])
on_lo, on_hi = (float(x) for x in a.on.split(","))
assert on_hi - on_lo >= 0.3
dt = float(d["policy_dt"])


class SlowPair(torch.nn.Module):
    def __init__(self, calm, shove):
        super().__init__()
        self.calm = calm
        self.shove = shove
        self.w0 = 3 * H + 3 * (H - 1)          # newest ang_vel frame
        self.wzc = 3 * (H - 1) + 2              # newest wz command
        self.avs = avs
        self.rk = float(a.roll_k)
        self.lo = on_lo; self.hi = on_hi
        self.hold_n = int(round(a.hold_s / dt))
        self.up = dt / max(a.in_s, dt); self.dn = dt / max(a.out_s, dt)
        self.H = H
        self.jp_lo = H * 9; self.jp_hi = H * 9 + H * 16
        self.register_buffer("u", torch.zeros(1))
        self.register_buffer("cnt", torch.zeros(1))
        self.register_buffer("started", torch.zeros(1))
        self.register_buffer("lat", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_c = self.calm(obs)
        a_s = self.shove(obs)
        w = obs[0, self.w0:self.w0 + 3] / self.avs
        dist = max(abs(float(w[2]) - float(obs[0, self.wzc])), self.rk * abs(float(w[0])))
        blk = obs[:, self.jp_lo:self.jp_hi].reshape(-1, self.H, 16)
        backfill = bool(torch.max(torch.abs(blk - blk[:, -1:, :])) == 0)
        if backfill or float(self.started.item()) == 0.0:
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
    def share(self) -> torch.Tensor:
        return self.u

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.u.fill_(0.0)
        self.cnt.fill_(0.0)
        self.lat.fill_(0.0)
        self.calm.reset()
        self.shove.reset()


calm = torch.jit.load(str(calm_dir / "policy.pt"), map_location="cpu")
shove = torch.jit.load(str(a.shove), map_location="cpu")
m = torch.jit.script(SlowPair(calm, shove).eval())
out.mkdir(parents=True, exist_ok=True)
m.save(str(out / "policy.pt"))
shutil.copy(calm_dir / "deploy.yaml", out / "deploy.yaml")
print("wrote", out / "policy.pt", vars(a))
