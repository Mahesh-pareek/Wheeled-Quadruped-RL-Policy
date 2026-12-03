"""Replay extracted LG runs (obs50.npz) through a built policy.pt and read its load flag (SpeedBands lgflag) each step.
Usage: python loadgate_replay_build.py <policy.pt> <dir>/LG_loadgate [case_glob] [shard nshards]
Valid while the build matches the recorded run (prints act_maxdiff = |action - recorded last_action| max; ~1e-4 is exact)."""
import torch, numpy as np, glob, json, sys, os
pol, d = sys.argv[1], sys.argv[2]; pat = sys.argv[3] if len(sys.argv) > 3 else "*"
m = torch.jit.load(pol); m.eval()
B = dict(m.named_buffers()); key = [k for k in B if k.endswith(".lgflag")][0]
TERMS = [(0, 3), (3, 6), (6, 9), (9, 25), (25, 41), (41, 57), (57, 60)]
out = []
sh, ns = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 1)
torch.set_num_threads(1)
for f in sorted(glob.glob(f"{d}/cases/{pat}/analysis/obs50.npz"))[sh::ns]:
    z = np.load(f); names = list(z["names"]); o = z["obs"][:, [names.index(f"obs_{i}") for i in range(60)]].astype(np.float32); t = z["t"]
    m.reset() if hasattr(m, "reset") else None
    m = torch.jit.load(pol); m.eval(); B = dict(m.named_buffers())
    first = None; maxdiff = 0.0
    with torch.no_grad():
        for k in range(len(o)):
            fr = [o[max(0, k - 5 + j)] for j in range(6)]
            x = np.concatenate([np.concatenate([fr[j][a:b] for j in range(6)]) for a, b in TERMS])
            a = m(torch.from_numpy(x)[None]).numpy()[0]
            if k + 1 < len(o): maxdiff = max(maxdiff, float(np.abs(a - o[k + 1, 41:57]).max()))
            if first is None and float(B[key].item()) > 0: first = float(t[k])
    sid = str(z["scenario"]); kg = json.loads(str(z["label"]))["payload_kg"]
    print(os.path.basename(os.path.dirname(os.path.dirname(f))), sid, kg, "flag_t", first, "act_maxdiff", round(maxdiff, 5), flush=True)
