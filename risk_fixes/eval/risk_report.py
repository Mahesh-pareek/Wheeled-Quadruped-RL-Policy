"""Risk read-out of riskfix risk-suite runs (PR #22 back-tester runs that keep timeseries_sim.csv + timeseries_policy.csv).
  python -I risk_report.py <run_dir> [...]           per-case read-out, as in eval/risk_film/*.txt
  python -I risk_report.py --table <run_dir> [...]   one line of key numbers per case
$PR22 is a PR #22 checkout (the organisers' robot model, for the wheel-under-hip kinematics).

Per case, after the launch (t > 2 s):
  lift = share of moving time with <= 3 wheels carrying > 20 N; LTRp99 = lateral load transfer (1 = tipping);
  hip95 = 95th pct |hip abduction| deg; thigh/calf = 99th pct |joint speed| over the measured-curve corner (9.9 / 4.95 rad/s);
  clip = share of leg-joint samples where the motor could not deliver the requested torque (|des - applied| > 1 N m);
  z = base height mean / min (m), zbob = high-pass rms (mm).
  LTR = (left - right) / total (lateral) and (front - rear) / total (fore-aft); |LTR| = 1 means one side carries everything.
  turn: path radius vs v/omega. brake (command step down): stop distance, time, peak deceleration, sideways drift.
  wheel-hip dx = wheel contact point minus thigh (hip-pitch) joint, + = wheel ahead of the hip (FK with yaw zeroed;
  default stand pose: front -1.2, rear -9.3 cm).
  The last lines give each case's worst roll / pitch / calf-speed / one-wheel moment, to find it in the video."""
import csv
import glob
import os
import sys

import mujoco
import numpy as np

XML = os.path.join(os.environ.get("PR22", "pr22"), "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml")
LEGS = ("FL", "FR", "RL", "RR")


def load(path):
    with open(path) as f:
        head = f.readline().strip().split(",")
    return head, np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)


def circle(x, y):
    """Least-squares circle radius through the path."""
    A = np.column_stack([x, y, np.ones_like(x)])
    c, *_ = np.linalg.lstsq(A, x**2 + y**2, rcond=None)
    return np.sqrt(c[2] + (c[0] / 2) ** 2 + (c[1] / 2) ** 2)


class Case:
    def __init__(self, d):
        self.name = os.path.basename(d.rstrip("/"))
        self.sh, self.S = load(glob.glob(f"{d}/**/timeseries_sim.csv", recursive=True)[0])
        self.ph, self.P = load(glob.glob(f"{d}/**/timeseries_policy.csv", recursive=True)[0])
        self.M = list(csv.DictReader(open(f"{d}/analysis/mission.csv")))
        self.t = self.S[:, 0]
        # contact force arrives in bursts at the 5 ms log rate (chatter); loads are 0.1 s moving averages
        k = max(1, int(round(0.1 / np.median(np.diff(self.t)))))
        self.F = np.stack([np.convolve(self.c(f"cn_{L}_wheel_collision"), np.ones(k) / k, "same") for L in LEGS])

    def c(self, n):
        return self.S[:, self.sh.index(n)]

    def m(self, n):
        return np.array([float(r[n]) for r in self.M])


def motors(c, s, keys):
    """Headline line: safety, speed, tilt, wheel lift, load transfer, hip, joint speed, torque clip, height."""
    F, t = c.F, c.t
    mov = (t > 2) & (F.sum(0) > 50)
    lift = 100 * np.mean((F[:, mov] > 20).sum(0) <= 3)
    ltr = np.abs((F[0] + F[2] - F[1] - F[3]) / (F.sum(0) + 1e-9))[mov]
    hip = np.degrees(np.abs(np.stack([c.c(f"q_{L}_hip_joint") for L in LEGS])))[:, t > 1]
    sp = lambda j, corner: np.percentile(np.abs(np.stack([c.c(f"dq_{L}_{j}_joint") for L in LEGS])), 99) / corner
    legs = [f"{L}_{j}_joint" for L in LEGS for j in ("hip", "thigh", "calf")]
    clip = 100 * np.mean(np.abs(np.stack([c.c(f"tau_des_{n}") - c.c(f"tau_app_{n}") for n in legs])) > 1.0)
    z = c.P[:, c.ph.index("base_z")]; zt = c.P[:, 0] > 2
    zh = z - np.convolve(z, np.ones(25) / 25, "same")
    safe = s["safety_pass"] == "True"
    keys.update({"SAFE|FAIL": "SAFE" if safe else "FAIL", "v2s": f"{float(s['max_sustained_forward_2s_mps']):.2f}",
                 "tilt": f"{float(s['max_tilt_deg']):.1f}", "hip95": f"{np.percentile(hip, 95):.1f}",
                 "calf": f"{sp('calf', 4.95):.2f}", "clip%": f"{clip:.1f}"})
    return (f"{'SAFE' if safe else 'FAIL ' + s['failure_reasons']:5s} v2s {float(s['max_sustained_forward_2s_mps']):4.2f} "
            f"tilt {float(s['max_tilt_deg']):4.1f}  lift {lift:4.1f}%  LTRp99 {np.percentile(ltr, 99) if len(ltr) else 0:.2f}  "
            f"hip95 {np.percentile(hip, 95):4.1f}  thigh {sp('thigh', 9.9):.2f}x calf {sp('calf', 4.95):.2f}x  clip {clip:4.1f}%  "
            f"z {z[zt].mean():.3f}/{z[zt].min():.3f} zbob {1000 * zh[zt][12:-12].std():.1f}")


def stability(c, keys):
    """Tip-over margin from wheel normal forces, roll / pitch, and the turn or brake read-out."""
    F = dict(zip(LEGS, c.F))
    tot = sum(F.values()) + 1e-9
    lat = (F["FL"] + F["RL"] - F["FR"] - F["RR"]) / tot
    lon = (F["FL"] + F["FR"] - F["RL"] - F["RR"]) / tot
    loaded = sum((f > 20).astype(int) for f in F.values())
    t, cmd, vx, wz, roll, pitch = (c.m(n) for n in ("time_s", "cmd_vx_mps", "vx_body_mps", "yaw_rate_radps", "roll_deg", "pitch_deg"))
    x, y = c.m("world_x_m"), c.m("world_y_m")
    ts = c.t; on = (ts > 2) & (tot > 50)   # skip the launch and airborne samples
    keys.update({"1wh%": f"{100 * np.mean(loaded[ts > 2] <= 1):.1f}", "roll": f"{np.abs(roll).max():.1f}",
                 "pitch+": f"{pitch.max():.1f}"})
    line = (f"LTR lat mean {lat[on].mean():+.2f} max|{np.abs(lat[on]).max():.2f}| p99|{np.percentile(np.abs(lat[on]), 99):.2f}|  "
            f"fore-aft mean {lon[on].mean():+.2f} max|{np.abs(lon[on]).max():.2f}|  "
            f"<=2 wheels loaded {100 * np.mean(loaded[ts > 2] <= 2):4.1f}%  1 wheel {100 * np.mean(loaded[ts > 2] <= 1):4.1f}%  "
            f"roll mean {roll[t > 2].mean():+5.1f} max|{np.abs(roll).max():4.1f}|  pitch max {pitch.max():+5.1f} min {pitch.min():+5.1f}")
    cw = float(np.median(c.m("cmd_yaw_radps")))
    if abs(cw) > 0.1:
        k = t > 4
        R = circle(x[k], y[k]); v, w = vx[k].mean(), wz[k].mean()
        line += (f"\n      turn: cmd vx {cmd.max():.1f} wz {cw:.2f} -> vx {v:.2f} wz {w:.2f} vy {c.m('vy_body_mps')[k].mean():+.2f}; "
                 f"radius {R:.2f} m (cmd v/w {cmd.max() / cw:.2f}, actual v/w {v / w:.2f}); lateral accel {v * w:.1f} m/s^2")
    drop = np.flatnonzero(np.diff(cmd) < -0.5)
    if len(drop):
        i0 = drop[0] + 1; v0 = vx[i0]
        st = np.flatnonzero((t > t[i0]) & (np.abs(vx) < 0.2))
        i1 = st[0] if len(st) else len(t) - 1
        dist = np.hypot(x[i1] - x[i0], y[i1] - y[i0])
        dv = np.gradient(vx, t); w = (t >= t[i0]) & (t <= t[i1] + 0.5)
        ab = ts >= t[i0]
        keys["drift"] = f"{abs(y[-1] - y[i0]):.2f}"
        line += (f"\n      brake @ {t[i0]:.1f}s from {v0:.2f} m/s: stopped in {t[i1] - t[i0]:.2f} s, {dist:.1f} m; "
                 f"peak decel {-dv[w].min():.1f} m/s^2 (mean {v0 / max(t[i1] - t[i0], 1e-3):.1f}); "
                 f"pitch during brake {pitch[w].min():+.1f}..{pitch[w].max():+.1f}; fore-aft LTR max {lon[ab & (tot > 50)].max():+.2f}; "
                 f"rear wheels < 20 N {100 * np.mean(((F['RL'] < 20) & (F['RR'] < 20))[ab]):.1f}%; "
                 f"overshoot back {min(vx[t > t[i1]].min(), 0) if (t > t[i1]).any() else 0:+.2f} m/s; drift {abs(y[-1] - y[i0]):.2f} m")
    return line


def wheel_hip(c, m, data, keys):
    """Mean fore-aft wheel contact point relative to the hip-pitch joint while the wheel carries > 20 N, in cm."""
    ph, P, sh, S = c.ph, c.P, c.sh, c.S
    idx = np.clip(np.searchsorted(c.t, P[:, ph.index("t")]), 0, len(c.t) - 1)
    jq = {m.joint(j).name: m.jnt_qposadr[j] for j in range(m.njnt) if m.jnt_type[j] == 3}
    qcols = {n: sh.index(f"q_{n}") for n in jq if f"q_{n}" in sh}
    cn = {L: sh.index(f"cn_{L}_wheel_collision") for L in LEGS}
    r = m.geom_size[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "FL_wheel_collision"), 0]
    dx = {L: [] for L in LEGS}
    for k, i in enumerate(idx):
        data.qpos[:] = m.qpos0
        data.qpos[2] = P[k, ph.index("base_z")]
        q = np.zeros(4)
        mujoco.mju_euler2Quat(q, np.array([P[k, ph.index("roll")], P[k, ph.index("pitch")], 0.0]), "XYZ")
        data.qpos[3:7] = q
        for n, col in qcols.items():
            data.qpos[jq[n]] = S[i, col]
        mujoco.mj_kinematics(m, data)
        for L in LEGS:
            if S[i, cn[L]] < 20:
                continue
            w = data.xpos[m.body(f"{L}_wheel").id] - np.array([0, 0, r])
            dx[L].append(w[0] - data.xanchor[m.joint(f"{L}_thigh_joint").id][0])
    mean = {L: f"{100 * np.mean(v):+5.1f}" for L, v in dx.items() if v}
    keys.update({f"{L}dx": mean[L].strip() for L in ("FL", "RL") if L in mean})
    return "wheel-hip dx cm: " + "  ".join(f"{L} {v}" for L, v in mean.items())


def moments(c):
    """Worst moments of a case, for the video: roll / pitch peaks, calf speed peak, the most-rolled one-wheel stance."""
    t, F = c.t, c.F
    tm = c.m("time_s")
    roll, pitch = np.interp(t, tm, c.m("roll_deg")), np.interp(t, tm, c.m("pitch_deg"))
    ok = t > 2
    one = ok & ((F > 20).sum(0) <= 1) & (F.sum(0) > 50)
    calf = np.abs(np.stack([c.c(f"dq_{L}_calf_joint") for L in LEGS])).max(0)
    out = [f"roll {t[ok][np.argmax(np.abs(roll[ok]))]:.2f}s ({roll[ok][np.argmax(np.abs(roll[ok]))]:+.1f})",
           f"pitch+ {t[ok][np.argmax(pitch[ok])]:.2f}s ({pitch[ok].max():+.1f})",
           f"calf {t[ok][np.argmax(calf[ok])]:.2f}s ({calf[ok].max():.1f} rad/s)"]
    if one.any():
        i = np.flatnonzero(one); j = i[np.argmax(np.abs(roll[i]))]
        out.append(f"one-wheel {t[j]:.2f}s (roll {roll[j]:+.1f}, {100 * one[ok].mean():.0f}% of time)")
    return f"{c.name} " + " | ".join(out)


TABLE = ("SAFE|FAIL", "v2s", "tilt", "1wh%", "roll", "pitch+", "hip95", "calf", "clip%", "drift", "FLdx", "RLdx")


def report(run, m, data, table):
    summ = {r["scenario_id"]: r for r in csv.DictReader(open(f"{run}/summary.csv"))}
    lines, rows, notes = [f"== {os.path.basename(run.rstrip('/'))}"], [], []
    for d in sorted(glob.glob(f"{run}/cases/*/")):
        c = Case(d)
        name = c.name[5:-5]   # 0001_<scenario>_t001
        s = next((v for k, v in summ.items() if k == name or name.startswith(k.replace(".", "-"))), None)
        if s is None:
            s = next(v for v in summ.values() if v["case_id"] == c.name)
        keys = {}
        if c.t[-1] < 2.5:   # the read-out windows start 1-2 s in; a run that ended this early gets its verdict only
            keys.update({"SAFE|FAIL": "SAFE" if s["safety_pass"] == "True" else "FAIL",
                         "v2s": f"{float(s['max_sustained_forward_2s_mps']):.2f}", "tilt": f"{float(s['max_tilt_deg']):.1f}"})
            lines.append(f"  {name[:28]:28s} {keys['SAFE|FAIL']} {s['failure_reasons']}: run ended at {c.t[-1]:.2f} s")
            rows.append(f"  {name[:22]:22s} " + " ".join(f"{keys.get(k, '-')[:6]:>6s}" for k in TABLE))
            continue
        lines.append(f"  {name[:28]:28s} {motors(c, s, keys)}")
        lines.append(f"      {stability(c, keys)}")
        lines.append(f"      {wheel_hip(c, m, data, keys)}")
        rows.append(f"  {name[:22]:22s} " + " ".join(f"{keys.get(k, '-')[:6]:>6s}" for k in TABLE))
        notes.append(moments(c))
    if table:
        return "\n".join([lines[0], f"  {'case':22s} " + " ".join(f"{k:>6s}" for k in TABLE)] + rows)
    return "\n".join(lines + notes)


if __name__ == "__main__":
    args = sys.argv[1:]
    table = args[:1] == ["--table"]
    m = mujoco.MjModel.from_xml_path(XML); data = mujoco.MjData(m)
    for run in args[table:]:
        print(report(run, m, data, table))
