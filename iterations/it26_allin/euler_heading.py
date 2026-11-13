"""Re-export an it10-feature policy with its heading integrator fed the Euler HEADING rate
instead of the body z-gyro (2026-11-13 root cause, results/research_loop/terrain_drift):

    psi_dot = (w_y sin(phi) + w_z cos(phi)) / cos(theta) = -(w_y g_y + w_z g_z) / (1 - g_x^2)

At the flying-trot gait the roll-pitch oscillation turns the robot with ~zero mean body z-rate,
so the trained feature (integral of w_z - w_z_cmd, gain injected by --add_gI) never sees the
payload drift. The network, its inputs and the command are untouched; only the scalar fed to
the integrator changes.

    .venv/bin/python iterations/it26_allin/euler_heading.py <pkg_dir> <out_dir> [--tau_i 30 --gate_v0 0.3 --sym 0.5]
"""

import argparse
import shutil
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from iterations.it10_heading.export_it10 import SymMLP  # noqa: E402
from iterations.it10_heading.features import HeadingWrapper, speed_gate, step  # noqa: E402
from rsl_rl.modules import MLP  # noqa: E402


class EulerHeadingWrapper(HeadingWrapper):
    def __init__(self, mlp, lp_tau: float = 0.0, **kw):
        super().__init__(mlp, **kw)
        self.grav = 2 * 3 * self.hist + 3 * (self.hist - 1)       # newest projected_gravity frame
        # lp_tau > 0: feed w_z + LPF(psi_dot - w_z) instead of psi_dot, so only the SLOW geometric
        # drift term is added and the high-frequency content (rock kicks, roll/pitch transients) stays
        # the body z-rate the policy was trained on (gate r8/r9: the raw psi_dot feed cost rough-ground
        # margin). lp_tau = 0 keeps the raw feed.
        self.lp_a = float(self.dt / lp_tau) if lp_tau > 0 else 1.0
        self.use_lp = lp_tau > 0
        self.register_buffer("d_lp", torch.zeros(1))

    def forward(self, x):
        blk = x[0, 18:18 + 3 * self.hist].reshape(self.hist, 3)
        backfill = bool((blk - blk[-1:]).abs().max() == 0.0)
        if backfill or self.started.item() == 0.0:
            self.reset()
            self.d_lp.zero_()
        wy = x[0, self.ang_z - 1] / self.ang_scale
        wzb = x[0, self.ang_z] / self.ang_scale
        gx, gy, gz = x[0, self.grav], x[0, self.grav + 1], x[0, self.grav + 2]
        wz = -(wy * gy + wzb * gz) / (1.0 - gx * gx).clamp(min=1e-3)
        if self.use_lp:
            self.d_lp.copy_(self.d_lp + self.lp_a * ((wz - wzb).reshape(1) - self.d_lp))
            wz = wzb + self.d_lp[0]
        cmd = x[0, self.cmd_z]
        v = torch.linalg.vector_norm(x[0, self.cmd_x:self.cmd_x + 2]).reshape(1)
        gate = speed_gate(v, self.gate_v0, self.gate_v1)
        i, e = step(self.i, self.e, gate * (wz - cmd).reshape(1), self.dt, self.tau_i, self.tau_e)
        self.i.copy_(i); self.e.copy_(e)
        f = torch.stack([self.si * i[0], self.se * e[0]]).reshape(1, 2)
        if self.started.item() == 0.0:
            self.fh.copy_(f.repeat(1, self.hist))
        else:
            self.fh.copy_(torch.cat([self.fh[:, 2:], f], dim=1))
        self.started.fill_(1.0)
        return self.mlp(torch.cat([x, self.fh.expand(x.shape[0], -1)], dim=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--tau_i", type=float, default=30.0)
    ap.add_argument("--gate_v0", type=float, default=0.3)
    ap.add_argument("--sym", type=float, default=0.5)
    ap.add_argument("--lp_tau", type=float, default=0.0, help="low-pass the Euler correction [s] (0 = raw psi_dot)")
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    shutil.copytree(src, out)
    sd = torch.load(src / "final_weights.pt", map_location="cpu", weights_only=False)["actor_state_dict"]
    head = {k[4:]: v for k, v in sd.items() if k.startswith("mlp.")}
    hidden = tuple(head[f"{i}.weight"].shape[0] for i in (0, 2, 4))
    mlp = MLP(head["0.weight"].shape[1], 16, hidden, "elu"); mlp.load_state_dict(head); mlp.eval()
    core = SymMLP(mlp, True, a.sym) if a.sym else mlp
    mod = EulerHeadingWrapper(core, lp_tau=a.lp_tau, tau_i=a.tau_i, tau_e=0.5, gate_v0=a.gate_v0)
    for p in mod.parameters():
        p.requires_grad_(False)
    mod = torch.jit.script(mod.eval())
    # parity on a level robot: g = (0, 0, -1) makes psi_dot == w_z, so outputs must match the original
    ref = torch.jit.load(str(src / "policy.pt"))
    g = torch.Generator().manual_seed(0)
    for _ in range(3):
        x = torch.randn(1, 360, generator=g) * 0.3
        x[0, 36:54] = torch.tensor([0.0, 0.0, -1.0]).repeat(6)
        ref.reset(); mod.reset()
        for _k in range(5):
            assert torch.allclose(ref(x), mod(x), atol=1e-5), "level-robot parity failed"
            x[0, 18:36] += 0.01
    mod.reset()
    mod.save(str(out / "policy.pt"))
    print(f"[euler] {out}/policy.pt (tau_i {a.tau_i}, gate_v0 {a.gate_v0}, sym {a.sym}, lp_tau {a.lp_tau}); level parity OK")
