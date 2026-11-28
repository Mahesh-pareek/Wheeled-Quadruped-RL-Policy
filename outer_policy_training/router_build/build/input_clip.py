"""Input-clip wrapper: keeps every observation the policy sees inside the limits the policy was built for.

    python -I router_f2/build/input_clip.py <policy_dir> <out_dir>

<policy_dir> holds policy.pt and deploy.yaml; every limit is read from that deploy.yaml:
  - non-finite values: NaN -> 0, +-inf -> the observation clip (+-100);
  - every observation value: the observation clip (deploy.yaml `observations[*].clip`, +-100);
  - velocity commands (obs[0:18], 6 history frames of vx, vy, wz): `twist_command` ranges
    (vx -1..8.5, vy +-0.5, wz +-1);
  - pose commands (obs[342:360], 6 frames of height offset, pitch, roll): `pose_command` ranges
    (height -0.12..0.03, pitch +-0.15, roll +-0.12);
  - in a frame whose pose command is non-zero, vx is also held to `conditional_command_limits.crouch_pitch_roll`
    (vx +-6), the pose expert's envelope.
Inside these limits the wrapper passes the observation through unchanged, so the actions are bit-identical to the
wrapped policy's. reset() and weight() are forwarded.
"""
import argparse
import shutil
from pathlib import Path

import torch
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("policy_dir")
ap.add_argument("out_dir")
a = ap.parse_args()
src = Path(a.policy_dir)
d = yaml.safe_load(open(src / "deploy.yaml"))

H = int(d["history_size"])
assert d["history_layout"] == "term_major_oldest_first", d["history_layout"]
# per-frame width of each observation term, in deploy.yaml order (the layout this policy was trained with)
widths = {"velocity_commands": 3, "base_ang_vel": 3, "projected_gravity": 3, "joint_pos_rel": 16,
          "joint_vel_rel": 16, "last_action": 16, "pose_commands": 3}
names = [o["name"] for o in d["observations"]]
assert names == list(widths), names
assert sum(widths.values()) == int(d["num_one_step_obs"])
N = H * int(d["num_one_step_obs"])
start, s = {}, 0
for n in names:
    start[n] = s
    s += H * widths[n]
assert s == N

lo = torch.empty(N)
hi = torch.empty(N)
for o in d["observations"]:
    b = start[o["name"]]
    lo[b:b + H * widths[o["name"]]] = float(o["clip"][0])
    hi[b:b + H * widths[o["name"]]] = float(o["clip"][1])
obs_clip = float(hi.max())
tw, pc = d["twist_command"], d["pose_command"]
for k, (key, rng) in enumerate([("vx", tw["lin_vel_x"]), ("vy", tw["lin_vel_y"]), ("wz", tw["ang_vel_z"])]):
    lo[start["velocity_commands"] + k:start["velocity_commands"] + 3 * H:3] = float(rng[0])
    hi[start["velocity_commands"] + k:start["velocity_commands"] + 3 * H:3] = float(rng[1])
for k, rng in enumerate([pc["height_range"], pc["pitch_range"], pc["roll_range"]]):
    lo[start["pose_commands"] + k:start["pose_commands"] + 3 * H:3] = float(rng[0])
    hi[start["pose_commands"] + k:start["pose_commands"] + 3 * H:3] = float(rng[1])
cvx = d["conditional_command_limits"]["crouch_pitch_roll"]["lin_vel_x"]


class InputClip(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m
        self.register_buffer("lo", lo.clone())
        self.register_buffer("hi", hi.clone())
        self.obs_clip = obs_clip
        self.h = H
        self.c0 = start["velocity_commands"]
        self.p0 = start["pose_commands"]
        self.cvx_lo = float(cvx[0])
        self.cvx_hi = float(cvx[1])

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        x = torch.nan_to_num(obs, nan=0.0, posinf=self.obs_clip, neginf=-self.obs_clip)
        x = torch.maximum(torch.minimum(x, self.hi), self.lo)
        pose = x[:, self.p0:self.p0 + 3 * self.h].reshape(-1, self.h, 3)
        posed = (pose != 0.0).any(dim=-1)                                   # (B, H): pose command set in that frame
        vx = x[:, self.c0:self.c0 + 3 * self.h:3]
        vx = torch.where(posed, torch.clamp(vx, self.cvx_lo, self.cvx_hi), vx)
        x = x.clone()
        x[:, self.c0:self.c0 + 3 * self.h:3] = vx
        return self.m(x)

    @torch.jit.export
    def weight(self) -> torch.Tensor:
        return self.m.weight()

    @torch.jit.export
    def reset(self):
        self.m.reset()


m = torch.jit.load(str(src / "policy.pt"), map_location="cpu")
w = torch.jit.script(InputClip(m).eval())
out = Path(a.out_dir)
out.mkdir(parents=True, exist_ok=True)
w.save(str(out / "policy.pt"))
for f in ("deploy.yaml", "agent.yaml"):
    if (src / f).exists():
        shutil.copy(src / f, out / f)
print("wrote", out, {"history": H, "obs": N, "obs_clip": obs_clip, "vx": tw["lin_vel_x"], "vx_with_pose": cvx})
