"""Same-metric comparison of capped builds on LV_capcmp (pc-a, 4 Dec).
Usage: python capcmp.py <pull_dir> <label> [<label> ...]   (labels without @sNN; seeds '', @s43, @s44 are pooled)
Fixed-command cases (stand 0-2 s, command from 2 s, 12 s): mean vx over 6-12 s, best 2 s rolling mean, share of
physics samples x wheels above 35 rad/s over 2-12 s, run peak. Ramp: per command step, vx and share over the last 0.6 s."""
import glob, sys, json, numpy as np, collections
D = sys.argv[1]; LABS = sys.argv[2:]; import os; SUITE = os.environ.get("SUITE", "LV_capcmp")
def cases(lab):
    out = collections.defaultdict(list)
    for s in ("", "@s43", "@s44"):
        for f in glob.glob(f"{D}/{lab}{s}/{SUITE}/cases/*/analysis/obs50.npz"):
            z = np.load(f); out[str(z["scenario"])].append(z)
    return out
def roll2(v, t):
    dt = np.median(np.diff(t)); k = max(1, int(round(2.0 / dt)))
    return np.convolve(v, np.ones(k) / k, mode="valid").max() if len(v) >= k else np.nan
rows = {}
for lab in LABS:
    C = cases(lab); R = {}
    for sid, Z in sorted(C.items()):
        if sid.startswith("F_") or sid.startswith("S_"):
            m, b, fr, pk, fell = [], [], [], [], 0
            for z in Z:
                t, vx = z["t"], z["vx"]; w = (t >= 6) & (t < 12)
                m.append(vx[w].mean() if w.any() else np.nan); b.append(roll2(vx[t >= 2], t[t >= 2]))
                if "wheel_frac35" in z:
                    a = t >= 2; fr.append(float(z["wheel_frac35"][a].mean())); pk.append(float(z["wheel_peak_run"]))
                fell += bool(z["fell"])
            R[sid] = dict(n=len(Z), mean612=np.nanmean(m), best2=np.nanmean(b), frac35=np.mean(fr) if fr else np.nan,
                          peak=np.max(pk) if pk else np.nan, fell=fell)
        elif sid.startswith("R_"):
            steps = collections.defaultdict(lambda: [[], []])
            for z in Z:
                t, vx, cmd = z["t"], z["vx"], z["obs"][:, list(z["names"]).index("cmd_vx")]
                for c in (3.0, 4.0, 4.6, 5.0, 6.0, 7.0, 8.0, 8.5):
                    idx = np.where(np.abs(cmd - c) < 2e-2)[0]
                    if len(idx) == 0: continue
                    e = idx[-1] + 1; s0 = max(idx[0], e - 30)   # last 0.6 s at 50 Hz
                    steps[c][0].append(vx[s0:e].mean())
                    if "wheel_frac35" in z: steps[c][1].append(float(z["wheel_frac35"][s0:e].mean()))
            R["ramp"] = {c: (np.mean(v[0]), np.mean(v[1]) if v[1] else np.nan) for c, v in sorted(steps.items())}
    rows[lab] = R
print("## from rest, fixed command: mean vx 6-12 s / best 2 s / share of wheel samples > 35 rad/s (2-12 s) / peak; falls")
print("| case | " + " | ".join(LABS) + " |"); print("|---" * (len(LABS) + 1) + "|")
for sid in ("F_4p0", "F_4p5", "F_5p0", "F_6p0", "F_7p0", "F_8p5", "S_6_shove250"):
    cells = []
    for lab in LABS:
        r = rows[lab].get(sid)
        cells.append("-" if not r else f"{r['mean612']:.2f} / {r['best2']:.2f} / {100*r['frac35']:.1f} % / {r['peak']:.0f}" + (f" / fell {r['fell']}" if r['fell'] else ""))
    print(f"| {sid} | " + " | ".join(cells) + " |")
print("\n## ramp 0 -> 8.5: vx / share > 35 over the last 0.6 s at each command")
print("| cmd | " + " | ".join(LABS) + " |"); print("|---" * (len(LABS) + 1) + "|")
for c in (3.0, 4.0, 4.6, 5.0, 6.0, 7.0, 8.0, 8.5):
    print(f"| {c} | " + " | ".join("-" if c not in rows[l].get("ramp", {}) else f"{rows[l]['ramp'][c][0]:.2f} / {100*rows[l]['ramp'][c][1]:.0f} %" for l in LABS) + " |")
