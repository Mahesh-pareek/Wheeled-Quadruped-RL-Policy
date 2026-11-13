"""Low-speed hand-over router (arena r1 fixer, method C): one TorchScript policy.pt.

    python -I lowspeed_router.py <slow_dir> <fast_dir> <out_dir> [--lo 0.3] [--hi 0.8] [--wheel_gain 2.0]
                                 [--decay 3.0] [--deploy_from fast]

Cause (r1): stride_v3 fell 5/8 and self-collided 3/8 in upright_flat_shoves_10kg (cmd 0, 10 kg at
COM z 0.24, three 350-400 N base shoves); it21b was clean 16/16 in both cmd-0 10 kg scenarios.
Router: both nets are called every tick (their heading integrators only read the observation, so both
stay in step) and blended with
    v_w   = wheel_gain * 0.086 * mean|wheel speed|                 newest frame, obs[230+{3,7,11,15}]
    s_mem = max(cmd_x, min(s_prev, max(v_w, s_prev - decay*0.02)))  cmd_x = obs[15]
            -> raised only by the command; after a brake it decays at <= decay m/s^2 (>= 0.3 s hysteresis)
               and wheels can only hold it, never raise it (a shove at cmd 0 keeps the slow net)
    w     = smoothstep((s_mem - lo) / (hi - lo))                  0 -> slow net, 1 -> fast net
    action = (1 - w) * slow(obs) + w * fast(obs)
s_mem restarts from cmd_x when the observation history is backfilled (all 6 joint_pos frames identical)
or on the first call. The wheel term keeps the fast net while the robot is still rolling after
a brake to 0, so the slow net is never handed a 7-8 m/s state.
deploy.yaml is copied from --deploy_from (default: the fast net, so the candidate keeps its base's envelope).
"""
import argparse
import shutil
from pathlib import Path

import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("slow"); ap.add_argument("fast"); ap.add_argument("out")
ap.add_argument("--lo", type=float, default=0.3); ap.add_argument("--hi", type=float, default=0.8)
ap.add_argument("--wheel_gain", type=float, default=2.0); ap.add_argument("--decay", type=float, default=3.0)
ap.add_argument("--deploy_from", choices=["slow", "fast"], default="fast")
# critic r1 amendments: the fast net keeps control when cmd_x < --rev_min (outside the slow net's training
# range) or when any pose command is non-zero (only the fast net's pose expert serves crouch/pitch/roll)
ap.add_argument("--amend", action="store_true")
ap.add_argument("--rev_min", type=float, default=-0.5)
# critic r1 F1: the slow net (it21b) ignores lateral commands, so it may drive only when |vy| and |wz| are ~0
ap.add_argument("--planar_max", type=float, default=0.0, help="> 0: fast net whenever |vy| or |wz| exceeds this")
# critic r2 F2: hard switch with hysteresis instead of the smoothstep blend; the weight then moves toward the
# selected net at a fixed rate (timed crossfade of --fade_s seconds), so it never rests half-and-half
ap.add_argument("--switch", default="", help="'lo,hi' e.g. 0.45,0.65: hard switch (fast above hi, slow below lo)")
ap.add_argument("--fade_s", type=float, default=0.2)
a = ap.parse_args()
slow_dir, fast_dir, out = Path(a.slow), Path(a.fast), Path(a.out)
ds = yaml.safe_load(open(slow_dir / "deploy.yaml")); df = yaml.safe_load(open(fast_dir / "deploy.yaml"))
for k in ("observations", "history_size", "history_layout", "num_one_step_obs", "joint_names", "action_joint_order",
          "actions", "stiffness", "damping", "default_joint_pos", "policy_dt"):
    assert ds.get(k) == df.get(k), f"deploy contracts differ in {k}"
H = df["history_size"]
assert H == 6 and df["num_one_step_obs"] == 60 and df["history_layout"] == "term_major_oldest_first"
CMD = (H - 1) * 3            # newest cmd_x
JV0 = H * 9 + H * 16 + (H - 1) * 16
jv_scale = [o for o in df["observations"] if o["name"] == "joint_vel_rel"][0]["scale"]
assert a.hi - a.lo >= 0.5, "band must be >= 0.5 m/s"


class LowSpeedRouter(torch.nn.Module):
    def __init__(self, slow, fast):
        super().__init__()
        self.slow = slow
        self.fast = fast
        self.lo = a.lo
        self.hi = a.hi
        self.wg = a.wheel_gain * 0.086 / float(jv_scale)
        self.dec = a.decay * float(df["policy_dt"])
        self.cmd = CMD
        self.jp_lo = H * 9
        self.jp_hi = H * 9 + H * 16
        self.H = H
        self.amend = bool(a.amend)
        # value forced into the speed memory by --amend: above BOTH the blend band and the switch's up threshold
        # (max(1.0, hi+0.2) = 1.0 sat below a switch above 1.0, so pose / reverse went to the slow net)
        self.force_c = max(1.0, a.hi + 0.2, (float(a.switch.split(',')[1]) + 0.2) if a.switch else 0.0)
        self.rev_min = a.rev_min
        self.pose0 = H * 57 + (H - 1) * 3   # newest pose_commands frame (3 values)
        self.planar_max = a.planar_max
        self.sw = bool(a.switch)
        self.sw_lo, self.sw_hi = (float(x) for x in a.switch.split(",")) if a.switch else (0.0, 0.0)
        self.fade = float(df["policy_dt"]) / max(a.fade_s, float(df["policy_dt"]))
        self.register_buffer("sel", torch.zeros(1))
        self.register_buffer("widx", torch.tensor([JV0 + 3, JV0 + 7, JV0 + 11, JV0 + 15], dtype=torch.long))
        self.register_buffer("smem", torch.zeros(1))
        self.register_buffer("started", torch.zeros(1))
        self.register_buffer("w_last", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_s = self.slow(obs)
        a_f = self.fast(obs)
        c = obs[0, self.cmd].reshape(1)
        if self.amend:
            pose_on = bool(torch.max(torch.abs(obs[0, self.pose0:self.pose0 + 3])) > 1e-3)
            planar_on = self.planar_max > 0.0 and bool(torch.max(torch.abs(obs[0, self.cmd + 1:self.cmd + 3])) > self.planar_max)
            if pose_on or planar_on or float(c.item()) < self.rev_min:
                c = torch.full_like(c, self.force_c)
        vw = (self.wg * obs[0, self.widx].abs().mean()).reshape(1)
        # episode start = history backfilled: all 6 joint_pos frames identical (never true with sensor
        # noise afterwards; the command block alone is NOT used: a constant command looks backfilled too)
        blk = obs[:, self.jp_lo:self.jp_hi].reshape(-1, self.H, 16)
        backfill = bool(torch.max(torch.abs(blk - blk[:, -1:, :])) == 0)
        if backfill or float(self.started.item()) == 0.0:
            self.smem.copy_(c)
        else:
            self.smem.copy_(torch.maximum(c, torch.minimum(self.smem, torch.maximum(vw, self.smem - self.dec))))
        self.started.fill_(1.0)
        if self.sw:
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
        else:
            f = ((self.smem - self.lo) / (self.hi - self.lo)).clamp(0.0, 1.0)
            w = f * f * (3.0 - 2.0 * f)
        self.w_last.copy_(w)
        return (1.0 - w) * a_s + w * a_f

    @torch.jit.export
    def weight(self) -> torch.Tensor:
        return self.w_last

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.w_last.fill_(-1.0)
        self.slow.reset()
        self.fast.reset()


slow = torch.jit.load(str(slow_dir / "policy.pt"), map_location="cpu")
fast = torch.jit.load(str(fast_dir / "policy.pt"), map_location="cpu")
m = torch.jit.script(LowSpeedRouter(slow, fast).eval())
out.mkdir(parents=True, exist_ok=True)
m.save(str(out / "policy.pt"))
src = fast_dir if a.deploy_from == "fast" else slow_dir
shutil.copy(src / "deploy.yaml", out / "deploy.yaml")
if (src / "agent.yaml").exists():
    shutil.copy(src / "agent.yaml", out / "agent.yaml")
print("wrote", out / "policy.pt", vars(a))
