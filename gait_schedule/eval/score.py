"""score.py LABEL CASE_ROOT: gait-loop score vs the references (5 Dec; user: "as close as possible to the initial trot under 6,
as close as possible to the gallop sprint above 6, good velocity tracking above 6").
Segments of gait_steps by command: cmd <= 6.0 (incl. the descent back to 6 and 5) -> trot reference L5surf 299
  low = |v - v_trot| + |p_lat - trot| + |p_diag - trot| (nan phase -> 0.5 each)
cmd > 6.0 -> sprint reference (speed-bands/version-9 stride_sprint_above_6p25 alone): gait = |p_lat - spr| + |p_diag - spr| + |fly - spr|,
  track = |v - cmd|; sudden 0->7 counts as a cmd-7 segment (track only).
J = mean(low) + mean(gait) + mean(track); fall -> +10.
Limits (user 5 Dec: "keep things under motor limits and keep the hip tuck in under check"), each a hard gate (+5 if broken):
  leg motor saturation (metrics.json per_joint saturated_frac, worst leg joint, worst case) <= 0.15;
  wheel speed on the ground (contact > 1 N) above 35 rad/s <= 1 % of ground time; hip tuck-in p95 <= 0.20 rad
  (left legs tuck at negative hip angle, right legs at positive; worst leg, worst case). Prints one JSON line."""
import json, os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))          # gaitread.py sits next to this file
from gaitread import analyse
REF = os.environ.get("GAIT_REF", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref"))   # backtester outputs of the two references
def segs(root):
    import glob
    out = {}
    for c in sorted(glob.glob(f"{root}/cases/*/")):
        out["sudden" if "sudden" in c else "steps"] = analyse(c)
    return out
def limits(root):
    import glob
    sat, w_on, w_over, tuck = 0.0, 0, 0, 0.0
    for c in sorted(glob.glob(f"{root}/cases/*/analysis/")):
        pj = json.load(open(c + "metrics.json")).get("per_joint") or {}
        sat = max([sat] + [v.get("saturated_frac", 0) for k, v in pj.items() if "wheel" not in k])
        rows = list(csv.DictReader(open(c + "timeseries_sim.csv")))
        for w in ("FL", "FR", "RL", "RR"):
            for r in rows:
                if float(r[f"cn_{w}_wheel_collision"]) > 1.0:
                    w_on += 1; w_over += abs(float(r[f"dq_{w}_wheel_joint"])) > 35
            sign = -1.0 if w[1] == "L" else 1.0
            t = sorted(max(0.0, sign * float(r[f"q_{w}_hip_joint"])) for r in rows)
            if t:
                tuck = max(tuck, t[int(0.95 * (len(t) - 1))])
    return sat, w_over / max(w_on, 1), tuck
def nz(x, d=0.5):
    return d if x != x else x
def main(label, root):
    cache = f"{REF}/ref.json"
    if os.path.exists(cache):
        ref = json.load(open(cache))
    else:
        ref = {k: segs(f"{REF}/{k}") for k in ("L5surf_299", "pr56sprint")}
        json.dump(ref, open(cache, "w"))
    me = segs(root)
    tr, sp = ref["L5surf_299"]["steps"], ref["pr56sprint"]["steps"]
    low, gait, track, rows = [], [], [], []
    for i, (c, a, b, rate, roll, fly, pl, pd, lab, vx) in enumerate(me["steps"]):
        if c <= 6.0:
            t = tr[i]
            e = abs(vx - t[9]) + abs(nz(pl) - t[6]) + abs(nz(pd) - t[7]); low.append(e)
        else:
            s = sp[i]
            g = abs(nz(pl) - s[6]) + abs(nz(pd) - s[7]) + abs(fly - s[5]); gait.append(g); track.append(abs(vx - c))
        rows.append(f"{c:.2f}:{vx:.2f}{lab[0]}")
    sud = me.get("sudden", [])
    for c, a, b, rate, roll, fly, pl, pd, lab, vx in sud:
        track.append(abs(vx - c))
    fell = 0
    p = f"{root}/summary.csv"
    if os.path.exists(p):
        fell = sum(r.get("fell", "False") == "True" for r in csv.DictReader(open(p)))
    m = lambda x: sum(x) / max(len(x), 1)
    sat, w35, tuck = limits(root)
    gates = {"motor": sat <= 0.15, "wheel35": w35 <= 0.01, "hip_tuck": tuck <= 0.20}
    J = m(low) + m(gait) + m(track) + 10 * fell + 5 * sum(not g for g in gates.values())
    print(json.dumps({"label": label, "J": round(J, 3), "low": round(m(low), 3), "gait": round(m(gait), 3),
                      "track": round(m(track), 3), "fell": fell,
                      "sat": round(sat, 3), "w35": round(w35, 4), "tuck95": round(tuck, 3),
                      "gates_ok": all(gates.values()), "failed": [k for k, g in gates.items() if not g], "steps": " ".join(rows),
                      "sudden_v": round(sud[0][9], 2) if sud else None}))
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
