"""Step 1 of the ONNX port: the root Clamp block of final.pt as two stateless ONNX graphs.

    clamp_in.onnx   (obs[1,360], hist[6,16])            -> o[1,360]          (inner policy fed its own raw past actions)
    clamp_out.onnx  (obs[1,360], hist[6,16], a[1,16])   -> act[1,16], hist'[6,16]

Buffers are copied from the TorchScript Clamp in final.pt, so the maths is the same as blocks.Clamp.forward with the state
(hist) passed in and out instead of held. Parity: final.pt stepped normally vs a loop of clamp_in (ORT) -> a second copy
of final.pt's inner tree (TorchScript) -> clamp_out (ORT), on build.py's 3,072-step sweep and eqcheck.py's inputs.

usage: python -I clamp_onnx.py <final.pt> <out_dir>
"""
import sys, time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from torch import nn

H = 6
BUFS = ("kp", "kd", "default", "scale", "sat", "effort", "tlo", "thi", "vnl", "vcorner", "is_pos", "kn", "legs", "bmargin")


class ClampIn(nn.Module):
    def forward(self, obs, hist):
        return torch.cat([obs[:, :246], hist.reshape(1, -1), obs[:, 246 + 16 * H:]], 1)


class ClampOut(nn.Module):
    def __init__(self, ts):
        super().__init__()
        for k in BUFS:
            self.register_buffer(k, getattr(ts, k).clone())
        self.jv_scale, self.wheel_cap, self.predict = float(ts.jv_scale), float(ts.wheel_cap), float(ts.predict)

    def window(self, dq):
        v = torch.maximum(torch.minimum(dq, self.vcorner), -self.vcorner)
        hi_s = torch.minimum(self.sat * (1.0 - v / self.vnl), self.effort)
        lo_s = torch.maximum(self.sat * (-1.0 - v / self.vnl), -self.effort)
        hi_s = torch.where(self.legs, hi_s, self.wheel_cap * hi_s)
        lo_s = torch.where(self.legs, lo_s, self.wheel_cap * lo_s)
        w = torch.abs(dq) * self.kn
        drive = torch.clamp(torch.minimum(torch.full_like(w, 38.71), 53.34 - 0.9759 * w - 0.04997 * w * w), min=0.0)
        drive = torch.where(w > 24.3, torch.zeros_like(w), drive) * self.kn
        hi = torch.clamp(drive - self.bmargin, min=0.0)
        return torch.where(self.legs, -hi, lo_s), torch.where(self.legs, hi, hi_s)

    def forward(self, obs, hist, a):
        a = torch.where(torch.isfinite(a), a, torch.zeros_like(a))
        hist2 = torch.cat([hist[1:], torch.clamp(a[0:1], -100.0, 100.0)], 0)
        q = self.default + obs[:, 134:150]
        dq = obs[:, 230:246] / self.jv_scale
        if self.predict > 0.0:                      # build-time constant, not a runtime branch
            dq = torch.where(self.legs, dq, dq + self.predict * (dq - obs[:, 214:230] / self.jv_scale))
        lo, hi = self.window(dq)
        t = torch.where(self.is_pos, self.default + a * self.scale, a * self.scale)
        t = torch.maximum(torch.minimum(t, self.thi), self.tlo)
        kp = torch.clamp(self.kp, min=1e-6)
        kd = torch.clamp(self.kd, min=1e-6)
        tmin = torch.where(self.is_pos, q + (lo + self.kd * dq) / kp, dq + lo / kd)
        tmax = torch.where(self.is_pos, q + (hi + self.kd * dq) / kp, dq + hi / kd)
        t = torch.maximum(torch.minimum(t, tmax), tmin)
        b = torch.where(self.is_pos, (t - self.default) / self.scale, t / self.scale)
        return a + 1.0 * (b - a), hist2


def build_sweep():
    """build.py --check inputs (6 episodes x 512 steps, reset per episode)."""
    g = torch.Generator().manual_seed(0); eps = []
    for ep in range(6):
        xs = []
        for t in range(512):
            x = 0.02 * torch.randn(1, 360, generator=g)
            vx = 9.0 * t / 511 if ep % 2 == 0 else 9.0 * (1 - t / 511)
            vy = 0.4 if ep == 2 else 0.0
            wz = 0.5 if ep == 3 else 0.0
            if ep == 4 and t >= 400: vx = -0.8
            for k in range(6):
                x[0, 3 * k:3 * k + 3] = torch.tensor([vx, vy, wz])
                x[0, 36 + 3 * k + 2] = -1.0
                x[0, 342 + 3 * k] = -0.05 if (ep == 5 and 200 <= t < 300) else 0.0
                x[0, 342 + 3 * k + 1] = 0.0; x[0, 342 + 3 * k + 2] = 0.0
            if t % 97 < 4: x[0, 33] = 0.8; x[0, 35] = 0.8
            xs.append(x)
        eps.append(xs)
    return eps


def eq_sweep():
    """eqcheck.py inputs (one 2,850-step episode with larger joint/gyro noise and tilt spikes)."""
    rng = np.random.default_rng(0)
    segs = [(0,0,0,0,2),(1,0,0,0,3),(2,0,0,0,3),(4,0,0,0,3),(6,0,0,0,3),(7.5,0,0,0,3),(8.5,0,0,0,4),(0,0,0,0,3),
            (0,0,1.0,0,3),(0.3,0,-1.0,0,3),(0,0.8,0,0,2),(-1,0,0,0,2),(0,0,0,-0.06,2),(0,0,0,0.05,2),(3,0,0.5,0,3),
            (9,0,0,0,4),(2,0,0,0,3),(5,0,0.6,0,3),(0,0,0,0,2)]
    h = np.zeros((6, 3)); n = 0; xs = []
    for vx, vy, wz, pose, sec in segs:
        for _ in range(int(sec * 50)):
            h = np.roll(h, -1, 0); h[-1] = (vx, vy, wz)
            o = rng.normal(0, 0.3, 360); o[0:18] = h.reshape(-1)
            big = (n % 173) < 6
            o[18:36] = rng.normal(0, 0.1 if not big else 3.0, 18)
            o[36:54] = np.tile([0, 0, -1], 6) + rng.normal(0, 0.02 if not big else 0.3, 18)
            o[357:360] = [pose, 0, 0]
            xs.append(torch.tensor(o, dtype=torch.float32)[None]); n += 1
    return [xs]


def main():
    src, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    ts = torch.jit.load(src).eval()
    cin, cout = ClampIn().eval(), ClampOut(ts).eval()
    ob, hi, a0 = torch.zeros(1, 360), torch.zeros(H, 16), torch.zeros(1, 16)
    kw = dict(opset_version=18, dynamo=False, do_constant_folding=True)
    torch.onnx.export(cin, (ob, hi), out / "clamp_in.onnx", input_names=["obs", "hist"], output_names=["o"], **kw)
    torch.onnx.export(cout, (ob, hi, a0), out / "clamp_out.onnx", input_names=["obs", "hist", "a"],
                      output_names=["act", "hist_next"], **kw)
    so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
    s_in = ort.InferenceSession(str(out / "clamp_in.onnx"), so, providers=["CPUExecutionProvider"])
    s_out = ort.InferenceSession(str(out / "clamp_out.onnx"), so, providers=["CPUExecutionProvider"])
    torch.set_num_threads(1)
    ref, run = torch.jit.load(src).eval(), torch.jit.load(src).eval()

    for name, eps in (("build.py --check sweep", build_sweep()), ("eqcheck sweep", eq_sweep())):
        worst = 0.0; worst_pt = 0.0; worst_h = 0.0; n = 0; active = 0; t_clamp = []
        for xs in eps:
            ref.reset(); run.reset(); h = np.zeros((H, 16), np.float32)
            for x in xs:
                with torch.no_grad():
                    want = ref(x).numpy()
                    t0 = time.perf_counter()
                    o = s_in.run(None, {"obs": x.numpy(), "hist": h})[0]
                    t_clamp.append(time.perf_counter() - t0)
                    a = run.inner(torch.from_numpy(o))
                    t0 = time.perf_counter()
                    got, h = s_out.run(None, {"obs": x.numpy(), "hist": h, "a": a.numpy()})
                    t_clamp[-1] += time.perf_counter() - t0
                    pt_got, _ = cout(x, torch.from_numpy(np.asarray(h)), a)   # eager copy, sanity only
                worst = max(worst, float(np.abs(got - want).max()))
                worst_h = max(worst_h, float(np.abs(h - ref.hist.numpy()).max()))
                active += int(np.abs(got - a.numpy()).max() > 1e-7); n += 1
        tc = np.array(t_clamp) * 1e3
        print(f"{name}: {n} steps  max|action diff| {worst:.3g}  max|state diff| {worst_h:.3g}  "
              f"clamp moved the action on {active} steps  ORT clamp med/p99 {np.median(tc):.3f}/{np.percentile(tc, 99):.3f} ms")


if __name__ == "__main__":
    main()
