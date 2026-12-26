"""Wheel-cap screen summary. usage: wc_summary.py <iteration> <variant> ... -> <iteration>/wc_summary.json + .txt
Per variant over the screen blocks (A1 E El G R): wheel peak and share of steps over 35 rad/s (by command band), speed
reached on flat ground by forward command, 100 m dash top speed and time, 8.5 m/s brake nose-down (El, flat), falls."""
import glob, json, sys
from collections import defaultdict
import numpy as np
I = sys.argv[1]; out = {}
fall = lambda m: any(e["severity"] == "fall" for e in m["events"])
def load(v):
    ms = {}
    for f in glob.glob(f"{I}/res_{v}/metrics/*.jsonl"):
        for line in open(f):
            try: m = json.loads(line)
            except Exception: continue
            ms[m["id"]] = m
    return list(ms.values())
for v in sys.argv[2:]:
    ms = load(v); o = dict(runs=len(ms)); out[v] = o
    if not ms: continue
    wk = [m for m in ms if "wheel" in m]
    o["wheel_peak_max"] = max(m["wheel"]["peak"] for m in wk)
    o["wheel_peak_median"] = float(np.median([m["wheel"]["peak"] for m in wk]))
    o["runs_peak_over35_pct"] = round(100 * np.mean([m["wheel"]["peak"] > 35 for m in wk]), 1)
    o["steps_over35_pct_mean"] = round(float(np.mean([m["wheel"]["pct_over35"] for m in wk])), 2)
    band = defaultdict(list)
    for m in wk:
        vx = abs(m["cmd"][0]); b = "<3" if vx < 3 else ("3-5" if vx < 5 else ("5-7" if vx <= 7 else ">7"))
        band[b].append(m["wheel"]["peak"])
    o["wheel_peak_by_cmd"] = {b: dict(max=round(max(x), 1), p50=round(float(np.median(x)), 1), n=len(x)) for b, x in sorted(band.items())}
    flat = [m for m in ms if m["block"] == "A1" and m["terrain"] == "flat" and m["cmd"][1] == 0 and m["cmd"][2] == 0 and m["cmd"][0] > 0]
    sp = defaultdict(list)
    for m in flat:
        if m["achieved"][0] is not None: sp[m["cmd"][0]].append(m["achieved"][0])
    o["flat_speed_by_cmd"] = {f"{k:g}": round(float(np.mean(x)), 2) for k, x in sorted(sp.items())}
    G = [m for m in ms if m["block"] == "G"]
    o["dash"] = dict(top_speed_mean=round(float(np.mean([m["top_speed"] for m in G])), 2) if G else None,
                     t100_mean=round(float(np.mean([m["dash"]["t100"] for m in G if m.get("dash", {}).get("t100")])), 2) if G else None,
                     reached=sum(bool(m.get("dash", {}).get("t100")) for m in G), n=len(G))
    br = [m for m in ms if m["block"] == "El" and m["cmd"][0] == 8.5 and m["terrain"] == "flat" and "brake" in m.get("stability", {})]
    o["brake85_flat_nose_down_max"] = max((m["stability"]["brake"]["nose_down"] for m in br), default=None)
    br2 = [m for m in ms if m["block"] in ("E", "El") and m["cmd"][0] >= 7 and "brake" in m.get("stability", {})]
    o["brake_ge7_nose_down_p90"] = round(float(np.percentile([m["stability"]["brake"]["nose_down"] for m in br2], 90)), 1) if br2 else None
    by = defaultdict(lambda: [0, 0, 0])
    for m in ms:
        b = by[m["block"]]; b[0] += 1; b[1] += m["fell"] is not None; b[2] += fall(m)
    o["by_block_runs_tipped_fallevent"] = dict(by)
    o["total_tipped"] = sum(m["fell"] is not None for m in ms); o["total_fall_event"] = sum(fall(m) for m in ms)
json.dump(out, open(f"{I}/wc_summary.json", "w"), indent=1)
with open(f"{I}/wc_summary.txt", "w") as f:
    for v, o in out.items():
        f.write(f"== {v}: {json.dumps(o)}\n")
print(open(f"{I}/wc_summary.txt").read())
