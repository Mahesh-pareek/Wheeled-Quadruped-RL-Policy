"""gait_labeler.py CASE_DIR [CASE_DIR ...]: gait readout per command segment from a back-tester case (5 Dec, gait schedule).

Contact = wheel-centre height (timeseries_sim foot_z_*) below Z_ON. For every touchdown, the lateral and diagonal phases
(as in gait_sched.py): time since the mate's last touchdown / mean stride period, folded to [0, 0.5]; mates must have
stepped within 1.1 strides. Per segment of constant command (policy timeseries cmd_vx):
  steps/s, rolling share (all four down), flight share (none down), median p_lat, p_diag, and a label:
  trot (p_lat > 0.35, p_diag < 0.15), bound (p_lat < 0.15, p_diag > 0.35), gallop (p_lat < 0.25, p_diag > 0.3, flight > 5 %),
  roll (< 1 step/s), else mixed.
"""
import csv
import sys
from statistics import median

Z_ON = 0.095
LEGS = ["FL", "FR", "RL", "RR"]
LAT, DIAG = [1, 0, 3, 2], [3, 2, 1, 0]


def read(case):
    sim = list(csv.DictReader(open(f"{case}/analysis/timeseries_sim.csv")))
    pol = list(csv.DictReader(open(f"{case}/analysis/timeseries_policy.csv")))
    return sim, pol


def segments(pol):
    seg, cur, t0 = [], None, 0.0
    for r in pol:
        c = round(float(r["cmd_vx"]), 2)
        if c != cur:
            if cur is not None:
                seg.append((t0, float(r["t"]), cur))
            cur, t0 = c, float(r["t"])
    seg.append((t0, float(pol[-1]["t"]), cur))
    return [s for s in seg if s[1] - s[0] >= 1.5]


def analyse(case):
    sim, pol = read(case)
    t = [float(r["t"]) for r in sim]
    down = [[float(r[f"foot_z_{l}_wheel_collision"]) < Z_ON for l in LEGS] for r in sim]
    td = [[] for _ in LEGS]
    for i in range(1, len(sim)):
        for k in range(4):
            if down[i][k] and not down[i - 1][k]:
                td[k].append(t[i])
    tp = [float(r["t"]) for r in pol]; vp = [float(r["v_x"]) for r in pol]
    out = []
    for a, b, c in segments(pol):
        a2 = a + 0.5                                     # skip the first 0.5 s of each segment
        events = {"lat": [], "diag": []}
        n_td = 0
        for k in range(4):
            for j, tk in enumerate(td[k]):
                if not (a2 <= tk < b) or j == 0:
                    continue
                n_td += 1
                Tk = tk - td[k][j - 1]
                for name, mate in (("lat", LAT[k]), ("diag", DIAG[k])):
                    prev = [x for x in td[mate] if x <= tk]
                    if len(prev) < 2:
                        continue
                    Tm = 0.5 * (Tk + (prev[-1] - prev[-2]))
                    d = tk - prev[-1]
                    if not (0.08 < Tm < 1.2) or d >= 1.1 * Tm:
                        continue
                    p = (d / Tm) % 1.0
                    events[name].append(min(p, 1 - p))
        idx = [i for i in range(len(t)) if a2 <= t[i] < b]
        roll = sum(all(down[i]) for i in idx) / max(len(idx), 1)
        fly = sum(not any(down[i]) for i in idx) / max(len(idx), 1)
        rate = n_td / max(b - a2, 1e-6)
        pl = median(events["lat"]) if events["lat"] else float("nan")
        pd = median(events["diag"]) if events["diag"] else float("nan")
        if rate < 1.0:
            lab = "roll"
        elif pl > 0.35 and pd < 0.15:
            lab = "trot"
        elif pl < 0.25 and pd > 0.3 and fly > 0.05:
            lab = "gallop"
        elif pl < 0.15 and pd > 0.35:
            lab = "bound"
        else:
            lab = "mixed"
        vv = [vp[i] for i in range(len(tp)) if a2 <= tp[i] < b]
        vx = sum(vv) / len(vv) if vv else float("nan")
        out.append((c, a, b, rate, roll, fly, pl, pd, lab, vx))
    return out


if __name__ == "__main__":
    for case in sys.argv[1:]:
        print(f"== {case.rstrip('/').split('/')[-1]}")
        print("  cmd   t0-t1        v_x   td/s  roll  fly   p_lat p_diag gait")
        for c, a, b, rate, roll, fly, pl, pd, lab, vx in analyse(case):
            print(f"  {c:4.2f}  {a:5.1f}-{b:5.1f}  {vx:5.2f}  {rate:5.1f}  {roll:.2f}  {fly:.2f}  {pl:5.2f} {pd:5.2f}  {lab}")
