import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

import os
OUT = os.environ.get("SPEEDLIMIT_OUT", ".")
v, smax = 3.44, 11.063
Vstar = v + smax
INK, BLUE, ORANGE, GREEN, GREY, RED = "#1d2733", "#2f6fb3", "#e08a1e", "#2e8b57", "#8a949e", "#c0392b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.edgecolor": INK})

# ---------------------------------------------------------------- Figure 1: the staircase of speeds
fig, ax = plt.subplots(figsize=(7.2, 3.3))
ax.set_xlim(0, 8.4); ax.set_ylim(-0.2, 3.5); ax.axis("off")
rows = [("Bottom of the wheel\n(on the ground)", 0.0, 0.0, GREY, "0 m/s: it is not sliding"),
        ("Wheel axle", 0.0, v, BLUE, None),
        ("Robot body", v, v, ORANGE, None)]
y = [0.4, 1.5, 2.6]
# bars: each row starts at zero, drawn as stacked pieces
ax.add_patch(Rectangle((0, y[0]), 0.06, 0.7, color=GREY))
ax.add_patch(Rectangle((0, y[1]), v, 0.7, color=BLUE))
ax.add_patch(Rectangle((0, y[2]), v, 0.7, color=BLUE))
ax.add_patch(Rectangle((v, y[2]), v, 0.7, color=ORANGE))
ax.text(-0.15, y[0] + 0.35, "Bottom of the wheel", ha="right", va="center", fontsize=10)
ax.text(-0.15, y[1] + 0.35, "Wheel axle", ha="right", va="center", fontsize=10)
ax.text(-0.15, y[2] + 0.35, "Robot body", ha="right", va="center", fontsize=10)
ax.text(0.2, y[0] + 0.35, "0 m/s  (grips the ground, does not slide)", va="center", fontsize=10)
ax.text(v / 2, y[1] + 0.35, "wheel rim speed  R = 3.44", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
ax.text(v / 2, y[2] + 0.35, "R = 3.44", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
ax.text(v + v / 2, y[2] + 0.35, "leg sweep  s = 3.44", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
ax.annotate("", xy=(2 * v, 2.45), xytext=(2 * v, 1.4), arrowprops=dict(arrowstyle="-", color=INK, ls=":"))
ax.text(2 * v + 0.12, 3.0, "= 6.88 m/s", va="center", fontsize=11, fontweight="bold", color=ORANGE)
ax.text(v + 0.12, 1.85, "= 3.44 m/s", va="center", fontsize=10, color=BLUE)
ax.annotate("", xy=(v, 1.4), xytext=(v, 2.55), arrowprops=dict(arrowstyle="-", color=INK, ls=":"))
ax.text(4.2, 0.0, "Speeds over the ground add up like steps on a staircase:  V = R + s", ha="center", fontsize=10.5, style="italic")
fig.tight_layout(); fig.savefig(f"{OUT}/fig1.png", dpi=200); plt.close(fig)

# ---------------------------------------------------------------- Figure 2: the speed ladder
fig, ax = plt.subplots(figsize=(7.2, 4.4))
items = [("Wheels only (rolling limit)", v, BLUE, "-", "calculated"),
         ("Best legs-only policy, wheels locked", 5.85, GREEN, "-", "measured in our simulator"),
         ("2v : legs sweep at the wheel's top speed", 2 * v, GREY, "-", "calculated"),
         ("Wheels + legs, realistic guess", v + 5.85, ORANGE, "//", "estimate, NOT tested"),
         ("Proven ceiling  V* = v + s_max", Vstar, RED, "--", "proven (this note)")]
for i, (lab, val, col, style, note) in enumerate(items):
    yy = len(items) - 1 - i
    if style in ("//",):
        ax.barh(yy, val, color="white", edgecolor=col, hatch="//", linewidth=1.5, height=0.5)
    elif style == "--":
        ax.barh(yy, val, color="white", edgecolor=col, linestyle="--", linewidth=2, height=0.5)
    else:
        ax.barh(yy, val, color=col, height=0.5)
    ax.text(val + 0.15, yy, f"{val:.2f} m/s", va="center", fontsize=10, fontweight="bold")
    ax.text(0.12, yy + 0.33, f"{lab}   [{note}]", va="bottom", fontsize=8.6, color=INK)
ax.set_yticks([]); ax.set_xlim(0, 17); ax.set_xlabel("forward speed (m/s)")
for s_ in ("top", "right", "left"): ax.spines[s_].set_visible(False)
ax.set_ylim(-0.5, len(items) + 0.05)
fig.tight_layout(); fig.savefig(f"{OUT}/fig2.png", dpi=200); plt.close(fig)

# ---------------------------------------------------------------- Figure 3: numerical check
d = np.load(f"{OUT}/sim.npz"); res = json.load(open(f"{OUT}/sim.json"))
dt = float(d["dt"]); t = np.arange(len(d["adv"])) * dt
fig, ax = plt.subplots(figsize=(7.2, 3.2))
for k, tr in enumerate(d["rnd"]):
    ax.plot(t[:len(tr)], tr, color=BLUE, alpha=0.5, lw=1, label="random controller" if k == 0 else None)
for k, tr in enumerate(d["ext"]):
    ax.plot(t[:len(tr)], tr, color=GREEN, alpha=0.5, lw=1, label="random extreme settings" if k == 0 else None)
ax.plot(t, d["adv"], color=ORANGE, lw=2.2, label="the nastiest controller (always max push)")
ax.axhline(float(d["Vstar"]), color=RED, ls="--", lw=1.8, label=f"proven ceiling V* = {float(d['Vstar']):.2f} m/s")
ax.set_xlabel("time (s)"); ax.set_ylabel("body speed (m/s)"); ax.set_ylim(-3, Vstar + 3)
ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.62), fontsize=8.5, frameon=True, framealpha=0.95, edgecolor="#c5cfd9")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig3.png", dpi=200); plt.close(fig)
print("figures written")

# ---------------------------------------------------------------- Figure 4: tip or slide?
tip = json.load(open(f"{OUT}/tip.json")); mu = tip["mu"]
fig, ax = plt.subplots(figsize=(7.2, 3.5))
rows = [("Braking hard\n(tips forward)", "r_brake"), ("Speeding up hard\n(tips backward)", "r_accel"), ("Turning at speed\n(rolls over sideways)", "r_roll")]
ypos = np.arange(len(rows))[::-1] * 1.0
ax.axvspan(0, mu, color="#f9dede", zorder=0); ax.axvspan(mu, 1.0, color="#e3f2e8", zorder=0)
for (lab, key), y0 in zip(rows, ypos):
    for off, name, col in ((0.17, "empty robot", BLUE), (-0.17, "with 10 kg payload", ORANGE)):
        val = tip["base" if name == "empty robot" else "pay"][key]
        ax.barh(y0 + off, val, height=0.3, color=col, label=name if key == "r_brake" else None, zorder=2)
        ax.text(val + 0.012, y0 + off, f"{val:.2f}", va="center", fontsize=9, fontweight="bold", zorder=3)
ax.axvline(mu, color=RED, ls="--", lw=1.8, zorder=3)
ax.text(mu - 0.01, 2.6, "TIPS FIRST", ha="right", fontsize=9, color=RED, fontweight="bold")
ax.text(mu + 0.01, 2.6, "SLIDES FIRST (safe)", ha="left", fontsize=9, color=GREEN, fontweight="bold")
ax.text(mu, 2.95, "friction coefficient μ = 0.6", ha="center", fontsize=8.5, color=RED)
ax.set_yticks(ypos); ax.set_yticklabels([r[0] for r in rows], fontsize=9.5)
ax.set_xlim(0, 1.0); ax.set_ylim(-0.6, 3.15)
ax.set_xlabel("stability ratio:  distance to the tipping line  ÷  height of the centre of mass")
ax.legend(loc="lower right", fontsize=8.5, frameon=True, framealpha=0.95, edgecolor="#c5cfd9")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig4.png", dpi=200); plt.close(fig)
print("fig4 written")
