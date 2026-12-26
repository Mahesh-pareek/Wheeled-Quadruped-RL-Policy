import glob, json, os, sys, numpy as np
C = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 100
TH, CA, WH = [26, 30, 34, 38], [11, 15, 19, 23], [28, 32, 36, 40]
FEATS = ["thigh_pos_share", "calf_mean", "calf_ext_share", "wheel_ripple", "thigh_rms", "calf_rms", "grav_x", "gyro_y_rms"]
def feats(o):
    th = o[:, TH] * 20; ca = o[:, CA]; wh = o[:, WH] * 20; cv = o[:, [27, 31, 35, 39]] * 20
    return np.array([(th > 0).mean(), ca.mean(), (ca > np.median(ca)).mean() if False else (ca > 0.0).mean(),
                     wh.std(axis=0).mean(), np.sqrt((th ** 2).mean()), np.sqrt((cv ** 2).mean()),
                     o[:, 6].mean(), np.sqrt(((o[:, 4] * 4) ** 2).mean())])
rows = []
for seed, lab in ((42, "lg_v6"), (43, "lg_v6@s43")):
    for f in glob.glob(f"{C}/{lab}/LG_loadgate/cases/*/analysis/obs50.npz"):
        z = np.load(f); names = list(z["names"]); o = z["obs"][:, [names.index(f"obs_{i}") for i in range(60)]]
        if os.environ.get("LG_GX") == "build":   # the build feeds grav_x from its tilt estimator, not obs[6]
            g = f.replace("obs50.npz", "gx_build.npy")
            if not os.path.exists(g): continue
            gx = np.load(g); o = o.copy(); n_ = min(len(o), len(gx)); o = o[:n_]; o[:, 6] = gx[:n_]
        cmd = z["obs"][:, names.index("cmd_vx")]; t = z["t"]; sid = str(z["scenario"]); L = json.loads(str(z["label"]))
        kg = L["payload_kg"]; grp = "B" if sid.startswith("B_") else "A"
        for e in range(W, len(o), 10):
            if t[e] < 3.0: continue
            c = cmd[e - W:e]
            if c.max() - c.min() > 1e-6 or c[0] < 3.99: continue
            if np.isnan(o[e - W:e, 6]).any(): continue
            rows.append((seed, grp, sid, kg, float(c[0]), feats(o[e - W:e])))
seed = np.array([r[0] for r in rows]); grp = np.array([r[1] for r in rows]); sid = np.array([r[2] for r in rows])
kg = np.array([r[3] for r in rows]); cmd = np.array([r[4] for r in rows]); X = np.array([r[5] for r in rows])
CMDS = np.array([4.0, 5.0, 6.0, 7.0, 8.5])
tr = seed == 42
base = np.array([X[tr & (grp == "A") & (kg == 0) & (cmd == c)].mean(0) for c in CMDS])
sd = np.array([X[tr & (grp == "A") & (kg == 0) & (cmd == c)].std(0) + 1e-6 for c in CMDS])
def resid(Xs, cs):
    b = np.array([[np.interp(c, CMDS, base[:, j]) for j in range(X.shape[1])] for c in cs])
    s = np.array([[np.interp(c, CMDS, sd[:, j]) for j in range(X.shape[1])] for c in cs])
    return (Xs - b) / s
Z = resid(X, cmd)
pos = (grp == "A") & (kg == 10); neg = ((grp == "A") & (kg == 0)) | (grp == "B")
print(f"windows: {len(rows)}  W={W} steps; 10kg {pos.sum()}  negatives {neg.sum()}")
print("single-feature separation (train seed 42): median z of 10 kg vs max z of all negatives")
for j, n in enumerate(FEATS):
    for sgn in (1, -1):
        zp = sgn * Z[tr & pos, j]; zn = sgn * Z[tr & neg, j]
        thr = zn.max(); rec = (sgn * Z[~tr & pos, j] > thr).mean(); fp = (sgn * Z[~tr & neg, j] > thr).sum()
        print(f"  {('+' if sgn > 0 else '-')}{n:16s} 10kg median {np.median(zp):7.2f}  neg max {thr:7.2f}  held-out recall {rec*100:5.1f}%  held-out FP {fp}")
# logistic regression on z-features (train seed 42), threshold = max negative score on train, test on seed 43
Xt = np.c_[Z, np.ones(len(Z))]; y = pos.astype(float); m = tr & (pos | neg)
w = np.zeros(Xt.shape[1])
for _ in range(3000):
    p = 1 / (1 + np.exp(-Xt[m] @ w)); w -= 0.05 * (Xt[m].T @ (p - y[m]) / m.sum() + 1e-3 * w)
sc = Xt @ w; thr = sc[tr & neg].max()
te = ~tr
print(f"\nlogistic on all 8 z-features: threshold {thr:.2f} (= max train negative)")
print(f"  held-out: recall 10 kg {((sc > thr) & te & pos).sum()}/{(te & pos).sum()}  FP on negatives {((sc > thr) & te & neg).sum()}/{(te & neg).sum()}  5 kg flagged {((sc > thr) & te & (kg == 5)).sum()}/{(te & (kg == 5)).sum()}")
for c in CMDS:
    for k in (0, 5, 10):
        mm = te & (grp == "A") & (kg == k) & (cmd == c)
        if mm.sum(): print(f"    cmd {c:3.1f} kg {k:2d}: flagged {100*(sc[mm] > thr).mean():5.1f}%")
for s in sorted(set(sid[grp == "B"])):
    mm = te & (sid == s)
    print(f"    {s:20s} FP {(sc[mm] > thr).sum()}/{mm.sum()}  max score margin {sc[mm].max() - thr:+.2f}")
print("weights:", {n: round(float(v), 3) for n, v in zip(FEATS + ["bias"], w)})
np.savez(sys.argv[3] if len(sys.argv) > 3 else "/dev/null", base=base, sd=sd, w=w, thr=thr, cmds=CMDS, feats=np.array(FEATS))
