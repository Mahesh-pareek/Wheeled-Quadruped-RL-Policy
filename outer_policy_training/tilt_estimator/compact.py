"""compact.py <results dir>...: streams/policy.csv -> streams/ep.npz (obs frame 60 + true quaternion), then delete the CSV."""
import glob, os, sys, numpy as np
for d in sys.argv[1:]:
    for f in glob.glob(f"{d}/cases/*/streams/policy.csv"):
        h = open(f).readline().strip().split(","); ix = {k: i for i, k in enumerate(h)}
        A = np.loadtxt(f, delimiter=",", skiprows=1, ndmin=2, usecols=[ix[f"obs_{i}"] for i in range(60)] + [ix[k] for k in ("quat_w", "quat_x", "quat_y", "quat_z")])
        np.savez_compressed(f[:-10] + "ep.npz", obs=A[:, :60].astype(np.float32), quat=A[:, 60:].astype(np.float32)); os.remove(f)
