"""Record, per step, what the build's load gate sees (SpeedBands ramped command lgc -> analysis/lgc_build.npy, tilt-estimator
grav_x -> analysis/gx_build.npy) while replaying extracted LG runs through a policy.pt. Same args as loadgate_replay_build.py.
Inputs for loadgate_fit.py / loadgate_buildstyle.py with LG_GX=build."""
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
    first = None; maxdiff = 0.0; LGC = []
    kc = [k for k in B if k.endswith(".lgc")][0]; kb = kc[:-3] + "lgbuf"; kn = kc[:-3] + "lgn"; ki = kc[:-3] + "lgi"; GX = []
    with torch.no_grad():
        for k in range(len(o)):
            fr = [o[max(0, k - 5 + j)] for j in range(6)]
            x = np.concatenate([np.concatenate([fr[j][a:b] for j in range(6)]) for a, b in TERMS])
            a = m(torch.from_numpy(x)[None]).numpy()[0]
            if k + 1 < len(o): maxdiff = max(maxdiff, float(np.abs(a - o[k + 1, 41:57]).max()))
            LGC.append(float(B[kc].item()))
            GX.append(float(B[kb][(int(B[ki].item()) - 1) % 100, 9]) if B[kn].item() > 0 else np.nan)
            if first is None and float(B[key].item()) > 0: first = float(t[k])
    np.save(f.replace("obs50.npz", "lgc_build.npy"), np.array(LGC, dtype=np.float32))
    np.save(f.replace("obs50.npz", "gx_build.npy"), np.array(GX, dtype=np.float32))
    sid = str(z["scenario"]); kg = json.loads(str(z["label"]))["payload_kg"]
    print(os.path.basename(os.path.dirname(os.path.dirname(f))), sid, kg, "flag_t", first, "act_maxdiff", round(maxdiff, 5), flush=True)
