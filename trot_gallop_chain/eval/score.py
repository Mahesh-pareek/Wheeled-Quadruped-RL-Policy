"""score.py LABEL CASE_ROOT: gait-loop score vs the references (5 Dec; user: "as close as possible to the initial trot under 6,
as close as possible to the gallop sprint above 6, good velocity tracking above 6").
Segments of gait_steps by command: cmd <= 6.0 (incl. the descent back to 6 and 5) -> trot reference L5surf 299
  low = |v - v_trot| + |p_lat - trot| + |p_diag - trot| (nan phase -> 0.5 each)
cmd > 6.0 -> sprint reference (version 9's stride_sprint_above_6p25 alone): gait = |p_lat - spr| + |p_diag - spr| + |fly - spr|,
  track = |v - cmd|; sudden 0->7 counts as a cmd-7 segment (track only).
J = mean(low) + mean(gait) + mean(track); fall -> +10.
Limits (user 5 Dec: "keep things under motor limits and keep the hip tuck in under check"), each a hard gate (+5 if broken):
  leg motor saturation (worst leg joint, worst case) <= 0.15 at commands <= 6 and <= 0.21 at commands > 6 (user 5 Dec 18:35);
  wheel speed on the ground (contact > 1 N) above 35 rad/s <= 1 % of ground time; hip tuck-in p95 <= 0.20 rad
  (left legs tuck at negative hip angle, right legs at positive; worst leg, worst case). Prints one JSON line."""
import json, os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))          # gait_labeler.py sits next to this file
from gait_labeler import analyse
REF = os.environ.get("GAIT_REF", os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref"))   # backtester outputs of the two references
def segs(root):
    import glob
    out = {}
    for c in sorted(glob.glob(f"{root}/cases/*/")):
        out["sudden" if "sudden" in c else "steps"] = analyse(c)
    return out
def _drive(w):
    # bench leg-actuator driving curve (hip/thigh units), as backtester scripts/_actuator.py bench_drive; braking mirrored
    return 0.0 if w > 24.3 else max(0.0, min(38.71, 53.34 - 0.9759 * w - 0.04997 * w * w))
def limits(root):
    """Returns (sat_lo, sat_hi, w35, tuck): worst leg joint's saturated fraction (|tau_des| beyond the bench window at its
    speed; matches metrics.json saturated_frac exactly) over the samples at forward command <= 6.0 (sat_lo) and > 6.0
    (sat_hi), worst case; wheel overspeed share; hip tuck-in p95."""
    import glob, bisect
    sat_lo, sat_hi, w_on, w_over, tuck = 0.0, 0.0, 0, 0, 0.0
    legs = [f"{l}_{j}_joint" for l in ("FL", "FR", "RL", "RR") for j in ("hip", "thigh", "calf")]
    for c in sorted(glob.glob(f"{root}/cases/*/analysis/")):
        rows = list(csv.DictReader(open(c + "timeseries_sim.csv")))
        pol = list(csv.DictReader(open(c + "timeseries_policy.csv")))
        pt = [float(r["t"]) for r in pol]; pc = [float(r["cmd_vx"]) for r in pol]
        hi_rows = [r for r in rows if pc[max(0, bisect.bisect_right(pt, float(r["t"])) - 1)] > 6.0]
        lo_rows = [r for r in rows if pc[max(0, bisect.bisect_right(pt, float(r["t"])) - 1)] <= 6.0]
        for j in legs:
            k = 2.0 if "calf" in j else 1.0
            for sub, which in ((lo_rows, 0), (hi_rows, 1)):
                if not sub:
                    continue
                f = sum(abs(float(r["tau_des_" + j])) > _drive(abs(float(r["dq_" + j])) * k) * k + 1e-6 for r in sub) / len(sub)
                if which == 0: sat_lo = max(sat_lo, f)
                else: sat_hi = max(sat_hi, f)
        for w in ("FL", "FR", "RL", "RR"):
            for r in rows:
                if float(r[f"cn_{w}_wheel_collision"]) > 1.0:
                    w_on += 1; w_over += abs(float(r[f"dq_{w}_wheel_joint"])) > 35
            sign = -1.0 if w[1] == "L" else 1.0
            t = sorted(max(0.0, sign * float(r[f"q_{w}_hip_joint"])) for r in rows)
            if t:
                tuck = max(tuck, t[int(0.95 * (len(t) - 1))])
    return sat_lo, sat_hi, w_over / max(w_on, 1), tuck
# 5 Dec 18:50 user: "make it go to 6.5 directly from 6; at cmd 6 if it drives at 6.5 then it is good" -> above 6 the
# tracking target is 6.5 m/s whatever the command (6.25-7 and the sudden 0->7); track = |v - 6.5|.
TGT_HI = 6.5
def nz(x, d=0.5):
    return d if x != x else x
def main(label, root):
    cache = f"{REF}/ref.json"
    if os.path.exists(cache):
        ref = json.load(open(cache))
    else:
        ref = {k: segs(f"{REF}/{k}") for k in ("L5surf_299", "v9sprint")}
        json.dump(ref, open(cache, "w"))
    me = segs(root)
    tr, sp = ref["L5surf_299"]["steps"], ref["v9sprint"]["steps"]
    low, gait, track, rows = [], [], [], []
    for i, (c, a, b, rate, roll, fly, pl, pd, lab, vx) in enumerate(me["steps"]):
        if c <= 6.0:
            t = tr[i]
            e = abs(vx - t[9]) + abs(nz(pl) - t[6]) + abs(nz(pd) - t[7]); low.append(e)
        else:
            s = sp[i]
            g = abs(nz(pl) - s[6]) + abs(nz(pd) - s[7]) + abs(fly - s[5]); gait.append(g); track.append(abs(vx - TGT_HI))
        rows.append(f"{c:.2f}:{vx:.2f}{lab[0]}")
    sud = me.get("sudden", [])
    for c, a, b, rate, roll, fly, pl, pd, lab, vx in sud:
        track.append(abs(vx - TGT_HI))
    fell = 0
    p = f"{root}/summary.csv"
    if os.path.exists(p):
        fell = sum(r.get("fell", "False") == "True" for r in csv.DictReader(open(p)))
    m = lambda x: sum(x) / max(len(x), 1)
    sat_lo, sat_hi, w35, tuck = limits(root)
    sat = max(sat_lo, sat_hi)
    # 5 Dec 18:35 user: "for the 6-7 range keep it under 20-21 %" -> motor gate 0.21 at commands > 6, 0.15 at <= 6
    gates = {"motor": sat_lo <= 0.15, "motor_hi": sat_hi <= 0.21, "wheel35": w35 <= 0.01, "hip_tuck": tuck <= 0.20}
    J = m(low) + m(gait) + m(track) + 10 * fell + 5 * sum(not g for g in gates.values())
    # 5 Dec ~18:00 user: "improve the gait above 6 first; in the final policy put both alongside so they merge cleanly"
    # -> Jhi ranks the above-6 (gallop) net: gait gap to the sprint + tracking above 6 + gates (+5 each) + falls (+10).
    Jhi = m(gait) + m(track) + 10 * fell + 5 * sum(not g for g in gates.values())
    print(json.dumps({"label": label, "J": round(J, 3), "Jhi": round(Jhi, 3), "low": round(m(low), 3), "gait": round(m(gait), 3),
                      "track": round(m(track), 3), "fell": fell,
                      "sat": round(sat, 3), "sat_lo": round(sat_lo, 3), "sat_hi": round(sat_hi, 3), "w35": round(w35, 4), "tuck95": round(tuck, 3),
                      "gates_ok": all(gates.values()), "failed": [k for k, g in gates.items() if not g], "steps": " ".join(rows),
                      "sudden_v": round(sud[0][9], 2) if sud else None}))
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
