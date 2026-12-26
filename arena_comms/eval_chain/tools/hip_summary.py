"""Per-run hip abduction summary from extracted obs (obs50.npz), pc-a 3 Dec.
Usage: python hip_summary.py <results_dir> <label> [<label> ...]  ->  <results_dir>/hip_<label>.jsonl
Convention (pc-b): hip axis +x; left legs (FL, RL) tuck in at negative angles, right legs (FR, RR) at positive.
obs 9/13/17/21 = hip joint position relative to default (default 0)."""
import glob, json, os, sys, numpy as np
R = sys.argv[1]
for lab in sys.argv[2:]:
    out = open(os.path.join(R, f"hip_{lab}.jsonl"), "w")
    for f in sorted(glob.glob(f"{R}/{lab}/*/cases/*/analysis/obs50.npz")):
        suite = f.split(f"/{lab}/")[1].split("/")[0]; case = f.split("/cases/")[1].split("/")[0]
        z = np.load(f); names = list(z["names"]); o = z["obs"][:, [names.index(f"obs_{i}") for i in range(60)]]
        q = o[:, [9, 13, 17, 21]]; T = np.stack([-q[:, 0], q[:, 1], -q[:, 2], q[:, 3]], 1)
        tuck = T.max(1); splay = (-T).max(1); yaw = np.abs(o[:, 2]); vx = np.abs(o[:, 0])
        cs = os.path.join(os.path.dirname(os.path.dirname(f)), "case_summary.json")
        fell = None
        if os.path.exists(cs):
            d = json.load(open(cs)); fell = d.get("fell")
        turn = yaw > 0.3
        rec = dict(suite=suite, case=case, scenario=str(z["scenario"]), fell=fell, n=int(len(o)),
                   tuck_max=float(tuck.max()), tuck_p50=float(np.median(tuck)), tuck_p95=float(np.percentile(tuck, 95)),
                   splay_max=float(splay.max()), worst_leg=int(np.argmax(T.max(0))),
                   turn_tuck_max=float(tuck[turn].max()) if turn.any() else None,
                   fast_tuck_max=float(tuck[vx >= 4].max()) if (vx >= 4).any() else None,
                   leg_tuck_max=[float(x) for x in T.max(0)])
        out.write(json.dumps(rec) + "\n")
    out.close(); print("wrote", lab, flush=True)
