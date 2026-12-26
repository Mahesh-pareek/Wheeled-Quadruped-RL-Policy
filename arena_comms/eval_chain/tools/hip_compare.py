import json, glob, sys, os, collections, numpy as np
D = sys.argv[1]; POLS = sys.argv[2:]
def runs(pol):
    R = []
    for s in ("", "@s43", "@s44"):
        f = f"{D}/hip_hipobs_{pol}{s}.jsonl"
        if os.path.exists(f): R += [json.loads(l) for l in open(f)]
    return R
def scores(pol):
    out = collections.defaultdict(lambda: collections.Counter())
    for s in ("", "@s43", "@s44"):
        f = f"{D}/scores_hipobs_{pol}{s}.jsonl"
        if not os.path.exists(f): continue
        for l in open(f):
            d = json.loads(l); c = out[d["suite"]]
            c["n"] += d["n"]; c["fell"] += d["fell"]; c["unsafe"] += d["n"] - d["safe"]; c["tilt17"] += d.get("tilt17_runs") or 0
            c["low"] += d.get("low_height_runs") or 0 if isinstance(d.get("low_height_runs"), int) else 0
            vt = d.get("vx_track") or {}
            if isinstance(vt, dict) and vt.get("vx_settled_abs_mean") is not None:
                c["vxerr_sum"] += vt["vx_settled_abs_mean"]; c["vxerr_k"] += 1
            c["vx_sum"] += d.get("vx_mean") or 0; c["vx_k"] += 1
    return out
GROUPS = [("flat LG unloaded", lambda r: r["suite"] == "LG_loadgate" and "_none" in r["scenario"]),
          ("LG 10 kg", lambda r: r["suite"] == "LG_loadgate" and "10kg" in r["scenario"]),
          ("LG disturb (B_)", lambda r: r["suite"] == "LG_loadgate" and r["scenario"].startswith("B_")),
          ("L1 shoves x5", lambda r: r["suite"].startswith("L1_")),
          ("L2 brake topheavy", lambda r: r["suite"] == "L2_brake_topheavy"),
          ("L3 rough", lambda r: r["suite"] == "L3_rough_4to7"),
          ("L0a+L0b300", lambda r: r["suite"] in ("L0a", "L0b300")),
          ("ALL", lambda r: True)]
print("## hip tuck-in, per-run max over the run (rad), runs that fell excluded: p50 / p95 / max  [n]")
hdr = "| group | " + " | ".join(POLS) + " |"; print(hdr); print("|---" * (len(POLS) + 1) + "|")
for g, fn in GROUPS:
    row = []
    for p in POLS:
        R = [r for r in runs(p) if fn(r) and not r.get("fell")]
        if not R: row.append("-"); continue
        a = np.array([r["tuck_max"] for r in R]); row.append(f"{np.median(a):.3f} / {np.percentile(a,95):.3f} / {a.max():.2f} [{len(R)}]")
    print(f"| {g} | " + " | ".join(row) + " |")
print("\n## tuck during turns (|yaw cmd|>0.3) and at |cmd vx|>=4, p95 of per-run max; splay p95; worst leg share")
for p in POLS:
    R = [r for r in runs(p) if not r.get("fell")]
    tt = [r["turn_tuck_max"] for r in R if r["turn_tuck_max"] is not None]; ft = [r["fast_tuck_max"] for r in R if r["fast_tuck_max"] is not None]
    sp = [r["splay_max"] for r in R]; legs = collections.Counter("FL FR RL RR".split()[r["worst_leg"]] for r in R)
    print(f"{p:10s} turn p95 {np.percentile(tt,95):.3f} [{len(tt)}]  fast p95 {np.percentile(ft,95):.3f}  splay p95 {np.percentile(sp,95):.3f}  worst {dict(legs)}")
print("\n## safety per suite (3 seeds summed): fell / unsafe / tilt17 runs / low<0.3 runs, mean settled |vx err|, mean vx")
print("| suite | " + " | ".join(POLS) + " |"); print("|---" * (len(POLS) + 1) + "|")
SC = {p: scores(p) for p in POLS}; suites = sorted(set().union(*[set(SC[p]) for p in POLS]))
tot = {p: collections.Counter() for p in POLS}
for s in suites:
    row = []
    for p in POLS:
        c = SC[p].get(s)
        if not c: row.append("-"); continue
        tot[p].update({k: c[k] for k in ("n", "fell", "unsafe", "tilt17", "low")})
        e = c["vxerr_sum"] / c["vxerr_k"] if c["vxerr_k"] else float("nan"); v = c["vx_sum"] / max(c["vx_k"], 1)
        row.append(f"{c['fell']}/{c['unsafe']}/{c['tilt17']}/{c['low']} e{e:.2f} v{v:.2f}")
    print(f"| {s} | " + " | ".join(row) + " |")
print("| TOTAL | " + " | ".join(f"{tot[p]['fell']}/{tot[p]['unsafe']}/{tot[p]['tilt17']}/{tot[p]['low']} of {tot[p]['n']}" for p in POLS) + " |")
