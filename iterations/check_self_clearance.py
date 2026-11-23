"""Compare iterations/self_clearance.py with mj_geomDistance on random joint poses (CPU)."""
import sys, os
import mujoco, numpy as np, torch
sys.path.insert(0, os.getcwd())
from iterations.self_clearance import Clearance, pair_names

m = mujoco.MjModel.from_xml_path("xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml")
d = mujoco.MjData(m)
names = sorted({n for p in pair_names() for n in p})
gid = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in names]
assert min(gid) >= 0
clr = Clearance(names, dtype=torch.float64)
pairs = [(names.index(a), names.index(b)) for a, b in pair_names()]
rng = np.random.default_rng(0)
jr = m.jnt_range.copy(); lim = m.jnt_limited.astype(bool)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
P, A = [], []
ft = np.zeros(6)
for k in range(N):
    d.qpos[:] = m.qpos0
    for j in range(1, m.njnt):
        a = m.jnt_qposadr[j]
        if lim[j]:
            lo, hi = jr[j]
            d.qpos[a] = rng.uniform(lo, hi) if rng.random() < 0.7 else (lo if rng.random() < 0.5 else hi)
        else:
            d.qpos[a] = rng.uniform(-np.pi, np.pi)
    mujoco.mj_kinematics(m, d)
    pos = torch.tensor(d.geom_xpos[gid])[None]; mat = torch.tensor(d.geom_xmat[gid]).reshape(1, -1, 3, 3)
    A.append(clr.gaps(pos, mat)[0].numpy())
    P.append([mujoco.mj_geomDistance(m, d, gid[a], gid[b], 0.10, ft) for a, b in pairs])
A, P = np.array(A), np.array(P)
names_p = pair_names()
kind = np.array(["box" if ("trunk" in a or "thigh" in a or "thigh" in b) else "round" for a, b in names_p])
for lab, sel in (("all", np.ones_like(kind, bool)), ("no boxes", kind == "round"), ("with boxes", kind == "box")):
    a, p = A[:, sel], P[:, sel]
    near = p < 0.05
    e = (a - p)[near]
    print(f"{lab:10s} pairs={sel.sum()} near-samples={near.sum()} err mean={e.mean()*100:+.2f}cm "
          f"p5={np.percentile(e,5)*100:+.2f} p95={np.percentile(e,95)*100:+.2f} max_over={e.max()*100:+.2f} max_under={e.min()*100:+.2f}cm")
# rule-level agreement: min gap per pose
amin, pmin = A.min(1), P.min(1)
print("per-pose min gap: rule<1.5cm  mj=%d  ours=%d  both=%d  ours-misses=%d" % (
    (pmin < .015).sum(), (amin < .015).sum(), ((pmin < .015) & (amin < .015)).sum(), ((pmin < .015) & (amin >= .015)).sum()))
w = np.argsort((A - P).ravel())[:5]
for i in w:
    r, c = divmod(i, A.shape[1]); print("  under", names_p[c], "ours %.3f mj %.3f" % (A[r, c], P[r, c]))
w = np.argsort((A - P).ravel())[-5:]
for i in w:
    r, c = divmod(i, A.shape[1]); print("  over ", names_p[c], "ours %.3f mj %.3f" % (A[r, c], P[r, c]))
print("worst over-estimates where mj < 5 cm (ours says farther than truth):")
E_ = np.where(P < 0.05, A - P, -9)
for i in np.argsort(E_.ravel())[-8:]:
    r, c = divmod(i, A.shape[1]); print("  ", names_p[c], "ours %.4f mj %.4f" % (A[r, c], P[r, c]))
miss = np.where((pmin < .015) & (amin >= .015))[0]
print("rule misses (pose: mj min, ours min):", [(int(i), round(float(pmin[i]), 4), round(float(amin[i]), 4)) for i in miss])
sel = (P > 0.001) & (P < 0.05)
e = (A - P)[sel]
print(f"real near-misses (mj gap 0.1-5 cm, n={sel.sum()}): err mean {e.mean()*100:+.2f} p1 {np.percentile(e,1)*100:+.2f} p99 {np.percentile(e,99)*100:+.2f} max_over {e.max()*100:+.2f} cm (positive = ours reports more room than there is)")
print("poses mj<1.5cm whose min gap ours puts >= D0=2cm (unpenalised):", int(((pmin < .015) & (amin >= .02)).sum()))
