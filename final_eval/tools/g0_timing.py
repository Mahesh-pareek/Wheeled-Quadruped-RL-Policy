"""G0: single-thread time per stateful call and trace/ONNX survivability for each final.pt.

    python -I g0_timing.py <out.json> name=path [name=path ...]
Observation: 360 = 6 frames x [cmd 3 | ang_vel 3 | gravity 3 | joint_pos 16 | joint_vel 16 | last_action 16 | pose 3],
term-major oldest first. Commands follow a scripted drive; other terms are small noise around a level stance.
Times the call only (torch.no_grad, batch 1). 200 warm-up calls, then 3,000 timed calls.
"""
import json, sys, time
from pathlib import Path

import torch

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
SEG = [(0, 0, 0, 100), (8.5, 0, 0, 900), (0, 0, 0, 400), (0, 0.5, 0, 300), (0, 0, 1.0, 300), (1.2, 0.5, 0, 300),
       (-1.0, 0, 0, 300), (3.0, 0, 0.8, 400)]          # 3,000 calls: dash, brake, strafe, spin, moving strafe, reverse, turn


def seq(seed=0):
    g = torch.Generator().manual_seed(seed)
    for vx, vy, wz, n in SEG:
        for _ in range(n):
            x = 0.02 * torch.randn(1, 360, generator=g)
            for f in range(6):
                x[0, 3 * f:3 * f + 3] = torch.tensor([vx, vy, wz])
                x[0, 36 + 3 * f + 2] = -1.0
            yield x


def time_model(m):
    with torch.no_grad():
        m.reset()
        for x in list(seq(1))[:200]:
            m(x)
        m.reset()
        xs, ts = list(seq(0)), []
        for x in xs:
            t0 = time.perf_counter_ns(); m(x); ts.append((time.perf_counter_ns() - t0) / 1e6)
    t = torch.tensor(ts)
    q = lambda p: float(torch.quantile(t, p))
    return {"mean": float(t.mean()), "p50": q(.5), "p95": q(.95), "p99": q(.99), "max": float(t.max()),
            "over_10ms": int((t > 10).sum()), "n": len(ts)}


def replay(m):
    m.reset(); out = []
    with torch.no_grad():
        for x in seq(0):
            out.append(m(x))
    return torch.cat(out)


# No trace check: torch.jit.trace on a loaded ScriptModule returns the same object, so it tests nothing.
# A real trace needs the Python source tree, which a converter given only the .pt does not have.


def onnx_check(path, out):
    try:
        import onnx  # noqa: F401
    except ImportError:
        return {"onnx": "onnx package not installed"}
    try:
        torch.onnx.export(torch.jit.load(path), (next(seq(0)),), str(out), dynamo=False)
        return {"onnx": "exported (state and branches not checked)"}
    except Exception as e:  # noqa: BLE001
        return {"onnx": f"failed: {str(e).splitlines()[0][:160]}"}


if __name__ == "__main__":
    res = {}
    for arg in sys.argv[2:]:
        name, path = arg.split("=", 1)
        m = torch.jit.load(path)
        r = {"params": sum(p.numel() for p in m.parameters()), **time_model(m)}
        a, b = replay(m), replay(torch.jit.load(path))
        r["replay_deterministic"] = bool(torch.equal(a, b))     # reset() restores the start state exactly
        r.update(onnx_check(path, Path(sys.argv[1]).with_name(f"{name}.onnx")))
        res[name] = r
        print(name, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}), flush=True)
    Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
