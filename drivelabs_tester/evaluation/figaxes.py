"""Axis check for every figure the report saves (imported by common.py, so every stage gets it).

On each savefig:
- an axis drawn on a log scale gets "[log scale]" added to its label (unless the label already says log);
- every panel that shows data must name both axes, either itself or through a panel it shares that axis with;
- every colour bar must name its quantity; polar panels must have a title.
Problems are appended to <results>/axes_audit.txt (one line each) and counted by build_final.py.
Nothing is changed in the data; only labels are added."""
import os
from pathlib import Path

from matplotlib.figure import Figure

_orig_savefig = Figure.savefig
AUDIT = Path(os.environ.get("AXES_AUDIT", "")) if os.environ.get("AXES_AUDIT") else None


def _is_cbar(ax):
    if getattr(ax, "_is_cbar", False) or getattr(ax, "_colorbar", None) is not None or ax.get_label() == "<colorbar>":
        return True
    pos = ax.get_position()                       # a colour bar drawn into its own thin axes (cax=...)
    return min(pos.width, pos.height) < 0.03 and len(ax.collections) + len(ax.images) >= 1 and not ax.lines


def _has_data(ax):
    return bool(ax.lines or ax.collections or ax.images or ax.patches or ax.containers)


def _label(ax, which):
    return (ax.get_xlabel() if which == "x" else ax.get_ylabel()).strip()


def _shared_label(ax, which):
    group = ax.get_shared_x_axes() if which == "x" else ax.get_shared_y_axes()
    return any(_label(o, which) for o in group.get_siblings(ax) if o is not ax)


def check(fig, name):
    problems = []
    for ax in fig.axes:
        if not ax.get_visible() or not ax.axison:
            continue
        if _is_cbar(ax):
            if not (ax.get_ylabel() or ax.get_xlabel()):
                problems.append(f"{name}: colour bar without a label")
            continue
        if not _has_data(ax):
            continue
        title = (ax.get_title() or ax.get_title(loc="left") or "")[:70]
        if ax.name == "polar":
            if not title:
                problems.append(f"{name}: polar panel without a title")
            continue
        for which in "xy":
            lab = _label(ax, which)
            scale = ax.get_xscale() if which == "x" else ax.get_yscale()
            if lab and scale in ("log", "symlog") and "log" not in lab.lower():
                (ax.set_xlabel if which == "x" else ax.set_ylabel)(lab + f" [{scale} scale]")
            if not lab and not _shared_label(ax, which):
                problems.append(f"{name}: panel '{title}' has no {which} axis label")
    return problems


def _savefig(self, fname, *args, **kwargs):
    try:
        problems = check(self, Path(str(fname)).name)
    except Exception as e:  # noqa: BLE001  (never stop a report because of the check)
        problems = [f"{fname}: axis check failed: {e}"]
    if problems:
        target = AUDIT
        if target is None:
            res = os.environ.get("RESDIR")
            if res:
                target = Path(os.environ.get("DHAV_REPO", ".")) / res / "axes_audit.txt"
        if target is not None:
            with open(target, "a") as f:
                f.write("\n".join(problems) + "\n")
    return _orig_savefig(self, fname, *args, **kwargs)


Figure.savefig = _savefig
