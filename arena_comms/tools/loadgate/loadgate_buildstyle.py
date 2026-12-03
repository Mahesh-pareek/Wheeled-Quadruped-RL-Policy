"""Per-step, build-style evaluation of a load-gate fit on extracted LG runs (pc-a, 3 Dec).

Copies SpeedBands.load_update: the buffer count resets on the first step, whenever the command the gate sees (the build's
ramped command `lgc`, recorded per step by loadgate_replay_lgc as analysis/lgc_build.npy) changes, or while it is < 4 m/s;
the score is evaluated every step once W rows are in; the flag latches. Use it to compare window lengths / thresholds
without rebuilding the policy.

LG_GX=build uses the build's own grav_x (tilt estimator, recorded as gx_build.npy) instead of obs[6].
Usage: python loadgate_buildstyle.py <fit.npz | loadgate_v1.json> <W> <dir>/LG_loadgate [<dir2>/LG_loadgate ...] [--margin m]
fit.npz = loadgate_fit.py output (base, sd, w with the bias last, thr = max train-negative score).
"""
import glob, json, os, sys, numpy as np
args = sys.argv[1:]; margin = 0.0
if "--margin" in args: i = args.index("--margin"); margin = float(args[i + 1]); del args[i:i + 2]
spec, W, dirs = args[0], int(args[1]), args[2:]
FEATS = ["thigh_pos_share", "calf_mean", "calf_ext_share", "wheel_ripple", "thigh_rms", "calf_rms", "grav_x", "gyro_y_rms"]
if spec.endswith(".json"):
    d = json.load(open(spec)); CMDS = np.array(d["cmd_table"]); base = np.array([d["base"][f] for f in FEATS]).T
    sd = np.array([d["sd"][f] for f in FEATS]).T; w = np.array([d["weights"][f] for f in FEATS] + [d["bias"]]); thr = d["threshold"]
else:
    z = np.load(spec); CMDS, base, sd, w, thr = z["cmds"], z["base"], z["sd"], z["w"], float(z["thr"])
thr += margin
TH, CA, WH, CV = [26, 30, 34, 38], [11, 15, 19, 23], [28, 32, 36, 40], [27, 31, 35, 39]
def score(o, c):
    th = o[:, TH] * 20; ca = o[:, CA]; wh = o[:, WH] * 20; cv = o[:, CV] * 20
    f = np.array([(th > 0).mean(), ca.mean(), (ca > 0).mean(), wh.std(axis=0).mean(), np.sqrt((th ** 2).mean()),
                  np.sqrt((cv ** 2).mean()), o[:, 6].mean(), np.sqrt(((o[:, 4] * 4) ** 2).mean())])
    b = np.array([np.interp(c, CMDS, base[:, j]) for j in range(8)]); s = np.array([np.interp(c, CMDS, sd[:, j]) for j in range(8)])
    return float(((f - b) / np.maximum(s, 1e-9)) @ w[:8] + w[8])
R = []
for d in dirs:
    for f in sorted(glob.glob(f"{d}/cases/*/analysis/obs50.npz")):
        g = f.replace("obs50.npz", "lgc_build.npy")
        if not os.path.exists(g): continue
        z = np.load(f); names = list(z["names"]); o = z["obs"][:, [names.index(f"obs_{i}") for i in range(60)]]; t = z["t"]
        lgc = np.load(g); n = 0; first = None; prev = None
        if os.environ.get("LG_GX") == "build":
            gx = np.load(f.replace("obs50.npz", "gx_build.npy")); o = o.copy(); m_ = min(len(o), len(gx)); o[:m_, 6] = np.nan_to_num(gx[:m_])
        for k in range(min(len(o), len(lgc))):
            c = float(lgc[k])
            if k == 0 or c < 4.0 or (prev is not None and abs(c - prev) > 1e-6): n = 0
            prev = c
            if c < 4.0: continue
            n = min(n + 1, W)
            if n < W: continue
            if score(o[k - W + 1:k + 1], c) > thr: first = float(t[k]); break
        L = json.loads(str(z["label"])); R.append((str(z["scenario"]), L["payload_kg"], first))
neg = [r for r in R if r[1] == 0]; fp = [r for r in neg if r[2] is not None]
print(f"{spec.split('/')[-1]} W={W} thr={thr:.3f}: runs {len(R)}; unloaded flagged {len(fp)}/{len(neg)} {[(r[0], round(r[2], 2)) for r in fp]}")
for kg in (5, 10):
    rs = [r for r in R if r[1] == kg]; fl = [r[2] for r in rs if r[2] is not None]
    by = {c: f"{sum(1 for r in rs if r[0].startswith('A_' + c) and r[2] is not None)}/{sum(1 for r in rs if r[0].startswith('A_' + c))}" for c in ("4p0", "5p0", "6p0", "7p0", "8p5")}
    print(f"  {kg} kg flagged {len(fl)}/{len(rs)}  first flag median {np.median(fl) if fl else float('nan'):.2f}s p90 {np.percentile(fl, 90) if fl else float('nan'):.2f}s  by cmd {by}")
