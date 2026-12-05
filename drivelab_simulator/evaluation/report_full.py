"""The comprehensive report (every item of the request), built from results/. usage: report_full.py WORKERS [--quick]
Writes results/report_full/{report.html, regimes.html, fig/, reg/}. --quick uses a small sample, to find errors."""
import gzip
import json
import math
import sys
import time
import traceback
from collections import Counter, defaultdict
from multiprocessing import Pool, get_context

import numpy as np

import analysis as an
import cases
import common
import report as R

RES = common.RES
QUICK = "--quick" in sys.argv
OUT = RES / ("report_full_quick" if QUICK else "report_full")
FIG, REG = OUT / "fig", OUT / "reg"
R.REP, R.FIG = OUT, FIG
TER = list(common.V1_TERRAINS)          # v1/v2 terrains; the v3 worlds have their own section
LEVEL = ["flat", "grass", "gravel"]
R15, R25 = [t for t in TER if t.startswith("r15")], [t for t in TER if t.startswith("r25")]
CLASSES = (("flat, grass, gravel", LEVEL), ("15° ramp, 8 headings", R15), ("25° ramp, 8 headings", R25))
LEGS = common.LEGS
HIP_XY = np.array([[22.35, 5.35], [22.35, -5.35], [-22.35, 5.35], [-22.35, -5.35]])   # cm, body frame
LEGCOL = ("#E69F00", "#56B4E9", "#009E73", "#D55E00")
COMMON = {(float(a), float(b), float(c)) for a, b, c in
          [(vx, 0, wz) for vx in (-1, 0, 1, 3, 5, 8.5) for wz in (-1, 0, 1)] + [(vx, vy, 0) for vx in (0, 3) for vy in (-0.5, 0.5)]}
TLAB = {t: (t if t in LEVEL else f"{t[1:3]}° ramp, heading {int(t[-3:])}°") for t in TER}
TLAB.update({t: t for t in common.TERRAINS if t not in TLAB})          # v3 worlds keep their names
mean = R.mean
table, esc = R.table, R.esc


def mpl():
    return R.mpl()


def save(fig, name, dpi=100):
    plt = mpl()
    fig.savefig(FIG / name, dpi=dpi)
    plt.close(fig)
    return R.img(name)


def cmd_of(m):
    return tuple(float(v) for v in m["cmd"])


def jshort(jn):
    return [n.replace("_joint", "") for n in jn]


JOINTS = [f"{l}_{p}" for l in LEGS for p in ("hip", "thigh", "calf", "wheel")]
EFF = np.array([77.42 if "calf" in j else (14.0 if "wheel" in j else 38.71) for j in JOINTS])
WBINS = {p: np.linspace(-w, w, 81) for p, w in (("hip", 25), ("thigh", 25), ("calf", 15), ("wheel", 60))}
TBINS = {p: np.linspace(-t, t, 81) for p, t in (("hip", 42), ("thigh", 42), ("calf", 82), ("wheel", 15))}

# ====================================================================== pass 1: read every run once
_SIMS = {}


def self_clearance(payload, qpos):
    """Smallest leg-leg or leg-trunk surface gap [m] over the saved poses (every 2nd), DriveLab's pairs."""
    import mujoco
    if payload not in _SIMS:
        sim = common.make_sim("flat", cases.PAYLOADS[payload])
        legs = list(sim.cl_leg)
        P = [(a, b) for i, x in enumerate(legs) for y in legs[i + 1:] for a in sim.cl_leg[x] for b in sim.cl_leg[y]]
        P += [(a, ("trunk", t)) for x in legs for a in sim.cl_leg[x][1:] for t in sim.cl_trunk]
        _SIMS[payload] = (sim, np.array([a[1] for a, b in P]), np.array([b[1] for a, b in P]),
                          [f"{a[0]}|{b[0]}".replace("_collision", "") for a, b in P])
    sim, g1, g2, names = _SIMS[payload]
    m, d = sim.model, sim.data
    best, name = 0.5, ""
    for q in qpos[::2]:
        d.qpos[:] = q[:d.qpos.shape[0]]          # the robot comes first; loose-object worlds add their bodies after it
        mujoco.mj_kinematics(m, d)
        low = np.linalg.norm(d.geom_xpos[g1] - d.geom_xpos[g2], axis=1) - m.geom_rbound[g1] - m.geom_rbound[g2]
        for i in np.flatnonzero(low < best):
            x = mujoco.mj_geomDistance(m, d, int(g1[i]), int(g2[i]), 0.5, None)
            if x >= low[i] - 0.001 and x < best:
                best, name = x, names[i]
    return float(best), name


def scan(m):
    try:
        D = json.load(gzip.open(RES / m["data"], "rt"))
        rec = D["rec"]
        out = dict(id=m["id"])
        out["selfclear"] = self_clearance(m["payload"], np.array(rec["qpos"], float))
        blk = m["block"]
        if blk in ("A1", "A2", "A3", "E", "El", "G"):
            dq, tau, des = (np.array(rec[k], float) for k in ("dq", "tau", "tau_des"))
            idx = np.zeros(dq.shape, np.uint16)                # torque-speed bin of every sample (80 x 80)
            for j, name in enumerate(JOINTS):
                p = name.split("_")[1]
                wi = np.clip(np.searchsorted(WBINS[p], dq[:, j]) - 1, 0, 79)
                ti = np.clip(np.searchsorted(TBINS[p], tau[:, j]) - 1, 0, 79)
                idx[:, j] = wi * 80 + ti
            out["hist"] = idx
            out["clip"] = (np.abs(des - tau) > 0.01 * EFF).sum(0)
            out["atmax"] = (np.abs(tau) >= 0.97 * EFF).sum(0)
            out["nstep"] = len(dq)
            out["wmax"] = np.abs(dq).max(0)
            out["trms"] = np.sqrt((tau ** 2).mean(0))
            out["t99"] = np.percentile(np.abs(des), 99, axis=0)
        if blk in ("A1", "A2", "A3"):
            i0 = D["i_cmd"]
            out["con"] = (np.array(rec["contact"][i0::2], float) > 0.5)
            out["ang"] = np.array([[[np.nan if x is None else x for x in w] for w in row] for row in rec["angle"][i0::2]], np.float32)
            side = np.array(rec["side"][i0::5], np.float32)
            out["top"] = side[:, :, :, :2]                       # knee and wheel, x y rel. hip
        if blk == "D":
            p = m["push"]
            k = int(round((m["settle"] + p["t"]) / 0.02))
            roll, pit = np.abs(np.array(rec["roll"], float)), np.abs(np.array(rec["pitch"], float))
            if k < len(roll) - 5:
                w = slice(k, min(len(roll), k + 150))
                calm = (roll < 10) & (pit < 10)
                rec_t = None
                for i in range(k + 6, len(roll) - 25):
                    if calm[i:i + 25].all():
                        rec_t = (i - k) * 0.02
                        break
                v = np.array(rec["v"], float)
                out["push"] = dict(roll=float(roll[w].max()), pitch=float(pit[w].max()), recover=rec_t,
                                   dv=float(np.hypot(*(v[w, :2] - v[max(0, k - 2), :2]).T).max()))
        if "spec" in m:
            z = np.load(RES / m["spec"])
            names, cum, tot = [str(x) for x in z["names"]], z["cum"], z["tot"]
            fc = z["fc"]
            share = {}
            for i, n in enumerate(names):
                if np.isfinite(fc[i]) and tot[i] > 1e-12:
                    hi = float(np.interp(fc[i], an.FGRID, cum[:, i]))
                    share[n] = (hi / float(tot[i]), math.sqrt(max(hi, 0)))
            out["joint_er"] = share
        return out
    except Exception:  # noqa: BLE001
        return dict(id=m["id"], error=traceback.format_exc())


# ====================================================================== pictures per regime
def ideal_gait(rec, i0, i1):
    """The same curve fit and cutoff as analysis.gait_and_cutoff, returned for drawing."""
    side = np.asarray(rec["side"][i0:i1], float)
    vx = np.asarray([v[0] for v in rec["v"][i0:i1]], float)
    x, z = side[:, :, 1, 0], side[:, :, 1, 2]
    if len(z) < 100 or z.std(0).max() < an.NOGAIT_Z:
        return None
    f0 = an.gait_frequency(z)
    t = np.arange(len(z)) * 0.02
    K = max(1, min(4, int(24 / f0)))
    cx = [an.fit_series(t, x[:, i], f0, K)[0] for i in range(4)]
    cz = [an.fit_series(t, z[:, i], f0, K)[0] for i in range(4)]
    v = float(vx.mean())
    p = np.linspace(0, 1, 513)[:-1]
    B = np.stack([np.ones_like(p)] + [fn(2 * np.pi * k * p) for k in range(1, K + 1) for fn in (np.cos, np.sin)], 1)
    out = dict(f0=f0, v=v, x=x, z=z, legs=[])
    for i in range(4):
        xb, zb = B @ cx[i] / 100, B @ cz[i] / 100
        xg = v * p / f0 + xb
        dxg = np.diff(np.append(xg, v / f0 + xb[0]))
        L = dict(xb=100 * xb, zb=100 * zb)
        if abs(v) > 0.2 and (np.all(dxg > 0) or np.all(dxg < 0)):
            sgn = 1.0 if v > 0 else -1.0
            X, length = sgn * xg, abs(v) / f0
            grid = X[0] + np.arange(256) * length / 256
            y = np.interp(grid, np.append(X, X[0] + length), np.append(zb, zb[0]))
            L.update(mode="distance", yx=(grid - grid[0], 100 * y), amp=100 * np.abs(np.fft.rfft(y - y.mean()))[1:60] * 2 / 256)
        else:
            L.update(mode="time", yx=(p / f0, 100 * zb), amp=100 * np.abs(np.fft.rfft(zb - zb.mean()))[1:9] * 2 / 512)
        n = int(np.flatnonzero(L["amp"] >= an.E2 * L["amp"].max()).max()) + 1
        L.update(n=n, fc=n * f0)
        out["legs"].append(L)
    return out


def method_figure(m, name):
    plt = mpl()
    D = json.load(gzip.open(RES / m["data"], "rt"))
    rec, (i0, i1) = D["rec"], D["stretch"]
    G = ideal_gait(rec, i0, i1)
    if G is None:
        return ""
    z = np.load(RES / m["spec"])
    names, cum = [str(x) for x in z["names"]], z["cum"]
    fc = max(L["fc"] for L in G["legs"])
    fig, ax = plt.subplots(3, 4, figsize=(17, 11))
    for i, L in enumerate(G["legs"]):
        a = ax[0, i]
        a.scatter(G["x"][:, i], G["z"][:, i], s=6, c="#999999", label="measured, body frame")
        a.plot(np.append(L["xb"], L["xb"][0]), np.append(L["zb"], L["zb"][0]), c=LEGCOL[i], lw=2, label="curve fit")
        a.set_title(f"1. {LEGS[i]} wheel path and fit ({G['f0']:.2f} Hz)", fontsize=9)
        a.set_xlabel("x from hip (cm), body frame, forward positive", fontsize=8)
        a.set_ylabel("z from hip (cm), body frame, up positive", fontsize=8)
        a.set_aspect("equal", adjustable="datalim")
        a.legend(fontsize=6)
        a = ax[1, i]
        xs, ys = L["yx"]
        per = (abs(G["v"]) / G["f0"]) if L["mode"] == "distance" else 1 / G["f0"]
        for c in range(3):
            a.plot(xs + c * per, ys, c=LEGCOL[i])
        a.set_title(f"2. ideal y({'x' if L['mode'] == 'distance' else 't'}), 3 cycles", fontsize=9)
        a.set_xlabel("distance travelled (m)" if L["mode"] == "distance" else "time (s)", fontsize=8)
        a.set_ylabel("height from hip (cm)", fontsize=8)
        a = ax[2, i]
        f = np.arange(1, len(L["amp"]) + 1) * G["f0"]
        a.stem(f, L["amp"], basefmt=" ")
        a.axhline(an.E2 * L["amp"].max(), color="grey", ls="--", lw=1, label="largest peak / e²")
        a.axvline(L["fc"], color="red", lw=1.5, label=f"cutoff {L['fc']:.1f} Hz")
        a.set_xlim(0, max(25, L["fc"] * 1.6))
        a.set_yscale("log")
        a.set_ylim(max(L["amp"].max() * 1e-3, 1e-4), L["amp"].max() * 2)
        a.set_title("3. FFT of the ideal curve", fontsize=9)
        a.set_xlabel("frequency (Hz)", fontsize=8)
        a.set_ylabel("amplitude of each harmonic (cm)", fontsize=8)
        a.legend(fontsize=6)
    fig.suptitle(f"{TLAB[m['terrain']]}, command vx {m['cmd'][0]:g} vy {m['cmd'][1]:g} wz {m['cmd'][2]:g} (speed {G['v']:.2f} m/s): finding the cutoff", fontsize=12)
    fig.tight_layout()
    out = save(fig, f"method_{name}.png")
    # 4. the actual signals with the area beyond the cutoff
    fig, ax = plt.subplots(2, 4, figsize=(17, 6.6))
    tg = np.array(rec["target"][i0:i1], float)
    leg = [j for j in range(16) if j % 4 != 3]
    panels = (("tau_asked_leg", "intended leg torque (policy)"), ("tau_asked_wheel", "intended wheel torque (policy)"),
              ("pos_target", "position targets (policy)"), ("wheel_target", "wheel speed targets (policy)"),
              ("q", "joint positions (feedback)"), ("dq_leg", "leg joint speeds (feedback)"), ("tau_leg", "applied leg torque (feedback)"),
              ("gyro", "body turn rates (feedback)"))
    for a, (g, label) in zip(ax.ravel(), panels):
        ix = an.groups_of(names).get(g, [])
        if g in ("pos_target", "wheel_target"):
            x = tg[:, leg] if g == "pos_target" else tg[:, 3::4]
            f, P = an.spectrum(x, 50.0)
            f, dens = f[1:], P[1:].mean(1)
        else:
            c = cum[:, ix].mean(1)
            dens = -np.diff(c) / np.diff(an.FGRID)
            f = 0.5 * (an.FGRID[1:] + an.FGRID[:-1])
        sel = (f > 0.3) & (dens > 0)
        a.loglog(f[sel], dens[sel], c="#2a5db0", lw=1.2)
        hi = sel & (f >= fc)
        if hi.any():
            a.fill_between(f[hi], dens[hi].min() * 0.5, dens[hi], color="#e0453a", alpha=0.35)
        a.axvline(fc, color="red", lw=1)
        shares = []
        for i in ix:
            tot = z["tot"][i]
            own = z["fc"][i]
            if tot > 1e-12 and np.isfinite(own):
                shares.append(float(np.interp(own, an.FGRID, cum[:, i]) / tot))
        a.set_title(f"4. {label}: {100 * mean(shares):.1f} % beyond" if shares else f"4. {label}", fontsize=9)
        a.set_xlabel("frequency (Hz)", fontsize=8)
        a.set_ylabel("energy density (" + {"tau_asked_leg": "N·m", "tau_asked_wheel": "N·m", "pos_target": "rad", "wheel_target": "rad/s", "q": "rad",
                                           "dq_leg": "rad/s", "tau_leg": "N·m", "gyro": "rad/s"}[g] + ")²/Hz, mean of the joints", fontsize=7)
        a.grid(alpha=0.3)
    fig.suptitle("Spectral energy density of the actual signals; red area = beyond the cutoff", fontsize=11)
    fig.tight_layout()
    return out + save(fig, f"method_{name}_signals.png")


def regime(job):
    key, m = job
    try:
        if (REG / f"{key}_torque.png").exists():
            return key, None
        import contact
        import gait
        import motor
        plt = mpl()
        D = json.load(gzip.open(RES / m["data"], "rt"))
        rec = D["rec"]
        i_cmd, (i0, i1) = D["i_cmd"], D["stretch"]
        n = len(rec["t"])
        if i1 - i0 < 20:                                  # fell before the settled stretch: show what there is
            i0, i1 = i_cmd, n
        side = np.array(rec["side"][i0:i1], float)
        T = np.array(rec["t"][i0:i1], float)
        con = np.array(rec["contact"][i0:i1]) > 0.5
        ang = np.array([[[np.nan if x is None else x for x in w] for w in row] for row in rec["angle"][i0:i1]], float)
        c = m["cmd"]
        title = f"{TLAB[m['terrain']]}   vx {c[0]:g}  vy {c[1]:g}  wz {c[2]:g}"
        sub = common.LABEL + ("   (fell: data up to the fall)" if m["fell"] is not None else "   last 3 s of the command")
        gait.DPI = contact.gait.DPI = 80
        gait.render(REG / f"{key}_gait.png", T, side, title, sub, [("shown stretch", np.ones(len(T), bool))])
        if m["terrain"] != "gravel" and con.any():
            contact.render(REG / f"{key}_contact.png", con, ang, [("shown stretch", np.ones(len(T), bool))], title, sub)
        f0 = (m.get("gait") or {}).get("f0")
        ph = ((T - T[0]) * f0) % 1.0 if f0 else np.linspace(0, 1, len(T), endpoint=False)
        # legs: side view through one cycle, support from above, footfall, path
        fig = plt.figure(figsize=(15, 8))
        gs = fig.add_gridspec(2, 4)
        for L in range(4):
            a = fig.add_subplot(gs[0, L])
            for s in range(8):
                sel = (ph >= s / 8) & (ph < (s + 1) / 8)
                if not sel.any():
                    continue
                knee, wheel = side[sel, L, 0].mean(0), side[sel, L, 1].mean(0)
                col = plt.cm.viridis(s / 8)
                a.plot([0, knee[0], wheel[0]], [0, knee[2], wheel[2]], "-o", c=col, ms=3, lw=1.4)
                a.add_patch(plt.Circle((wheel[0], wheel[2]), 8.6, fill=False, color=col, lw=0.6, alpha=0.7))
            a.set_xlim(-42, 42)
            a.set_ylim(-52, 12)
            a.set_aspect("equal")
            a.set_xlabel("x from hip (cm), body frame, forward", fontsize=7)
            a.set_ylabel("z from hip (cm), body frame, up", fontsize=7)
            a.set_title(f"{LEGS[L]} side view, 8 phases (dark → light)" if f0 else f"{LEGS[L]} side view over the stretch", fontsize=9)
            a.grid(alpha=0.2)
        a = fig.add_subplot(gs[1, 0])
        W = side[:, :, 1, :2] + HIP_XY[None]
        for L in range(4):
            on = con[:, L]
            a.scatter(W[on, L, 1], W[on, L, 0], s=5, c=LEGCOL[L], alpha=0.6)
            a.scatter(W[~on, L, 1], W[~on, L, 0], s=5, c=LEGCOL[L], alpha=0.25, marker="x")
        pts = W.mean(0)[[0, 1, 3, 2, 0]]
        a.plot(pts[:, 1], pts[:, 0], c="black", lw=1)
        a.plot(HIP_XY[[0, 1, 3, 2, 0], 1], HIP_XY[[0, 1, 3, 2, 0], 0], c="grey", ls="--", lw=0.8)
        a.scatter(0, 0, marker="+", c="black")
        a.invert_xaxis()
        a.set_aspect("equal", adjustable="datalim")
        a.set_title("from above: wheels (● ground, × air), mean support", fontsize=9)
        a.set_xlabel("left ← y (cm) → right, from the body centre", fontsize=8)
        a.set_ylabel("forward x (cm) from the body centre", fontsize=8)
        a = fig.add_subplot(gs[1, 1:3])
        nb = 40
        M = [[con[(ph >= b / nb) & (ph < (b + 1) / nb), L].mean() if ((ph >= b / nb) & (ph < (b + 1) / nb)).any() else 0 for b in range(nb)] for L in range(4)]
        a.imshow(M, aspect="auto", cmap="Greys", vmin=0, vmax=1, extent=(0, 1, 3.5, -0.5))
        a.set_yticks(range(4), LEGS)
        g = m.get("gait") or {}
        a.set_title(f"footfall over one cycle (black = on the ground): {g.get('name', 'no settled gait')}" + (f", {f0:.2f} Hz" if f0 else ", no stepping cycle"), fontsize=9)
        a.set_xlabel("phase of the gait cycle (0 to 1)" if f0 else "share of the stretch (0 to 1)", fontsize=8)
        a.set_ylabel("leg", fontsize=8)
        a = fig.add_subplot(gs[1, 3])
        pos = np.array(rec["pos"], float)[i_cmd:i1, :2]
        yaw0 = rec["yaw"][i_cmd]
        rot = np.array([[math.cos(yaw0), math.sin(yaw0)], [-math.sin(yaw0), math.cos(yaw0)]])
        tr = (pos - pos[0]) @ rot.T
        tt = np.arange(len(tr)) * 0.02
        ix = iy = None
        px, py, h = np.zeros(len(tt)), np.zeros(len(tt)), 0.0
        for k in range(1, len(tt)):
            h = c[2] * tt[k]
            px[k] = px[k - 1] + 0.02 * (c[0] * math.cos(h) - c[1] * math.sin(h))
            py[k] = py[k - 1] + 0.02 * (c[0] * math.sin(h) + c[1] * math.cos(h))
        a.plot(py, px, ls="--", c="black", lw=1, label="intended")
        a.plot(tr[:, 1], tr[:, 0], c="#d62728", label="actual")
        a.invert_xaxis()
        a.set_aspect("equal", adjustable="datalim")
        a.legend(fontsize=7)
        a.set_title("path from above (m), from the command start", fontsize=9)
        a.set_xlabel("sideways y (m), left positive (axis reversed)", fontsize=7)
        a.set_ylabel("forward x (m)", fontsize=7)
        fig.suptitle(title + "   " + sub, fontsize=11)
        fig.tight_layout()
        fig.savefig(REG / f"{key}_cycle.png", dpi=80)
        plt.close(fig)
        # torque-speed path of every joint, phase folded
        dq, tau = np.array(rec["dq"][i0:i1], float), np.array(rec["tau"][i0:i1], float)
        fig, axes = plt.subplots(4, 4, figsize=(13, 11))
        for r, p in enumerate(("hip", "thigh", "calf", "wheel")):
            for L in range(4):
                a, j = axes[r, L], 4 * L + r
                sc_ = a.scatter(dq[:, j], tau[:, j], c=ph, cmap="twilight", s=9, vmin=0, vmax=1)
                red = 2.0 if p == "calf" else 1.0
                lim = max(float(np.abs(dq[:, j]).max()) * 1.2, 5.0)
                w = np.linspace(-lim, lim, 300)
                if p != "wheel":
                    lo, hi = motor.bench_limits(w, np.full_like(w, red))
                else:
                    lo, hi = np.clip(14 * (-1 - w / 45), -14, 14), np.clip(14 * (1 - w / 45), -14, 14)
                a.plot(w, hi, c="black", lw=0.9)
                a.plot(w, lo, c="black", lw=0.9)
                a.set_title(f"{LEGS[L]} {p}", fontsize=9)
                a.set_xlabel("joint speed (rad/s)", fontsize=7)
                a.set_ylabel("torque (N·m)", fontsize=7)
                a.grid(alpha=0.2)
                a.tick_params(labelsize=7)
        cb = fig.colorbar(sc_, ax=axes, fraction=0.02)
        cb.ax._is_cbar = True
        cb.set_label("phase of the gait cycle (0 to 1; linear colour scale)", fontsize=8)
        fig.suptitle(title + ": torque (N·m) against speed (rad/s), colour = phase of the gait cycle; black = motor limit", fontsize=11)
        fig.savefig(REG / f"{key}_torque.png", dpi=75)
        plt.close(fig)
        return key, None
    except Exception:  # noqa: BLE001
        return key, traceback.format_exc()


def dash_strip(m):
    """Side-view snapshots along a 100 m dash."""
    try:
        import mujoco
        from PIL import Image, ImageDraw, ImageFont
        D = json.load(gzip.open(RES / m["data"], "rt"))
        rec = D["rec"]
        sim = common.make_sim(m["terrain"], cases.PAYLOADS[m["payload"]])
        mm, d = sim.model, sim.data
        ren = mujoco.Renderer(mm, 240, 320)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        end = D["i_brake"] or len(rec["t"]) - 1
        end = min(len(rec["t"]) - 1, end + 100)
        ks = np.linspace(D["i_cmd"], end, 12).astype(int)
        img = Image.new("RGB", (320 * 6, 240 * 2), "white")
        font = ImageFont.load_default(size=14)
        p0 = np.array(rec["pos"][D["i_cmd"]])
        for n, k in enumerate(ks):
            d.qpos[:] = rec["qpos"][k]
            mujoco.mj_forward(mm, d)
            cam.lookat[:] = d.xpos[sim.base_id]
            cam.distance, cam.elevation, cam.azimuth = 2.0, -6, math.degrees(rec["yaw"][k]) + 90
            ren.update_scene(d, cam)
            tile = Image.fromarray(ren.render())
            g = ImageDraw.Draw(tile)
            dist = float(np.linalg.norm(np.array(rec["pos"][k]) - p0))
            v = rec["v"][k]
            g.text((8, 6), f"t {rec['t'][k] - m['settle']:5.1f} s  {math.hypot(v[0], v[1]):4.1f} m/s  {dist:5.1f} m", font=font, fill="white")
            img.paste(tile, (320 * (n % 6), 240 * (n // 6)))
        ren.close()
        img.save(FIG / f"strip_{m['terrain']}.jpg", quality=85)
        return None
    except Exception:  # noqa: BLE001
        return traceback.format_exc()


# ====================================================================== the document
class Doc:
    def __init__(self):
        self.toc, self.body = [], []

    def h1(self, anchor, title):
        self.toc.append((1, anchor, title))
        self.body.append(f"<h1 id='{anchor}'>{esc(title)}</h1>")

    def h2(self, anchor, title):
        self.toc.append((2, anchor, title))
        self.body.append(f"<h2 id='{anchor}'>{esc(title)}</h2>")

    def add(self, *x):
        self.body.extend(x)

    def p(self, text):
        self.body.append(f"<p>{text}</p>")

    def what(self, text):
        self.body.append(f"<p class='what'><b>How it is measured.</b> {text}</p>")

    def found(self, lines):
        lines = [l for l in lines if l]
        if lines:
            self.body.append("<div class='found'><b>What the numbers say</b><ul>" + "".join(f"<li>{l}</li>" for l in lines) + "</ul></div>")

    def more(self, title, html_):
        self.body.append(f"<details><summary>{esc(title)}</summary>{html_}</details>")

    def write(self, path, foot):
        nav = "".join(f"<a class='l{lv}' href='#{a}'>{esc(t)}</a>" for lv, a, t in self.toc)
        css = R.CSS.replace("</style>", "nav{position:fixed;top:0;bottom:0;left:0;width:270px;overflow:auto;padding:14px 10px;background:#1b1d21}"
                            "nav a{display:block;color:#cfd6e4;text-decoration:none;padding:2px 6px;font-size:13px}nav a.l1{color:#fff;font-weight:700;margin-top:10px}"
                            "nav a.l2{padding-left:18px}main{margin-left:292px;max-width:1500px}.found{background:#eef5ff;border-left:4px solid #2a5db0;padding:8px 16px;margin:10px 0}"
                            ".what{background:#f5f5f2;padding:8px 14px;border-radius:6px;max-width:1100px}details{margin:10px 0;border:1px solid #d5d8de;border-radius:6px;padding:6px 12px}"
                            "summary{cursor:pointer;font-weight:600}h1{margin-top:44px;border-bottom:4px solid #1b1d21}.vids{display:flex;flex-wrap:wrap;gap:10px}.vid{width:460px;font-size:12px}"
                            ".vid video{width:100%}</style>")
        path.write_text(f"<!doctype html><meta charset='utf-8'><title>{common.LABEL} full test report</title>{css}<nav><a class='l1' href='regimes.html'>▶ Regime browser (every gait)</a>{nav}</nav>"
                        f"<main>{''.join(self.body)}<hr><p class='note'>{foot}</p></main>")


def videos(items, clips):
    out = ["<div class='vids'>"]
    for m in items:
        c = clips.get(m["id"])
        if not c:
            continue
        poster = f" poster='../{c['shots'][1]}'" if c["shots"] else ""
        extra = "" if m["payload"] == "P0" else ", payload " + m["payload"]
        if m["latency"]:
            extra += f", delay {m['latency']:g} ms"
        out.append(f"<div class='vid'><video src='../{c['video']}' controls preload='none'{poster}></video>run {m['id']}: {esc(TLAB[m['terrain']])}, {esc(m['name'])}{extra}</div>")
    return "".join(out) + "</div>"


def line_by_class(name, ms, xval, yval, xlabel, ylabel, title):
    """One panel per terrain class, one line per terrain."""
    plt = mpl()
    fig, axes = plt.subplots(1, 3, figsize=(16, 3.8), sharey=True)
    for ax, (cname, ts) in zip(axes, CLASSES):
        for t in ts:
            acc = defaultdict(list)
            for m in ms:
                if m["terrain"] == t:
                    y = yval(m)
                    if y is not None:
                        acc[xval(m)].append(y)
            if acc:
                x = sorted(acc)
                ax.plot(x, [np.mean(acc[v]) for v in x], marker="o", ms=3, label=t)
        ax.set_title(f"{title}: {cname}", fontsize=9)
        ax.set_xlabel(xlabel, fontsize=8)
        ax.grid(alpha=0.3)
        if ax.has_data():
            ax.legend(fontsize=6, ncol=2)
    axes[0].set_ylabel(ylabel, fontsize=8)
    fig.tight_layout()
    return save(fig, name)


def tv(name, ms, value, title, fmtv="{:.2g}", rows=TER, vmax=None, cmap="magma_r"):
    """terrain x commanded vx heat map"""
    vxs = sorted({m["cmd"][0] for m in ms})
    rows = [t for t in rows if any(m["terrain"] == t for m in ms)]
    if not rows or not vxs:
        return ""
    return R.heat(name, rows, [f"{v:g}" for v in vxs], R.grid_of(ms, lambda m: m["terrain"], lambda m: m["cmd"][0], rows, vxs, value), title, fmtv, cmap, vmax)


def extremes(ms, value, label, unit, fmtv="{:.2f}"):
    """sentence: lowest and highest terrain for a per-run value (common commands only)"""
    acc = defaultdict(list)
    for m in ms:
        v = value(m)
        if v is not None:
            acc[m["terrain"]].append(v)
    if len(acc) < 2:
        return ""
    avg = {t: float(np.mean(v)) for t, v in acc.items()}
    lo, hi = min(avg, key=avg.get), max(avg, key=avg.get)
    fl = f"; flat: {fmtv.format(avg['flat'])} {unit}" if "flat" in avg else ""
    return f"{label}: lowest on <b>{TLAB[lo]}</b> ({fmtv.format(avg[lo])} {unit}), highest on <b>{TLAB[hi]}</b> ({fmtv.format(avg[hi])} {unit}){fl}."


def build(ms, S, clips, foot, errors):
    plt = mpl()
    import contact
    import motor
    D = Doc()
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3")]
    cc = [m for m in cm if cmd_of(m) in COMMON]                 # same 22 commands on every terrain
    brk = [m for m in ms if m["block"] == "E" and "brake" in m["stability"] and m["after"][0] == 0]
    by_id = {m["id"]: m for m in ms}

    def sec(fn):
        try:
            fn()
        except Exception:  # noqa: BLE001
            errors.append(f"{fn.__name__}: {traceback.format_exc()}")
            D.p(f"<b style='color:#b3261e'>Section {fn.__name__} failed to build.</b>")
            print(errors[-1], flush=True)

    ST = lambda m, *k: _get(m["stability"], k)                  # noqa: E731

    # ------------------------------------------------------------------ 0
    def summary():
        D.h1("summary", "0. Summary")
        n = len(ms)
        tip = sum(m["fell"] is not None for m in ms)
        D.add(f"<div class='banner'><b>{tip}</b> of {n} runs tipped over · <b>{sum(any(e['severity'] == 'fall' for e in m['events']) for m in ms)}</b> had a fall event · "
              f"<b>{sum(R.has(m, 'E3') for m in ms)}</b> had self-collision · {100 * sum(not m['events'] for m in ms) / n:.1f} % had no event</div>")

        def cnt(sel):
            g = [m for m in ms if sel(m)]
            return f"{sum(m['fell'] is not None for m in g)} of {len(g)}"
        D.found([
            f"Flat ground, all {sum(m['block'] == 'A1' for m in ms)} command runs: tipped <b>{cnt(lambda m: m['block'] == 'A1')}</b>. Grass and gravel combinations: {cnt(lambda m: m['block'] == 'A2')}.",
            f"Ramps, command runs: 15° <b>{cnt(lambda m: m['block'] == 'A3' and m['terrain'] in R15)}</b>, 25° <b>{cnt(lambda m: m['block'] == 'A3' and m['terrain'] in R25)}</b>.",
            f"Standing still (zero command) on ramps: {cnt(lambda m: m['block'] == 'A3' and cmd_of(m) == (0.0, 0.0, 0.0))} tipped.",
            f"10 kg mounted forward and high (P8, P9) on flat and grass: <b>{cnt(lambda m: m['block'] == 'B' and m['payload'] in ('P8', 'P9') and m['terrain'] in LEVEL)}</b>; centred 10 kg and 12 kg (P2, P12): {cnt(lambda m: m['block'] == 'B' and m['payload'] in ('P2', 'P12') and m['terrain'] in LEVEL)}.",
            f"Pushes on flat, grass and gravel: 150 N {cnt(lambda m: m['block'] == 'D' and m['push']['force'] == 150 and m['terrain'] in LEVEL)}, 250 N {cnt(lambda m: m['block'] == 'D' and m['push']['force'] == 250 and m['terrain'] in LEVEL)}, 200 N {cnt(lambda m: m['block'] == 'D' and m['push']['force'] == 200 and m['terrain'] in LEVEL)}, 300 N {cnt(lambda m: m['block'] == 'D' and m['push']['force'] == 300 and m['terrain'] in LEVEL)}.",
            f"Motor delay on flat and grass: up to 20 ms {cnt(lambda m: m['block'] == 'C' and m['latency'] <= 20 and m['terrain'] in LEVEL)}, 30 and 40 ms {cnt(lambda m: m['block'] == 'C' and m['latency'] >= 30 and m['terrain'] in LEVEL)}.",
            f"After the 6 s hold, flat straight command 8.5 had reached {mean([m['stability']['reach']['achieved'][0] for m in ms if m['block'] == 'A1' and cmd_of(m) == (8.5, 0.0, 0.0) and 'reach' in m['stability']]):.2f} m/s: where this is far below the command, settled values at high commands include acceleration."])
        D.h2("score", "0.1 Stability scorecard (one number per parameter)")
        D.what("Every terrain is compared on the same 22 commands (the ramp set). Braking uses the braking block (all speeds, brake to zero). "
               "Values are means over runs; colour runs from the best terrain (white) to the worst (red) in that column. No pass or fail limits have been given yet.")
        cols = [  # label, higher is worse, function(terrain)
            ("Runs tipped %", 1, lambda t: 100 * mean([float(m["fell"] is not None) for m in cc if m["terrain"] == t])),
            ("Braking: stop distance m", 1, lambda t: mean([ST(m, "brake", "dist") for m in brk if m["terrain"] == t and ST(m, "brake", "done") and m["fell"] is None])),
            ("Braking: nose-down °", 1, lambda t: mean([ST(m, "brake", "nose_down") for m in brk if m["terrain"] == t and m["fell"] is None])),
            ("Ground clearance, lowest joint, 1st pct cm", -1, lambda t: mean([100 * min(m["stability"]["clearance"]["p1"]) for m in cc if m["terrain"] == t])),
            ("Intended behaviour: |vx error| m/s", 1, lambda t: mean([abs(ST(m, "reach", "achieved")[0] - m["cmd"][0]) for m in cc if m["terrain"] == t and ST(m, "reach")])),
            ("|vy error| m/s", 1, lambda t: mean([abs(ST(m, "reach", "achieved")[1] - m["cmd"][1]) for m in cc if m["terrain"] == t and ST(m, "reach")])),
            ("|turn error| rad/s", 1, lambda t: mean([abs(ST(m, "reach", "achieved")[2] - m["cmd"][2]) for m in cc if m["terrain"] == t and ST(m, "reach")])),
            ("Point of contact: |fore/aft| °", 1, lambda t: mean([abs(w[0][0]) for m in cc if m["terrain"] == t for w in m["stability"]["contact_angle"] if w[0]])),
            ("Point of contact: spread °", 1, lambda t: mean([w[0][1] for m in cc if m["terrain"] == t for w in m["stability"]["contact_angle"] if w[0]])),
            ("Wobble: roll peak-to-peak °", 1, lambda t: mean([ST(m, "wobble", "roll_p2p") for m in cc if m["terrain"] == t])),
            ("Wobble: pitch peak-to-peak °", 1, lambda t: mean([ST(m, "wobble", "pitch_p2p") for m in cc if m["terrain"] == t])),
            ("Nose dive at start °", 1, lambda t: mean([ST(m, "start", "nose_down") for m in cc if m["terrain"] == t and m["cmd"][0] > 0])),
            ("Gait: cycle variation %", 1, lambda t: mean([100 * m["gait"]["cycle_cv"] for m in cc if m["terrain"] == t and (m.get("gait") or {}).get("cycle_cv") is not None])),
            ("Gait: left-right contact imbalance %", 1, lambda t: mean([100 * abs(m["gait"]["balance_lr"]) for m in cc if m["terrain"] == t and m.get("gait") and m["cmd"][1] == 0 and m["cmd"][2] == 0])),
            ("Hip line: wheel sideways offset cm", 1, lambda t: mean([abs(v) for m in cc if m["terrain"] == t for v in m["stability"]["hip_offset_cm"]["wheel_mean"]])),
            ("Hip joint away from standing rad", 1, lambda t: mean([v for m in cc if m["terrain"] == t for v in m["stability"]["hip_offset_cm"]["hip_dev_rad"]])),
            ("Not scored: self clearance, smallest cm", -1, lambda t: mean([100 * S[m["id"]]["selfclear"][0] for m in cc if m["terrain"] == t and m["id"] in S]))]
        V = np.array([[f(t) for _, _, f in cols] for t in TER], float)
        body = ["<div style='overflow:auto'><table><tr><th>terrain</th>" + "".join(f"<th style='max-width:90px'>{esc(c[0])}</th>" for c in cols) + "</tr>"]
        for i, t in enumerate(TER):
            row = [f"<td>{esc(TLAB[t])}</td>"]
            for j, (_, sign, _) in enumerate(cols):
                col = V[:, j][np.isfinite(V[:, j])]
                v = V[i, j]
                a = 0.0
                if col.size and np.isfinite(v) and col.max() > col.min():
                    a = (v - col.min()) / (col.max() - col.min())
                    a = a if sign > 0 else 1 - a
                row.append(f"<td style='background:rgba(214,60,45,{0.7 * a:.2f})'>{'-' if not np.isfinite(v) else f'{v:.3g}'}</td>")
            body.append("<tr>" + "".join(row) + "</tr>")
        D.add("".join(body) + "</table></div>")
        D.h2("cover", "0.2 Requested items, one by one")
        items = [("Events: fall, base below 0.3 m, self-collision, roll and tip beyond 17°; multiple runs", "events", "done"),
                 ("Braking behaviour", "s-brake", "done"), ("Brake from every command combination, also reverse", "s-brakeall", "done"),
                 ("Joint to ground clearance", "s-clear", "done"), ("Reaching intended behaviour", "s-reach", "done"), ("Point of contact (orientation)", "s-poc", "done; not measurable on gravel"),
                 ("Wobble", "s-wobble", "done"), ("Nose diving at the beginning", "s-nose", "done"), ("Gait quality and visualisation in all regimes", "gait", "done; every command regime in the regime browser"),
                 ("Joint position offset from hip line", "s-hip", "done"), ("Base clearance, self joint clearance (struck out: counted as events)", "s-self", "events; smallest values shown, not scored"),
                 ("Erraticness: FFT of intended torque, position and wheel-speed outputs", "erratic", "done (cutoff by the 1/e² rule, as interpreted for this report)"),
                 ("Vibration: the same on the feedback", "vib", "done"), ("Noise accumulation", "vib-growth", "done (fixed 20 Hz cutoff, a choice made for this report)"),
                 ("Jerk on all joints and states", "jerk", "done"), ("Path radius: actual against intended", "path", "done"), ("16 payload settings", "payload", "done"),
                 ("Latencies", "latency", "done"), ("Pushes at different points and heights", "push", "done"), ("Terrains: flat, grass, gravel, 15° and 25° at 8 headings", "events", "done"),
                 ("Earlier-report pictures: torque limits, torque-speed for all joints, one-cycle path, contact by terrain and speed", "torque", "done"),
                 ("DriveLab pictures: event views, gait, contact, dash strip, support from above, leg side views, torque diagrams, time at maximum torque", "drivelab", "done, drawn from saved data; the live browser view is not available"),
                 ("Video clips with live panels", "clips", f"{len(clips)} clips; not one per run"), ("JSON files kept", "method", "done")]
        D.add(table(["item", "where", "status"], [[esc(a), f"<a href='#{b}'>open</a>", esc(c)] for a, b, c in items]))

    # ------------------------------------------------------------------ 1
    def events():
        D.h1("events", "1. Event analysis (highest priority)")
        D.what("Checked at every 0.5 ms physics step. <b>E1</b> base lower than 0.30 m above the ground surface (fall). <b>E2</b> roll or pitch 70° or more from upright (fall). "
               "<b>E3</b> any two robot parts touch. <b>E4 / E5</b> roll or pitch beyond 17° relative to the ground. Breaks shorter than 0.1 s are merged into one event.")
        n = len(ms)
        minutes = sum(m["dur"] for m in ms) / 60
        rows = []
        for eid, name, sev in R.EV:
            runs = sum(R.has(m, eid) for m in ms)
            ev = [e for m in ms for e in m["events"] if e["id"] == eid]
            rows.append([f"{eid} {name}", sev, runs, 100 * runs / n, len(ev), len(ev) / minutes, float(np.median([e["dur"] for e in ev])) if ev else None,
                         max((e["peak"] for e in ev), default=None) if eid != "E1" else min((e["peak"] for e in ev), default=None)])
        D.add(table(["event", "severity", "runs", "% of runs", "events", "per minute", "median duration s", "worst value"], rows, [s for _, _, s in R.EV]))
        D.h2("ev-block", "1.1 By test block and terrain")
        D.add(R.breakdown(ms, "By test block", lambda m: f"{m['block']} {R.BLOCKS[m['block']]}"))
        D.add(R.breakdown(cc, "By terrain (the same 22 commands on each)", lambda m: m["terrain"], TER))
        fig, ax = plt.subplots(figsize=(16, 4.5))
        x = np.arange(len(TER))
        for i, (eid, name, _) in enumerate(R.EV):
            ax.bar(x + (i - 2) * 0.16, [100 * mean([float(R.has(m, eid)) for m in cc if m["terrain"] == t]) for t in TER], 0.16, label=f"{eid} {name}")
        ax.set_xticks(x, TER, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("% of runs with the event (same 22 commands)")
        ax.set_xlabel(R.AX_TERRAIN)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3, axis="y")
        fig.tight_layout()
        D.add(save(fig, "ev_bars.png"))
        D.h2("ev-cmd", "1.2 By command (terrain × speed, speed × turn, speed × sideways)")
        a1 = [m for m in ms if m["block"] == "A1"]
        for eid, name, _ in R.EV:
            D.add(tv(f"e_{eid}_tv.png", cm, lambda m, eid=eid: 100.0 * R.has(m, eid), f"{eid} {name}: % of command runs", "{:.0f}", vmax=100))
        for key, idx, lab in (("wz", 2, "turn rate"), ("vy", 1, "sideways")):
            vals = sorted({m["cmd"][idx] for m in a1})
            vxs = sorted({m["cmd"][0] for m in a1})
            h = ""
            for eid, name, _ in R.EV:
                h += R.heat(f"e_{eid}_{key}.png", [f"{key} {v:g}" for v in vals], [f"{v:g}" for v in vxs],
                            R.grid_of(a1, lambda m: m["cmd"][idx], lambda m: m["cmd"][0], vals, vxs, lambda m, eid=eid: 100.0 * R.has(m, eid)), f"{name}: % of flat runs, {lab} × vx", "{:.0f}", vmax=100)
            D.more(f"Flat ground: events by {lab} and forward speed", h)
        D.h2("ev-when", "1.3 When and how events happen")
        for field, lab in (("phase", "phase of the run"), ("band", "driving network (inferred from the command)")):
            c = Counter((e["id"], e[field]) for m in ms for e in m["events"])
            keys = sorted({k[1] for k in c})
            D.add(f"<h3>By {lab}</h3>", table([field] + [e for e, _, _ in R.EV], [[k] + [c[(e, k)] for e, _, _ in R.EV] for k in keys]))
        fig, axes = plt.subplots(2, 5, figsize=(17, 6))
        for j, (eid, name, _) in enumerate(R.EV):
            ev = [(e, m) for m in ms for e in m["events"] if e["id"] == eid]
            axes[0, j].hist([e["t"] - m["settle"] for e, m in ev if m["block"] not in ("F", "G")], bins=np.linspace(-1.5, 16, 70))
            axes[0, j].set_title(f"{eid}: time after command start (s)", fontsize=9)
            axes[0, j].set_xlabel("time after the command starts (s)", fontsize=8)
            axes[0, j].set_ylabel("number of events", fontsize=8)
            axes[1, j].hist([e["speed"] for e, _ in ev], bins=np.linspace(0, 12, 49), color="#c44e52")
            axes[1, j].set_title(f"{eid}: speed at onset (m/s)", fontsize=9)
            axes[1, j].set_xlabel("body speed when the event starts (m/s)", fontsize=8)
            axes[1, j].set_ylabel("number of events", fontsize=8)
        fig.tight_layout()
        D.add(save(fig, "ev_hist.png"))
        pc = Counter(p for m in ms for e in m["events"] for p in e["parts"])
        D.add("<h3>Self-collision: which parts touch</h3>", table(["pair", "events"], [[p, v] for p, v in pc.most_common(25)]))
        D.found([f"Most frequent contact: <b>{esc(pc.most_common(1)[0][0])}</b> ({pc.most_common(1)[0][1]} events)." if pc else ""])
        D.h2("ev-videos", "1.4 Worst conditions, with videos")
        worst = defaultdict(list)
        for m in ms:
            worst[(m["block"], m["terrain"], m["payload"], m["latency"], m["cmd"][0])].append(m)
        ranked = sorted((g for g in worst.items() if len(g[1]) >= 3), key=lambda g: (-mean([float(m["fell"] is not None) for m in g[1]]), -len(g[1])))[:30]
        D.add(table(["block", "terrain", "payload", "delay ms", "vx", "runs", "tipped", "clips"],
                    [[k[0], k[1], k[2], f"{k[3]:g}", f"{k[4]:g}", len(g), sum(m["fell"] is not None for m in g), " ".join(R.link(clips.get(m["id"]), str(m["id"])) for m in g if m["id"] in clips)] for k, g in ranked]))
        falls = [m for m in ms if m["id"] in clips and m["fell"] is not None]
        for blk in dict.fromkeys(m["block"] for m in falls):
            g = [m for m in falls if m["block"] == blk]
            D.more(f"Fall videos: {R.BLOCKS[blk]} ({len(g)})", videos(g[:40], clips))
        for eid, name, _ in R.EV[2:]:
            g = [m for m in ms if m["id"] in clips and m["fell"] is None and R.has(m, eid)]
            D.more(f"Videos without a tip-over: {name} ({len(g)})", videos(g[:24], clips))
        D.p("Every event of every run, with its time, speed, command and parts: <a href='../report/events.html'>event page of the first report</a> and metrics_all.json.")

    # ------------------------------------------------------------------ 2
    def braking():
        D.h1("stability", "2. Stability")
        D.h2("s-brake", "2.1 Braking behaviour")
        D.what("From the moment the command drops: stopping distance and time (until under 0.1 m/s), largest nose-down pitch and roll, sideways shift, heading change, time with wheels off the ground, and how far it rolls back.")
        D.found([extremes([m for m in brk if m["fell"] is None], lambda m: ST(m, "brake", "dist") if ST(m, "brake", "done") else None, "Stopping distance (mean over braking speeds)", "m"),
                 extremes([m for m in brk if m["fell"] is None], lambda m: ST(m, "brake", "nose_down"), "Nose-down pitch while braking", "°", "{:.1f}")])
        for key, label in (("dist", "stopping distance (m)"), ("time", "stopping time (s)"), ("nose_down", "nose-down pitch (°)"), ("nose_up", "nose-up pitch (°)"), ("roll", "roll (°)"),
                           ("lat", "sideways shift (m)"), ("heading", "heading change (°)"), ("wheels_off_s", "wheel time off the ground (s)"), ("back_overshoot_m", "roll-back (m)")):
            D.add(line_by_class(f"b_{key}.png", [m for m in brk if m["fell"] is None], lambda m: m["cmd"][0],
                                lambda m, key=key: ST(m, "brake", key) if (ST(m, "brake", "done") or key not in ("dist", "time")) else None, "commanded speed before braking (m/s)", label, label))
        D.add(tv("b_done.png", brk, lambda m: 100.0 * (bool(ST(m, "brake", "done")) and m["fell"] is None), "% of braking runs that stopped without tipping", "{:.0f}", vmax=100, cmap="viridis"))
        rows = []
        for blk, lab in (("E", "6 s"), ("El", "14 s")):
            g = [m for m in ms if m["block"] == blk and ST(m, "brake") and m["cmd"][0] > 0]
            for t in LEVEL:
                for v in sorted({m["cmd"][0] for m in g}):
                    for to in (0, -1):
                        s = [m for m in g if m["terrain"] == t and m["cmd"][0] == v and m["after"][0] == to]
                        if s:
                            rows.append([lab, t, v, to, len(s), mean([ST(m, "brake", "v0") for m in s]), mean([ST(m, "brake", "dist") for m in s if ST(m, "brake", "done")]),
                                         mean([ST(m, "brake", "time") for m in s if ST(m, "brake", "done")]), mean([ST(m, "brake", "nose_down") for m in s]), sum(m["fell"] is not None for m in s)])
        D.add("<h3>Speed really reached when the brake came on</h3><div class='scroll'>" + table(["run-up", "terrain", "command", "brake to", "runs", "speed m/s", "distance m", "time s", "nose-down °", "tipped"], rows) + "</div>")
        rev = [m for m in ms if m["block"] == "E" and m["after"][0] == -1 and ST(m, "brake")]
        D.add("<h3>Straight into reverse</h3>", tv("b_rev_time.png", [m for m in rev if m["fell"] is None], lambda m: ST(m, "brake", "time"), "time to reach 90 % of -1 m/s (s)", "{:.1f}"),
              tv("b_rev_nose.png", rev, lambda m: ST(m, "brake", "nose_down"), "nose-down pitch going into reverse (°)", "{:.0f}"),
              tv("b_rev_tip.png", rev, lambda m: 100.0 * (m["fell"] is not None), "% tipped going into reverse", "{:.0f}", vmax=100))

    def braking_all():
        D.h2("s-brakeall", "2.2 Braking from every command combination")
        D.what("Every command run ends with a 4 s brake to zero. Here are those brakes for each combination of forward, sideways and turn command, including reverse.")
        g = [m for m in cm if ST(m, "brake")]
        a1 = [m for m in g if m["block"] == "A1"]
        vxs = sorted({m["cmd"][0] for m in a1})
        for key, label in (("dist", "stopping distance (m)"), ("nose_down", "nose-down pitch (°)"), ("roll", "roll (°)"), ("heading", "heading change (°, absolute)"), ("lat", "sideways shift (m, absolute)")):
            for idx, name in ((2, "turn"), (1, "sideways")):
                vals = sorted({m["cmd"][idx] for m in a1})
                D.add(R.heat(f"ba_{key}_{name}.png", [f"{name} {v:g}" for v in vals], [f"{v:g}" for v in vxs],
                             R.grid_of(a1, lambda m: m["cmd"][idx], lambda m: m["cmd"][0], vals, vxs, lambda m: None if ST(m, "brake", key) is None else abs(ST(m, "brake", key))),
                             f"flat: braking {label}, {name} × forward command", "{:.2g}"))
            D.add(tv(f"ba_{key}_terr.png", g, lambda m, key=key: None if ST(m, "brake", key) is None else abs(ST(m, "brake", key)), f"braking {label}, all terrains", "{:.2g}"))
        D.add(tv("ba_tip.png", g, lambda m: 100.0 * any(e["id"] == "E2" and e["phase"] == "braking" for e in m["events"]), "% of runs that tipped during the brake", "{:.0f}", vmax=100))

    def clearance():
        D.h2("s-clear", "2.3 Joint to ground clearance")
        D.what("Smallest distance from each thigh, knee (joint point) and calf to the ground surface, sampled at 50 Hz: the minimum, and the value exceeded 99 % of the time.")
        joints = [f"{l} {p}" for l in LEGS for p in ("thigh", "knee", "calf")]
        for key, label in (("min", "smallest (cm)"), ("p1", "exceeded 99 % of the time (cm)")):
            D.add(R.heat(f"c_{key}.png", TER, joints, [[mean([100 * m["stability"]["clearance"][key][j] for m in cc if m["terrain"] == t]) for j in range(12)] for t in TER], f"clearance {label}: terrain × joint (22 commands)", "{:.1f}", "viridis"))
        D.add(tv("c_low.png", cm, lambda m: 100 * min(m["stability"]["clearance"]["min"]), "lowest clearance of any joint (cm)", "{:.1f}", cmap="viridis"))
        fig, axes = plt.subplots(1, 3, figsize=(16, 4))
        for ax, j, p in zip(axes, range(3), ("thigh", "knee", "calf")):
            for cname, ts in CLASSES:
                ax.hist([100 * m["stability"]["clearance"]["min"][3 * L + j] for m in cm if m["terrain"] in ts for L in range(4)], bins=60, histtype="step", density=True, label=cname)
            ax.set_title(f"{p}: distribution of the smallest clearance per run (cm)", fontsize=9)
            ax.set_xlabel(f"smallest {p} clearance to the ground in a run (cm)", fontsize=8)
            ax.set_ylabel("probability density (1/cm)", fontsize=8)
            ax.legend(fontsize=7)
        fig.tight_layout()
        D.add(save(fig, "c_dist.png"))
        D.found([extremes(cc, lambda m: 100 * min(m["stability"]["clearance"]["p1"]), "Lowest joint, 99 % value", "cm", "{:.1f}")])

    def reach():
        D.h2("s-reach", "2.4 Reaching the intended behaviour")
        D.what("Achieved forward speed, sideways speed and turn rate (mean over the last 3 s of the command) against what was requested, time to first reach 90 %, and overshoot.")
        for axis, name in enumerate(("vx", "vy", "wz")):
            alone = [m for m in cm if ST(m, "reach") and all(abs(m["cmd"][a]) < 1e-9 for a in range(3) if a != axis)]
            D.add(line_by_class(f"r_{name}.png", alone, lambda m, axis=axis: m["cmd"][axis], lambda m, axis=axis: ST(m, "reach", "achieved")[axis], f"commanded {name} ({R.UNIT[name]})", f"achieved {name} ({R.UNIT[name]}), mean of the last 3 s", f"{name} alone"))
            D.add(tv(f"r_err_{name}.png", cm, lambda m, axis=axis: abs(ST(m, "reach", "achieved")[axis] - m["cmd"][axis]) if ST(m, "reach") else None, f"|achieved - commanded| {name} ({R.UNIT[name]})", "{:.2f}"))
            h = tv(f"r_t90_{name}.png", cm, lambda m, axis=axis: ST(m, "reach", "t90")[axis] if ST(m, "reach") else None, f"time to 90 % of {name} (s)", "{:.1f}")
            h += tv(f"r_over_{name}.png", cm, lambda m, axis=axis: ST(m, "reach", "overshoot_pct")[axis] if ST(m, "reach") else None, f"overshoot of {name} (%)", "{:.0f}")
            D.more(f"{name}: time to 90 % and overshoot", h)
        a1 = [m for m in cm if m["block"] == "A1" and ST(m, "reach")]
        vxs = sorted({m["cmd"][0] for m in a1})
        for idx, name in ((2, "turn"), (1, "sideways")):
            vals = sorted({m["cmd"][idx] for m in a1})
            for axis, an_ in ((0, "vx"), (idx, name)):
                D.add(R.heat(f"r_cross_{name}_{axis}.png", [f"{name} {v:g}" for v in vals], [f"{v:g}" for v in vxs],
                             R.grid_of(a1, lambda m: m["cmd"][idx], lambda m: m["cmd"][0], vals, vxs, lambda m: ST(m, "reach", "achieved")[axis]), f"flat: achieved {an_} when {name} × vx are commanded together", "{:.2f}", "viridis"))
        flat = [m for m in a1 if m["cmd"][1] == 0 and m["cmd"][2] == 0]
        D.found(["Flat, straight, achieved vx after 3 to 6 s: " + ", ".join(f"{v:g} → {mean([ST(m, 'reach', 'achieved')[0] for m in flat if m['cmd'][0] == v]):.2f}" for v in sorted({m['cmd'][0] for m in flat})) + " m/s."])

    def poc():
        D.h2("s-poc", "2.5 Point of contact (orientation)")
        D.what("DriveLab's definition: the angle of the line from each wheel's axle to its ground contact point, from straight down, in the body frame. Fore/aft positive = ahead of the axle; side positive = left of the axle. Not measurable on gravel (the soil model holds the wheel with forces).")
        pool = [m for m in cm if m["id"] in S and "ang" in S[m["id"]] and m["terrain"] != "gravel"]

        def stack(sel):
            g = [S[m["id"]] for m in pool if sel(m)]
            if not g:
                return np.zeros((0, 4), bool), np.zeros((0, 4, 2))
            return np.concatenate([x["con"] for x in g]), np.concatenate([x["ang"] for x in g])
        for key, groups, label in (
                ("terrain", [("flat", lambda m: m["terrain"] == "flat"), ("grass", lambda m: m["terrain"] == "grass"), ("15° ramps", lambda m: m["terrain"] in R15), ("25° ramps", lambda m: m["terrain"] in R25)], "by terrain"),
                ("speed", [(f"flat, vx {a:g} to {b:g}", lambda m, a=a, b=b: m["terrain"] == "flat" and a <= m["cmd"][0] < b) for a, b in ((-1, -0.1), (-0.1, 0.6), (0.6, 2.5), (2.5, 4.5), (4.5, 6.5), (6.5, 9))], "by speed on flat"),
                ("head15", [(TLAB[t], lambda m, t=t: m["terrain"] == t) for t in R15], "by heading, 15°"), ("head25", [(TLAB[t], lambda m, t=t: m["terrain"] == t) for t in R25], "by heading, 25°")):
            down, ang, gr, n0 = [], [], [], 0
            blocks = []
            for lab, sel in groups:
                d_, a_ = stack(sel)
                if len(d_):
                    blocks.append((lab, n0, n0 + len(d_)))
                    down.append(d_)
                    ang.append(a_)
                    n0 += len(d_)
            if not blocks:
                continue
            down, ang = np.concatenate(down), np.concatenate(ang)
            gr = [(lab, (np.arange(n0) >= a) & (np.arange(n0) < b)) for lab, a, b in blocks]
            contact.gait.DPI = 80
            contact.render(FIG / f"poc_{key}.png", down, ang, gr, f"{common.LABEL}: wheel contact angle {label}", "command runs", 17.4)
            D.add(f"<h3>Contact maps and histograms {label}</h3>", R.img(f"poc_{key}.png"))
        for a, name in enumerate(("fore/aft", "side")):
            fig, axes = plt.subplots(2, 4, figsize=(17, 7))
            for L, leg in enumerate(LEGS):
                for r, (stat, sname) in enumerate(((0, "mean"), (1, "spread"))):
                    ax = axes[r, L]
                    for t in [t for t in TER if t != "gravel"]:
                        acc = defaultdict(list)
                        for m in cm:
                            w = m["stability"]["contact_angle"][L][a]
                            if m["terrain"] == t and w:
                                acc[m["cmd"][0]].append(w[stat])
                        if acc:
                            x = sorted(acc)
                            ax.plot(x, [np.mean(acc[v]) for v in x], lw=1, color="black" if t == "flat" else ("green" if t == "grass" else ("#1f77b4" if t in R15 else "#d62728")), alpha=1 if t in LEVEL else 0.45)
                    ax.set_title(f"{leg} {name} {sname} (°)", fontsize=9)
                    ax.set_xlabel(R.AX_VX, fontsize=8)
                    ax.set_ylabel(f"{name} contact angle, {sname} over runs (°)", fontsize=8)
                    ax.grid(alpha=0.3)
            fig.suptitle("black flat, green grass, blue 15° headings, red 25° headings; angle from straight down, body frame", fontsize=9)
            fig.tight_layout()
            D.add(save(fig, f"poc_line_{'fore' if a == 0 else 'side'}.png"))
            D.add(tv(f"poc_tv_{'fore' if a == 0 else 'side'}.png", cm, lambda m, a=a: mean([w[a][0] for w in m["stability"]["contact_angle"] if w[a]]) if any(w[a] for w in m["stability"]["contact_angle"]) else None, f"mean {name} contact angle (°)", "{:.1f}", cmap="coolwarm"))
        D.more("Table: mean ± spread (extremes) per terrain and wheel", "".join(f"<h3>{name}</h3>" + table(["terrain"] + list(LEGS), [[t] + [
            (lambda v: "-" if not v else f"{np.mean([x[0] for x in v]):.1f} ± {np.mean([x[1] for x in v]):.1f} ({min(x[2] for x in v):.0f} to {max(x[3] for x in v):.0f})")([m["stability"]["contact_angle"][L][a] for m in cm if m["terrain"] == t and m["stability"]["contact_angle"][L][a]]) for L in range(4)] for t in TER if t != "gravel"]) for a, name in enumerate(("fore/aft", "side"))))
        d_, a_ = stack(lambda m: m["terrain"] == "flat")
        if len(d_):
            D.found(["Flat, share of time each wheel is on the ground: " + ", ".join(f"{l} {100 * d_[:, i].mean():.0f} %" for i, l in enumerate(LEGS)) + ".",
                     "Flat, median fore/aft contact angle: " + ", ".join(f"{l} {np.nanmedian(a_[:, i, 0]):+.1f}°" for i, l in enumerate(LEGS)) + "."])

    def wobble_nose_hip():
        D.h2("s-wobble", "2.6 Wobble")
        D.what("Over the settled stretch: RMS of roll and pitch rate, peak-to-peak roll and pitch, the main wobble frequency and the ripple of the turn rate.")
        keys = (("roll_p2p", "roll peak to peak (°)"), ("pitch_p2p", "pitch peak to peak (°)"), ("roll_rate_rms", "roll rate RMS (rad/s)"), ("pitch_rate_rms", "pitch rate RMS (rad/s)"), ("freq", "main wobble frequency (Hz)"), ("yaw_ripple", "turn rate ripple (rad/s)"))
        D.found([extremes(cc, lambda m, k=k: ST(m, "wobble", k), l, "") for k, l in keys[:2]])
        for k, label in keys:
            D.add(tv(f"w_{k}.png", cm, lambda m, k=k: ST(m, "wobble", k), label))
        for k, label in keys[:2]:
            D.add(line_by_class(f"w_line_{k}.png", [m for m in cm if m["cmd"][1] == 0 and m["cmd"][2] == 0], lambda m: m["cmd"][0], lambda m, k=k: ST(m, "wobble", k), R.AX_VX, label, label))
        D.h2("s-nose", "2.7 Nose diving at the beginning")
        D.what("The first 1.5 s after a command from standstill: largest nose-down pitch, lowest clearance of the front legs, and time with both rear wheels off the ground.")
        for k, label, sc in (("nose_down", "largest nose-down pitch (°)", 1), ("front_clear", "lowest front clearance (cm)", 100), ("rear_off_s", "both rear wheels off (s)", 1)):
            f = lambda m, k=k, sc=sc: None if ST(m, "start", k) is None else sc * ST(m, "start", k)  # noqa: E731
            D.add(tv(f"n_{k}.png", cm, f, label), line_by_class(f"n_line_{k}.png", [m for m in cm if m["cmd"][1] == 0 and m["cmd"][2] == 0], lambda m: m["cmd"][0], f, R.AX_VX, label, label))
        D.found([extremes([m for m in cc if m["cmd"][0] > 0], lambda m: ST(m, "start", "nose_down"), "Nose-down at a forward start", "°", "{:.1f}")])
        D.h2("s-hip", "2.8 Joint position offset from the hip line")
        D.what("Sideways position of each knee and wheel relative to the front-to-back line through its own hip, body frame (standing offset is about 10 to 15 cm), and how far the hip joint is from its standing angle.")
        fig, axes = plt.subplots(2, 4, figsize=(17, 9))
        for L, leg in enumerate(LEGS):
            for r, (cname, ts) in enumerate((("flat, grass, gravel", LEVEL), ("ramps", R15 + R25))):
                ax = axes[r, L]
                g = [S[m["id"]]["top"][:, L] for m in cm if m["terrain"] in ts and m["id"] in S and "top" in S[m["id"]]]
                if not g:
                    continue
                x = np.concatenate(g)
                for part, name, col in ((1, "wheel", "Blues"),):
                    *_, im_ = ax.hist2d(x[:, part, 1] + (0 if L % 2 == 0 else 0), x[:, part, 0], bins=90, range=[[-30, 30], [-35, 35]], cmin=1, cmap=col, norm=__import__("matplotlib").colors.LogNorm())
                    cb = fig.colorbar(im_, ax=ax, fraction=0.05)
                    cb.ax._is_cbar = True
                    cb.set_label("50 Hz samples per 0.67 × 0.78 cm cell (log colour scale)", fontsize=6)
                ax.axvline(0, color="black", lw=0.8, ls="--")
                ax.invert_xaxis()
                ax.set_title(f"{leg} WHEEL from above, {cname}", fontsize=8)
                ax.set_xlabel("sideways from hip line (cm, left positive)", fontsize=7)
                ax.set_ylabel("fore/aft from hip (cm)", fontsize=7)
        fig.tight_layout()
        D.add(save(fig, "h_top.png"))
        import fig_knee
        fig_knee.draw(out=FIG / "h_top_knee.png")
        D.add(R.img("h_top_knee.png"))
        for part in ("wheel", "knee"):
            for stat, lab in (("mean", "mean"), ("p95", "95th percentile of the size")):
                D.add(R.heat(f"h_{part}_{stat}.png", TER, list(LEGS), [[mean([m["stability"]["hip_offset_cm"][f"{part}_{stat}"][L] for m in cc if m["terrain"] == t]) for L in range(4)] for t in TER], f"{part} sideways offset, {lab} (cm)", "{:.1f}", "coolwarm" if stat == "mean" else "magma_r"))
        D.add(tv("h_hipdev.png", cm, lambda m: mean(m["stability"]["hip_offset_cm"]["hip_dev_rad"]), "hip joint distance from standing angle (rad)", "{:.2f}"))
        D.h2("s-self", "2.9 Self clearance (struck out in the test notes: counted as events; values kept)")
        D.what("Smallest surface gap between two legs, or leg and trunk, from the saved poses at 25 Hz. Not scored. Touching is counted at 2000 Hz in the events chapter.")
        D.add(tv("sc.png", [m for m in cm if m["id"] in S], lambda m: 100 * S[m["id"]]["selfclear"][0], "mean smallest self clearance (cm)", "{:.1f}", cmap="viridis"))
        c = Counter(S[m["id"]]["selfclear"][1] for m in cm if m["id"] in S)
        D.add(table(["closest pair", "runs where it was the closest"], [[a, b] for a, b in c.most_common(10)]))

    # ------------------------------------------------------------------ 3, 4, 5
    ref = {}
    for m in sorted((m for m in cm if (m.get("gait") or {}).get("f0")), key=lambda m: math.hypot(*m["cmd"][:2])):
        if math.hypot(*m["cmd"][:2]) > 0.2:
            ref.setdefault(m["terrain"], max(m["gait"]["fc"]))
    ER = {}
    for m in cm:
        if m.get("erratic"):
            ER[m["id"]] = m["erratic"]
        elif "erratic" in m and "spec" in m and m["terrain"] in ref:
            z = np.load(RES / m["spec"])
            names, cum, tot = [str(x) for x in z["names"]], z["cum"], z["tot"]
            hi = np.array([np.interp(ref[m["terrain"]], an.FGRID, cum[:, i]) for i in range(len(names))])
            ER[m["id"]] = {g: dict(e_high=float(hi[ix].mean()), share=float(np.mean(hi[ix] / np.maximum(tot[ix], 1e-12)))) for g, ix in an.groups_of(names).items()}
    OUTS = (("tau_asked_leg", "intended leg torque", "N·m"), ("tau_asked_wheel", "intended wheel torque", "N·m"), ("pos_target", "position targets", "rad"), ("wheel_target", "wheel speed targets", "rad/s"))
    FEED = (("q", "joint positions", "rad"), ("dq_leg", "leg joint speeds", "rad/s"), ("dq_wheel", "wheel speeds", "rad/s"), ("tau_leg", "applied leg torque", "N·m"),
            ("tau_wheel", "applied wheel torque", "N·m"), ("gyro", "body turn rates", "rad/s"), ("accel", "body acceleration", "m/s²"))
    flat_straight = {m["cmd"][0]: m for m in cm if m["terrain"] == "flat" and m["cmd"][1] == 0 and m["cmd"][2] == 0 and m["rep"] == 0}

    def spectral(sigs, prefix):
        D.add("<div class='found'><b>Read share together with RMS.</b> Rolling runs (many speeds up to 3 m/s) have no stepping gait, so they borrow another run's cutoff and their signals can be very quiet: a high share there does not mean a large disturbance.</div>")
        val = lambda m, g, f: (ER.get(m["id"], {}).get(g) or {}).get(f)  # noqa: E731
        straight = [m for m in cm if m["cmd"][1] == 0 and m["cmd"][2] == 0]
        D.add(R.heat(f"{prefix}_overview.png", [s[1] for s in sigs], [f"{v:g}" for v in sorted(flat_straight)],
                     [[100 * mean([val(m, g, "share") for m in straight if m["terrain"] == "flat" and m["cmd"][0] == v]) for v in sorted(flat_straight)] for g, _, _ in sigs], "flat, straight: % of energy beyond the cutoff", "{:.1f}", cell=0.75, yl="signal"))
        D.add(R.heat(f"{prefix}_terr.png", TER, [s[1] for s in sigs], [[100 * mean([val(m, g, "share") for m in cc if m["terrain"] == t]) for g, _, _ in sigs] for t in TER], "terrain × signal: % beyond the cutoff (22 commands)", "{:.1f}", cell=1.1, xl="signal"))
        for g, label, unit in sigs:
            D.add(f"<h3>{esc(label)}</h3>")
            D.add(line_by_class(f"{prefix}_{g}_share.png", straight, lambda m: m["cmd"][0], lambda m, g=g: None if val(m, g, "share") is None else 100 * val(m, g, "share"), R.AX_VX, "% beyond cutoff", f"{label}: share"))
            D.add(line_by_class(f"{prefix}_{g}_rms.png", straight, lambda m: m["cmd"][0], lambda m, g=g: None if val(m, g, "e_high") is None else math.sqrt(max(val(m, g, "e_high"), 0)), R.AX_VX, f"RMS beyond cutoff ({unit})", f"{label}: RMS"))
            h = tv(f"{prefix}_{g}_tv.png", cm, lambda m, g=g: None if val(m, g, "share") is None else 100 * val(m, g, "share"), f"{label}: % beyond cutoff (all commands)", "{:.1f}")
            h += tv(f"{prefix}_{g}_tvr.png", cm, lambda m, g=g: None if val(m, g, "e_high") is None else math.sqrt(max(val(m, g, "e_high"), 0)), f"{label}: RMS beyond cutoff ({unit})")
            a1 = [m for m in cm if m["block"] == "A1"]
            for idx, name in ((2, "turn"), (1, "sideways")):
                vals, vxs = sorted({m["cmd"][idx] for m in a1}), sorted({m["cmd"][0] for m in a1})
                h += R.heat(f"{prefix}_{g}_{name}.png", [f"{name} {v:g}" for v in vals], [f"{v:g}" for v in vxs], R.grid_of(a1, lambda m: m["cmd"][idx], lambda m: m["cmd"][0], vals, vxs, lambda m: None if val(m, g, "share") is None else 100 * val(m, g, "share")), f"flat, {label}: {name} × vx (%)", "{:.1f}")
            D.more(f"{label}: all terrains, turning and sideways", h)

        def joint_share(prefixes, title, name):
            h = ""
            for g, label, _ in sigs:
                if g not in prefixes:
                    continue
                keys = sorted({k for m in cc if m["id"] in S for k in S[m["id"]].get("joint_er", {}) if k.split(":")[0] == g}, key=lambda k: (k.split("_")[-1], k))
                if not keys:
                    continue
                vxs = sorted({m["cmd"][0] for m in cm if m["terrain"] == "flat"})
                M = [[100 * mean([S[m["id"]]["joint_er"][k][0] for m in cm if m["terrain"] == "flat" and m["cmd"][0] == v and m["id"] in S and k in S[m["id"]].get("joint_er", {})]) for v in vxs] for k in keys]
                h += R.heat(f"{name}_{g}.png", [k.split(":")[1] for k in keys], [f"{v:g}" for v in vxs], M, f"flat, {label}: % beyond cutoff per joint / axis (stepping runs)", "{:.1f}", yl="joint, or body axis (x forward, y left, z up)")
            D.add(f"<h3>{title}</h3>", h)
        joint_share([s[0] for s in sigs], "Which joint is worst (flat)", prefix + "_joint")

    def erratic():
        D.h1("erratic", "3. Erraticness: what the policy asks for")
        D.what("Method: (1) fit a smooth repeating curve to each wheel centre's path in the body frame over the last 3 s of the command; (2) assume the robot follows it perfectly at its speed and write it as height against distance, y(x); "
               "(3) Fourier transform y(x) and take as cutoff the last frequency whose amplitude is still at least the largest peak divided by e²; (4) integrate the spectral energy density of each real signal beyond that cutoff. "
               "Applied to the intended torque (before the motor limit), the position targets and the wheel speed targets. Share = energy beyond the cutoff divided by all energy (average removed). The largest of the four wheel cutoffs is used for body signals; each joint uses its own wheel's cutoff.")
        D.p(f"Limits: 50 Hz signals cannot show anything above 25 Hz. Where the wheel does not always move forward, y(t) is used instead of y(x). Runs without a stepping gait (rolling) borrow the cutoff of the slowest stepping run on the same terrain.")
        D.h2("er-method", "3.1 The method, step by step, at several speeds")
        picks = [(f"flat_{v:g}", flat_straight[v]) for v in (1, 2, 3, 4, 5, 8.5) if v in flat_straight and "spec" in flat_straight[v]]
        picks += [(f"{t}_3", m) for t in ("gravel", "r15_h000", "r25_h180") for m in [next((m for m in cm if m["terrain"] == t and cmd_of(m) == (3.0, 0.0, 0.0) and "spec" in m), None)] if m]
        shown = 0
        for name, m in picks:
            h = method_figure(m, name)
            if not h:
                continue
            if shown < 2:
                D.add(h)
            else:
                D.more(f"{TLAB[m['terrain']]}, vx {m['cmd'][0]:g}", h)
            shown += 1
        D.h2("er-cut", "3.2 The cutoff frequencies")
        D.add(tv("er_fc.png", cm, lambda m: max(m["gait"]["fc"]) if (m.get("gait") or {}).get("fc") else None, "cutoff frequency (Hz), stepping runs", "{:.1f}", cmap="viridis"),
              tv("er_f0.png", cm, lambda m: (m.get("gait") or {}).get("f0"), "stepping frequency (Hz)", "{:.2f}", cmap="viridis"),
              table(["terrain", "cutoff borrowed by non-stepping runs (Hz)"], [[t, ref.get(t)] for t in TER]))
        D.h2("er-res", "3.3 Results")
        v = [m for m in cm if m["terrain"] == "flat" and m["cmd"][1] == 0 and m["cmd"][2] == 0]
        D.found([f"{label}, flat straight: " + ", ".join(f"vx {s:g}: {100 * mean([(ER.get(m['id'], {}).get(g) or {}).get('share') for m in v if m['cmd'][0] == s]):.1f} %" for s in (1, 3, 5, 8.5)) for g, label, _ in OUTS]
                + [extremes(cc, lambda m, g=g: None if g not in ER.get(m["id"], {}) else 100 * ER[m["id"]][g]["share"], f"{label}, share beyond cutoff", "%", "{:.1f}") for g, label, _ in OUTS[:3]])
        spectral(OUTS, "er")

    def vibration():
        D.h1("vib", "4. Vibration (what the physics did) and noise accumulation")
        D.what("The same calculation and the same cutoffs as chapter 3, applied to the feedback: measured joint positions and speeds, applied torques, body turn rates and body acceleration, all at 2000 Hz.")
        v = [m for m in cm if m["terrain"] == "flat" and m["cmd"][1] == 0 and m["cmd"][2] == 0]
        D.found([f"{label}, flat straight: " + ", ".join(f"vx {s:g}: {100 * mean([(ER.get(m['id'], {}).get(g) or {}).get('share') for m in v if m['cmd'][0] == s]):.1f} %" for s in (1, 3, 5, 8.5)) for g, label, _ in FEED])
        spectral(FEED, "vib")
        D.h2("vib-growth", "4.1 Noise accumulation over 30 s of random driving")
        D.what("Energy above a fixed 20 Hz in each 2 s window (a choice made for this report: commands change all the time, so there is no gait cutoff), three seeds per terrain, with and without the sensor noise used in training. A positive slope means it builds up.")
        f = [m for m in ms if m["block"] == "F" and "windows" in m]
        ts = ["flat", "grass", "gravel", "r15_h000", "r25_h000"]
        fig, axes = plt.subplots(4, 5, figsize=(17, 10), squeeze=False)
        for r, k in enumerate(("q", "dq", "tau", "gyro")):
            for c, t in enumerate(ts):
                ax = axes[r, c]
                for m in f:
                    if m["terrain"] == t:
                        y = m["windows"]["windows"][k]
                        ax.plot(np.arange(len(y)) * 2 + 1, y, ls="--" if m["noise"] else "-", color=f"C{m['rep']}")
                ax.set_title(f"{t}: {k}  (dashed = with noise)", fontsize=8)
                ax.set_yscale("log")
                ax.set_xlabel("time from the start of random driving (s), 2 s windows", fontsize=7)
                ax.set_ylabel(f"energy above 20 Hz ({ {'q': 'rad', 'dq': 'rad/s', 'tau': 'N·m', 'gyro': 'rad/s'}.get(k, '?')})²", fontsize=7)
                ax.grid(alpha=0.3)
        fig.tight_layout()
        D.add(save(fig, "growth.png"))
        rows = []
        for t in ts:
            for noise in (0, 1):
                g = [m for m in f if m["terrain"] == t and bool(m["noise"]) == bool(noise)]
                row = [t, "yes" if noise else "no", len(g), sum(m["fell"] is not None for m in g)]
                for k in ("q", "dq", "tau", "gyro"):
                    row += [f"{mean([float(np.mean(m['windows']['windows'][k])) if m['windows']['windows'][k] else None for m in g]):.3g}", f"{mean([m['windows']['slope_per_s'][k] for m in g]):.2e}"]
                rows.append(row)
        D.add(table(["terrain", "noise", "runs", "tipped", "q mean", "q slope", "dq mean", "dq slope", "tau mean", "tau slope", "gyro mean", "gyro slope"], rows))
        D.p("With only three seeds per case and changing commands, the slopes are a weak test of build-up.")

    def jerk():
        D.h1("jerk", "5. Jerk")
        D.what("Formula: the integral over the stretch of |d²v/dt²|² divided by the stretch length, for every joint speed (16) and body state (3 speeds, 3 turn rates). From the 2000 Hz physics data, raw and low-pass filtered at 100 Hz. Heat maps show log10.")
        D.add("<p style='font-size:17px'>J = ∫₀ᵀ |d²v/dt²|² dt &nbsp;/&nbsp; ∫₀ᵀ dt</p>")
        names = [j.replace("_", " ") for j in JOINTS] + ["body vx", "body vy", "body vz", "roll rate", "pitch rate", "yaw rate"]
        g = [m for m in cm if m.get("jerk")]
        for key, lab in (("raw", "raw"), ("lp100", "filtered at 100 Hz")):
            D.add(R.heat(f"j_terr_{key}.png", TER, names, [[math.log10(max(mean([m["jerk"][key][i] for m in g if m["terrain"] == t and cmd_of(m) in COMMON]), 1e-9)) for i in range(len(names))] for t in TER],
                         f"log10 jerk, terrain × signal, {lab}", "{:.1f}", vmax=11, cell=0.5))
            h = ""
            for t in TER:
                gt = [m for m in g if m["terrain"] == t]
                if not gt:
                    continue
                vxs = sorted({m["cmd"][0] for m in gt})
                M = [[math.log10(max(mean([m["jerk"][key][i] for m in gt if m["cmd"][0] == v]), 1e-9)) for v in vxs] for i in range(len(names))]
                hh = R.heat(f"j_{t}_{key}.png", names, [f"{v:g}" for v in vxs], M, f"{TLAB[t]}: log10 jerk, {lab}", "{:.1f}", vmax=float(np.nanmax(M)))
                if t == "flat":
                    D.add(hh)
                else:
                    h += hh
            D.more(f"All other terrains, signal × speed ({lab})", h)
        for part, idx in (("hip", [0, 4, 8, 12]), ("thigh", [1, 5, 9, 13]), ("calf", [2, 6, 10, 14]), ("wheel", [3, 7, 11, 15]), ("body speeds", [16, 17, 18]), ("body turn rates", [19, 20, 21])):
            D.add(line_by_class(f"j_line_{part.replace(' ', '_')}.png", [m for m in g if m["cmd"][1] == 0 and m["cmd"][2] == 0], lambda m: m["cmd"][0],
                                lambda m, idx=idx: math.log10(max(np.mean([m["jerk"]["lp100"][i] for i in idx]), 1e-9)), R.AX_VX, "log10 jerk", f"{part} jerk (filtered)"))
        fs = [m for m in g if m["terrain"] == "flat" and m["cmd"][1] == 0 and m["cmd"][2] == 0]
        D.found(["Flat straight, mean over leg joint speeds (filtered, (rad/s³)²): " + ", ".join(f"vx {v:g}: {mean([np.mean([m['jerk']['lp100'][i] for i in range(16) if i % 4 != 3]) for m in fs if m['cmd'][0] == v]):.2e}" for v in (0, 1, 3, 5, 8.5))])

    # ------------------------------------------------------------------ 6
    def gait_chapter():
        D.h1("gait", "6. Gait quality and visualisation")
        D.what("From the last 3 s of each command: contact share per wheel, phase offsets between the wheels' up-down motion, cycle regularity, and a name by fixed rule (rolling: up-down spread under 0.6 cm; irregular: cycle length varying over 30 %; "
               "hop: all wheels off over 25 % and all in step; bound / gallop: left and right in step, front and rear apart; trot: diagonals in step; pace: sides in step; otherwise mixed).")
        D.p("<a href='regimes.html'><b>Open the regime browser</b></a>: pick any terrain, speed, sideways and turn command to see its DriveLab gait picture, contact map, leg side views, support seen from above, footfall chart, path and torque-speed paths.")
        gm = [m for m in cm if m.get("gait")]
        names = sorted({m["gait"]["name"] for m in gm})
        D.h2("g-names", "6.1 Which gait, where")
        D.add(table(["terrain", "runs"] + names, [[t, sum(m["terrain"] == t for m in gm)] + [f"{100 * mean([float(m['gait']['name'] == n) for m in gm if m['terrain'] == t]):.0f} %" for n in names] for t in TER]))
        vxs = sorted({m["cmd"][0] for m in gm if m["terrain"] == "flat"})
        D.add(R.heat("g_share_vx.png", names, [f"{v:g}" for v in vxs], [[100 * mean([float(m["gait"]["name"] == n) for m in gm if m["terrain"] == "flat" and m["cmd"][0] == v]) for v in vxs] for n in names], "flat: % of runs with each gait, by commanded vx", "{:.0f}", vmax=100, yl="gait name (fixed naming rule, section 6.1)"))
        D.h2("g-num", "6.2 Gait numbers by terrain and speed")
        for key, label, sc, f_ in (("f0", "stepping frequency (Hz)", 1, "{:.2f}"), ("all_off", "all wheels off the ground (%)", 100, "{:.0f}"), ("all_on", "all wheels on the ground (%)", 100, "{:.0f}"),
                                   ("lr_front", "left-right offset, front pair (cycle)", 1, "{:.2f}"), ("lr_rear", "left-right offset, rear pair (cycle)", 1, "{:.2f}"), ("front_rear", "front-rear offset (cycle)", 1, "{:.2f}"),
                                   ("cycle_cv", "cycle length variation (%)", 100, "{:.0f}"), ("z_spread_cm", "wheel up-down spread (cm)", 1, "{:.1f}"), ("balance_lr", "left minus right contact (%)", 100, "{:.0f}")):
            D.add(tv(f"g_{key}.png", gm, lambda m, key=key, sc=sc: None if m["gait"].get(key) is None else sc * m["gait"][key], label, f_, cmap="viridis"))
        D.add("<h3>Contact share per wheel</h3>")
        for L, leg in enumerate(LEGS):
            D.add(line_by_class(f"g_con_{leg}.png", [m for m in gm if m["cmd"][1] == 0 and m["cmd"][2] == 0], lambda m: m["cmd"][0], lambda m, L=L: 100 * m["gait"]["contact"][L], R.AX_VX, "% on ground", f"{leg} contact"))
        D.h2("g-phase", "6.3 Phase diagrams (flat, straight)")
        sp = [v for v in sorted(flat_straight) if (flat_straight[v].get("gait") or {}).get("phase")]
        if sp:
            cols = 5
            rows = math.ceil(len(sp) / cols)
            fig, axes = plt.subplots(rows, cols, figsize=(15, 3.1 * rows), subplot_kw=dict(projection="polar"), squeeze=False)
            for a in axes.ravel():
                a.set_visible(False)
            for a, v in zip(axes.ravel(), sp):
                a.set_visible(True)
                g_ = flat_straight[v]["gait"]
                for L in range(4):
                    a.plot([2 * math.pi * g_["phase"][L]] * 2, [0, 1 - 0.12 * L], c=LEGCOL[L], lw=3, label=LEGS[L])
                a.set_yticks([])
                a.set_title(f"vx {v:g}: {g_['name']}", fontsize=9)
                a.set_xlabel("angle = phase of the wheel's up-down motion in the cycle (0-360°)", fontsize=6)
                a.legend(fontsize=6, loc="lower left", bbox_to_anchor=(-0.25, -0.1))
            fig.suptitle("Phase of each wheel's up-down motion in the gait cycle (angle, 0 to 360°; FL at 0°); line length only separates the legs", fontsize=10)
            fig.tight_layout()
            D.add(save(fig, "g_phase.png"))
        D.h2("g-pics", "6.4 Gait pictures, flat ground by speed")
        for v in sorted(flat_straight):
            key = rkey(flat_straight[v])
            D.more(f"vx {v:g}: {(flat_straight[v].get('gait') or {}).get('name', '-')}", f"<img loading='lazy' src='reg/{key}_cycle.png'><img loading='lazy' src='reg/{key}_gait.png'><img loading='lazy' src='reg/{key}_contact.png'><img loading='lazy' src='reg/{key}_torque.png'>")
        D.h2("g-grid", "6.5 Overview grid: terrain × speed (straight)")
        straight = {(m["terrain"], m["cmd"][0]): m for m in cm if m["cmd"][1] == 0 and m["cmd"][2] == 0 and m["rep"] == 0}
        vs = [-1.0, 0.0, 1.0, 3.0, 5.0, 8.5]
        D.add("<div style='overflow:auto'>" + table(["terrain"] + [f"vx {v:g}" for v in vs], [[t] + [(lambda m: "-" if not m else f"<a href='reg/{rkey(m)}_cycle.png'><img style='width:220px' loading='lazy' src='reg/{rkey(m)}_cycle.png'></a><br><small>{esc((m.get('gait') or {}).get('name', 'fell'))}</small>")(straight.get((t, v))) for v in vs] for t in TER]) + "</div>")
        D.found([f"Flat, straight: " + ", ".join(f"vx {v:g} {(flat_straight[v].get('gait') or {}).get('name', '-')}" for v in sorted(flat_straight)) + "."])

    # ------------------------------------------------------------------ 7
    def path():
        D.h1("path", "7. Path: actual against intended radius, drift, energy")
        D.what("Intended radius = speed of the command divided by the turn rate. Actual radius from a circle fitted to the path over the last 3 s. Without a turn command: sideways drift, curvature and the error in the direction of travel.")
        D.add("<p style='font-size:16px'>R intended = √(vx² + vy²) / |wz| &nbsp;&nbsp;·&nbsp;&nbsp; k actual = (x′y″ − y′x″) / (x′² + y′²)<sup>3/2</sup></p>")
        g = [m for m in cm if ST(m, "path")]
        for t in TER:
            gt = [m for m in g if m["terrain"] == t and m["rep"] == 0]
            vs = sorted({m["cmd"][0] for m in gt})
            if not vs:
                continue
            fig, axes = plt.subplots(2, math.ceil(len(vs) / 2), figsize=(2.9 * math.ceil(len(vs) / 2) + 1, 6.4), squeeze=False)
            for a in axes.ravel():
                a.axis("off")
            for a, v in zip(axes.ravel(), vs):
                a.axis("on")
                for m in (m for m in gt if m["cmd"][0] == v and (m["cmd"][1] == 0 or m["cmd"][2] == 0)):
                    tr = np.array(ST(m, "path", "trace"), float)
                    c = m["cmd"]
                    line = a.plot(tr[:, 1], tr[:, 0], lw=1.2, label=f"vy {c[1]:g} wz {c[2]:g}")[0]
                    tt = np.linspace(0, 6, 300)
                    h = c[2] * tt
                    px = np.cumsum(c[0] * np.cos(h) - c[1] * np.sin(h)) * (tt[1] - tt[0])
                    py = np.cumsum(c[0] * np.sin(h) + c[1] * np.cos(h)) * (tt[1] - tt[0])
                    a.plot(py, px, ls="--", lw=0.7, color=line.get_color())
                a.set_title(f"vx {v:g}", fontsize=9)
                a.set_xlabel("sideways y (m), left positive (reversed)", fontsize=6)
                a.set_ylabel("forward x (m)", fontsize=6)
                a.set_aspect("equal", adjustable="datalim")
                a.invert_xaxis()
                a.grid(alpha=0.3)
                a.legend(fontsize=5)
            fig.suptitle(f"{TLAB[t]}: actual (solid) and intended (dashed), seen from above, metres", fontsize=10)
            fig.tight_layout()
            h = save(fig, f"p_{t}.png", 90)
            if t in LEVEL:
                D.add(h)
            else:
                D.more(f"Paths on {TLAB[t]}", h)
        for key, label, f_, ab, vm in (("r_ratio", "actual radius / intended radius", "{:.2f}", False, 3), ("dir_err_deg", "direction of travel error (°, size)", "{:.1f}", True, None),
                                       ("drift_m", "sideways drift over 3 s without turn (m, size)", "{:.2f}", True, None), ("curvature", "curvature without turn command (1/m, size)", "{:.3f}", True, None)):
            D.add(tv(f"p_{key}.png", g, lambda m, key=key, ab=ab: None if ST(m, "path", key) is None else (abs(ST(m, "path", key)) if ab else ST(m, "path", key)), label, f_, vmax=vm))
        a1 = [m for m in g if m["block"] == "A1" and m["cmd"][2] != 0]
        vxs, wzs = sorted({m["cmd"][0] for m in a1}), sorted({m["cmd"][2] for m in a1})
        D.add(R.heat("p_ratio_flat.png", [f"wz {w:g}" for w in wzs], [f"{v:g}" for v in vxs], R.grid_of([m for m in a1 if m["cmd"][1] == 0], lambda m: m["cmd"][2], lambda m: m["cmd"][0], wzs, vxs, lambda m: ST(m, "path", "r_ratio")), "flat: radius ratio, turn × vx (1 = as intended)", "{:.2f}", "coolwarm", 2.5))
        flat = sorted((m for m in a1 if m["terrain"] == "flat" and m["rep"] == 0 and m["cmd"][1] == 0), key=cmd_of)
        D.more("Radius table, flat", table(["vx", "wz", "intended m", "actual m", "ratio"], [[m["cmd"][0], m["cmd"][2], ST(m, "path", "r_intended"), ST(m, "path", "r_actual"), ST(m, "path", "r_ratio")] for m in flat]))
        rat = [ST(m, "path", "r_ratio") for m in a1 if m["cmd"][1] == 0 and ST(m, "path", "r_ratio") is not None and abs(m["cmd"][0]) >= 0.5]
        D.found([f"Flat, driving and turning (|vx| at least 0.5): median radius ratio {np.median(rat):.2f}; 80 % of runs between {np.percentile(rat, 10):.2f} and {np.percentile(rat, 90):.2f}." if rat else "",
                 extremes([m for m in cc if m["cmd"][2] == 0 and m["cmd"][0] > 0], lambda m: None if ST(m, "path", "drift_m") is None else abs(ST(m, "path", "drift_m")), "Sideways drift when driving straight", "m")])
        D.h2("cot", "7.1 Cost of transport (added item)")
        D.what("Positive motor work divided by weight (with payload) times distance over the settled 3 s.")
        D.add(tv("cot.png", g, lambda m: ST(m, "cot"), "cost of transport", "{:.2f}"), line_by_class("cot_line.png", [m for m in g if m["cmd"][1] == 0 and m["cmd"][2] == 0 and m["cmd"][0] != 0], lambda m: m["cmd"][0], lambda m: ST(m, "cot"), R.AX_VX, "CoT", "cost of transport"))

    # ------------------------------------------------------------------ 8
    METRICS = (("tipped %", lambda m: 100.0 * (m["fell"] is not None)), ("fall event %", lambda m: 100.0 * any(e["severity"] == "fall" for e in m["events"])),
               ("self-collision %", lambda m: 100.0 * R.has(m, "E3")), ("|vx error| m/s", lambda m: abs(m["stability"]["reach"]["achieved"][0] - m["cmd"][0]) if "reach" in m["stability"] else None),
               ("roll peak-to-peak °", lambda m: (m["stability"].get("wobble") or {}).get("roll_p2p")), ("pitch peak-to-peak °", lambda m: (m["stability"].get("wobble") or {}).get("pitch_p2p")),
               ("nose dive at start °", lambda m: (m["stability"].get("start") or {}).get("nose_down")), ("braking nose-down °", lambda m: (m["stability"].get("brake") or {}).get("nose_down")),
               ("stop distance m", lambda m: (m["stability"].get("brake") or {}).get("dist")), ("lowest joint clearance cm", lambda m: 100 * min(m["stability"]["clearance"]["min"])),
               ("intended torque beyond cutoff %", lambda m: 100 * m["erratic"]["tau_asked_leg"]["share"] if m.get("erratic") else None),
               ("leg speed vibration %", lambda m: 100 * m["erratic"]["dq_leg"]["share"] if m.get("erratic") else None))

    def sweep(block, key, values, anchor, title, labels):
        D.h2(anchor, title)
        g = [m for m in ms if m["block"] == block]
        ts = [t for t in common.TERRAINS if any(m["terrain"] == t for m in g)]
        fig, axes = plt.subplots(3, 4, figsize=(18, 11))
        for ax, (name, f) in zip(axes.ravel(), METRICS):
            for i, t in enumerate(ts):
                y = [mean([f(m) for m in g if m["terrain"] == t and m[key] == v]) for v in values]
                if block == "B":
                    ax.bar(np.arange(len(values)) + (i - 1.5) * 0.2, y, 0.2, label=t)
                    ax.set_xticks(range(len(values)), labels, rotation=90, fontsize=6)
                else:
                    ax.plot(values, y, marker="o", label=t)
            ax.set_title(name, fontsize=9)
            ax.set_ylabel(name + ", mean over runs", fontsize=7)
            ax.set_xlabel({"B": "payload setting (list in the table below)", "C": "delay added to the motor commands (ms)",
                           "Cs": "delay added to the sensor readings (ms)"}.get(block, key), fontsize=7)
            ax.grid(alpha=0.3)
        axes[0, 0].legend(fontsize=7)
        fig.tight_layout()
        D.add(save(fig, f"sw_{block}.png"))
        D.add(table(["setting", "runs", "tipped", "fall event", "self-collision", "no event"], [[lab, len(s), sum(m["fell"] is not None for m in s), sum(any(e["severity"] == "fall" for e in m["events"]) for m in s), sum(R.has(m, "E3") for m in s), sum(not m["events"] for m in s)]
                                                                                             for v, lab in zip(values, labels) for s in [[m for m in g if m[key] == v]]]))
        for eid, name, _ in R.EV:
            D.add(R.heat(f"sw_{block}_{eid}.png", labels, ts, [[100 * mean([float(R.has(m, eid)) for m in g if m[key] == v and m["terrain"] == t]) for t in ts] for v in values], f"{name}: % of runs, setting × terrain", "{:.0f}", vmax=100, cell=1.0, yl=R.SWEEP_Y.get(block, key)))
        fell = [m for m in g if m["id"] in clips and m["fell"] is not None]
        D.more(f"Fall videos ({len(fell)})", videos(fell[:30], clips))

    def disturbances():
        D.h1("payload", "8. Payload, latency and pushes")
        plab = [k + " " + (v["type"] if v["type"] != "rigid" else f"{v['mass']:g}kg") + (f" x{v['x'] * 100:+.0f} y{v['y'] * 100:+.0f} z{v['z'] * 100:+.0f}" if "x" in v and (v["x"] or v["y"] or v["z"]) else "") for k, v in cases.PAYLOADS.items()]
        sweep("B", "payload", list(cases.PAYLOADS), "payload-16", "8.1 The 16 payload settings (x forward, y left, z up, cm)", plab)
        D.h1("latency", "9. Latency")
        sweep("C", "latency", list(cases.LATENCY), "lat-motor", "9.1 Delay on the motor commands (training range 2.5 to 10 ms)", [f"{v:g} ms" for v in cases.LATENCY])
        sweep("Cs", "sensor_delay", [5.0, 10.0, 20.0], "lat-sensor", "9.2 Delay on the sensor readings", ["5 ms", "10 ms", "20 ms"])
        D.h2("filt", "9.3 Filtered tilt reading (extra)")
        D.what("The same commands with the policy's gravity reading taken from a simple Mahony-type filter (kp 0.5) written for this test, compared with the true tilt (the 0 ms runs). Not the back-tester's filter.")
        pairs = {(m["terrain"], cmd_of(m)): m for m in ms if m["block"] == "C" and m["latency"] == 0}
        H = [m for m in ms if m["block"] == "H"]
        rows = []
        for name, f in METRICS[:10]:
            for t in common.TERRAINS:
                s = [m for m in H if m["terrain"] == t and (t, cmd_of(m)) in pairs]
                if s:
                    rows.append([name, t, mean([f(pairs[(t, cmd_of(m))]) for m in s]), mean([f(m) for m in s])])
        D.add("<div class='scroll'>" + table(["measure", "terrain", "true tilt", "filtered tilt"], rows) + "</div>")

    def pushes():
        D.h1("push", "10. Pushes")
        D.what("A force on the body for 0.1 s at 48 points on the body box. After the push: largest roll and pitch in the next 3 s, the largest change of velocity, and the time until roll and pitch both stay under 10° for 0.5 s.")
        g = [m for m in ms if m["block"] == "D" and m["id"] in S and "push" in S[m["id"]]]
        rows = [f"{s} | {a}" for s in ("left", "right") for a in ("front end", "middle", "rear end")] + [f"{s} | {a}" for s in ("front", "behind") for a in ("left edge", "middle", "right edge")]
        hs = ["bottom", "centre", "top", "payload"]
        for key, label in (("roll", "largest roll (°)"), ("pitch", "largest pitch (°)"), ("dv", "largest velocity change (m/s)"), ("recover", "recovery time (s), runs that recovered")):
            for force in (150, 200, 250, 300):
                sel = [m for m in g if m["push"]["force"] == force]
                D.add(R.heat(f"pu_{key}_{force}.png", rows, hs, R.grid_of(sel, lambda m: f"{m['push']['side']} | {m['push']['along']}", lambda m: m["push"]["height"], rows, hs, lambda m, key=key: S[m["id"]]["push"][key]), f"{force} N: {label}, point × height", "{:.2g}", cell=0.8, xl=R.PUSH_X, yl=R.PUSH_Y))
        for eid, name, _ in R.EV:
            D.add(R.heat(f"pu_{eid}.png", rows, hs, R.grid_of(g, lambda m: f"{m['push']['side']} | {m['push']['along']}", lambda m: m["push"]["height"], rows, hs, lambda m, eid=eid: 100.0 * R.has(m, eid)), f"{name}: % of push runs (all strengths)", "{:.0f}", cell=0.8, xl=R.PUSH_X, yl=R.PUSH_Y))
        fig, axes = plt.subplots(2, 4, figsize=(17, 8))
        for c, (key, label) in enumerate((("roll", "roll °"), ("pitch", "pitch °"), ("dv", "velocity change m/s"), ("recover", "recovery s"))):
            for r, (fld, vals) in enumerate((("force", [150, 200, 250, 300]), ("phase", ["accelerating", "cruising", "braking"]))):
                ax = axes[r, c]
                for v in (-1.0, 0.0, 1.5, 4.0, 8.5):
                    ax.plot([str(x) for x in vals], [mean([S[m["id"]]["push"][key] for m in g if m["terrain"] == "flat" and m["push"][fld] == x and m["cmd"][0] == v and (fld == "force" and m["push"]["phase"] == "cruising" or fld == "phase" and m["push"]["force"] == 250)]) for x in vals], marker="o", label=f"vx {v:g}")
                ax.set_title(f"flat: {label} by {fld}", fontsize=9)
                ax.set_xlabel("push strength (N), pushes while cruising" if fld == "force" else "phase of the run at the push (250 N pushes)", fontsize=7)
                ax.set_ylabel(label.replace(" °", " (°)").replace(" m/s", " (m/s)").replace(" s", " (s)") + ", mean", fontsize=7)
                ax.grid(alpha=0.3)
        axes[0, 0].legend(fontsize=7, title="commanded vx (m/s)")
        fig.tight_layout()
        D.add(save(fig, "pu_lines.png"))
        for fld, lab in (("force", "strength"), ("phase", "phase")):
            D.add(R.breakdown(g, f"Pushes by {lab}", lambda m, fld=fld: m["push"][fld]))
        D.add(R.breakdown(g, "Pushes by terrain", lambda m: m["terrain"]))
        fell = [m for m in g if m["id"] in clips and m["fell"] is not None]
        D.more(f"Push fall videos ({len(fell)})", videos(fell[:30], clips))

    # ------------------------------------------------------------------ 11, 12
    def torque():
        D.h1("torque", "11. Motors and torque")
        D.what("Command, braking and dash runs. Torque and speed at 50 Hz, taken at slightly different instants within a step, so a few points can sit just outside the limit line. Legs use the 21 November bench curve (braking side = driving curve mirrored, team rule 4 Dec; earlier reports: flat); wheels use the simulator law.")
        fig, axes = plt.subplots(1, 4, figsize=(17, 4))
        for ax, p in zip(axes, ("hip", "thigh", "calf", "wheel")):
            red = 2.0 if p == "calf" else 1.0
            if p == "wheel":
                w = np.linspace(0, 45, 200)
                ax.plot(w, np.clip(14 * (1 - w / 45), 0, 14), label="simulator law")
            else:
                w = np.linspace(0, 24.3 / red, 300)
                ax.plot(w, motor.drive_limit(w, red), label="bench curve (used)")
                vnl, eff = (9.51575, 80.0) if p == "calf" else (19.0315, 40.0)
                ax.plot(w, np.clip(eff * (1 - w / vnl), 0, eff), ls="--", label="organisers' simulator law")
            ax.set_title(f"{p}: largest driving torque", fontsize=9)
            ax.set_xlabel("joint speed (rad/s)", fontsize=8)
            ax.set_ylabel("largest driving torque (N·m)", fontsize=8)
            ax.legend(fontsize=7)
            ax.grid(alpha=0.3)
        fig.tight_layout()
        D.add("<h3>Torque limits</h3>", save(fig, "t_limits.png"))
        groups = (("all terrains", lambda m: True), ("flat", lambda m: m["terrain"] == "flat"), ("grass and gravel", lambda m: m["terrain"] in ("grass", "gravel")), ("15° ramps", lambda m: m["terrain"] in R15), ("25° ramps", lambda m: m["terrain"] in R25))
        hm = [m for m in ms if m["id"] in S and "hist" in S[m["id"]]]
        for gi, (gname, sel) in enumerate(groups):
            part = [S[m["id"]]["hist"] for m in hm if sel(m)]
            if not part:
                continue
            part = np.concatenate(part)
            H = [np.bincount(part[:, j], minlength=6400).reshape(80, 80) for j in range(16)]
            fig, axes = plt.subplots(4, 4, figsize=(16, 14))
            for r, p in enumerate(("hip", "thigh", "calf", "wheel")):
                for L in range(4):
                    ax, j = axes[r, L], 4 * L + r
                    pm_ = ax.pcolormesh(WBINS[p], TBINS[p], np.where(H[j].T > 0, H[j].T, np.nan), norm=__import__("matplotlib").colors.LogNorm(), cmap="viridis")
                    w = np.linspace(WBINS[p][0], WBINS[p][-1], 500)
                    if p == "wheel":
                        lo, hi = np.clip(14 * (-1 - w / 45), -14, 14), np.clip(14 * (1 - w / 45), -14, 14)
                    else:
                        lo, hi = motor.bench_limits(w, np.full_like(w, 2.0 if p == "calf" else 1.0))
                    ax.plot(w, hi, "r", lw=1)
                    ax.plot(w, lo, "r", lw=1)
                    ax.set_title(f"{LEGS[L]} {p}", fontsize=10)
                    ax.set_xlabel("joint speed (rad/s)", fontsize=7)
                    ax.set_ylabel("torque (N·m)", fontsize=7)
                    cb = fig.colorbar(pm_, ax=ax, fraction=0.05)
                    cb.ax._is_cbar = True
                    cb.set_label("50 Hz samples per cell (log scale)", fontsize=6)
            fig.suptitle(f"Operating points on the torque-speed plane, all 16 joints: {gname} (red: limit; x rad/s, y N·m)", fontsize=12)
            fig.tight_layout()
            h = save(fig, f"t_scatter_{gi}.png", 80)
            if gi == 0:
                D.add("<h3>Torque against speed, all joints</h3>", h)
            else:
                D.more(f"Torque against speed: {gname}", h)
        if not hm:                                   # no command, braking or dash runs in this (partial) run
            return
        rows = []
        for r_, p in enumerate(("hip", "thigh", "calf", "wheel")):
            for L, leg in enumerate(LEGS):
                j = 4 * L + r_
                n = sum(S[m["id"]]["nstep"] for m in hm) or 1
                rows.append([f"{leg} {p}", EFF[j], mean([float(S[m["id"]]["trms"][j]) for m in hm]), mean([float(S[m["id"]]["t99"][j]) for m in hm]), 100 * sum(int(S[m["id"]]["clip"][j]) for m in hm) / n,
                             100 * sum(int(S[m["id"]]["atmax"][j]) for m in hm) / n, max(float(S[m["id"]]["wmax"][j]) for m in hm)])
        D.add("<h3>Per joint</h3>", table(["joint", "peak limit N·m", "RMS torque (mean of runs)", "asked, 99th pct (mean of runs)", "request clipped %", "time at ≥ 97 % of peak %", "largest speed rad/s"], rows))
        for key, label in (("clip", "request clipped (%)"), ("atmax", "time at maximum torque (%)")):
            for t_, sel, ts in (("flat by speed", None, None),):
                vxs = sorted({m["cmd"][0] for m in cm if m["terrain"] == "flat"})
                D.add(R.heat(f"t_{key}_vx.png", [j.replace("_", " ") for j in JOINTS], [f"{v:g}" for v in vxs], [[100 * mean([S[m["id"]][key][j] / S[m["id"]]["nstep"] for m in hm if m["terrain"] == "flat" and m["block"] == "A1" and m["cmd"][0] == v]) for v in vxs] for j in range(16)], f"flat: {label}, joint × commanded vx", "{:.1f}"))
            D.add(R.heat(f"t_{key}_terr.png", [j.replace("_", " ") for j in JOINTS], TER, [[100 * mean([S[m["id"]][key][j] / S[m["id"]]["nstep"] for m in cc if m["terrain"] == t and m["id"] in S and key in S[m["id"]]]) for t in TER] for j in range(16)], f"{label}, joint × terrain (22 commands)", "{:.1f}"))
        D.add("<h3>One gait cycle: the path of every joint (flat, straight)</h3>")
        for v in (1.0, 3.0, 5.0, 8.5):
            if v in flat_straight:
                h = f"<img loading='lazy' src='reg/{rkey(flat_straight[v])}_torque.png'>"
                D.add(h) if v == 8.5 else D.more(f"vx {v:g}", h)

    def drivelab():
        D.h1("drivelab", "12. DriveLab pictures: 100 m dashes and event views")
        D.add("<div class='banner'><b>Dashes:</b> '100 m reached' counts straight-line distance in <b>any direction</b>. The table shows where the robot really went (uphill positive).</div>")
        dash = sorted((m for m in ms if m["block"] == "G"), key=lambda m: TER.index(m["terrain"]))
        rows = []
        for m in dash:
            d_ = json.load(gzip.open(RES / m["data"], "rt"))
            rec = d_["rec"]
            e = (d_["i_brake"] or len(rec["t"])) - 1
            dv = np.array(rec["pos"][e]) - np.array(rec["pos"][d_["i_cmd"]])
            rows.append([m["terrain"], m["dash"]["t100"] or "not reached", float(dv[0]), float(dv[1]), m["dash"]["dist"], m["top_speed"], m["fell"], R.link(clips.get(m["id"]))])
        D.add(table(["terrain", "time to 100 m s", "uphill / forward m", "left m", "largest distance m", "top speed m/s", "tipped at s", "clip"], rows))
        for m in dash:
            t = m["terrain"]
            h = f"<img loading='lazy' src='fig/strip_{t}.jpg'>" + videos([m], clips) + "".join(f"<img loading='lazy' src='../report/fig/{k}_dash_{t}.png'>" for k in ("gait", "contact") if (RES / "report/fig" / f"{k}_dash_{t}.png").exists())
            if t == "flat":
                D.add("<h3>flat: side-view strip, video, gait, contact</h3>", h)
            else:
                D.more(f"{TLAB[t]}: side-view strip, video, gait, contact", h)
        D.h2("dl-events", "12.1 Event views: behind, side, front (touching parts in red)")
        shots = sorted((c for c in clips.values() if c["shots"] and c["event"]), key=lambda c: (c["event"]["id"], c["id"]))
        for eid, name, _ in R.EV:
            g = [c for c in shots if c["event"]["id"] == eid]
            D.more(f"{name} ({len(g)})", "".join(f"<p><b>run {c['id']}</b> {esc(c['terrain'])}, {esc(c['name'])}, {c['payload']}, t = {c['event']['t']} s, {esc(', '.join(c['event'].get('parts', [])))}<br>" + "".join(f"<img loading='lazy' style='width:32%' src='../{s}'>" for s in c["shots"]) + "</p>" for c in g))

    def method():
        D.h1("clips", "13. All video clips")
        D.p(f"{len(clips)} clips with live panels (commanded and achieved motion, roll and pitch against limits, wheel contacts, torque use, event banner, driving band): <a href='../report/clips.html'>filterable clip page</a>.")
        D.h1("method", "14. Method, assumptions, limits, data")
        done = Counter(m["block"] for m in ms)
        sel = common.selected_ids()
        ran = {m["block"] for m in ms}
        planned = Counter(c["block"] for c in cases.make() if (sel is None or c["id"] in sel) and c["block"] in ran)
        D.add(table(["block", "what", "runs done", "planned"], [[b, R.BLOCKS[b], done[b], planned[b]] for b in R.BLOCKS if planned.get(b)]))
        D.add("<ul><li>Simulation only: MuJoCo with DriveLab's stepping of the organisers' evaluator loop, policy at 50 Hz, 0.5 ms physics. Nothing here ran on the robot.</li>"
              "<li>21 November bench torque-speed curve on the leg joints; the braking side is assumed. Wheels use the simulator law.</li><li>True gravity and no sensor noise unless a block says so.</li>"
              "<li>The 25° ramps may be steeper than the motors can climb.</li><li>6 s command holds are too short for the top commands.</li>"
              "<li>The driving network is inferred from the commanded speed, not read from the policy.</li><li>Gait names follow fixed rules written for this report and are not a validated classifier. Repeats differ only by start time and a small seeded joint offset.</li>"
              "<li>Heat map cells are means; some cells hold very few runs (ramp cells at 2, 4, 6 and 7 m/s come only from braking runs).</li>"
              "<li>The live DriveLab browser view could not be captured in automatic runs; its pictures are redrawn from the saved data.</li>"
              "<li>Plots of plain position or torque against time are left out, as requested. All data is kept: data/*.json.gz (50 Hz, every run), spec/*.npz (spectral energy), full/*.npz (2000 Hz, first 100 runs that tipped), metrics_all.json, index.json.</li></ul>")

    def terrain_v3():
        import report_v3
        report_v3.section(D, ms, RES, save, mpl, table, R.heat, esc)
        report_v3.regime_section(D, ms, save, mpl, table, R.heat, esc)

    for fn in (summary, events, braking, braking_all, clearance, reach, poc, wobble_nose_hip, erratic, vibration, jerk, gait_chapter, path, disturbances, pushes, torque, drivelab, method, terrain_v3):
        t0 = time.time()
        sec(fn)
        print("section", fn.__name__, f"{time.time() - t0:.0f} s", flush=True)
    D.write(OUT / "report.html", foot)


def _get(d, keys):
    for k in keys:
        if d is None:
            return None
        d = d.get(k)
    return d


def rkey(m):
    return f"{m['terrain']}_{m['cmd'][0]:g}_{m['cmd'][1]:g}_{m['cmd'][2]:g}"


def browser(ms, regs, clips, foot):
    """regimes.html: pick terrain and command, see every picture and number."""
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3")]
    by = defaultdict(list)
    for m in cm:
        by[rkey(m)].append(m)
    data = []
    for key, m in regs:
        g = by[key]
        st, gt = m["stability"], m.get("gait") or {}
        row = dict(k=key, t=m["terrain"], vx=m["cmd"][0], vy=m["cmd"][1], wz=m["cmd"][2], gait=gt.get("name", "fell before settling"),
                   n={"runs": len(g), "tipped": sum(x["fell"] is not None for x in g), "self-collision runs": sum(R.has(x, "E3") for x in g), "roll limit runs": sum(R.has(x, "E4") for x in g), "pitch limit runs": sum(R.has(x, "E5") for x in g),
                      "stepping Hz": gt.get("f0"), "cutoff Hz": max(gt["fc"]) if gt.get("fc") else None, "achieved vx, vy, wz": (st.get("reach") or {}).get("achieved"), "roll p2p °": (st.get("wobble") or {}).get("roll_p2p"),
                      "pitch p2p °": (st.get("wobble") or {}).get("pitch_p2p"), "nose dive °": (st.get("start") or {}).get("nose_down"), "stop distance m": (st.get("brake") or {}).get("dist"),
                      "radius ratio": (st.get("path") or {}).get("r_ratio"), "cost of transport": st.get("cot"),
                      "intended torque beyond cutoff %": round(100 * m["erratic"]["tau_asked_leg"]["share"], 2) if m.get("erratic") else None},
                   img=[f"reg/{key}_{s}.png" for s in ("cycle", "gait", "contact", "torque") if (REG / f"{key}_{s}.png").exists()],
                   clip=[clips[x["id"]]["video"] for x in g if x["id"] in clips])
        data.append(row)
    js = json.dumps(data, separators=(",", ":"))
    (OUT / "regimes.html").write_text(
        f"<!doctype html><meta charset='utf-8'><title>Regime browser</title>{R.CSS}<nav><a href='report.html'>← Full report</a></nav><main><h1>Regime browser: {len(data)} regimes</h1>"
        "<p><span id='sel'></span> <button id='prev'>◀</button> <button id='next'>▶</button></p><div id='out'></div>"
        f"<p class='note'>{foot}</p></main><script>const D={js};const K=['t','vx','vy','wz'],L={{t:'terrain',vx:'vx',vy:'vy',wz:'turn'}};let cur={{t:'flat',vx:4,vy:0,wz:0}};"
        "const S=document.getElementById('sel');K.forEach(k=>{S.insertAdjacentHTML('beforeend',` ${L[k]} <select id='s_${k}'></select>`)});"
        "function fill(){let pool=D;K.forEach(k=>{const e=document.getElementById('s_'+k);const v=[...new Set(pool.map(d=>d[k]))];if(k!=='t')v.sort((a,b)=>a-b);"
        "if(!v.includes(cur[k]))cur[k]=v.includes(0)?0:v[0];e.innerHTML=v.map(x=>`<option ${x===cur[k]?'selected':''}>${x}</option>`).join('');pool=pool.filter(d=>d[k]===cur[k])});show(pool[0])}"
        "function show(d){document.getElementById('out').innerHTML=`<h2>${d.t}, vx ${d.vx}, vy ${d.vy}, turn ${d.wz}: ${d.gait}</h2><table>${Object.entries(d.n).map(([a,b])=>`<tr><td>${a}</td><td>${b===null?'-':b}</td></tr>`).join('')}</table>`+"
        "d.clip.map(c=>`<video controls preload='none' width='620' src='../${c}'></video>`).join('')+d.img.map(i=>`<p><img src='${i}'></p>`).join('')}"
        "K.forEach(k=>document.getElementById('s_'+k).onchange=e=>{cur[k]=k==='t'?e.target.value:Number(e.target.value);fill()});"
        "function step(n){let i=D.findIndex(d=>K.every(k=>d[k]===cur[k]));const d=D[(i+n+D.length)%D.length];K.forEach(k=>cur[k]=d[k]);fill()}"
        "document.getElementById('prev').onclick=()=>step(-1);document.getElementById('next').onclick=()=>step(1);fill()</script>")


if __name__ == "__main__":
    workers = int(sys.argv[1])
    t00 = time.time()
    FIG.mkdir(parents=True, exist_ok=True)
    REG.mkdir(parents=True, exist_ok=True)
    common.load_drivelab()
    ms = json.loads((RES / "metrics_all.json").read_text())
    clips = R.clip_index()
    if QUICK:
        ms = [m for m in ms if m["id"] % 9 == 0 or m["block"] == "G" or (m["terrain"] == "flat" and m["block"] == "A1" and m["rep"] == 0 and m["cmd"][1] == 0 and m["cmd"][2] == 0)]
    errors = []
    regs = {}
    for m in ms:
        if m["block"] in ("A1", "A2", "A3") and m["rep"] == 0:
            regs[rkey(m)] = m
    regs = list(regs.items())
    with Pool(workers) as pool:
        S = {}
        for r in pool.imap_unordered(scan, ms, chunksize=4):
            if "error" in r:
                errors.append(f"scan {r['id']}: {r['error']}")
            else:
                S[r["id"]] = r
        print(f"read {len(S)} of {len(ms)} runs in {time.time() - t00:.0f} s; {len(errors)} errors", flush=True)
        if errors:
            print(errors[0], flush=True)
        todo = regs[::12] + [x for x in regs if x[1]["terrain"] == "flat" and x[1]["cmd"][1] == 0 and x[1]["cmd"][2] == 0] if QUICK else regs
        n = 0
        for key, err in pool.imap_unordered(regime, todo, chunksize=2):
            n += 1
            if err:
                errors.append(f"regime {key}: {err}")
                if sum(e.startswith("regime") for e in errors) <= 2:
                    print(errors[-1], flush=True)
            if n % 100 == 0:
                print(f"regime pictures {n}/{len(todo)} after {time.time() - t00:.0f} s", flush=True)
    print(f"regime pictures done: {n}, {time.time() - t00:.0f} s", flush=True)
    with get_context("spawn").Pool(4) as pool:
        for e in pool.map(dash_strip, [m for m in ms if m["block"] == "G"], chunksize=1):
            if e:
                errors.append("strip: " + e)
                print(e, flush=True)
    print(f"dash strips done, {time.time() - t00:.0f} s", flush=True)
    sha = common.POLICY.read_bytes()
    foot = (f"Policy: {common.LABEL}, commit {common.COMMIT}, final.pt sha256 {__import__('hashlib').sha256(sha).hexdigest()}. Protocol {common.PROTOCOL}. "
            f"Built from {len(ms)} runs. Simulation only.")
    build(ms, S, clips, foot, errors)
    browser(ms, [x for x in regs if (REG / f"{x[0]}_cycle.png").exists()], clips, foot)
    (RES / "policy.json").write_text(json.dumps(common.CFG))
    (OUT / "build_errors.txt").write_text("\n\n".join(errors))
    import re
    for page_ in ("report.html",):
        refs = set(re.findall(r"src=[\"']([^\"'$]+)[\"']", (OUT / page_).read_text()))
        missing = sorted(r for r in refs if not (OUT / r).exists())
        print(f"{page_}: {len(refs)} pictures and videos referenced, {len(missing)} missing", missing[:15], flush=True)
    print(f"full report finished in {time.time() - t00:.0f} s, {len(errors)} errors", flush=True)
