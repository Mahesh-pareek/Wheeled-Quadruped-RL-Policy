"""Tip-over margin from wheel normal forces (needs runs that keep timeseries_sim.csv; mission.csv for path/speed).
  python -I stability.py <run_dir> [case_substring]
Load transfer ratio LTR = (left - right) / total (lateral) and (front - rear) / total (fore-aft); |LTR| = 1 means one side
carries everything, i.e. the robot is on the verge of tipping over that side. Also: wheels carrying < 20 N (0.1 s average), roll/pitch, and
for a turn the path radius vs v/omega; for a brake (command step to 0) the stop distance, time and peak deceleration."""
import csv, glob, os, sys
import numpy as np


def load(path):
    with open(path) as f:
        head = f.readline().strip().split(",")
    return head, np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)


def circle(x, y):
    """Least-squares circle radius through the path."""
    A = np.column_stack([x, y, np.ones_like(x)])
    c, *_ = np.linalg.lstsq(A, x**2 + y**2, rcond=None)
    return np.sqrt(c[2] + (c[0] / 2) ** 2 + (c[1] / 2) ** 2)


def case(d):
    sh, S = load(glob.glob(f"{d}/**/timeseries_sim.csv", recursive=True)[0])
    # contact force arrives in bursts at the 5 ms log rate (chatter); loads are 0.1 s moving averages
    k = max(1, int(round(0.1 / np.median(np.diff(S[:, 0])))))
    sm = lambda v: np.convolve(v, np.ones(k) / k, "same")
    F = {L: sm(S[:, sh.index(f"cn_{L}_wheel_collision")]) for L in ("FL", "FR", "RL", "RR")}
    tot = sum(F.values()) + 1e-9
    lat = (F["FL"] + F["RL"] - F["FR"] - F["RR"]) / tot
    lon = (F["FL"] + F["FR"] - F["RL"] - F["RR"]) / tot
    loaded = sum((f > 20).astype(int) for f in F.values())
    M = list(csv.DictReader(open(f"{d}/analysis/mission.csv")))
    g = lambda k: np.array([float(r[k]) for r in M])
    t, cmd, vx, wz, roll, pitch = g("time_s"), g("cmd_vx_mps"), g("vx_body_mps"), g("yaw_rate_radps"), g("roll_deg"), g("pitch_deg")
    x, y = g("world_x_m"), g("world_y_m")
    ts = S[:, 0]; on = (ts > 2) & (tot > 50)   # skip the launch and airborne samples
    line = (f"LTR lat mean {lat[on].mean():+.2f} max|{np.abs(lat[on]).max():.2f}| p99|{np.percentile(np.abs(lat[on]), 99):.2f}|  "
            f"fore-aft mean {lon[on].mean():+.2f} max|{np.abs(lon[on]).max():.2f}|  "
            f"<=2 wheels loaded {100 * np.mean(loaded[ts > 2] <= 2):4.1f}%  1 wheel {100 * np.mean(loaded[ts > 2] <= 1):4.1f}%  "
            f"roll mean {roll[t > 2].mean():+5.1f} max|{np.abs(roll).max():4.1f}|  pitch max {pitch.max():+5.1f} min {pitch.min():+5.1f}")
    cw = float(np.median(g("cmd_yaw_radps")))
    if abs(cw) > 0.1:
        k = t > 4
        R = circle(x[k], y[k]); v, w = vx[k].mean(), wz[k].mean()
        line += (f"\n      turn: cmd vx {cmd.max():.1f} wz {cw:.2f} -> vx {v:.2f} wz {w:.2f} vy {g('vy_body_mps')[k].mean():+.2f}; "
                 f"radius {R:.2f} m (cmd v/w {cmd.max() / cw:.2f}, actual v/w {v / w:.2f}); lateral accel {v * w:.1f} m/s^2")
    drop = np.flatnonzero(np.diff(cmd) < -0.5)
    if len(drop):
        i0 = drop[0] + 1; v0 = vx[i0]
        st = np.flatnonzero((t > t[i0]) & (np.abs(vx) < 0.2))
        i1 = st[0] if len(st) else len(t) - 1
        dist = np.hypot(x[i1] - x[i0], y[i1] - y[i0])
        dv = np.gradient(vx, t); w = (t >= t[i0]) & (t <= t[i1] + 0.5)
        ab = ts >= t[i0]
        line += (f"\n      brake @ {t[i0]:.1f}s from {v0:.2f} m/s: stopped in {t[i1] - t[i0]:.2f} s, {dist:.1f} m; "
                 f"peak decel {-dv[w].min():.1f} m/s^2 (mean {v0 / max(t[i1] - t[i0], 1e-3):.1f}); "
                 f"pitch during brake {pitch[w].min():+.1f}..{pitch[w].max():+.1f}; fore-aft LTR max {lon[ab & (tot > 50)].max():+.2f}; "
                 f"rear wheels < 20 N {100 * np.mean(((F['RL'] < 20) & (F['RR'] < 20))[ab]):.1f}%; "
                 f"overshoot back {min(vx[t > t[i1]].min(), 0) if (t > t[i1]).any() else 0:+.2f} m/s; drift {abs(y[-1] - y[i0]):.2f} m")
    return line


for run in sys.argv[1:2]:
    sub = sys.argv[2] if len(sys.argv) > 2 else ""
    print("==", os.path.basename(run.rstrip("/")))
    for d in sorted(glob.glob(f"{run}/cases/*{sub}*/")):
        print(f"  {os.path.basename(d.rstrip('/'))[5:-5]}: " + case(d))
