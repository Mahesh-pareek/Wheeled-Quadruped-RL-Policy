"""Knee positions from above, relative to each hip (companion to the wheel figure h_top.png). usage: fig_knee.py WORKERS"""
import gzip
import json
from multiprocessing import Pool

import numpy as np

import common

RES = common.RES
LEVEL = ("flat", "grass", "gravel")


def one(m):
    D = json.load(gzip.open(RES / m["data"], "rt"))
    return m["terrain"] in LEVEL, np.array(D["rec"]["side"][D["i_cmd"]::5], np.float32)[:, :, 0, :2]


def draw(workers=0, out=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    ms = [m for m in json.loads((RES / "metrics_all.json").read_text()) if m["block"] in ("A1", "A2", "A3")]
    if workers:
        with Pool(workers) as pool:
            got = pool.map(one, ms, chunksize=4)
    else:
        got = [one(m) for m in ms]
    fig, axes = plt.subplots(2, 4, figsize=(17, 9))
    for r, (label, level) in enumerate((("flat, grass, gravel", True), ("ramps", False))):
        parts = [a for lv, a in got if lv == level]
        if not parts:                                   # no runs of this kind in a partial run
            for L in range(4):
                axes[r, L].set_visible(False)
            continue
        x = np.concatenate(parts)
        for L, leg in enumerate(common.LEGS):
            ax = axes[r, L]
            *_, im_ = ax.hist2d(x[:, L, 1], x[:, L, 0], bins=90, range=[[-30, 30], [-35, 35]], cmin=1, cmap="Oranges", norm=LogNorm())
            cb = fig.colorbar(im_, ax=ax, fraction=0.05)
            cb.ax._is_cbar = True
            cb.set_label("50 Hz samples per 0.67 × 0.78 cm cell (log colour scale)", fontsize=6)
            ax.axvline(0, color="black", lw=0.8, ls="--")
            ax.invert_xaxis()
            ax.set_title(f"{leg} KNEE from above, {label}", fontsize=9)
            ax.set_xlabel("sideways from hip line (cm, left positive)", fontsize=7)
            ax.set_ylabel("fore/aft from hip (cm)", fontsize=7)
    fig.tight_layout()
    fig.savefig(out or RES / "report_full/fig/h_top_knee.png", dpi=100)
    print("knee figure written from", len(ms), "runs")


if __name__ == "__main__":
    draw(int(__import__("sys").argv[1]))
