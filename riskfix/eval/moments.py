"""Worst moments of a case (for video evidence): python -I moments.py <case_dir> [...]
one-wheel = longest-loaded single-wheel stance after 2 s; roll / pitch peaks; calf speed peak; worst wheel-behind-hip (front)."""
import csv, glob, sys

import numpy as np

for d in sys.argv[1:]:
    f = glob.glob(f"{d}/**/timeseries_sim.csv", recursive=True)[0]
    h = open(f).readline().strip().split(","); S = np.loadtxt(f, delimiter=",", skiprows=1, ndmin=2)
    t = S[:, 0]; k = max(1, int(round(0.1 / np.median(np.diff(t)))))
    F = np.stack([np.convolve(S[:, h.index(f"cn_{L}_wheel_collision")], np.ones(k) / k, "same") for L in ("FL", "FR", "RL", "RR")])
    M = list(csv.DictReader(open(f"{d}/analysis/mission.csv")))
    g = lambda n: np.array([float(r[n]) for r in M]); tm = g("time_s")
    roll, pitch = np.interp(t, tm, g("roll_deg")), np.interp(t, tm, g("pitch_deg"))
    ok = t > 2
    one = ok & ((F > 20).sum(0) <= 1) & (F.sum(0) > 50)
    calf = np.abs(np.stack([S[:, h.index(f"dq_{L}_calf_joint")] for L in ("FL", "FR", "RL", "RR")])).max(0)
    out = [f"roll {t[ok][np.argmax(np.abs(roll[ok]))]:.2f}s ({roll[ok][np.argmax(np.abs(roll[ok]))]:+.1f})",
           f"pitch+ {t[ok][np.argmax(pitch[ok])]:.2f}s ({pitch[ok].max():+.1f})",
           f"calf {t[ok][np.argmax(calf[ok])]:.2f}s ({calf[ok].max():.1f} rad/s)"]
    if one.any():
        i = np.flatnonzero(one); j = i[np.argmax(np.abs(roll[i]))]
        out.append(f"one-wheel {t[j]:.2f}s (roll {roll[j]:+.1f}, {100 * one[ok].mean():.0f}% of time)")
    print(d.rstrip("/").split("/")[-1], " | ".join(out))
