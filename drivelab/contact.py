"""DriveLab wheel contact: how long each wheel is on the ground, and in which direction from its axle it touches.

Used live (Contacts tab), by the Contact map button (key T: the last N seconds, default 10) and by the 100 m dash.

Contact: a wheel is "in contact" when MuJoCo reports any contact between its collision cylinder and something that
is not the robot (the same rule as the wheel_FL .. wheel_RR columns). Sampled once per 50 Hz policy step.
Contact point: with several contact points on one wheel, their mean weighted by normal force.
Angles: of the vector from the AXLE (centre of the wheel cylinder) to the contact point, measured from straight down.
  fore    > 0: the contact is in front of the axle (side view)
  side    > 0: the contact is to the left of the axle (rear view); the rim edges are at about +-17 deg
BODY frame (down = the body's -z; used in the plots): changes with body pitch and roll, wheel lean and terrain.
GRAVITY frame (heading frame, down = world -z; saved as *_grav): terrain slope and wheel lean only.
"""

from __future__ import annotations

import math

import numpy as np

import gait

LEGS = gait.LEGS
ANGLE_KEYS = ("fore", "side", "fore_grav", "side_grav")
BIN_DEG = 2.0
MIN_RANGE_DEG = 25.0      # direction maps always show at least +- this, so separate figures compare directly
HIST_BIN_DEG = 1.0
HIST_MIN_DEG = 10.0       # fore/aft histograms always show at least +- this
COLS = ([f"contact_{l}_{k}_deg" for l in LEGS for k in ANGLE_KEYS]
        + [f"contact_{l}_{a}_cm" for l in LEGS for a in "xyz"])      # telemetry columns; empty while airborne


def measure(mujoco, model, data, wheel_gids, robot_geom, R_body) -> list:
    """Per wheel (FL, FR, RL, RR): None while airborne, else the axle -> contact point vector and its angles.
    R_body: base rotation matrix (body -> world)."""
    slot = {g: k for k, g in enumerate(wheel_gids)}
    wsum, wpos = np.zeros(4), np.zeros((4, 3))
    n, pos = np.zeros(4), np.zeros((4, 3))
    f6 = np.zeros(6)
    for i in range(data.ncon):
        c = data.contact[i]
        g1, g2 = int(c.geom1), int(c.geom2)
        if g1 in slot and not robot_geom[g2]:
            k = slot[g1]
        elif g2 in slot and not robot_geom[g1]:
            k = slot[g2]
        else:
            continue
        mujoco.mj_contactForce(model, data, i, f6)
        w = max(float(f6[0]), 0.0)
        p = np.array(c.pos, float)
        wsum[k] += w
        wpos[k] += w * p
        n[k] += 1
        pos[k] += p
    yaw = math.atan2(R_body[1, 0], R_body[0, 0])
    Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
    out = []
    for k, g in enumerate(wheel_gids):
        if n[k] == 0:
            out.append(None)
            continue
        point = wpos[k] / wsum[k] if wsum[k] > 1e-9 else pos[k] / n[k]
        v = point - np.array(data.geom_xpos[g], float)
        b, h = R_body.T @ v, Rz.T @ v
        deg = lambda a, z: round(math.degrees(math.atan2(a, -z)), 2)  # noqa: E731
        out.append({"fore": deg(b[0], b[2]), "side": deg(b[1], b[2]), "fore_grav": deg(h[0], h[2]),
                    "side_grav": deg(h[1], h[2]), "vec_cm": [round(100 * float(x), 3) for x in b],
                    "force": round(float(wsum[k]), 2)})   # normal force [N], summed over this wheel's contacts (4 Dec)
    return out


def row(wc) -> list:
    """The telemetry values for COLS, from measure()."""
    return ([("" if c is None else c[k]) for c in wc for k in ANGLE_KEYS]
            + [("" if c is None else c["vec_cm"][a]) for c in wc for a in range(3)])


def summarise(down, ang, groups) -> list:
    """down [N, 4] bool; ang [N, 4, 2] (fore, side; NaN while airborne); groups [(label, mask)] -> one dict each."""
    down, ang = np.asarray(down, bool), np.asarray(ang, float)
    out = []
    for label, m in groups:
        m = np.asarray(m, bool)
        g = {"label": label, "steps": int(m.sum()), "wheels": {}}
        for L, leg in enumerate(LEGS):
            on = m & down[:, L] & np.isfinite(ang[:, L]).all(axis=1)
            w = {"contact_pct": round(100 * float(down[m, L].mean()), 1) if m.any() else None,
                 "contact_steps": int((m & down[:, L]).sum())}
            for a, key in enumerate(("fore_deg", "side_deg")):
                v = ang[on, L, a]
                w[key] = None if not v.size else {
                    "median": round(float(np.median(v)), 2), "mean": round(float(v.mean()), 2),
                    "std": round(float(v.std()), 2), "min": round(float(v.min()), 2), "max": round(float(v.max()), 2)}
            g["wheels"][leg] = w
        out.append(g)
    return out


def render(path, down, ang, groups, title, subtitle="", edge_deg=17.4):
    """One figure: a contact-time bar chart over all blocks, then per block, for each wheel, a direction density
    map (looking down on the contact patch) and a histogram of the fore/aft angle."""
    import textwrap

    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    from matplotlib.figure import Figure
    from matplotlib.patches import Circle

    down, ang = np.asarray(down, bool), np.asarray(ang, float)
    groups = [(lab, np.asarray(m, bool)) for lab, m in groups if np.asarray(m, bool).any()]
    if not groups or len(down) < 2:
        raise RuntimeError("not enough data for a contact map")
    stats = summarise(down, ang, groups)
    valid = down & np.isfinite(ang).all(axis=2)
    extent = float(np.abs(ang[valid]).max()) if valid.any() else 0.0
    R = min(90.0, max(MIN_RANGE_DEG, 5.0 * math.ceil((extent + 1.0) / 5.0)))
    bins = np.arange(-R, R + BIN_DEG / 2, BIN_DEG)
    f_ext = float(np.abs(ang[..., 0][valid]).max()) if valid.any() else 0.0
    F = min(90.0, max(HIST_MIN_DEG, 5.0 * math.ceil((f_ext + 1.0) / 5.0)))
    f_bins = np.arange(-F, F + HIST_BIN_DEG / 2, HIST_BIN_DEG)
    # share of that wheel's contact steps per cell (map) and per bin (histogram)
    maps, hists = [], []
    for _, m in groups:
        mm, hh = [], []
        for L in range(4):
            on = m & valid[:, L]
            tot = max(int(on.sum()), 1)
            fore, side = ang[on, L, 0], ang[on, L, 1]
            mm.append(100 * np.histogram2d(side.clip(-R, R - 1e-6), fore.clip(-R, R - 1e-6), bins=(bins, bins))[0] / tot)
            hh.append(100 * np.histogram(fore.clip(-F, F - 1e-6), bins=f_bins)[0] / tot)
        maps.append(mm)
        hists.append(hh)
    cmap = LinearSegmentedColormap.from_list("b", matplotlib.colormaps["Blues"](np.linspace(0.25, 1.0, 64)))
    norm = LogNorm(vmin=0.2, vmax=100.0)

    pw, gx, left = 2.75, 0.5, 0.75                 # inches
    hist_h = 1.45
    blk_h = 0.65 + pw + 0.65 + hist_h + 0.75
    top_h, bar_h = 1.45, 3.1
    W = left + 4 * (pw + gx)
    H = top_h + bar_h + len(groups) * blk_h + 0.1
    fig = Figure(figsize=(W, H), dpi=gait.DPI)
    FigureCanvasAgg(fig)
    fig.text(0.012, 1 - 0.3 / H, "\n".join(textwrap.wrap(title, 100)), fontsize=12.5, weight="bold", va="center")
    sub = (subtitle + ("  ·  " if subtitle else "") + "angle of the line from the wheel axle to the ground contact "
           "point, measured from straight down in the robot's body frame · darker = larger share of that wheel's "
           "contact time")
    fig.text(0.012, 1 - 0.9 / H, "\n".join(textwrap.wrap(sub, 140)), fontsize=9, va="center")

    # ---- contact time per wheel and block
    ax = fig.add_axes([left / W, 1 - (top_h + bar_h - 0.85) / H, (W - left - 0.35) / W, (bar_h - 1.2) / H])
    x = np.arange(len(groups))
    for L, leg in enumerate(LEGS):
        v = [s["wheels"][leg]["contact_pct"] for s in stats]
        bars = ax.bar(x + (L - 1.5) * 0.2, v, 0.19, color=gait.LEG_COLORS[leg], label=leg)
        ax.bar_label(bars, labels=[f"{p:.0f}" for p in v], fontsize=6.5, padding=1)
    short = [lab.replace("forward speed ", "").split(" (")[0] for lab, _ in groups]
    ax.set_xticks(x, short, fontsize=8)
    ax.set_xlim(-0.6, max(len(groups) - 0.4, 3.4))
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 25))
    ax.tick_params(axis="y", labelsize=7.5)
    ax.grid(axis="y", alpha=0.3, lw=0.5)
    ax.set_ylabel("time in contact [%]", fontsize=8.5)
    ax.set_xlabel("stretch of the run (block)", fontsize=8)
    ax.legend(ncol=4, fontsize=8, frameon=False, loc="lower right", bbox_to_anchor=(1.0, 1.0))
    ax.set_title("Wheel contact time", fontsize=11, weight="bold", loc="left")

    # ---- per block: direction maps and fore/aft histograms
    for s_, (lab, m) in enumerate(groups):
        y0 = top_h + bar_h + s_ * blk_h                       # inches from the top
        span = f"{int(m.sum())} steps = {m.sum() * 0.02:.1f} s"
        fig.text(0.012, 1 - (y0 + 0.08) / H, f"{lab}   ({span})", fontsize=11, weight="bold", va="center")
        y_max = max(float(h.max()) for h in hists[s_]) or 1.0
        for L, leg in enumerate(LEGS):
            w = stats[s_]["wheels"][leg]
            x_in = left + L * (pw + gx)
            ax = fig.add_axes([x_in / W, 1 - (y0 + 0.65 + pw) / H, pw / W, pw / H])
            ax.pcolormesh(bins, bins, np.ma.masked_less_equal(maps[s_][L], 0.0).T, cmap=cmap, norm=norm,
                          rasterized=True)
            for r in np.arange(10.0, R + 1, 10.0):
                ax.add_patch(Circle((0, 0), r, fill=False, color="#999999", lw=0.5, ls=":"))
            ax.axhline(0, color="#999999", lw=0.5)
            ax.axvline(0, color="#999999", lw=0.5)
            for e in (-edge_deg, edge_deg):
                ax.axvline(e, color="#D55E00", lw=0.6, ls="--")
            ax.set_xlim(R, -R)                                # left of the robot on the left of the panel
            ax.set_ylim(-R, R)
            ax.set_aspect("equal")
            ax.tick_params(labelsize=7)
            ax.set_xlabel("left  <  side angle [deg]  >  right", fontsize=7.5, labelpad=1)
            ax.set_ylabel("back  <  fore/aft angle [deg]  >  front", fontsize=7.5, labelpad=1)
            ax.set_title(f"{leg}  ·  {w['contact_pct']:.0f} % in contact", fontsize=10, weight="bold",
                         color=gait.LEG_COLORS[leg], pad=4)
            med = ("no contact" if w["fore_deg"] is None else
                   f"median: fore {w['fore_deg']['median']:+.1f}, side {w['side_deg']['median']:+.1f} deg")
            ax.text(0.5, 0.97, med, transform=ax.transAxes, ha="center", va="top", fontsize=7.5)
            hx = fig.add_axes([x_in / W, 1 - (y0 + 0.65 + pw + 0.65 + hist_h) / H, pw / W, hist_h / H])
            hx.bar(f_bins[:-1], hists[s_][L], width=HIST_BIN_DEG, align="edge", color=gait.LEG_COLORS[leg])
            hx.axvline(0, color="#555555", lw=0.6)
            hx.set_xlim(-F, F)                                # back on the left, front on the right (side view)
            hx.set_ylim(0, y_max * 1.1)
            hx.grid(axis="y", alpha=0.3, lw=0.5)
            hx.tick_params(labelsize=7)
            hx.set_xlabel("back  <  fore/aft angle [deg]  >  front", fontsize=7.5, labelpad=1)
            hx.set_ylabel(f"% of contact time\nper {HIST_BIN_DEG:g} deg", fontsize=7.5, labelpad=1)
    cax = fig.add_axes([(W - 3.4) / W, 1 - 0.38 / H, 3.0 / W, 0.12 / H])
    cb = fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal")
    cax._is_cbar = True
    cb.set_label(f"% of contact time per {BIN_DEG:g} deg cell (log colour scale)  ·  dashed lines: rim edges", fontsize=7)
    cb.ax.tick_params(labelsize=6.5)
    gait._save_rgb(fig, path)
