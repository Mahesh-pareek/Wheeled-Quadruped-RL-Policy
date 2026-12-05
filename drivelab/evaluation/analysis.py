"""Per-run evaluation (protocol sections 8 and 9): events, stability, erraticness, vibration, jerk, gait, path."""
import math

import numpy as np

from common import CLEAR_S, LEGS, LIM, band

E2 = math.e ** -2
FGRID = np.concatenate([[0.0], np.geomspace(0.2, 1000.0, 63)])
NOGAIT_Z = 0.6          # cm: wheel up-down spread below this = no stepping gait


def rnd(x, n=3):
    if x is None:
        return None
    x = float(x)
    return round(x, n) if math.isfinite(x) else None


def segments(flag, dt, gap=CLEAR_S):
    idx = np.flatnonzero(flag)
    if not idx.size:
        return []
    cut = np.flatnonzero(np.diff(idx) > gap / dt) + 1
    return [(int(g[0]), int(g[-1])) for g in np.split(idx, cut)]


def events(case, S, R, meta):
    """S: substep arrays; R: 50 Hz dict. Returns the event list."""
    dt = meta["dt_sub"]
    out = []
    specs = (("E1", "low body", S["height"] < LIM["low"], S["height"], np.min, "fall"),
             ("E2", "tipped over", S["tilt"] >= LIM["tip"], S["tilt"], np.max, "fall"),
             ("E3", "self-collision", S["selfhit"] > 0, S["selfhit"], np.max, "severe"),
             ("E4", "roll limit", np.abs(S["roll"]) > LIM["roll"], np.abs(S["roll"]), np.max, "warning"),
             ("E5", "pitch limit", np.abs(S["pitch"]) > LIM["pitch"], np.abs(S["pitch"]), np.max, "warning"))
    for eid, label, flag, val, agg, sev in specs:
        for a, b in segments(flag, dt):
            t = a * dt
            k = min(int(t / 0.02), len(R["t"]) - 1)
            tc = t - meta["settle"]
            if tc < 0:
                phase = "standing"
            elif case["block"] == "F":
                phase = "random driving"
            elif case["block"] != "G" and tc >= case["hold"]:
                phase = "braking"
            elif case["block"] == "G" and meta.get("brake_at") is not None and t >= meta["brake_at"]:
                phase = "braking"
            elif tc < 2.0:
                phase = "starting / accelerating"
            else:
                phase = "cruising"
            p = case.get("push")
            if p and p["t"] <= tc < p["t"] + 1.5:
                phase = "being pushed"
            parts = []
            if eid == "E3":
                parts = sorted({n for ti, n in meta["pairs"] if a - 1 <= ti <= b + 1})
            out.append(dict(id=eid, label=label, severity=sev, t=rnd(t), dur=rnd((b - a + 1) * dt, 4),
                            peak=rnd(agg(val[a:b + 1])), speed=rnd(np.hypot(*R["v"][k][:2])),
                            cmd=[rnd(v, 2) for v in R["cmd"][k]], phase=phase, band=band(R["cmd"][k][0]), parts=parts))
    out.sort(key=lambda e: e["t"])
    return out


# ------------------------------------------------------------------ gait and ideal curve
def fit_series(t, y, f0, K):
    A = [np.ones_like(t)]
    for k in range(1, K + 1):
        A += [np.cos(2 * np.pi * k * f0 * t), np.sin(2 * np.pi * k * f0 * t)]
    A = np.stack(A, 1)
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    return c, float(np.mean((A @ c - y) ** 2))


def gait_frequency(z):
    """Dominant up-down frequency of the wheels, 0.7 to 12 Hz. z [N, 4] cm."""
    N = len(z)
    w = np.hanning(N)[:, None]
    P = (np.abs(np.fft.rfft((z - z.mean(0)) * w, 4096, axis=0)) ** 2).sum(1)
    f = np.fft.rfftfreq(4096, 0.02)
    m = (f >= 0.7) & (f <= 12)
    f0 = float(f[m][np.argmax(P[m])])
    t = np.arange(N) * 0.02
    cand = f0 * np.linspace(0.93, 1.07, 29)
    res = [sum(fit_series(t, z[:, i], c, max(1, min(4, int(24 / c))))[1] for i in range(4)) for c in cand]
    return float(cand[int(np.argmin(res))])


def gait_and_cutoff(R, i0, i1):
    side = np.asarray(R["side"][i0:i1], float)          # [N, 4, 2 (knee, wheel), 3] cm
    con = np.asarray(R["contact"][i0:i1], float)
    vx = np.asarray([v[0] for v in R["v"][i0:i1]], float)
    x, z = side[:, :, 1, 0], side[:, :, 1, 2]
    g = dict(contact=[rnd(c) for c in con.mean(0)], all_off=rnd(np.mean(con.sum(1) == 0)),
             all_on=rnd(np.mean(con.sum(1) == 4)), z_spread_cm=rnd(z.std(0).max()),
             balance_lr=rnd(con[:, [0, 2]].mean() - con[:, [1, 3]].mean()))
    if z.std(0).max() < NOGAIT_Z:
        g.update(name="rolling" if g["all_on"] > 0.8 else "rolling, wheels leaving ground", f0=None)
        return g, None
    f0 = gait_frequency(z)
    t = np.arange(len(z)) * 0.02
    K = max(1, min(4, int(24 / f0)))
    cx = [fit_series(t, x[:, i], f0, K)[0] for i in range(4)]
    cz = [fit_series(t, z[:, i], f0, K)[0] for i in range(4)]
    phase = [math.atan2(c[2], c[1]) / (2 * math.pi) for c in cz]

    def off(a, b):
        d = (a - b) % 1.0
        return min(d, 1 - d)

    def mean_phase(a, b):
        return math.atan2(math.sin(2 * math.pi * a) + math.sin(2 * math.pi * b),
                          math.cos(2 * math.pi * a) + math.cos(2 * math.pi * b)) / (2 * math.pi)
    lrf, lrr = off(phase[0], phase[1]), off(phase[2], phase[3])
    fr = off(mean_phase(phase[0], phase[1]), mean_phase(phase[2], phase[3]))
    d1, d2 = off(phase[0], phase[3]), off(phase[1], phase[2])
    s = z[:, 0] - z[:, 0].mean()
    up = np.flatnonzero((s[:-1] < 0) & (s[1:] >= 0))
    per = np.diff(up) * 0.02
    per = per[per > 0.5 / f0]
    cv = float(per.std() / per.mean()) if len(per) >= 3 else None
    cycles = f0 * len(z) * 0.02
    if cv is not None and cv > 0.3:
        name = "irregular"
    elif g["all_off"] > 0.25 and max(lrf, lrr, fr) < 0.15:
        name = "hop"
    elif lrf < 0.2 and lrr < 0.2 and fr >= 0.15:
        name = "bound / gallop"
    elif lrf > 0.3 and lrr > 0.3 and d1 < 0.2 and d2 < 0.2:
        name = "trot"
    elif lrf > 0.3 and lrr > 0.3 and fr < 0.2:
        name = "pace"
    else:
        name = "mixed"
    g.update(name=name, f0=rnd(f0), cycles=rnd(cycles, 1), lr_front=rnd(lrf), lr_rear=rnd(lrr), front_rear=rnd(fr),
             cycle_cv=rnd(cv), phase=[rnd(p % 1) for p in phase])
    # footfall over one cycle: contact share in 20 phase bins
    ph = (t * f0) % 1.0
    g["footfall"] = [[rnd(con[(ph >= b / 20) & (ph < (b + 1) / 20), i].mean() if ((ph >= b / 20) & (ph < (b + 1) / 20)).any() else 0, 2)
                      for b in range(20)] for i in range(4)]
    # ideal gait -> cutoff: highest frequency whose amplitude is still >= peak / e^2
    v = float(vx.mean())
    p = np.linspace(0, 1, 513)[:-1]
    B = np.stack([np.ones_like(p)] + [fn(2 * np.pi * k * p) for k in range(1, K + 1) for fn in (np.cos, np.sin)], 1)
    fc, mode = [], []
    for i in range(4):
        xb, zb = B @ cx[i] / 100, B @ cz[i] / 100        # m
        xg = v * p / f0 + xb
        dxg = np.diff(np.append(xg, v / f0 + xb[0]))
        if abs(v) > 0.2 and (np.all(dxg > 0) or np.all(dxg < 0)):
            sgn = 1.0 if v > 0 else -1.0
            X, L = sgn * xg, abs(v) / f0
            grid = X[0] + np.arange(256) * L / 256
            y = np.interp(grid, np.append(X, X[0] + L), np.append(zb, zb[0]))
            amp = np.abs(np.fft.rfft(y - y.mean()))[1:]
            mode.append("distance")
        else:
            amp = np.abs(np.fft.rfft(zb - zb.mean()))[1:9]
            mode.append("time")
        n = int(np.flatnonzero(amp >= E2 * amp.max()).max()) + 1
        fc.append(n * f0)
    g.update(fc=[rnd(f) for f in fc], fc_mode=mode)
    return g, fc


def spectrum(x, fs):
    """One-sided power spectrum of each column, average removed."""
    x = x - x.mean(0)
    w = np.hanning(len(x))[:, None]
    P = np.abs(np.fft.rfft(x * w, axis=0)) ** 2 * 2.0 / (fs * (w ** 2).sum())
    return np.fft.rfftfreq(len(x), 1 / fs), P


def energy_above(f, P):
    """cum[len(FGRID), n_signals] = energy above each grid frequency (f > grid value)."""
    df = f[1] - f[0]
    c = np.cumsum(P[::-1], axis=0)[::-1] * df
    c = np.vstack([c, np.zeros(P.shape[1])])
    idx = np.searchsorted(f, np.maximum(FGRID, f[0]), side="right")
    return c[idx]


def high_part(f, P, fc):
    df = f[1] - f[0]
    tot = P[f > 0].sum(0) * df
    hi = np.array([P[f > fc[i], i].sum() * df for i in range(P.shape[1])])
    return hi, tot


def groups_of(names):
    """signal name -> aggregate group."""
    out = {}
    for i, n in enumerate(names):
        out.setdefault(n.split(":")[0], []).append(i)
    return out


def erratic(S, R, meta, i0, i1, fc):
    """Signals of 8.2 (policy requests) and 8.3 (physics). Returns (summary, arrays for the npz)."""
    dts, jn = meta["dt_sub"], meta["joints"]
    fs = 1.0 / dts
    a, b = int(i0 * 0.02 / dts), int(i1 * 0.02 / dts)
    leg = [j for j, n in enumerate(jn) if "wheel" not in n]
    whl = [j for j, n in enumerate(jn) if "wheel" in n]
    short = [n.replace("_joint", "") for n in jn]
    acc = np.gradient(S["vlin"][a:b], dts, axis=0)
    acc = np.einsum("nij,ni->nj", S["R"][a:b].reshape(-1, 3, 3), acc)
    hi_sig = [("tau_asked_leg", S["tau_des"][a:b][:, leg], leg), ("tau_asked_wheel", S["tau_des"][a:b][:, whl], whl),
              ("q", S["q"][a:b][:, leg], leg), ("dq_leg", S["dq"][a:b][:, leg], leg), ("dq_wheel", S["dq"][a:b][:, whl], whl),
              ("tau_leg", S["tau"][a:b][:, leg], leg), ("tau_wheel", S["tau"][a:b][:, whl], whl),
              ("gyro", S["gyro"][a:b], None), ("accel", acc, None)]
    tg = np.asarray(R["target"][i0:i1], float)
    lo_sig = [("pos_target", tg[:, leg], leg), ("wheel_target", tg[:, whl], whl)]
    fc4 = fc or [None] * 4
    fcmax = max(fc) if fc else None
    names, cum, tot, fcs, summ = [], [], [], [], {}
    for sig, rate in ((hi_sig, fs), (lo_sig, 50.0)):
        for g, x, cols in sig:
            if len(x) < 64:
                continue
            f, P = spectrum(x, rate)
            labels = [short[j] for j in cols] if cols else ["x", "y", "z"]
            own = [fc4[LEGS.index(l[:2])] if cols else fcmax for l in labels]
            c = energy_above(f, P)
            t = P[f > 0].sum(0) * (f[1] - f[0])
            names += [f"{g}:{l}" for l in labels]
            cum.append(c)
            tot.append(t)
            fcs += [o if o is not None else np.nan for o in own]
            if fc:
                h, t2 = high_part(f, P, own)
                summ[g] = dict(e_high=rnd(float(h.mean()), 6), share=rnd(float(np.mean(h / np.maximum(t2, 1e-12))), 5))
    if not names:
        return {}, None
    arr = dict(names=np.array(names), cum=np.concatenate(cum, 1).astype(np.float32),
               tot=np.concatenate(tot).astype(np.float32), fc=np.array(fcs, np.float32))
    return summ, arr


def windows(S, meta, fc_hz, win=2.0):
    """8.3 noise accumulation: energy above a fixed cutoff in each 2 s window."""
    dts = meta["dt_sub"]
    n = int(win / dts)
    out = {k: [] for k in ("q", "dq", "tau", "gyro")}
    for a in range(int(meta["settle"] / dts), len(S["q"]) - n + 1, n):
        for k in out:
            f, P = spectrum(S[k][a:a + n], 1 / dts)
            out[k].append(rnd(float((P[f > fc_hz].sum(0) * (f[1] - f[0])).mean()), 6))
    slope = {k: rnd(np.polyfit(np.arange(len(v)) * win, v, 1)[0], 8) if len(v) >= 3 else None for k, v in out.items()}
    return dict(cutoff_hz=fc_hz, windows=out, slope_per_s=slope)


def jerk(S, meta, i0, i1):
    from scipy.signal import butter, sosfiltfilt
    dts = meta["dt_sub"]
    a, b = int(i0 * 0.02 / dts), int(i1 * 0.02 / dts)
    if b - a < 100:
        return None
    vb = np.einsum("nij,ni->nj", S["R"][a:b].reshape(-1, 3, 3), S["vlin"][a:b])
    x = np.concatenate([S["dq"][a:b], vb, S["gyro"][a:b]], 1)
    sos = butter(4, 100.0, fs=1 / dts, output="sos")
    out = {}
    for key, y in (("raw", x), ("lp100", sosfiltfilt(sos, x, axis=0))):
        d2 = np.diff(y, 2, axis=0) / dts ** 2
        out[key] = [float(f"{v:.4g}") for v in np.mean(d2 ** 2, 0)]
    return out


# ------------------------------------------------------------------ stability, path
def stability(case, S, R, meta, i_cmd, i_brake, i0, i1):
    t = np.asarray(R["t"])
    cmd = np.asarray(R["cmd"], float)
    v = np.asarray(R["v"], float)
    pos = np.asarray(R["pos"], float)[:, :2]
    yaw = np.unwrap(np.asarray(R["yaw"], float))
    roll, pitch = np.asarray(R["roll"], float), np.asarray(R["pitch"], float)
    rates = np.asarray(R["rates"], float)
    con = np.asarray(R["contact"], float)
    clr = np.asarray(R["clear"], float)              # [N, 4 legs, 3 (thigh, knee, calf)] m
    side = np.asarray(R["side"], float)
    spd = np.hypot(v[:, 0], v[:, 1])
    n = len(t)
    out = {}
    flat_clr = clr.reshape(n, 12)
    out["clearance"] = dict(min=[rnd(x) for x in flat_clr.min(0)], p1=[rnd(x) for x in np.percentile(flat_clr, 1, axis=0)])
    # contact orientation per wheel: fore and side angle while on the ground
    ang = np.asarray(R["angle"], float)              # [N, 4, 2], NaN in the air
    out["contact_angle"] = []
    for L in range(4):
        row = []
        for a in range(2):
            x = ang[:, L, a]
            x = x[np.isfinite(x)]
            row.append([rnd(x.mean(), 2), rnd(x.std(), 2), rnd(x.min(), 2), rnd(x.max(), 2)] if x.size else None)
        out["contact_angle"].append(row)
    out["hip_offset_cm"] = dict(knee_mean=[rnd(x, 2) for x in side[:, :, 0, 1].mean(0)],
                                knee_p95=[rnd(x, 2) for x in np.percentile(np.abs(side[:, :, 0, 1]), 95, axis=0)],
                                wheel_mean=[rnd(x, 2) for x in side[:, :, 1, 1].mean(0)],
                                wheel_p95=[rnd(x, 2) for x in np.percentile(np.abs(side[:, :, 1, 1]), 95, axis=0)],
                                hip_dev_rad=[rnd(x) for x in np.mean(np.abs(np.asarray(R["hipdev"], float)), 0)])
    # reaching the intended behaviour
    if case["block"] not in ("F", "G") and i1 - i0 >= 10:
        c = np.array(case["cmd"])
        ach = np.array([v[i0:i1, 0].mean(), v[i0:i1, 1].mean(), rates[i0:i1, 2].mean()])
        reach = dict(cmd=case["cmd"], achieved=[rnd(x) for x in ach], t90=[None] * 3, overshoot_pct=[None] * 3)
        meas = [v[:, 0], v[:, 1], rates[:, 2]]
        for a in range(3):
            if abs(c[a]) < 1e-6:
                continue
            seg = meas[a][i_cmd:i_brake or n] * np.sign(c[a])
            if len(seg) < 5:
                continue
            sm = np.convolve(seg, np.ones(5) / 5, mode="same")
            hit = np.flatnonzero(sm >= 0.9 * abs(c[a]))
            reach["t90"][a] = rnd(hit[0] * 0.02) if hit.size else None
            reach["overshoot_pct"][a] = rnd(100 * max(0.0, float(sm[:-3].max()) / abs(c[a]) - 1), 1)
        out["reach"] = reach
    # wobble over the settled stretch
    if i1 - i0 >= 50:
        sl = slice(i0, i1)
        f = np.fft.rfftfreq(2048, 0.02)
        P = sum(np.abs(np.fft.rfft((x[sl] - x[sl].mean()) * np.hanning(i1 - i0), 2048)) ** 2 for x in (roll, pitch))
        m = f > 0.5
        out["wobble"] = dict(roll_rate_rms=rnd(np.sqrt(np.mean(rates[sl, 0] ** 2))), pitch_rate_rms=rnd(np.sqrt(np.mean(rates[sl, 1] ** 2))),
                             roll_p2p=rnd(np.ptp(roll[sl]), 2), pitch_p2p=rnd(np.ptp(pitch[sl]), 2),
                             freq=rnd(f[m][np.argmax(P[m])]), yaw_ripple=rnd(rates[sl, 2].std()))
    # nose dive: first 1.5 s of the command
    if case["block"] != "F" and n > i_cmd + 10:
        sl = slice(i_cmd, min(n, i_cmd + 75))
        out["start"] = dict(nose_down=rnd(pitch[sl].max(), 2), front_clear=rnd(clr[sl, :2, :].min()),
                            rear_off_s=rnd(np.sum((con[sl, 2:] == 0).all(1)) * 0.02))
    # braking
    if i_brake is not None and n > i_brake + 25:
        B = slice(i_brake, n)
        s = spd[B]
        v0 = float(spd[max(i_brake - 10, 0):i_brake].mean())
        heading = yaw[i_brake]
        fwd = np.array([math.cos(heading), math.sin(heading)])
        rel = pos[B] - pos[i_brake]
        along, lat = rel @ fwd, rel @ np.array([-fwd[1], fwd[0]])
        target = case["after"][0]
        if abs(target) < 1e-6:
            done = np.flatnonzero(s < 0.1)
        else:
            done = np.flatnonzero(v[B, 0] * np.sign(target) >= 0.9 * abs(target))
        j = int(done[0]) if done.size else len(s) - 1
        sign = 1.0 if v[max(i_brake - 1, 0), 0] >= 0 else -1.0
        out["brake"] = dict(v0=rnd(v0, 2), to=target, done=bool(done.size), time=rnd(j * 0.02), dist=rnd(np.hypot(*np.diff(pos[B][:j + 1], axis=0).T).sum() if j else 0.0),
                            nose_down=rnd(pitch[B][:j + 25].max(), 2), nose_up=rnd(-pitch[B][:j + 25].min(), 2),
                            roll=rnd(np.abs(roll[B][:j + 25]).max(), 2), lat=rnd(lat[j]),
                            heading=rnd(math.degrees(yaw[B][j] - heading), 1),
                            wheels_off_s=rnd(np.sum(con[B][:j + 25] == 0) * 0.02 / 4),
                            back_overshoot_m=rnd(float((along[:j + 1].max() - along[j:].min())) if abs(target) < 1e-6 and sign > 0 else 0.0))
    # path against intention, and cost of transport
    if case["block"] not in ("F", "G") and i1 - i0 >= 50:
        c = np.array(case["cmd"])
        P = pos[i0:i1]
        length = float(np.hypot(*np.diff(P, axis=0).T).sum())
        path = dict(length=rnd(length))
        want, got = math.atan2(c[1], c[0]), math.atan2(v[i0:i1, 1].mean(), v[i0:i1, 0].mean())
        if math.hypot(c[0], c[1]) > 0.1:
            path["dir_err_deg"] = rnd(math.degrees((got - want + math.pi) % (2 * math.pi) - math.pi), 2)
        if abs(c[2]) > 1e-6:
            path["r_intended"] = rnd(math.hypot(c[0], c[1]) / abs(c[2]))
            if length > 0.5:
                A = np.c_[2 * P, np.ones(len(P))]
                sol = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
                rad = math.sqrt(max(sol[2] + sol[0] ** 2 + sol[1] ** 2, 0))
                path["r_actual"] = rnd(rad)
                if path["r_intended"] and path["r_intended"] > 0.05:
                    path["r_ratio"] = rnd(rad / path["r_intended"])
        elif math.hypot(c[0], c[1]) > 0.1 and length > 0.5:
            dirn = yaw[i0] + want
            rel = P - P[0]
            drift = rel @ np.array([-math.sin(dirn), math.cos(dirn)])
            path["drift_m"] = rnd(drift[-1])
            path["curvature"] = rnd((yaw[i1 - 1] - yaw[i0]) / length, 5)
        k = max(1, (i1 - i0) // 60)
        rel = (pos[i_cmd:i1] - pos[i_cmd])
        h0 = yaw[i_cmd]
        rot = np.array([[math.cos(h0), math.sin(h0)], [-math.sin(h0), math.cos(h0)]])
        path["trace"] = [[rnd(a, 2), rnd(b, 2)] for a, b in (rel @ rot.T)[::k * 2]]
        dts = meta["dt_sub"]
        a, b = int(i0 * 0.02 / dts), int(i1 * 0.02 / dts)
        E = float(np.maximum(S["tau"][a:b] * S["dq"][a:b], 0).sum() * dts)
        out["cot"] = rnd(E / (meta["mass"] * 9.81 * length)) if length > 1.0 else None
        out["energy_J"] = rnd(E, 1)
        out["path"] = path
    return out
