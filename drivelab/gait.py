"""DriveLab gait plots: where each leg's knee and wheel go, seen from the side in the robot's own frame.

Used by the Gait clip button (key G: the last N seconds, default 5) and by the 100 m dash (dash_gait.png).
Points are GROUPED BY FORWARD SPEED (1 m/s bands), one block per band, because the policy follows the same gait
pattern at the same speed. A band needs at least MIN_STEPS steps (0.2 s) to get a block. The dash puts its braking
part in a separate last block (braking at 5 m/s is not the same situation as accelerating through 5 m/s).

Frame: the BODY frame of the base (orientation is always the same: x forward, z up; roll, pitch and yaw removed),
with the leg's hip (abduction joint) at the origin. Same points as the Legs tab side views.
Each leg panel: a density scatter (2-D histogram, log colour) of the knee (calf joint, oranges) and the wheel
centre (blues) over the span, with a thin grey line joining them in time order, so a gait cycle shows as a loop.
Last panel: the wheel-centre loops of all four legs on top of each other (FL orange, FR sky blue, RL green,
RR vermilion). All panels of one figure share the same axes, so shapes can be compared directly.
The point data (cm, body frame) is saved next to the image (gait.json / dash.json) for curve fitting.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

LEGS = ("FL", "FR", "RL", "RR")
LEG_COLORS = {"FL": "#E69F00", "FR": "#56B4E9", "RL": "#009E73", "RR": "#D55E00"}   # Okabe-Ito
BIN_CM = 0.5
DPI = 150
SPEED_BAND = 1.0          # m/s per block
MIN_STEPS = 10            # steps (50 Hz) a band needs to get its own block
FRAME_X = (-45.0, 45.0)   # cm, body frame from the hip: the same axes on every gait plot
FRAME_Z = (-45.0, 5.0)


def quat_to_rot(q) -> np.ndarray:
    w, x, y, z = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def body_side(quat, hip, knee, wheel) -> np.ndarray:
    """World positions [m] -> [N, 4 legs, 2 points (knee, wheel), 3] in cm, body frame, hip at the origin."""
    out = np.zeros((len(quat), 4, 2, 3))
    for n, q in enumerate(quat):
        Rt = quat_to_rot(q).T
        for L in range(4):
            out[n, L, 0] = 100 * Rt @ (np.asarray(knee[n][L]) - np.asarray(hip[n][L]))
            out[n, L, 1] = 100 * Rt @ (np.asarray(wheel[n][L]) - np.asarray(hip[n][L]))
    return out


def speed_groups(vx, keep=None, band=SPEED_BAND, min_steps=MIN_STEPS):
    """Blocks by forward speed: [(label, mask)] for each band with >= min_steps steps (within `keep` if given)."""
    vx = np.asarray(vx, float)
    keep = np.ones(len(vx), bool) if keep is None else np.asarray(keep, bool)
    out = []
    if not keep.any():
        return out
    lo, hi = math.floor(vx[keep].min() / band), math.floor(vx[keep].max() / band)
    for k in range(lo, hi + 1):
        m = keep & (vx >= k * band) & (vx < (k + 1) * band)
        if m.sum() >= min_steps:
            out.append((f"forward speed {k * band:g} – {(k + 1) * band:g} m/s", m))
    return out


def render(path, T, side, title, subtitle="", groups=()):
    """T [N] s; side [N, 4, 2, 3] cm (knee, wheel) body frame from the hip; groups: [(label, mask [N])], one block
    each (from speed_groups(), plus any extra block such as braking)."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    from matplotlib.figure import Figure

    T, side = np.asarray(T, float), np.asarray(side, float)
    if len(T) < 2:
        raise RuntimeError("not enough data for a gait plot")
    X, Z = side[..., 0], side[..., 2]                       # [N, 4, 2]
    pad = 2.0          # fixed frame (grows only if the data leaves it), so separate plots compare directly
    x_lo, x_hi = min(FRAME_X[0], float(X.min()) - pad), max(FRAME_X[1], float(X.max()) + pad)
    z_lo, z_hi = min(FRAME_Z[0], float(Z.min()) - pad), max(FRAME_Z[1], float(Z.max()) + pad)
    xb = np.arange(x_lo, x_hi + BIN_CM, BIN_CM)
    zb = np.arange(z_lo, z_hi + BIN_CM, BIN_CM)
    groups = [(lab, np.asarray(m, bool)) for lab, m in groups if np.asarray(m, bool).any()]
    if not groups:
        groups = [("all", np.ones(len(T), bool))]
    nseg = len(groups)
    # each group is a block of 2 x 3 panels: FL FR | all wheels  /  RL RR | colour scale + legend
    # (compact, about 1.8:1 for one segment, so it stays readable when shared on a phone)
    pw = 3.2                                                # inches per panel (width)
    ph = pw * (z_hi - z_lo) / (x_hi - x_lo)                 # equal aspect: 1 cm across = 1 cm up
    gx, gy, left = 0.35, 0.62, 0.65
    blk_h = 2 * (ph + gy) + 0.4
    top_h = 1.25
    W = left + 3 * (pw + gx) + 0.1
    H = top_h + nseg * blk_h + 0.1
    fig = Figure(figsize=(W, H), dpi=DPI)
    FigureCanvasAgg(fig)
    import textwrap
    fig.text(0.012, 1 - 0.3 / H, "\n".join(textwrap.wrap(title, 95)), fontsize=12, weight="bold", va="center")
    sub = (subtitle + ("  ·  " if subtitle else "") + "side view in the robot's body frame (x forward, z up, hip at "
           "0,0) · knee: oranges · wheel centre: blues · darker = more steps there · grey line: time order")
    fig.text(0.012, 1 - 0.85 / H, "\n".join(textwrap.wrap(sub, 135)), fontsize=8.5, va="center")
    cmax = 1
    hists = []
    for lab, m in groups:
        hs = []
        for L in range(4):
            hk = np.histogram2d(X[m, L, 0], Z[m, L, 0], bins=(xb, zb))[0]
            hw = np.histogram2d(X[m, L, 1], Z[m, L, 1], bins=(xb, zb))[0]
            cmax = max(cmax, hk.max(), hw.max())
            hs.append((hk, hw))
        hists.append((lab, m, hs))
    norm = LogNorm(vmin=1, vmax=max(cmax, 2))
    cmaps = {k: LinearSegmentedColormap.from_list(k, matplotlib.colormaps[k](np.linspace(0.4, 1.0, 64)))
             for k in ("Oranges", "Blues")}            # start at mid tone: a point seen once is still visible

    def cell_count(h, x, z):
        i = np.clip(np.searchsorted(xb, x) - 1, 0, h.shape[0] - 1)
        j = np.clip(np.searchsorted(zb, z) - 1, 0, h.shape[1] - 1)
        return h[i, j]
    slots = {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1), 4: (0, 2)}     # panel -> (row, column) in a block
    def broken(idx, v):
        """Values at idx with NaN where the steps are not consecutive: the time-order line does not jump."""
        out = np.asarray(v, float).copy()
        out[1:][np.diff(idx) > 1] = np.nan
        return out

    for s, (lab, m, hs) in enumerate(hists):
        y_blk = 1 - (top_h + s * blk_h) / H                 # top of this block
        idx = np.where(m)[0]
        tt = T[idx]
        fig.text(0.012, y_blk - 0.12 / H, f"{lab}   ({len(idx)} steps = {len(idx) * float(np.median(np.diff(T))):.1f} s,"
                 f" between t = {tt.min():.1f} and {tt.max():.1f} s)", fontsize=10, weight="bold", va="center")
        for c, (r, k) in slots.items():
            y = y_blk - (0.4 + r * (ph + gy) + ph) / H
            ax = fig.add_axes([(left + k * (pw + gx)) / W, y, pw / W, ph / H])
            ax.set_xlim(x_lo, x_hi)
            ax.set_ylim(z_lo, z_hi)
            ax.set_aspect("equal")
            ax.grid(alpha=0.25, lw=0.5)
            ax.tick_params(labelsize=7)
            ax.plot(0, 0, marker="+", color="black", ms=8)
            ax.set_xlabel("x forward from hip [cm]", fontsize=7.5, labelpad=1)
            ax.set_ylabel("z up from hip [cm]", fontsize=7.5, labelpad=1)
            if c < 4:
                hk, hw = hs[c]
                ax.plot(X[idx, c, 1], broken(idx, Z[idx, c, 1]), color="#999999", lw=0.4, zorder=1)
                ax.plot(X[idx, c, 0], broken(idx, Z[idx, c, 0]), color="#bbbbbb", lw=0.4, zorder=1)
                for p_, h, cmap in ((0, hk, "Oranges"), (1, hw, "Blues")):
                    x_, z_ = X[m, c, p_], Z[m, c, p_]
                    o = np.argsort(cell_count(h, x_, z_))          # dense points drawn last (on top)
                    ax.scatter(x_[o], z_[o], c=cell_count(h, x_, z_)[o], cmap=cmaps[cmap], norm=norm, s=6,
                               linewidths=0, zorder=2)
                if m.any():                                  # median leg pose: hip - knee - wheel
                    kx, kz = np.median(X[m, c, 0]), np.median(Z[m, c, 0])
                    wx, wz = np.median(X[m, c, 1]), np.median(Z[m, c, 1])
                    ax.plot([0, kx, wx], [0, kz, wz], color="black", lw=0.8, alpha=0.5, zorder=3)
                ax.set_title(LEGS[c], fontsize=10, color=LEG_COLORS[LEGS[c]], weight="bold", pad=3)
            else:
                for L, leg in enumerate(LEGS):
                    ax.plot(X[m, L, 1], Z[m, L, 1], ".", ms=2.5, color=LEG_COLORS[leg], alpha=0.7, label=leg)
                ax.set_title("all wheel centres", fontsize=10, pad=3)
                h_, l_ = ax.get_legend_handles_labels()
        # bottom-right slot of the block: legend of the overlay + colour scale
        y = y_blk - (0.4 + (ph + gy) + ph) / H
        x0 = (left + 2 * (pw + gx)) / W
        fig.legend(h_, l_, loc="upper left", bbox_to_anchor=(x0, y + ph / H), ncol=4, fontsize=8, markerscale=4,
                   frameon=False, title="all wheel centres", title_fontsize=8)
        cax = fig.add_axes([x0 + 0.1 / W, y + 0.1 * ph / H, pw * 0.8 / W, 0.12 / H])
        cb = fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm, cmap=cmaps["Blues"]), cax=cax, orientation="horizontal")
        cax._is_cbar = True
        cb.set_label(f"steps per {BIN_CM:g} cm cell, log colour scale (wheel; knee uses the same scale in orange)", fontsize=7)
        cb.ax.tick_params(labelsize=6.5)
    _save_rgb(fig, path)


def _save_rgb(fig, path):
    """Plain RGB PNG (no alpha channel): shows the same everywhere, phones and chat apps included."""
    import io
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, facecolor="white")
    try:
        from PIL import Image
        Image.open(io.BytesIO(buf.getvalue())).convert("RGB").save(path, optimize=True)
    except ImportError:
        Path(path).write_bytes(buf.getvalue())
