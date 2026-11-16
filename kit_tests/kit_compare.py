"""Compare K / RMA / IDH / BOTH / PR14 on the teammate test kits.
Usage: python3 -I kit_compare.py <downloaded kit_tests dir>   (holds kit_<label>/...)
Writes kit_summary.json next to it and prints the tables."""
import csv
import collections
import json
import math
import sys
from pathlib import Path

D = Path(sys.argv[1])
LABELS = ["PR14", "K", "IDH", "RMA", "BOTH"]
OUT = {}


def f(x, nd=2):
    try:
        x = float(x)
        return None if math.isnan(x) else round(x, nd)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- DriveLab grass dash
dash = collections.defaultdict(dict)
for L in LABELS:
    for s in sorted((D / f"kit_{L}/runs/drivelab_grass").glob("*/summary.json")):
        if s.parent.name.endswith("_smoke"):
            continue
        m = json.loads(s.read_text())
        ev = s.parent / "self_collisions/events.json"
        pk = 0.0
        if ev.exists():
            for e in json.loads(ev.read_text())["events"]:
                for p in e["pairs"].values():
                    pk = max(pk, p["max_force_N"])
        dash[s.parent.name][L] = dict(verdict=m["verdict"], t100=m["t_finish_s"], peak_vx=m["peak_vx"],
                                      mean_vx=m["mean_vx_after_5s"], tilt=m["max_tilt_deg"],
                                      selfcol=m["self_collisions"], pairs=m["self_collision_pairs"],
                                      selfcol_peak_N=pk, sat=m["torque_sat_pct"], fell_t=m["fell_t"])
OUT["dash"] = dash
print("\n== DriveLab grass dash (verdict / 100 m time)")
print(f"{'case':34s} " + " ".join(f"{L:>18s}" for L in LABELS))
for case in sorted(dash):
    cells = []
    for L in LABELS:
        r = dash[case].get(L)
        cells.append("-" if not r else f"{r['verdict'][:6]} {r['t100'] if r['t100'] is not None else '':>6}")
    print(f"{case:34s} " + " ".join(f"{c:>18s}" for c in cells))

# ---------------------------------------------------------------- gauntlet
gaunt = {}
for L in LABELS:
    p = D / f"kit_{L}/runs/ledger.jsonl"
    rows = {}
    if p.exists():
        for line in p.read_text().splitlines():
            r = json.loads(line)
            rows[(r["campaign"], r["name"])] = r      # last write wins
    gaunt[L] = rows
keys = sorted(set().union(*[set(v) for v in gaunt.values()]) - {("smoke", "smoke_30m")} | {("smoke", "smoke_30m")})
camp = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
fails = collections.defaultdict(collections.Counter)
differ = []
for k in keys:
    vs = {}
    for L in LABELS:
        r = gaunt[L].get(k)
        if not r:
            continue
        ok = r["verdict"] == "PASS"
        camp[k[0]][L][0] += ok
        camp[k[0]][L][1] += 1
        if not ok:
            fails[L][(r.get("fail") or r["verdict"]).split(":")[0].split(" ")[0]] += 1
        vs[L] = r
    if len({v["verdict"] for v in vs.values()}) > 1:
        differ.append((k, {L: (v["verdict"], v.get("fail"), f(v.get("t_finish_s"))) for L, v in vs.items()}))
OUT["gauntlet"] = dict(by_campaign={c: {L: v for L, v in d.items()} for c, d in camp.items()},
                       fail_kinds={L: dict(c) for L, c in fails.items()},
                       differing=[dict(campaign=k[0], name=k[1], results=v) for k, v in differ])
tot = {L: [sum(camp[c][L][0] for c in camp), sum(camp[c][L][1] for c in camp)] for L in LABELS}
OUT["gauntlet"]["total"] = tot
print("\n== Gauntlet: passed / run, by campaign")
print(f"{'campaign':22s} " + " ".join(f"{L:>8s}" for L in LABELS))
for c in sorted(camp):
    print(f"{c:22s} " + " ".join(f"{camp[c][L][0]:>3d}/{camp[c][L][1]:<4d}" for L in LABELS))
print(f"{'TOTAL':22s} " + " ".join(f"{tot[L][0]:>3d}/{tot[L][1]:<4d}" for L in LABELS))
print("fail kinds:", {L: dict(c) for L, c in fails.items()})
print(f"configs where policies disagree: {len(differ)}")

# grass-only finish times (paired)
g = collections.defaultdict(dict)
for (cp, n), _ in [(k, 0) for k in keys]:
    if cp == "grass":
        for L in LABELS:
            r = gaunt[L].get((cp, n))
            if r and r["verdict"] == "PASS":
                g[n][L] = r["t_finish_s"]
OUT["gauntlet"]["grass_times"] = g

# ---------------------------------------------------------------- envsuite
env = {}
for variant in ("quick", "full_s2"):
    per = {}
    for L in LABELS:
        p = D / f"kit_{L}/analysis/envsuite/{variant}/runs.csv"
        if p.exists():
            per[L] = list(csv.DictReader(p.open()))
    if not per:
        continue
    groups = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))  # ok, n, falls, selfcol
    tests = collections.defaultdict(dict)
    for L, rows in per.items():
        for r in rows:
            gname = f"{r['env']}:{r['group']}"
            s = groups[gname][L]
            s[0] += r["success"] == "True"
            s[1] += 1
            s[2] += r["fall"] == "True"
            s[3] += int(float(r["self_collisions"] or 0)) > 0
            tests[(r["test"], r["seed"])][L] = dict(ok=r["success"] == "True", fall=r["fall"] == "True",
                                                     cause=r["fall_cause"], t100=f(r["t_100m_s"]),
                                                     selfcol=int(float(r["self_collisions"] or 0)),
                                                     m_theta=f(r["m_theta_deg"]), roll_max=f(r["whole_roll_max"]),
                                                     pitch_max=f(r["whole_pitch_max"]), err_vx=f(r["whole_err_vx_rms"], 3),
                                                     cot=f(r["cot"], 3))
    env[variant] = dict(groups={gname: {L: v for L, v in d.items()} for gname, d in groups.items()},
                        tests={f"{t}|s{s}": v for (t, s), v in tests.items()})
    print(f"\n== envsuite {variant}: success / runs  (falls, runs with self-collision)")
    print(f"{'group':26s} " + " ".join(f"{L:>14s}" for L in LABELS))
    tot = {L: [0, 0, 0, 0] for L in LABELS}
    for gname in sorted(groups):
        cells = []
        for L in LABELS:
            v = groups[gname].get(L)
            if v:
                tot[L] = [a + b for a, b in zip(tot[L], v)]
            cells.append("-" if not v else f"{v[0]}/{v[1]} ({v[2]},{v[3]})")
        print(f"{gname:26s} " + " ".join(f"{c:>14s}" for c in cells))
    print(f"{'TOTAL':26s} " + " ".join(f"{f'{t[0]}/{t[1]} ({t[2]},{t[3]})':>14s}" for t in tot.values()))
    env[variant]["total"] = tot
OUT["envsuite"] = env
(D / "kit_summary.json").write_text(json.dumps(OUT, indent=1, default=str))
print(f"\nwrote {D / 'kit_summary.json'}")
