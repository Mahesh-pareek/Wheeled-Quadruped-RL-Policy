"""Gait shape across speed regimes: wheel and knee loops side by side, in two frames. usage: fig_gaitshape.py
Writes results/report_full/gaitshape/*.png and gait_shapes.html.

Two views of the same data (both side views, x forward, in cm):
- "body" (file names without a suffix): the robot's own frame with the hip as the origin. Everything moves about the
  hip, so body pitch and bounce are removed. x forward along the trunk, z up along the trunk.
- "ground" (file names ending _ground): the hip is held still only in the forward direction; the vertical axis is the
  height above the ground plane (ground = 0). x is the distance from the hip along the robot's heading, measured in the
  ground plane; z is measured along the ground's normal, so on a ramp it is the height above the ramp surface. The hip's
  own height is drawn at x = 0. The dashed line at 8.6 cm is where the wheel centre sits when the wheel (radius 8.6 cm)
  touches the plane. Grass and gravel are height maps: their reference is the mean plane through the origin, so the
  wheel can sit a little above or below it.
The ground view is computed from the saved data: knee height above the ground plane, body roll and pitch relative to the
ground, and the knee and wheel positions in the body frame."""
import gzip
import json
import math

import numpy as np

import analysis as an
import common

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = common.RES
OUT = RES / "report_full/gaitshape"
LEGS = common.LEGS
COL = ("#E69F00", "#56B4E9", "#009E73", "#D55E00")
WHEEL_R = 8.6                              # cm, wheel collision cylinder radius in the robot model
MS = json.loads((RES / "metrics_all.json").read_text())
FRAMES = {
    "body": dict(suffix="", xlim=(-42, 32), ylim=(-52, 6),
                 x="x from hip (cm), body frame, forward", z="z from hip (cm), body frame, up",
                 note="Body frame, origin at the hip (+): x forward along the trunk, z up along the trunk, cm."),
    "ground": dict(suffix="_ground", xlim=(-42, 32), ylim=(-4, 58),
                   x="x from hip along the heading, in the ground plane (cm)", z="height above the ground plane (cm)",
                   note="Ground frame: hip held still only in x (forward, along the heading); height measured from the ground (0, brown line); "
                        "dashed line = wheel centre height when the wheel touches (radius 8.6 cm); hip height drawn at x = 0, cm."),
}


def run(block, terrain, vx, vy=0.0, wz=0.0):
    g = [m for m in MS if m["block"] == block and m["terrain"] == terrain and m["rep"] == 0
         and [float(v) for v in m["cmd"]] == [float(vx), float(vy), float(wz)] and m["after"][0] == 0]
    return g[0] if g else None


def to_ground(rec, i0, i1):
    """knee, wheel and hip in the ground frame, shape (N, 4, 3, 3): [:, L, 0] knee, [:, L, 1] wheel centre, [:, L, 2] hip;
    last axis (x forward along the heading in the ground plane, unused, height above the ground plane), cm"""
    side = np.array(rec["side"][i0:i1], float)                      # cm, body frame, from the hip
    knee_h = 100 * np.array(rec["clear"][i0:i1], float)[:, :, 1]     # m -> cm, knee height above the ground plane
    r = np.radians(np.array(rec["roll"][i0:i1], float))
    p = np.radians(np.array(rec["pitch"][i0:i1], float))
    n = np.stack([-np.sin(p), np.cos(p) * np.sin(r), np.cos(p) * np.cos(r)], 1)   # ground normal in the body frame
    up = np.einsum("nlpk,nk->nlp", side, n)                           # height above the hip along the normal
    fwd = (side[..., 0] + np.sin(p)[:, None, None] * up) / np.cos(p)[:, None, None]
    hip_h = knee_h - up[:, :, 0]
    out = np.zeros((len(side), 4, 3, 3))
    out[:, :, :2, 0] = fwd
    out[:, :, :2, 2] = hip_h[:, :, None] + up
    out[:, :, 2, 2] = hip_h
    return out


def load(m, kind="body"):
    D = json.load(gzip.open(RES / m["data"], "rt"))
    rec = D["rec"]
    i0, i1 = D["stretch"]
    fell = i1 - i0 < 100 or (m["fell"] is not None and m["fell"] < i1 * 0.02)
    if fell:
        i0, i1 = D["i_cmd"], len(rec["t"])
    side = np.array(rec["side"][i0:i1], float) if kind == "body" else to_ground(rec, i0, i1)
    v = np.array(rec["v"][i0:i1], float)
    return side, float(v[:, 0].mean()), fell


def fitted(side, f0, L):
    """mean cycle of one wheel: the same curve fit the report uses"""
    t = np.arange(len(side)) * 0.02
    K = max(1, min(4, int(24 / f0)))
    p = np.linspace(0, 1, 200)
    B = np.stack([np.ones_like(p)] + [fn(2 * np.pi * k * p) for k in range(1, K + 1) for fn in (np.cos, np.sin)], 1)
    return [B @ an.fit_series(t, side[:, L, 1, a], f0, K)[0] for a in (0, 2)]


def frame(ax, kind, side=None, L=None, labels=True):
    F = FRAMES[kind]
    if kind == "body":
        ax.plot(0, 0, "k+", ms=8)
    else:
        ax.axhspan(F["ylim"][0], 0, color="#c8b49a", alpha=0.5, lw=0)
        ax.axhline(0, color="#7f4f24", lw=1.6)
        ax.axhline(WHEEL_R, color="#7f4f24", lw=0.8, ls="--")
        if side is not None and L is not None:
            h = side[:, L, 2, 2]
            ax.plot([0, 0], [h.min(), h.max()], c="black", lw=2.5)
            ax.plot(0, h.mean(), "k+", ms=8)
    ax.set_xlim(*F["xlim"])
    ax.set_ylim(*F["ylim"])
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.tick_params(labelsize=6)
    if labels:
        ax.set_xlabel(F["x"], fontsize=7)
        ax.set_ylabel(F["z"], fontsize=7)


def per_leg(name, items, title, kind):
    """columns = speed regimes, rows = the four legs and the footfall chart"""
    n = len(items)
    if not n:
        return
    fig, axes = plt.subplots(5, n, figsize=(3.1 * n, 14), squeeze=False, gridspec_kw=dict(height_ratios=[1, 1, 1, 1, 0.55]))
    for c, (label, m) in enumerate(items):
        side, speed, fell = load(m, kind)
        g = m.get("gait") or {}
        for L in range(4):
            ax = axes[L, c]
            kn, wh = side[:, L, 0], side[:, L, 1]
            ax.plot(wh[:, 0], wh[:, 2], c="#bbbbbb", lw=0.5)
            ax.scatter(wh[:, 0], wh[:, 2], s=5, c=COL[L])
            ax.scatter(kn[:, 0], kn[:, 2], s=4, c="#7f4f24", alpha=0.5)
            if g.get("f0") and not fell:
                x, z = fitted(side, g["f0"], L)
                ax.plot(x, z, c="black", lw=1.3)
                ax.annotate("", xy=(x[12], z[12]), xytext=(x[0], z[0]), arrowprops=dict(arrowstyle="-|>", color="black", mutation_scale=14))
            mk, mw = kn.mean(0), wh.mean(0)
            h0 = 0.0 if kind == "body" else float(side[:, L, 2, 2].mean())
            ax.plot([0, mk[0], mw[0]], [h0, mk[2], mw[2]], c="grey", lw=0.8, alpha=0.7)
            frame(ax, kind, side, L)
            if c == 0:
                ax.set_ylabel(f"{LEGS[L]}: {FRAMES[kind]['z']}", fontsize=8)
        axes[0, c].set_title(f"{label}\nactual {speed:.2f} m/s\n{g.get('name', 'fell' if fell else '-')}" + (f", {g['f0']:.2f} Hz" if g.get("f0") else ""), fontsize=10)
        ax = axes[4, c]
        if g.get("footfall"):
            ax.imshow(g["footfall"], aspect="auto", cmap="Greys", vmin=0, vmax=1, extent=(0, 1, 3.5, -0.5))
            ax.set_yticks(range(4), LEGS, fontsize=7)
            ax.set_xlabel("phase of one gait cycle (0 to 1); black = on the ground", fontsize=7)
            ax.set_ylabel("leg", fontsize=7)
        else:
            ax.text(0.5, 0.5, "no stepping cycle\n(on the ground: " + " / ".join(f"{100 * x:.0f}" for x in g.get("contact", [])) + " %)", ha="center", va="center", fontsize=8)
            ax.axis("off")
        ax.tick_params(labelsize=6)
    fig.suptitle(title + "\n" + FRAMES[kind]["note"] + "\nColoured: wheel centre. Brown: knee. Black: fitted cycle, arrow = direction.", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(OUT / name, dpi=90)
    plt.close(fig)


def overlay_speeds(name, items, title, kind):
    """one panel per leg: the fitted wheel loop of every stepping speed on the same axes"""
    fig, axes = plt.subplots(1, 4, figsize=(18, 5.8 if kind == "body" else 6.4))
    cmap = plt.get_cmap("plasma")
    stepping = [(lab, m) for lab, m in items if (m.get("gait") or {}).get("f0")]
    if not stepping:
        return
    for k, (label, m) in enumerate(stepping):
        side, speed, fell = load(m, kind)
        if fell:
            continue
        for L in range(4):
            x, z = fitted(side, m["gait"]["f0"], L)
            col = cmap(0.9 * k / max(len(stepping) - 1, 1))
            axes[L].plot(x, z, c=col, lw=2, label=f"{speed:.1f} m/s")
            if kind == "ground":
                axes[L].plot(0, side[:, L, 2, 2].mean(), "o", c=col, ms=4)
    for L, ax in enumerate(axes):
        frame(ax, kind)
        ax.set_title(f"{LEGS[L]} wheel" + ("" if kind == "body" else " (dots at x = 0: mean hip height)"), fontsize=10)
    axes[0].legend(fontsize=8, title="actual speed")
    fig.suptitle(title + "\n" + FRAMES[kind]["note"], fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=100)
    plt.close(fig)


def grid(name, rows, cols, cell, title, kind):
    """rows x cols of panels with all four wheel paths overlaid; cell(row, col) -> (side, caption) or None"""
    got_any = {(rk, ck): cell(rk, ck) for rk, _ in rows for ck, _ in cols}
    if not any(got_any.values()):
        return
    fig, axes = plt.subplots(len(rows), len(cols), figsize=(2.5 * len(cols) + 1.4, 2.25 * len(rows) + 1.2), squeeze=False, sharex=True, sharey=True)
    for r, (rk, rl) in enumerate(rows):
        for c, (ck, cl) in enumerate(cols):
            ax = axes[r, c]
            got = got_any[(rk, ck)]
            if got is None:
                ax.text(0.5, 0.5, "-", ha="center", transform=ax.transAxes)
            else:
                side, cap = got
                for L in range(4):
                    ax.plot(side[:, L, 1, 0], side[:, L, 1, 2], c=COL[L], lw=0.6, alpha=0.5)
                    ax.scatter(side[:, L, 1, 0], side[:, L, 1, 2], s=2.5, c=COL[L])
                ax.set_title(cap, fontsize=7.5)
            frame(ax, kind, labels=False)
            if c == 0:
                ax.set_ylabel(f"{rl}\n{'z from hip (cm)' if kind == 'body' else 'height (cm)'}", fontsize=8)
            if r == len(rows) - 1:
                ax.set_xlabel("x from hip (cm)", fontsize=8)
            if r == 0:
                ax.annotate(cl, (0.5, 1.2), xycoords="axes fraction", ha="center", fontsize=10, weight="bold")
    fig.suptitle(title + "   (wheel centres: FL orange, FR blue, RL green, RR red)\n" + FRAMES[kind]["note"], fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(OUT / name, dpi=90)
    plt.close(fig)


SECTIONS = [("flat_overlay", "How the loop changes with speed (flat)"), ("flat_low", "Flat, low speeds, leg by leg"), ("flat_high", "Flat, high speeds, leg by leg"),
            ("dash_bands", "By actual speed during the 100 m dashes"), ("terrain_level", "Flat, grass and gravel"), ("terrain_ramp15", "15 degree ramp"),
            ("terrain_ramp25", "25 degree ramp"), ("flat_turn", "Turning and sideways")]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    low = [(f"command {v:g}", run("A1", "flat", v)) for v in (-1, 0, 0.5, 1, 2, 3)]
    high = [(f"command {v:g}", run("A1", "flat", v)) for v in (4, 5)] + [(f"command {v:g} (14 s run-up)", run("El", "flat", v)) for v in (6, 7, 8, 8.5)]
    low, high = [x for x in low if x[1]], [x for x in high if x[1]]
    for kind, F in FRAMES.items():
        sx = F["suffix"]
        per_leg(f"flat_low{sx}.png", low, "Flat ground, low speeds", kind)
        per_leg(f"flat_high{sx}.png", high, "Flat ground, 4 m/s and above", kind)
        overlay_speeds(f"flat_overlay{sx}.png", low + high, "Flat ground: how the wheel loop changes shape with speed", kind)

        def dash_cell(t, b, kind=kind):
            m = next((m for m in MS if m["block"] == "G" and m["terrain"] == t), None)
            if m is None:
                return None
            D = json.load(gzip.open(RES / m["data"], "rt"))
            rec = D["rec"]
            end = D["i_brake"] or len(rec["t"])
            v = np.array(rec["v"][D["i_cmd"]:end], float)[:, 0]
            sel = (v >= b) & (v < b + 1)
            if sel.sum() < 10:
                return None
            side = np.array(rec["side"][D["i_cmd"]:end], float) if kind == "body" else to_ground(rec, D["i_cmd"], end)
            return side[sel], f"{sel.sum() * 0.02:.1f} s of data"
        grid(f"dash_bands{sx}.png", [(t, t) for t in ("flat", "grass", "gravel", "r15_h000", "r15_h180", "r25_h180")], [(b, f"{b} to {b + 1} m/s") for b in range(0, 11)], dash_cell,
             "100 m dashes, grouped by ACTUAL speed (r15_h000 = 15 deg uphill; h180 runs head downhill)", kind)

        def a_cell(t, v, kind=kind):
            m = run("A1" if t == "flat" else ("A2" if t in ("grass", "gravel") else "A3"), t, v)
            if not m:
                return None
            side, speed, fell = load(m, kind)
            return side, f"{speed:.1f} m/s, " + ("fell" if fell else (m.get("gait") or {}).get("name", "-"))
        vs = [(v, f"command {v:g}") for v in (-1, 0, 1, 3, 5, 8.5)]
        grid(f"terrain_level{sx}.png", [(t, t) for t in ("flat", "grass", "gravel")], vs, a_cell, "Level ground by commanded speed (6 s runs; each panel gives the actual speed)", kind)
        for s in (15, 25):
            grid(f"terrain_ramp{s}{sx}.png", [(f"r{s}_h{h:03d}", f"{s} deg, {h}") for h in common.HEADINGS], vs, a_cell, f"{s} degree ramp by heading from uphill and commanded speed", kind)

        def turn_cell(vx, k, kind=kind):
            vy, wz = k
            m = run("A1", "flat", vx, vy, wz)
            if not m:
                return None
            side, speed, fell = load(m, kind)
            return side, f"{speed:.1f} m/s, " + ("fell" if fell else (m.get("gait") or {}).get("name", "-"))
        grid(f"flat_turn{sx}.png", [(v, f"vx {v:g}") for v in (-1, 0, 1, 3, 4, 5, 8)],
             [((0, 0), "straight"), ((0, 1), "turn +1"), ((0, -1), "turn -1"), ((0.5, 0), "sideways +0.5"), ((-0.5, 0), "sideways -0.5")], turn_cell, "Flat ground: turning and sideways", kind)
    sections = [(f, t) for f, t in SECTIONS if (OUT / f"{f}.png").exists()]
    body = "".join(f"<h2 id='{f}'>{t}</h2><p>Body frame, hip as origin:</p><p><a href='gaitshape/{f}.png'><img src='gaitshape/{f}.png' style='max-width:100%'></a></p>"
                   f"<p>Ground frame, hip held only in x, ground = 0:</p><p><a href='gaitshape/{f}_ground.png'><img src='gaitshape/{f}_ground.png' style='max-width:100%'></a></p>"
                   for f, t in sections)
    nav = "".join(f"<a href='#{f}' style='margin-right:16px;color:#cfd6e4'>{t}</a>" for f, t in sections)
    (RES / "report_full/gait_shapes.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Gait shapes by speed</title><body style='font:14px system-ui,sans-serif;margin:0'>"
        f"<div style='background:#1b1d21;padding:10px 20px;position:sticky;top:0'><a href='report.html' style='color:#fff;margin-right:20px'>Full report</a>{nav}</div>"
        f"<div style='padding:0 20px'><h1>Gait shape in different speed regimes ({common.LABEL})</h1><p>Click a picture for full size. Each picture comes in two frames: "
        f"{FRAMES['body']['note']} {FRAMES['ground']['note']}</p>{body}</div></body>")
    print("gait shape pictures:", len(list(OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
