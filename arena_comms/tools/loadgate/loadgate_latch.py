import glob, json, sys, numpy as np
sys.argv = [sys.argv[0], sys.argv[1], "100"]
exec(open(sys.argv[0].replace("loadgate_latch.py", "loadgate_fit.py")).read().split("# logistic regression")[0])
M = np.load(sys.argv[0].replace("loadgate_latch.py", "loadgate_W100.npz")); w = M["w"]; thr0 = float(M["thr"])
sc = np.c_[Z, np.ones(len(Z))] @ w
t_e = []  # recompute window end times aligned with rows
for seed_, lab in ((42, "lg_v6"), (43, "lg_v6@s43")):
    for f in glob.glob(f"{C}/{lab}/LG_loadgate/cases/*/analysis/obs50.npz"):
        z = np.load(f); names = list(z["names"]); cmdv = z["obs"][:, names.index("cmd_vx")]; t = z["t"]
        for e in range(W, len(t), 10):
            if t[e] < 3.0: continue
            c = cmdv[e - W:e]
            if c.max() - c.min() > 1e-6 or c[0] < 3.99: continue
            t_e.append((f, float(t[e])))
runid = np.array([a for a, _ in t_e]); tend = np.array([b for _, b in t_e])
for margin in (0.0, 0.5, 1.0, 1.5):
    thr = thr0 + margin; R = {}
    for r in np.unique(runid[seed == 43]):
        m = runid == r; i = np.where(m)[0][0]
        fl = sc[m] > thr; first = tend[m][fl].min() if fl.any() else None
        R[r] = (grp[i], kg[i], cmd[i], sid[i], first)
    pos_runs = [v for v in R.values() if v[0] == "A" and v[1] == 10]; neg_runs = [v for v in R.values() if (v[0] == "A" and v[1] == 0) or v[0] == "B"]
    det = [v for v in pos_runs if v[4] is not None]; fp = [v for v in neg_runs if v[4] is not None]
    print(f"margin +{margin:.1f}: 10kg runs flagged {len(det)}/{len(pos_runs)} (median first flag t={np.median([v[4] for v in det]) if det else float('nan'):.1f}s, p90 {np.percentile([v[4] for v in det],90) if det else float('nan'):.1f}s)  unloaded runs ever flagged {len(fp)}/{len(neg_runs)} {sorted(set(v[3] for v in fp))}  5kg runs flagged {sum(1 for v in R.values() if v[1]==5 and v[4] is not None)}/{sum(1 for v in R.values() if v[1]==5)}")
    if margin == 1.0:
        for c in (4.0, 5.0, 6.0, 7.0, 8.5):
            pr = [v for v in pos_runs if v[2] == c]; print(f"     cmd {c}: {sum(1 for v in pr if v[4] is not None)}/{len(pr)} flagged, by config {sorted(set(v[3].split('_',2)[2] for v in pr if v[4] is None))} missed")
