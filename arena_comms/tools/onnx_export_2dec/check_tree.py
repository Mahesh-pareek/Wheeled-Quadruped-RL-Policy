"""Parity of tree_fn.TreeFn (eager PyTorch) and, with --onnx <file>, of the exported ONNX model, against final.pt.

usage: python -I check_tree.py <final.pt> [--onnx final.onnx] [--only NAME]
Each step compares the action and (eager mode) every state value with final.pt's buffers; prints per-scenario maxima,
the first state key that differs, and how often each rare branch was taken (read from final.pt's own buffers).
"""
import argparse, math, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tree_fn import TreeFn  # noqa: E402

H = 6
WHEELS = [3, 7, 11, 15]


# ------------------------------------------------------------------ observation scenarios
def frame(cmd, gyro, grav, jp, jv, act, pose):
    return dict(cmd=np.asarray(cmd, float), gyro=np.asarray(gyro, float), grav=np.asarray(grav, float),
                jp=np.asarray(jp, float), jv=np.asarray(jv, float), act=np.asarray(act, float),
                pose=np.asarray(pose, float))


def obs_of(ring):
    parts = []
    for key, scale in (("cmd", 1), ("gyro", 0.25), ("grav", 1), ("jp", 1), ("jv", 0.05), ("act", 1), ("pose", 1)):
        parts.append(np.concatenate([f[key] * scale for f in ring]))
    return torch.tensor(np.concatenate(parts), dtype=torch.float32)[None]


def grav_of(pitch_deg, roll_deg):
    p, r = math.radians(pitch_deg), math.radians(roll_deg)
    return np.array([-math.sin(p), math.sin(r) * math.cos(p), -math.cos(r) * math.cos(p)])


def scenario(segs, seed, backfill_at=()):
    """segs: list of dicts (sec + overrides). Builds a consistent 6-frame history; frame 0 (and any step in
    backfill_at) is backfilled like the simulator does at an episode start."""
    rng = np.random.default_rng(seed)
    out, ring, n = [], None, 0
    wheel_v = 0.0
    jp = rng.normal(0, 0.05, 16)
    for sg in segs:
        p = dict(vx=0.0, vy=0.0, wz=0.0, pose=(0, 0, 0), noise=1.0, pitch=0.0, roll=0.0, wheel=None, stuck=False,
                 bias=(0.0, 0.0, 0.0), spike=0.0, tilt_spike=0.0, riser=0.0, nan=False, lr=0.0, still=False)
        p.update(sg)
        for k in range(int(p["sec"] * 50)):
            nz = p["noise"]
            tgt = p["vx"] if p["wheel"] is None else p["wheel"]
            wheel_v = 0.0 if p["stuck"] else wheel_v + float(np.clip(tgt - wheel_v, -0.15, 0.15))
            cmd = [p["vx"], p["vy"], p["wz"]]
            if p["nan"] and k % 7 < 3:
                cmd[0] = float("nan") if k % 2 else 12.0
            gyro = np.array(p["bias"]) + (0.0 if p["still"] else rng.normal(0, 0.15 * nz, 3))
            if p["still"]:
                gyro = gyro + rng.normal(0, 0.002, 3)
            if p["spike"] and rng.random() < p["spike"]:
                gyro = gyro + rng.normal(0, 6.0, 3)
            roll = p["roll"] + (rng.normal(0, 25.0) if p["tilt_spike"] and rng.random() < p["tilt_spike"] else 0.0)
            grav = grav_of(p["pitch"] + rng.normal(0, 1.0 * nz), roll + rng.normal(0, 1.0 * nz))
            if p["still"]:
                grav = grav_of(p["pitch"], p["roll"]) + rng.normal(0, 1e-4, 3)
            jp = jp + (0.0 if p["still"] else rng.normal(0, 0.02 * nz, 16))
            jp = np.clip(jp, -0.6, 0.6)
            if p["riser"] and k % 40 == 0:
                jp[1 + 4 * int(rng.integers(0, 4))] += p["riser"]
            jv = (rng.normal(0, 0.01, 16) if p["still"] else rng.normal(0, 2.0 * nz, 16))
            for i, wi in enumerate(WHEELS):
                side = (1 if i % 2 else -1) * p["lr"]
                jv[wi] = (wheel_v + side) / 0.086 + (0 if p["still"] else rng.normal(0, 0.3))
            act = rng.normal(0, 0.3 * nz, 16)
            f = frame(cmd, gyro, grav, jp, jv, act, p["pose"])
            if ring is None or n in backfill_at:
                ring = [f] * H
            else:
                ring = ring[1:] + [f]
            out.append(obs_of(ring))
            n += 1
    return out


SCENARIOS = {
    "drive": lambda: [scenario([dict(sec=1, still=True, bias=(0.01, -0.005, 0.008)), dict(sec=6, vx=9.0),
                                dict(sec=3, vx=0.0), dict(sec=2, vx=4.5), dict(sec=2, vx=8.0), dict(sec=2, vx=2.0)], 1)],
    "turn": lambda: [scenario([dict(sec=3, wz=1.0), dict(sec=1, wz=0.1), dict(sec=2, vx=1.0, vy=0.5),
                               dict(sec=2, vx=-1.0), dict(sec=2, vx=0.5, pose=(-0.05, 0, 0)), dict(sec=2, vx=3.0, wz=0.6),
                               dict(sec=2, vx=0.2, wz=-1.2)], 2)],
    "stuck": lambda: [scenario([dict(sec=1, vx=1.5), dict(sec=4, vx=1.5, stuck=True, noise=0.05),
                                dict(sec=4, vx=1.5, wheel=2.5, noise=0.3), dict(sec=2, vx=0.0)], 3)],
    "slope": lambda: [scenario([dict(sec=1, vx=2.0, noise=0.3), dict(sec=3, vx=2.0, pitch=16.0, noise=0.3),
                                dict(sec=2, vx=6.0, pitch=16.0, noise=0.3), dict(sec=2, vx=3.0, pitch=8.0, noise=0.3),
                                dict(sec=3, vx=2.5, pitch=16.0, riser=0.45, noise=0.3),
                                dict(sec=2, vx=2.0, pitch=0.0, noise=0.3)], 4)],
    "sprint": lambda: [scenario([dict(sec=4, vx=8.5, noise=0.5), dict(sec=4, vx=8.5, tilt_spike=0.05, spike=0.05),
                                 dict(sec=4, vx=8.5, noise=0.3), dict(sec=2, vx=7.2, roll=19.0),
                                 dict(sec=3, vx=8.5, noise=0.4)], 5)],
    "odd": lambda: [scenario([dict(sec=1, vx=2.0), dict(sec=1, vx=2.0, nan=True), dict(sec=2, vx=5.0),
                              dict(sec=1, vx=5.0, nan=True), dict(sec=2, vx=1.0)], 6, backfill_at=(150, 151, 260))],
    "gyrocal": lambda: [scenario([dict(sec=3, still=True, bias=(0.02, -0.01, 0.015)),
                                  dict(sec=4, vx=2.0, lr=0.05, noise=0.1, bias=(0.02, -0.01, 0.015)),
                                  dict(sec=2, still=True, bias=(0.0, 0.0, 0.03)),
                                  dict(sec=3, vx=7.4, noise=0.4)], 7)],
}


def build_sweep():
    g = torch.Generator().manual_seed(0)
    eps = []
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


ALL = dict(SCENARIOS)
ALL["build_check"] = build_sweep
ALL["eqcheck"] = eq_sweep

COVER = {   # rare branches, read from final.pt's buffers after each step
    "unstick escape": ("inner.inner.inner.inner.phase", lambda v: v[0] > 0),
    "steep climb": ("inner.inner.inner.inner.inner.inner.slope", lambda v: v[0] > 0),
    "riser hold": ("inner.inner.inner.inner.inner.inner.shold", lambda v: v[0] > 0),
    "turn in place": ("inner.inner.inner.inner.inner.inner.turn", lambda v: v[0] > 0),
    "gallop weight>0": ("inner.inner.inner.inner.inner.inner.w", lambda v: v[0] > 0),
    "stride weight>0": ("inner.inner.inner.inner.inner.inner.outer.inner.m.w_last", lambda v: v[0] > 0),
    "slow shove u>0": ("inner.inner.inner.inner.inner.inner.outer.inner.m.slow.u", lambda v: v[0] > 0),
    "stride guard": ("inner.inner.inner.inner.inner.inner.outer.inner.m.fast.m.st", lambda v: v[3] > 0),
    "stride noisy": ("inner.inner.inner.inner.inner.inner.outer.inner.m.fast.m.st", lambda v: v[4] > 0),
    "sprint weight>0": ("inner.inner.inner.inner.inner.inner.outer.inner.m.fast.m.st", lambda v: v[2] > 0),
    "head-hold off (gw<1)": ("inner.inner.inner.inner.inner.gw", lambda v: v[0] < 1),
    "gyro still count": ("inner.inner.inner.n", lambda v: v[0] > 0),
    "brake ramp on": ("inner.inner.inner.inner.inner.inner.outer.rampon", lambda v: v[0] > 0),
    "rise ramp held": ("inner.held", lambda v: v[0] > 0),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("final"); ap.add_argument("--onnx", default=""); ap.add_argument("--only", default="")
    ap.add_argument("--ort-opt", dest="ort_opt", default="all", choices=["all", "none", "basic", "extended"])
    ap.add_argument("--states", action="store_true", help="also compare every state value (eager mode)")
    ap.add_argument("--generic", action="store_true", help="test ts2fn.GenericPolicy instead of tree_fn.TreeFn")
    a = ap.parse_args()
    torch.set_num_threads(1)
    ref = torch.jit.load(a.final).eval()
    if a.generic:
        from ts2fn import GenericPolicy
        fn = GenericPolicy(torch.jit.load(a.final).eval(), [torch.zeros(1, 360)])
        fn.reset_state = lambda S, r: (fn.__dict__.__setitem__("_r", r), S)[1]
        _gstep = fn.step
        fn.step = lambda x, S: _gstep(x, S, fn.__dict__["_r"])
    else:
        fn = TreeFn(torch.jit.load(a.final).eval()).eval()
    sess = None
    if a.onnx:
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.inter_op_num_threads = 1
        if a.ort_opt != "all":
            so.graph_optimization_level = {"none": ort.GraphOptimizationLevel.ORT_DISABLE_ALL, "basic": ort.GraphOptimizationLevel.ORT_ENABLE_BASIC, "extended": ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED}[a.ort_opt]
        from onnx_policy import OnnxPolicy
        pol = OnnxPolicy(a.onnx)          # the deliverable runner (numpy + onnxruntime only)
        sess = pol.sess
    S = dict(fn.init_state)
    flat = None
    names = [a.only] if a.only else list(ALL)
    grand = 0.0
    for name in names:
        eps = ALL[name]()
        worst, worst_s, first_key, steps, cover, tt = 0.0, 0.0, None, 0, {k: 0 for k in COVER}, []
        for xs in eps:
            ref.reset()
            reset = True
            for x in xs:
                with torch.no_grad():
                    want = ref(x)
                    t0 = time.perf_counter()
                    if sess is None:
                        S = fn.reset_state(S, torch.tensor(reset))
                        got, S = fn.step(x, S)
                        got = got.numpy()
                    else:
                        if reset:
                            pol.reset()
                        got = pol.act(x.numpy())[None]
                    tt.append(time.perf_counter() - t0)
                reset = False
                w_ = want.numpy()
                same_nan = np.isnan(got) & np.isnan(w_)
                d = float(np.where(same_nan, 0.0, np.abs(got - w_)).max())
                d = d if d == d else float("inf")
                worst = max(worst, d)
                bufs = dict(ref.named_buffers())
                if sess is None and a.states:
                    for k in fn.keys:
                        u, r = S[k].float(), bufs[k].float()
                        same_nan = torch.isnan(u) & torch.isnan(r)
                        ds = float(torch.where(same_nan, torch.zeros_like(u), (u - r).abs()).max())
                        if not ds <= 0.0 and first_key is None:
                            first_key = (steps, k, ds)
                        worst_s = max(worst_s, ds if ds == ds else float("inf"))
                for k, (bk, f) in COVER.items():
                    if bk in bufs:
                        cover[k] += int(bool(f(bufs[bk].tolist())))
                steps += 1
        grand = max(grand, worst)
        tt = np.array(tt) * 1e3
        print(f"{name:12s} {steps:5d} steps  max|action diff| {worst:.3g}" +
              (f"  max|state diff| {worst_s:.3g}" if (sess is None and a.states) else "") +
              (f"  first state diff: step {first_key[0]} {first_key[1]} ({first_key[2]:.3g})" if first_key else "") +
              f"  step med/p99 {np.median(tt):.2f}/{np.percentile(tt, 99):.2f} ms")
        print("             covered: " + ", ".join(f"{k} {v}" for k, v in cover.items() if v))
    print(f"ALL max|action diff| {grand:.3g}")


if __name__ == "__main__":
    main()
