"""Speed-band router: one deploy policy.pt that runs two whole policies and picks by commanded speed (arena r8).

    python -I speed_bands.py <outer_dir> <mid_dir> <out_dir> [--lo 1.5,1.2] [--hi 5.5,5.0] [--decel 3.0] [--fade_s 0.2]

outer = r6 dual+brake (outer router + slow pair + brake ramp): used below --lo and above --hi.
mid   = gallop (push 1.6 -> 2.0): used between them.
Why: per-band arena results (L0a-L6, 2 seeds) - r6 is best below 1.5 m/s and the Stride sprint expert inside it is the
only thing that reaches 8.7 m/s; the gallop has about a quarter of the unsafe runs at 1.5-5.5.

Band variable s = max(cmd_x, s_prev - decel*dt): follows a rising command at once, a falling one at most --decel m/s^2,
so a brake from a sprint does not hand a fast-moving robot straight to the slow net.
Hysteresis: mid when s >= lo_up (1.5) until s < lo_dn (1.2); outer again when s >= hi_up (5.5) until s < hi_dn (5.0).
Outer keeps control when any pose command is non-zero or cmd_x < 0 (r6/the outer router handle pose and reverse).
Selection changes cross-fade the actions linearly over --fade_s. Both policies run every tick, so their internal
heading/brake state stays in step. reset() resets both. weight() returns the mid weight.
"""
import argparse
import shutil
from pathlib import Path

import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("outer"); ap.add_argument("mid"); ap.add_argument("out")
ap.add_argument("--lo", default="1.5,1.2"); ap.add_argument("--hi", default="5.5,5.0")
ap.add_argument("--decel", type=float, default=3.0); ap.add_argument("--fade_s", type=float, default=0.2)
# stall hand-back (r8 stairs fix): the gallop stops dead at a 10 cm step (legs nearly still, wheels spinning).
# leg activity = 1 s EMA of mean |dq| over thighs+calves (rad/s); below --stall_dq after --stall_arm s on the gallop
# -> outer takes over and keeps it until the forward command moves by > 0.3 m/s or leaves the gallop band. 0 = off.
ap.add_argument("--stall_dq", type=float, default=0.0); ap.add_argument("--stall_arm", type=float, default=1.5)
ap.add_argument("--stall_tau", type=float, default=1.0)
a = ap.parse_args()
do, dm = (yaml.safe_load(open(Path(p) / "deploy.yaml")) for p in (a.outer, a.mid))
for k in ("observations", "history_size", "history_layout", "num_one_step_obs", "joint_names", "action_joint_order",
          "actions", "stiffness", "damping", "default_joint_pos", "policy_dt"):
    assert do.get(k) == dm.get(k), f"deploy contracts differ in {k}"
H = int(do["history_size"]); dt = float(do["policy_dt"])
assert H == 6 and int(do["num_one_step_obs"]) == 60 and do["history_layout"] == "term_major_oldest_first"
assert [o["name"] for o in do["observations"]][0] == "velocity_commands"
assert [o["name"] for o in do["observations"]][-1] == "pose_commands"
lo_up, lo_dn = (float(x) for x in a.lo.split(",")); hi_up, hi_dn = (float(x) for x in a.hi.split(","))
assert lo_dn < lo_up < hi_dn < hi_up
names = [o["name"] for o in do["observations"]]
assert names == ["velocity_commands", "base_ang_vel", "projected_gravity", "joint_pos_rel", "joint_vel_rel", "last_action", "pose_commands"]
JV_NEW = H * (3 + 3 + 3 + 16) + (H - 1) * 16      # newest joint_vel_rel frame
JV_SCALE = float([o for o in do["observations"] if o["name"] == "joint_vel_rel"][0]["scale"])
LEGS = [i for i, n in enumerate(do["joint_names"]) if ("thigh" in n or "calf" in n)]
assert len(LEGS) == 8


class SpeedBands(torch.nn.Module):
    def __init__(self, outer, mid):
        super().__init__()
        self.outer = outer
        self.mid = mid
        self.cmd = (H - 1) * 3
        self.pose0 = H * 57 + (H - 1) * 3
        self.jp_lo = H * 9; self.jp_hi = H * 9 + H * 16; self.H = H
        self.lo_up = lo_up; self.lo_dn = lo_dn; self.hi_up = hi_up; self.hi_dn = hi_dn
        self.dv = a.decel * dt
        self.fade = dt / max(a.fade_s, dt)
        self.register_buffer("s", torch.zeros(1))
        self.register_buffer("sel", torch.zeros(1))      # 1 = mid
        self.register_buffer("w", torch.zeros(1))
        self.register_buffer("started", torch.zeros(1))
        self.register_buffer("legidx", torch.tensor([JV_NEW + i for i in LEGS], dtype=torch.long))
        self.jv_scale = JV_SCALE
        self.stall_dq = a.stall_dq
        self.arm_n = int(round(a.stall_arm / dt))
        self.k = dt / max(a.stall_tau, dt)
        self.register_buffer("leg", torch.zeros(1))
        self.register_buffer("on_mid", torch.zeros(1))    # ticks fully on the gallop
        self.register_buffer("stalled", torch.zeros(1))
        self.register_buffer("c_latch", torch.zeros(1))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        a_o = self.outer(obs)
        a_m = self.mid(obs)
        c = float(obs[0, self.cmd].item())
        blk = obs[:, self.jp_lo:self.jp_hi].reshape(-1, self.H, 16)
        backfill = bool(torch.max(torch.abs(blk - blk[:, -1:, :])) == 0)
        first = backfill or float(self.started.item()) == 0.0
        s = c if first else max(c, float(self.s.item()) - self.dv)
        self.s.fill_(s)
        self.started.fill_(1.0)
        pose_on = bool(torch.max(torch.abs(obs[0, self.pose0:self.pose0 + 3])) > 1e-3)
        lg = float(obs[0, self.legidx].abs().mean().item()) / self.jv_scale
        if first:
            self.leg.fill_(lg)
            self.on_mid.fill_(0.0)
            self.stalled.fill_(0.0)
        else:
            self.leg.fill_(float(self.leg.item()) + self.k * (lg - float(self.leg.item())))
        if float(self.stalled.item()) > 0.0:
            if abs(c - float(self.c_latch.item())) > 0.3 or s < self.lo_dn or s >= self.hi_up or pose_on or c < 0.0:
                self.stalled.fill_(0.0)
                self.on_mid.fill_(0.0)
        elif self.stall_dq > 0.0 and float(self.on_mid.item()) >= self.arm_n and float(self.leg.item()) < self.stall_dq:
            self.stalled.fill_(1.0)
            self.c_latch.fill_(c)
        if float(self.stalled.item()) > 0.0:
            self.sel.fill_(0.0)
        elif pose_on or c < 0.0 or s >= self.hi_up:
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
        if float(self.w.item()) >= 1.0:
            self.on_mid.fill_(float(self.on_mid.item()) + 1.0)
        else:
            self.on_mid.fill_(0.0)
        return (1.0 - self.w) * a_o + self.w * a_m

    @torch.jit.export
    def weight(self) -> torch.Tensor:
        return self.w

    @torch.jit.export
    def stall(self) -> torch.Tensor:
        return torch.cat([self.stalled, self.leg])

    @torch.jit.export
    def reset(self):
        self.started.fill_(0.0)
        self.outer.reset()
        self.mid.reset()


o = torch.jit.load(str(Path(a.outer) / "policy.pt"), map_location="cpu")
m = torch.jit.load(str(Path(a.mid) / "policy.pt"), map_location="cpu")
r = torch.jit.script(SpeedBands(o, m).eval())
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
r.save(str(out / "policy.pt"))
for f in ("deploy.yaml", "agent.yaml"):
    if (Path(a.outer) / f).exists():
        shutil.copy(Path(a.outer) / f, out / f)
print("wrote", out / "policy.pt", vars(a))
