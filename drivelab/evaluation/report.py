"""HTML report (protocol section 14) from results/. usage: report.py WORKERS"""
import gzip
import hashlib
import html
import json
import math
import sys
import traceback
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np

import analysis as an
import cases
import common

RES = common.RES
REP = RES / "report"
FIG = REP / "fig"
EV = (("E1", "Low body (< 0.30 m)", "fall"), ("E2", "Tipped over (>= 70 deg)", "fall"), ("E3", "Self-collision", "severe"),
      ("E4", "Roll > 17 deg", "warning"), ("E5", "Pitch > 17 deg", "warning"))
TER = list(common.V1_TERRAINS)          # v1/v2 terrains; the v3 worlds have their own section
BLOCKS = dict(A1="all command combinations, flat", A2="reduced combinations, grass and gravel", A3="ramp combinations",
              B="payloads", C="motor command delay", Cs="sensor delay", D="pushes", E="braking", F="30 s random driving",
              G="100 m dash", H="filtered tilt (extra)",
              El="braking after a 14 s run-up (extra)",
              I="potholes and bumps up to 10 cm (v3)", J="terrain changes within one world (v3)", K="concave and convex runways (v3)",
              L="continuous step up / step down (v3)", M="holes, bumps and steps on 15 and 25 degree ramps (v3)",
              N="full command grid on grass and gravel (v4)", O="full command grid on 8 pothole worlds (v4)",
              P="turns and sideways on rough ground (v4)", Q="pushes on grass, gravel and 15 degree ramps (v4)",
              R="the 4-7 m/s regime: driving, payloads, pushes, delays, brakes, rough ground, loose objects (v5)")
PAGES = (("index.html", "Summary"), ("events.html", "Events"), ("stability.html", "Stability"),
         ("erratic_vibration.html", "Erraticness, vibration, jerk"), ("gait.html", "Gait"), ("path.html", "Path and energy"),
         ("drivelab.html", "DriveLab pictures"), ("clips.html", "Clips"))
CSS = """<style>body{font:14px/1.45 system-ui,sans-serif;margin:0;background:#fff;color:#1b1d21}
main{padding:16px 24px;max-width:1500px}nav{background:#1b1d21;padding:10px 24px;position:sticky;top:0;z-index:2}
nav a{color:#cfd6e4;margin-right:18px;text-decoration:none}nav a.on{color:#fff;font-weight:700}
table{border-collapse:collapse;margin:8px 0 22px;font-size:13px}td,th{border:1px solid #d5d8de;padding:3px 8px;text-align:right}
th{background:#f0f2f5}td:first-child,th:first-child{text-align:left}h2{margin-top:30px;border-bottom:2px solid #e3e5ea}
.fall{background:#b3261e;color:#fff;font-weight:700}.severe{background:#f4b4ae}.warning{background:#fde2b3}
.banner{background:#b3261e;color:#fff;padding:14px 18px;border-radius:6px;font-size:16px}.note{color:#555;max-width:1000px}
img{max-width:100%;height:auto;border:1px solid #e3e5ea}.grid{display:flex;flex-wrap:wrap;gap:10px}
.card{border:1px solid #d5d8de;border-radius:6px;padding:8px;width:430px}.card video,.card img{width:100%}
.thumb{width:230px}.scroll{max-height:520px;overflow:auto;border:1px solid #d5d8de}</style>"""


def esc(x):
    return html.escape(str(x))


def fmt(x, n=2):
    return "-" if x is None or (isinstance(x, float) and not math.isfinite(x)) else (f"{x:.{n}f}" if isinstance(x, float) else esc(x))


def table(head, rows, cls=None):
    out = ["<table><tr>" + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr>"]
    for i, r in enumerate(rows):
        c = f' class="{cls[i]}"' if cls and cls[i] else ""
        out.append(f"<tr{c}>" + "".join(f"<td>{v if isinstance(v, str) else fmt(v)}</td>" for v in r) + "</tr>")
    return "".join(out) + "</table>"


def page(name, title, body, foot):
    nav = "".join(f'<a href="{p}" class="{"on" if p == name else ""}">{t}</a>' for p, t in PAGES)
    (REP / name).write_text(f"<!doctype html><meta charset='utf-8'><title>{esc(title)}</title>{CSS}<nav>{nav}</nav>"
                            f"<main><h1>{esc(title)}</h1>{body}<hr><div class='note'>{foot}</div></main>")


def img(name, alt=""):
    return f'<p><img src="fig/{name}" alt="{esc(alt)}" loading="lazy"></p>'


def mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


# axis names used by every heat map and line plot, so the same quantity is always named the same way
AX_VX = "commanded forward speed vx (m/s)"
AX_VY = "commanded sideways speed vy (m/s, left positive)"
AX_WZ = "commanded turn rate wz (rad/s, anticlockwise from above positive)"
AX_TERRAIN = "terrain (rSS_hHHH = SS° ramp, robot heading HHH° from straight uphill)"
AX_JOINT = "joint (FL front left, FR front right, RL rear left, RR rear right)"
AX_LEG = "leg (FL front left, FR front right, RL rear left, RR rear right)"
UNIT = {"vx": "m/s", "vy": "m/s", "wz": "rad/s"}
PUSH_X = "where on the trunk the push acts: bottom, centre or top edge, or on the payload"
PUSH_Y = "side of the trunk pushed | position along that side"
SWEEP_Y = {"B": "payload setting (see the payload list)", "C": "delay added to the motor commands", "Cs": "delay added to the sensor readings",
           "H": "terrain (filtered-tilt runs)"}


def axis_name(labels):
    """name for a heat-map axis from its tick labels, or None if it cannot be told"""
    labels = [str(x) for x in labels]
    if not labels:
        return None
    if all(x in common.TERRAINS for x in labels):
        return AX_TERRAIN
    if all(x in common.LEGS for x in labels):
        return AX_LEG
    for pre, name in (("wz ", AX_WZ), ("vy ", AX_VY), ("vx ", AX_VX), ("turn ", AX_WZ), ("sideways ", AX_VY)):
        if all(x.startswith(pre) for x in labels):
            return name
    if all(any(k in x for k in ("hip", "thigh", "calf", "knee", "wheel", "body", "rate")) for x in labels):
        return AX_JOINT + "; body states: speeds and turn rates of the trunk"
    try:
        [float(x) for x in labels]
        return AX_VX
    except ValueError:
        return None


def heat(name, rows, cols, M, title, fmtv="{:.2g}", cmap="magma_r", vmax=None, cell=0.55, xl=None, yl=None, cl=None):
    """rows x cols table drawn as colours. xl / yl name the axes (guessed from the tick labels when left out),
    cl names the coloured quantity with its unit (the title when left out)."""
    plt = mpl()
    M = np.array(M, float)
    if M.ndim != 2 or not M.size or not np.isfinite(M).any():
        return ""                                    # nothing measured for this table (a partial run)
    fig, ax = plt.subplots(figsize=(max(5.5, 3.2 + cell * len(cols)), max(2.6, 1.6 + 0.33 * len(rows))))
    top = vmax if vmax is not None else (np.nanmax(M) if np.isfinite(M).any() else 1)
    lo = min(0, np.nanmin(M)) if np.isfinite(M).any() else 0
    im = ax.imshow(M, aspect="auto", cmap=cmap, vmin=lo, vmax=top or 1)
    ax.set_xticks(range(len(cols)), cols, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(rows)), rows, fontsize=8)
    for i in range(len(rows)):
        for j in range(len(cols)):
            if np.isfinite(M[i, j]):
                ax.text(j, i, fmtv.format(M[i, j]), ha="center", va="center", fontsize=7,
                        color="white" if M[i, j] > 0.6 * (top or 1) else "black")
    ax.set_title(title, fontsize=10)
    xl = xl or axis_name(cols)
    yl = yl or axis_name(rows)
    if xl:
        ax.set_xlabel(xl, fontsize=8)
    if yl:
        ax.set_ylabel(yl, fontsize=8)
    cb = fig.colorbar(im, ax=ax, fraction=0.025)
    cb.ax._is_cbar = True
    cb.set_label(f"{cl or title}\n(linear colour scale, {lo:g} to {float(top or 1):.3g}; empty cell = no runs)", fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=110)
    plt.close(fig)
    return img(name, title)


def mean(v):
    v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else np.nan


def grid_of(ms, rowkey, colkey, rows, cols, value):
    acc = defaultdict(list)
    for m in ms:
        v = value(m)
        if v is not None:
            acc[(rowkey(m), colkey(m))].append(v)
    return [[mean(acc.get((r, c), [])) for c in cols] for r in rows]


def has(m, eid):
    return any(e["id"] == eid for e in m["events"])


def load_metrics():
    out = {}
    for f in (RES / "metrics").glob("*.jsonl"):
        for line in open(f):
            try:
                m = json.loads(line)
            except ValueError:
                continue
            out[m["id"]] = m
    return [out[k] for k in sorted(out)]


def load_run(m):
    return json.load(gzip.open(RES / m["data"], "rt"))


def clip_index():
    out = {}
    for f in (RES / "clips").glob("*/info.json"):
        c = json.loads(f.read_text())
        out[c["id"]] = c
    return out


def link(c, text="clip"):
    return f'<a href="../{c["video"]}">{text}</a>' if c else ""


# ---------------------------------------------------------------- pages
def breakdown(ms, title, key, order=None):
    groups = defaultdict(list)
    for m in ms:
        groups[key(m)].append(m)
    keys = [k for k in (order or sorted(groups, key=str)) if k in groups]
    rows = []
    for k in keys:
        g = groups[k]
        minutes = sum(m["dur"] for m in g) / 60
        row = [esc(k), len(g)]
        for eid, _, _ in EV:
            runs = sum(has(m, eid) for m in g)
            count = sum(sum(e["id"] == eid for e in m["events"]) for m in g)
            row.append(f"{runs} ({100 * runs / len(g):.1f}%) <small>{count / max(minutes, 1e-9):.1f}/min</small>")
        row.append(f"{100 * sum(not m['events'] for m in g) / len(g):.1f}%")
        rows.append(row)
    return f"<h2>{esc(title)}</h2>" + table(["group", "runs"] + [f"{e} {n}: runs" for e, n, _ in EV] + ["no event"], rows)


def events_pages(ms, clips, foot, planned):
    n = len(ms)
    minutes = sum(m["dur"] for m in ms) / 60
    falls = [m for m in ms if any(e["severity"] == "fall" for e in m["events"])]
    tipped = [m for m in ms if m["fell"] is not None]
    summary = []
    for eid, name, sev in EV:
        runs = sum(has(m, eid) for m in ms)
        count = sum(sum(e["id"] == eid for e in m["events"]) for m in ms)
        summary.append([f"{eid} {name}", sev, runs, 100 * runs / n, count, 100 * count / n, count / minutes])
    st = table(["event", "severity", "runs with it", "% of runs", "events", "events per 100 runs", "per minute"],
               summary, [s for _, _, s in EV])
    done = Counter(m["block"] for m in ms)
    cov = table(["block", "what", "runs done", "planned", "tipped over", "any fall event", "self-collision", "no event"],
                [[b, BLOCKS[b], done[b], planned[b], sum(m["fell"] is not None for m in ms if m["block"] == b),
                  sum(m in falls for m in ms if m["block"] == b), sum(has(m, "E3") for m in ms if m["block"] == b),
                  sum(not m["events"] for m in ms if m["block"] == b)] for b in BLOCKS if planned.get(b)])
    worst = defaultdict(list)
    for m in ms:
        worst[(m["block"], m["terrain"], m["payload"], m["latency"], f"vx {m['cmd'][0]:g}")].append(m)
    ranked = sorted((g for g in worst.items() if len(g[1]) >= 3), key=lambda g: (
        -mean([float(m["fell"] is not None) for m in g[1]]), -mean([float(any(e["severity"] != "warning" for e in m["events"])) for m in g[1]])))[:25]
    wt = table(["block", "terrain", "payload", "delay ms", "command", "runs", "tipped", "fall or self-collision"],
               [[k[0], k[1], k[2], f"{k[3]:g}", k[4], len(g), sum(m["fell"] is not None for m in g),
                 sum(any(e["severity"] != "warning" for e in m["events"]) for m in g)] for k, g in ranked])
    dash = sorted((m for m in ms if m["block"] == "G"), key=lambda m: TER.index(m["terrain"]))
    dt = table(["terrain", "100 m reached", "time (s)", "distance (m)", "top speed (m/s)", "tipped at (s)", "clip"],
               [[m["terrain"], "yes" if m["dash"]["t100"] else "no", m["dash"]["t100"], m["dash"]["dist"], m["top_speed"],
                 m["fell"], link(clips.get(m["id"]))] for m in dash])
    body = (f"<div class='banner'><b>{len(tipped)} runs tipped over</b>, {len(falls)} had a fall event (low body or tip), "
            f"{sum(has(m, 'E3') for m in ms)} had self-collision, out of {n} runs ({minutes:.0f} simulated minutes). "
            f"{100 * sum(not m['events'] for m in ms) / n:.1f}% of runs had no event.</div>"
            f"<h2>Events (Phase 1)</h2>{st}<h2>Coverage</h2>{cov}<h2>Worst conditions</h2>{wt}<h2>100 m dashes</h2>{dt}")
    page("index.html", f"{common.TITLE}: test summary", body, foot)

    b = ["<p class='note'>Counted: runs containing the event, the share of runs, and events per simulated minute. "
         "Roll and pitch are relative to the ground surface; the 70 deg tip is relative to gravity. The network band is "
         "inferred from the commanded speed (model card), not read from the policy.</p>"]
    b.append(breakdown(ms, "By test block", lambda m: f"{m['block']} {BLOCKS[m['block']]}"))
    cmdset = [m for m in ms if m["block"] in ("A1", "A2", "A3", "E")]
    b.append(breakdown([m for m in ms if m["block"] == "El"], "Braking after a 14 s run-up, by command", lambda m: m["name"]) if any(m["block"] == "El" for m in ms) else "")
    b.append(breakdown(cmdset, "By terrain (command and braking runs)", lambda m: m["terrain"], TER))
    b.append(breakdown(cmdset, "By commanded forward speed", lambda m: m["cmd"][0], sorted({m["cmd"][0] for m in cmdset})))
    b.append(breakdown(cmdset, "By commanded yaw rate", lambda m: m["cmd"][2]))
    b.append(breakdown(cmdset, "By commanded sideways speed", lambda m: m["cmd"][1]))
    for eid, name, _ in EV[:3]:
        vxs = sorted({m["cmd"][0] for m in cmdset})
        b.append(heat(f"ev_{eid}_terrain_vx.png", TER, [f"{v:g}" for v in vxs],
                      grid_of(cmdset, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs, lambda m: 100.0 * has(m, eid)),
                      f"{eid} {name}: % of runs, terrain x commanded vx", "{:.0f}", vmax=100))
        a1 = [m for m in ms if m["block"] == "A1"]
        wzs = sorted({m["cmd"][2] for m in a1})
        vxa = sorted({m["cmd"][0] for m in a1})
        b.append(heat(f"ev_{eid}_vx_wz.png", [f"wz {w:g}" for w in wzs], [f"{v:g}" for v in vxa],
                      grid_of(a1, lambda m: m["cmd"][2], lambda m: m["cmd"][0], wzs, vxa, lambda m: 100.0 * has(m, eid)),
                      f"{eid} {name}: % of flat runs, yaw rate x vx", "{:.0f}", vmax=100))
    for block, key, label in (("B", "payload", "payload"), ("C", "latency", "motor delay ms"), ("Cs", "sensor_delay", "sensor delay ms"),
                              ("H", "terrain", "filtered tilt, terrain")):
        g = [m for m in ms if m["block"] == block]
        if not g:
            continue
        vals = sorted({m[key] for m in g}, key=lambda v: (len(str(v)), v) if isinstance(v, str) else v)
        b.append(breakdown(g, f"By {label}", lambda m: m[key], vals))
        for eid, name in (("E2", "tipped over"), ("E3", "self-collision")):
            b.append(heat(f"ev_{block}_{eid}.png", [str(v) for v in vals], list(common.TERRAINS)[:0] + sorted({m["terrain"] for m in g}),
                          grid_of(g, lambda m: m[key], lambda m: m["terrain"], vals, sorted({m["terrain"] for m in g}), lambda m: 100.0 * has(m, eid)),
                          f"{name}: % of runs, {label} x terrain", "{:.0f}", vmax=100,
                          yl={"B": "payload setting (see the payload list below)", "C": "delay added to the motor commands (ms)",
                              "Cs": "delay added to the sensor readings (ms)", "H": "terrain (filtered-tilt runs)"}[block]))
    b.append("<p class='note'>Payloads: " + "; ".join(
        f"{k} {v['type']}" + (f" {v.get('mass', 0)} kg" if v['type'] != 'none' else "") + (
            f" at x {v['x'] * 100:+.0f}, y {v['y'] * 100:+.0f}, z {v['z'] * 100:+.0f} cm" if 'x' in v else "") for k, v in cases.PAYLOADS.items()) + "</p>")
    push = [m for m in ms if m["block"] == "D"]
    if push:
        b.append(breakdown(push, "Pushes: by strength", lambda m: m["push"]["force"]))
        b.append(breakdown(push, "Pushes: by phase", lambda m: m["push"]["phase"]))
        b.append(breakdown(push, "Pushes: by terrain", lambda m: m["terrain"]))
        b.append(breakdown(push, "Pushes: by speed", lambda m: m["cmd"][0]))
        rows = [f"{s} | {a}" for s in ("left", "right") for a in ("front end", "middle", "rear end")] + \
               [f"{s} | {a}" for s in ("front", "behind") for a in ("left edge", "middle", "right edge")]
        hs = ["bottom", "centre", "top", "payload"]
        for eid, name in (("E2", "tipped over"), ("E1", "low body"), ("E3", "self-collision")):
            b.append(heat(f"push_{eid}.png", rows, hs, grid_of(push, lambda m: f"{m['push']['side']} | {m['push']['along']}",
                          lambda m: m["push"]["height"], rows, hs, lambda m: 100.0 * has(m, eid)),
                          f"{name}: % of push runs by placement (all strengths)", "{:.0f}", vmax=None, cell=0.8,
                          xl=PUSH_X, yl=PUSH_Y))
    for phase_set in ["phase", "band"]:
        c = Counter((e["id"], e[phase_set]) for m in ms for e in m["events"])
        keys = sorted({k[1] for k in c})
        b.append(f"<h2>Event counts by {phase_set}</h2>" + table([phase_set] + [e for e, _, _ in EV], [[k] + [c[(e, k)] for e, _, _ in EV] for k in keys]))
    pc = Counter(p for m in ms for e in m["events"] for p in e["parts"])
    b.append("<h2>Parts that touched (self-collision events)</h2>" + table(["pair", "events"], [[p, v] for p, v in pc.most_common(30)]))
    rows = []
    for m in sorted(tipped, key=lambda m: m["id"]):
        e = next((e for e in m["events"] if e["id"] == "E2"), None) or {}
        c = clips.get(m["id"])
        pics = " ".join(f'<a href="../{s}">{s.split("/")[-1][:-4]}</a>' for s in (c or {}).get("shots", []))
        rows.append([m["id"], m["block"], m["terrain"], m["name"], m["payload"], m["latency"], m["fell"], e.get("phase", "-"),
                     e.get("speed"), e.get("band", "-"), link(c), pics])
    b.append(f"<h2>Every run that tipped over ({len(tipped)})</h2><div class='scroll'>" + table(
        ["run", "block", "terrain", "case", "payload", "delay ms", "t (s)", "phase", "speed", "band", "clip", "pictures"], rows) + "</div>")
    page("events.html", "Phase 1: event analysis", "".join(b), foot)


def stability_page(ms, foot):
    plt = mpl()
    b = []
    brk = [m for m in ms if m["block"] == "E" and "brake" in m["stability"]]
    terr = [t for t in TER if any(m["terrain"] == t for m in brk)]
    groups = {"flat, grass, gravel": ["flat", "grass", "gravel"], "15 deg ramp": [t for t in TER if t.startswith("r15")],
              "25 deg ramp": [t for t in TER if t.startswith("r25")]}
    for key, label in (("dist", "stopping distance (m)"), ("time", "stopping time (s)"), ("nose_down", "largest nose-down pitch (deg)"),
                       ("roll", "largest roll (deg)"), ("lat", "sideways shift (m)"), ("heading", "heading change (deg)"),
                       ("wheels_off_s", "wheel time off the ground (s)"), ("back_overshoot_m", "backwards overshoot (m)")):
        fig, axes = plt.subplots(1, 3, figsize=(15, 3.6))
        for ax, (gname, ts) in zip(axes, groups.items()):
            for t in ts:
                pts = defaultdict(list)
                for m in brk:
                    br = m["stability"]["brake"]
                    if m["terrain"] == t and br["to"] == 0 and br[key] is not None and m["fell"] is None and (br["done"] or key not in ("dist", "time")):
                        pts[m["cmd"][0]].append(br[key])
                if pts:
                    x = sorted(pts)
                    ax.plot(x, [np.mean(pts[v]) for v in x], marker="o", ms=3, label=t)
            ax.set_title(gname, fontsize=9)
            ax.set_xlabel("commanded forward speed before the brake (m/s)", fontsize=8)
            ax.set_ylabel(label + ", mean over runs", fontsize=8)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=6, ncol=2)
        fig.tight_layout()
        fig.savefig(FIG / f"brake_{key}.png", dpi=110)
        plt.close(fig)
    b.append("<h2>Braking to zero</h2><p class='note'>Runs without a tip-over; distance and time only for runs that stopped.</p>")
    b += [img(f"brake_{k}.png") for k in ("dist", "time", "nose_down", "roll", "lat", "heading", "wheels_off_s", "back_overshoot_m")]
    if brk:
        v0s = sorted({m["cmd"][0] for m in brk})
        b.append(heat("brake_done.png", terr, [f"{v:g}" for v in v0s], grid_of(brk, lambda m: m["terrain"], lambda m: m["cmd"][0], terr, v0s,
                      lambda m: 100.0 * (m["stability"]["brake"]["done"] and m["fell"] is None)), "% of brake runs that reached the new command without tipping", "{:.0f}", "viridis", 100))
    b.append("<h2>Speed actually reached when the brake is applied</h2><p class='note'>The protocol holds each command for 6 s from standstill, "
             "which is too short for the top commands: the graphs above are plotted against the command, so read them with this table. "
             "The extra block brakes again after a 14 s run-up.</p>")
    rows = []
    for blk, label in (("E", "6 s (protocol)"), ("El", "14 s (extra)")):
        g = [m for m in ms if m["block"] == blk and "brake" in m["stability"] and m["cmd"][0] > 0]
        for t in ("flat", "grass", "gravel"):
            for v in sorted({m["cmd"][0] for m in g}):
                for to in (0, -1):
                    s_ = [m for m in g if m["terrain"] == t and m["cmd"][0] == v and m["after"][0] == to]
                    if s_:
                        br = [m["stability"]["brake"] for m in s_]
                        rows.append([label, t, v, to, len(s_), mean([x["v0"] for x in br]), mean([x["dist"] for x in br if x["done"]]),
                                     mean([x["time"] for x in br if x["done"]]), mean([x["nose_down"] for x in br]), sum(m["fell"] is not None for m in s_)])
    b.append("<div class='scroll'>" + table(["run-up", "terrain", "command", "brake to", "runs", "speed at brake m/s", "distance m", "time s", "nose-down deg", "tipped"], rows) + "</div>")
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3")]
    joints = [f"{l} {p}" for l in common.LEGS for p in ("thigh", "knee", "calf")]
    conds = [("flat " + f"vx {v:g}", lambda m, v=v: m["terrain"] == "flat" and m["cmd"][0] == v) for v in (-1, 0, 1, 3, 5, 8, 8.5)] + \
            [(t, lambda m, t=t: m["terrain"] == t) for t in TER[1:]]
    for key, label in (("min", "smallest clearance (cm)"), ("p1", "clearance exceeded 99% of the time (cm)")):
        M = [[mean([100 * m["stability"]["clearance"][key][j] for m in cm if f(m)]) for _, f in conds] for j in range(12)]
        b.append(heat(f"clear_{key}.png", joints, [n for n, _ in conds], M, f"Joint to ground {label}, mean over runs", "{:.0f}", "viridis",
                      xl="condition: flat ground at each commanded vx (m/s), then each terrain over all commands"))
    b.append("<h2>Achieved against commanded</h2>")
    for axis, an_ in enumerate(("vx", "vy", "wz")):
        fig, axes = plt.subplots(1, 3, figsize=(14, 4))
        for ax, (gname, ts) in zip(axes, groups.items()):
            for t in ts:
                pts = defaultdict(list)
                for m in cm:
                    r = m["stability"].get("reach")
                    if m["terrain"] == t and r and all(abs(m["cmd"][a]) < 1e-9 for a in range(3) if a != axis):
                        pts[r["cmd"][axis]].append(r["achieved"][axis])
                if pts:
                    x = sorted(pts)
                    ax.plot(x, [np.mean(pts[v]) for v in x], marker="o", ms=3, label=t)
            lim = ax.get_xlim()
            ax.plot(lim, lim, "k--", lw=0.8)
            ax.set_title(f"{gname}: {an_} alone", fontsize=9)
            ax.set_xlabel(f"commanded {an_} ({UNIT[an_]})", fontsize=8)
            ax.set_ylabel(f"achieved {an_} ({UNIT[an_]}), mean of the last 3 s", fontsize=8)
            ax.grid(alpha=0.3)
            ax.legend(fontsize=6, ncol=2)
        fig.tight_layout()
        fig.savefig(FIG / f"reach_{an_}.png", dpi=110)
        plt.close(fig)
        b.append(img(f"reach_{an_}.png"))
    vxs = sorted({m["cmd"][0] for m in cm})
    for axis, an_ in enumerate(("vx", "vy", "wz")):
        b.append(heat(f"err_{an_}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                      lambda m: abs(m["stability"]["reach"]["achieved"][axis] - m["cmd"][axis]) if "reach" in m["stability"] else None),
                      f"mean |achieved - commanded| {an_}, terrain x commanded vx", "{:.2f}"))
        b.append(heat(f"t90_{an_}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                      lambda m: (m["stability"].get("reach") or {}).get("t90", [None] * 3)[axis]),
                      f"time to 90% of {an_} (s), runs that got there", "{:.1f}"))
        b.append(heat(f"over_{an_}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                      lambda m: (m["stability"].get("reach") or {}).get("overshoot_pct", [None] * 3)[axis]),
                      f"overshoot of {an_} (%)", "{:.0f}"))
    b.append("<h2>Wobble (settled stretch)</h2>")
    for key, label in (("roll_rate_rms", "roll rate RMS (rad/s)"), ("pitch_rate_rms", "pitch rate RMS (rad/s)"), ("roll_p2p", "roll peak to peak (deg)"),
                       ("pitch_p2p", "pitch peak to peak (deg)"), ("freq", "main wobble frequency (Hz)"), ("yaw_ripple", "yaw rate ripple (rad/s)")):
        b.append(heat(f"wob_{key}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                      lambda m: (m["stability"].get("wobble") or {}).get(key)), label, "{:.2g}"))
    b.append("<h2>Nose diving at the start (first 1.5 s)</h2>")
    for key, label, sc in (("nose_down", "largest nose-down pitch (deg)", 1), ("front_clear", "lowest front clearance (cm)", 100), ("rear_off_s", "time with both rear wheels off (s)", 1)):
        b.append(heat(f"start_{key}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                      lambda m: None if (m["stability"].get("start") or {}).get(key) is None else sc * m["stability"]["start"][key]), label, "{:.2g}"))
    b.append("<h2>Contact point orientation (angle from straight down, deg)</h2>")
    for a, label in enumerate(("fore / aft", "sideways")):
        rows = []
        for t in [t for t in TER if t != "gravel"]:
            g = [m for m in cm if m["terrain"] == t]
            row = [t]
            for L in range(4):
                v = [m["stability"]["contact_angle"][L][a] for m in g if m["stability"]["contact_angle"][L][a]]
                row.append("-" if not v else f"{np.mean([x[0] for x in v]):.1f} ± {np.mean([x[1] for x in v]):.1f} ({min(x[2] for x in v):.0f} to {max(x[3] for x in v):.0f})")
            rows.append(row)
        b.append(f"<h3>{label}: mean ± spread (extremes)</h3>" + table(["terrain"] + list(common.LEGS), rows))
    b.append("<p class='note'>Gravel is left out here: the soil model holds the wheels with forces, so there is no contact point to measure. Maps are on the DriveLab pictures page.</p>")
    b.append("<h2>Offset of knee and wheel from the hip line</h2>")
    fig, axes = plt.subplots(2, 4, figsize=(15, 6.5))
    for L, leg in enumerate(common.LEGS):
        for r, part in enumerate(("knee", "wheel")):
            ax = axes[r, L]
            ax.scatter([m["cmd"][0] for m in cm], [m["stability"]["hip_offset_cm"][f"{part}_p95"][L] for m in cm], s=3, alpha=0.25)
            ax.set_title(f"{leg} {part}: 95th percentile |sideways| (cm)", fontsize=8)
            ax.set_xlabel(AX_VX, fontsize=7)
            ax.set_ylabel(f"95th pct |{part} sideways offset\nfrom the hip line| (cm), one dot per run", fontsize=7)
            ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "hip_offset.png", dpi=110)
    plt.close(fig)
    b.append(img("hip_offset.png"))
    b.append(table(["terrain"] + [f"{l} {p} mean cm" for l in common.LEGS for p in ("knee", "wheel")] + [f"{l} hip away from standing (rad)" for l in common.LEGS],
                   [[t] + [mean([m["stability"]["hip_offset_cm"][f"{p}_mean"][L] for m in cm if m["terrain"] == t]) for L in range(4) for p in ("knee", "wheel")]
                    + [mean([m["stability"]["hip_offset_cm"]["hip_dev_rad"][L] for m in cm if m["terrain"] == t]) for L in range(4)] for t in TER]))
    page("stability.html", "Stability", "".join(b), foot)


def erratic_page(ms, foot):
    plt = mpl()
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3") and "erratic" in m]
    vxs = sorted({m["cmd"][0] for m in cm})
    # runs without a stepping gait take the cutoff of the slowest stepping run on the same terrain
    ref = {}
    for m in sorted((m for m in cm if (m.get("gait") or {}).get("f0")), key=lambda m: math.hypot(*m["cmd"][:2])):
        if math.hypot(*m["cmd"][:2]) > 0.2:
            ref.setdefault(m["terrain"], max(m["gait"]["fc"]))
    filled = {}
    for m in cm:
        if m["erratic"] or "spec" not in m or m["terrain"] not in ref:
            continue
        z = np.load(RES / m["spec"])
        names, cum, tot = [str(x) for x in z["names"]], z["cum"], z["tot"]
        fc = ref[m["terrain"]]
        hi = np.array([np.interp(fc, an.FGRID, cum[:, i]) for i in range(len(names))])
        m["erratic"] = {g: dict(e_high=float(hi[ix].mean()), share=float(np.mean(hi[ix] / np.maximum(tot[ix], 1e-12))))
                        for g, ix in an.groups_of(names).items()}
        filled[m["id"]] = fc
    b = [f"<p class='note'>Cutoff rule: for each wheel a repeating curve is fitted to its path in the body frame over the last 3 s of the command, "
         f"turned into height against distance, and the cutoff is the highest frequency whose amplitude is still at least the largest peak divided by e². "
         f"Energy above it is reported. Where the wheel does not move forward over the ground the same fit is used against time. "
         f"{len(filled)} runs without a stepping gait use the cutoff of the slowest stepping run on the same terrain (marked in the table). "
         f"Signals at 50 Hz cannot show anything above 25 Hz, so where the cutoff is above 25 Hz their energy above it is zero.</p>"]
    b.append(heat("fc.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs,
                  lambda m: max(m["gait"]["fc"]) if (m.get("gait") or {}).get("fc") else None), "cutoff frequency (Hz), stepping runs", "{:.1f}", "viridis"))
    b.append(table(["terrain", "cutoff used for runs without a gait (Hz)"], [[t, ref.get(t)] for t in TER]))
    sections = (("Erraticness: what the policy asks for", (("tau_asked_leg", "intended leg torque", "N·m"), ("tau_asked_wheel", "intended wheel torque", "N·m"),
                 ("pos_target", "position targets", "rad"), ("wheel_target", "wheel speed targets", "rad/s"))),
                ("Vibration: what the physics did", (("q", "joint positions", "rad"), ("dq_leg", "leg joint speeds", "rad/s"), ("dq_wheel", "wheel speeds", "rad/s"),
                 ("tau_leg", "applied leg torque", "N·m"), ("tau_wheel", "applied wheel torque", "N·m"), ("gyro", "body turn rates", "rad/s"), ("accel", "body acceleration", "m/s²"))))
    for title, sigs in sections:
        b.append(f"<h2>{title}</h2>")
        for key, label, unit in sigs:
            for field, what, f_ in (("share", "share of energy above the cutoff (%)", "{:.1f}"), ("e_high", f"RMS above the cutoff ({unit})", "{:.2g}")):
                val = (lambda m, key=key, field=field: None if key not in m["erratic"] else
                       (100 * m["erratic"][key]["share"] if field == "share" else math.sqrt(max(m["erratic"][key]["e_high"], 0))))
                b.append(heat(f"er_{key}_{field}.png", TER, [f"{v:g}" for v in vxs],
                              grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs, val), f"{label}: {what}", f_))
    # example spectra with the cutoff marked
    b.append("<h2>Example spectra (flat, straight), cutoff marked</h2>")
    for v in (1, 3, 5, 8.5):
        m = next((m for m in cm if m["terrain"] == "flat" and m["cmd"] == [v, 0, 0] and "spec" in m), None)
        if not m:
            continue
        z = np.load(RES / m["spec"])
        names, cum = [str(x) for x in z["names"]], z["cum"]
        fc = max(m["gait"]["fc"]) if (m.get("gait") or {}).get("fc") else filled.get(m["id"])
        fig, axes = plt.subplots(1, 4, figsize=(16, 3.2))
        for ax, g in zip(axes, ("tau_asked_leg", "pos_target", "dq_leg", "gyro")):
            ix = an.groups_of(names).get(g, [])
            if not ix:
                continue
            c = cum[:, ix].mean(1)
            dens = -np.diff(c) / np.diff(an.FGRID)
            mid = 0.5 * (an.FGRID[1:] + an.FGRID[:-1])
            top = 25 if g == "pos_target" else 1000
            sel = (mid > 0.2) & (mid < top)
            ax.loglog(mid[sel], np.maximum(dens[sel], 1e-14))
            if fc:
                ax.axvline(fc, color="red", lw=1)
            ax.set_title(f"{g}, vx {v:g}" + (f", cutoff {fc:.1f} Hz" if fc else ""), fontsize=9)
            ax.set_xlabel("frequency (Hz)", fontsize=8)
            ax.set_ylabel(f"energy density ({ {'tau_asked_leg': 'N·m', 'pos_target': 'rad', 'dq_leg': 'rad/s', 'gyro': 'rad/s'}[g]})²/Hz, joint mean", fontsize=8)
            ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(FIG / f"spec_{v}.png", dpi=110)
        plt.close(fig)
        b.append(img(f"spec_{v}.png"))
    f = [m for m in ms if m["block"] == "F" and "windows" in m]
    b.append("<h2>Vibration build-up over 30 s random driving</h2><p class='note'>Energy above a fixed 20 Hz in each 2 s window (a choice made for this report; the commands change all the time, so there is no gait cutoff). "
             "Slope = growth of that energy per second. Dashed lines: with the training sensor noise.</p>")
    if f:
        fig, axes = plt.subplots(4, 5, figsize=(17, 10), squeeze=False)
        ts = ["flat", "grass", "gravel", "r15_h000", "r25_h000"]
        for r, k in enumerate(("q", "dq", "tau", "gyro")):
            for c, t in enumerate(ts):
                ax = axes[r, c]
                for m in f:
                    if m["terrain"] == t:
                        y = m["windows"]["windows"][k]
                        ax.plot(np.arange(len(y)) * 2 + 1, y, ls="--" if m["noise"] else "-", color=f"C{m['rep']}")
                ax.set_title(f"{t}: {k}", fontsize=9)
                ax.set_yscale("log")
                ax.set_xlabel("time from the start of random driving (s), 2 s windows", fontsize=7)
                ax.set_ylabel(f"energy above 20 Hz ({ {'q': 'rad', 'dq': 'rad/s', 'tau': 'N·m', 'gyro': 'rad/s'}[k]})²", fontsize=7)
                ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(FIG / "growth.png", dpi=100)
        plt.close(fig)
        b.append(img("growth.png"))
        b.append(table(["terrain", "seed", "noise", "tipped at"] + [f"slope {k}" for k in ("q", "dq", "tau", "gyro")],
                       [[m["terrain"], m["rep"], "yes" if m["noise"] else "no", m["fell"]] + [f"{m['windows']['slope_per_s'][k]:.2e}" if m["windows"]["slope_per_s"][k] is not None else "-" for k in ("q", "dq", "tau", "gyro")] for m in f]))
    b.append("<h2>Jerk</h2><p class='note'>Mean of the squared second derivative of each speed signal over the settled stretch, raw (2000 Hz physics) and low-pass filtered at 100 Hz.</p>")
    jn = [f"{l} {p}" for l in common.LEGS for p in ("hip", "thigh", "calf", "wheel")] + ["body vx", "body vy", "body vz", "roll rate", "pitch rate", "yaw rate"]
    for t in ("flat", "grass", "gravel", "r15_h000", "r25_h000"):
        g = [m for m in cm if m["terrain"] == t and m.get("jerk")]
        if not g:
            continue
        v_t = sorted({m["cmd"][0] for m in g})
        for key in ("raw", "lp100"):
            M = [[math.log10(max(mean([m["jerk"][key][i] for m in g if m["cmd"][0] == v]), 1e-9)) for v in v_t] for i in range(len(jn))]
            b.append(heat(f"jerk_{t}_{key}.png", jn, [f"{v:g}" for v in v_t], M, f"{t}: log10 jerk, {'raw' if key == 'raw' else 'filtered at 100 Hz'}", "{:.1f}", "magma_r", float(np.nanmax(M)),
                          cl="log10 of jerk = mean of (d²v/dt²)² over the settled stretch;\njoint speeds and turn rates in (rad/s³)², trunk speeds in (m/s³)²"))
    page("erratic_vibration.html", "Erraticness, vibration and noise build-up, jerk", "".join(b), foot)


def pictures(job):
    """DriveLab gait picture and contact map for one run (terrain x speed)."""
    m, key = job
    try:
        import contact
        import gait
        D = load_run(m)
        rec = D["rec"]
        i0, i1 = D["i_cmd"], len(rec["t"]) if m["block"] == "G" else D["stretch"][1]
        side = np.array(rec["side"][i0:i1], float)
        T = np.array(rec["t"][i0:i1], float)
        con = np.array(rec["contact"][i0:i1]) > 0.5
        if m["block"] == "G":
            groups = gait.speed_groups(np.array([v[0] for v in rec["v"][i0:i1]]))
        else:
            a = D["stretch"][0] - i0
            mask = np.arange(len(T)) >= a
            groups = [("settled (last 3 s of the command)", mask)]
        title = f"{m['terrain']}  {m['name']}"
        gait.render(FIG / f"gait_{key}.png", T, side, title, common.LABEL, groups)
        ang = np.array([[[np.nan if x is None else x for x in w] for w in row] for row in rec["angle"][i0:i1]], float)
        if m["terrain"] != "gravel":
            contact.render(FIG / f"contact_{key}.png", con, ang, groups, title, common.LABEL)
        return key, None
    except Exception:  # noqa: BLE001
        return key, traceback.format_exc()


def footfall(ms, name):
    plt = mpl()
    ts = [m for m in ms if (m.get("gait") or {}).get("footfall")]
    if not ts:
        return ""
    cols = 4
    rows = math.ceil(len(ts) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(14, 1.5 * rows), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, m in zip(axes.ravel(), ts):
        ax.axis("on")
        ax.imshow(m["gait"]["footfall"], aspect="auto", cmap="Greys", vmin=0, vmax=1, extent=(0, 1, 3.5, -0.5))
        ax.set_yticks(range(4), common.LEGS, fontsize=7)
        ax.set_title(f"vx {m['cmd'][0]:g}: {m['gait']['name']}, {m['gait']['f0']:.1f} Hz", fontsize=8)
        ax.set_xlabel("phase of one gait cycle (0 to 1)", fontsize=6)
        ax.set_ylabel("leg (black = on ground)", fontsize=6)
        ax.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=100)
    plt.close(fig)
    return img(name)


def gait_pages(ms, clips, foot, pool):
    straight = {}
    for m in ms:
        if m["block"] in ("A1", "A2", "A3") and m["cmd"][1] == 0 and m["cmd"][2] == 0 and m["rep"] == 0 and "gait" in m:
            straight[(m["terrain"], m["cmd"][0])] = m
    turning = {}
    for m in ms:
        if m["block"] == "A1" and m["rep"] == 0 and "gait" in m and m["cmd"][0] in (0, 3, 5, 8.5):
            c = m["cmd"]
            if (abs(c[1]) == 0.5 and c[2] == 0) or (abs(c[2]) == 1 and c[1] == 0):
                turning[(c[0], c[1], c[2])] = m
    jobs = [(m, f"{t}_{v:g}") for (t, v), m in straight.items()] + [(m, f"turn_{k[0]:g}_{k[1]:g}_{k[2]:g}") for k, m in turning.items()]
    dash = [m for m in ms if m["block"] == "G"]
    jobs += [(m, f"dash_{m['terrain']}") for m in dash]
    errs = [e for _, e in pool.map(pictures, jobs, chunksize=1) if e]
    if errs:
        (REP / "picture_errors.txt").write_text("\n".join(errs))

    def thumb(kind, key):
        f = f"fig/{kind}_{key}.png"
        return f'<a href="{f}"><img class="thumb" src="{f}" loading="lazy"></a>' if (REP / f).exists() else "-"
    vxs = sorted({v for _, v in straight})
    b = ["<p class='note'>Name rule (from the wheels' up-down phase over the last 3 s): up-down spread under 0.6 cm = rolling; cycle length varying over 30% = irregular; "
         "all wheels off over 25% with all in step = hop; left and right in step with front and rear apart = bound / gallop; left and right half a cycle apart with diagonals in step = trot; "
         "left and right apart with front and rear in step = pace; otherwise mixed.</p><h2>Overview: terrain × speed (click to enlarge)</h2>"]
    b.append(table(["terrain"] + [f"vx {v:g}" for v in vxs], [[t] + [(thumb("gait", f"{t}_{v:g}") + f"<br><small>{esc(straight[(t, v)]['gait']['name'])}</small>") if (t, v) in straight else "-" for v in vxs] for t in TER]))
    b.append("<h2>Turning and sideways on flat</h2><div class='grid'>" + "".join(
        f"<div>{thumb('gait', f'turn_{k[0]:g}_{k[1]:g}_{k[2]:g}')}<br><small>vx {k[0]:g} vy {k[1]:g} wz {k[2]:g}: {esc(m['gait']['name'])}</small></div>" for k, m in sorted(turning.items())) + "</div>")
    b.append("<h2>Footfall over one cycle (flat, straight)</h2>" + footfall([straight[k] for k in sorted(straight) if k[0] == "flat"], "footfall_flat.png"))
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3") and "gait" in m]
    names = sorted({m["gait"]["name"] for m in cm})
    b.append("<h2>Gait names: share of runs</h2>" + table(["terrain", "runs"] + names, [[t, sum(m["terrain"] == t for m in cm)] + [f"{100 * mean([float(m['gait']['name'] == n) for m in cm if m['terrain'] == t]):.0f}%" for n in names] for t in TER if any(m["terrain"] == t for m in cm)]))
    rows = []
    for (t, v), m in sorted(straight.items(), key=lambda kv: (TER.index(kv[0][0]), kv[0][1])):
        g = m["gait"]
        rows.append([t, v, g["name"], g.get("f0"), " / ".join(f"{100 * c:.0f}" for c in g["contact"]), 100 * g["all_off"], 100 * g["all_on"],
                     g.get("lr_front"), g.get("lr_rear"), g.get("front_rear"), g.get("cycle_cv"), g.get("balance_lr"), link(clips.get(m["id"]))])
    b.append("<h2>Numbers (straight runs)</h2><div class='scroll'>" + table(["terrain", "vx", "gait", "Hz", "contact % FL/FR/RL/RR", "all off %", "all on %", "L-R front (cycle)", "L-R rear", "front-rear", "cycle variation", "left - right contact", "clip"], rows) + "</div>")
    page("gait.html", "Gait quality and pictures", "".join(b), foot)

    # DriveLab-style pictures
    b = ["<h2>100 m dash: gait picture, contact map, video</h2>"]
    for m in sorted(dash, key=lambda m: TER.index(m["terrain"])):
        t = m["terrain"]
        c = clips.get(m["id"])
        vid = f'<video src="../{c["video"]}" controls preload="none" width="430"></video>' if c else ""
        b.append(f"<h3>{t}: {'100 m in ' + str(m['dash']['t100']) + ' s' if m['dash']['t100'] else 'did not reach 100 m (' + str(m['dash']['dist']) + ' m)'}</h3><div class='grid'>{vid}{thumb('gait', 'dash_' + t)}{thumb('contact', 'dash_' + t)}</div>")
    b.append("<h2>Contact maps: terrain × speed</h2>" + table(["terrain"] + [f"vx {v:g}" for v in vxs], [[t] + [thumb("contact", f"{t}_{v:g}") for v in vxs] for t in TER if t != "gravel"]))
    b.append(torque_figures(ms))
    b.append("<h2>Event pictures: behind, side, front (touching parts in red)</h2><div class='grid'>")
    for c in sorted(clips.values(), key=lambda c: c["id"]):
        if c["shots"] and c["event"]:
            b.append(f"<div class='card'><b>run {c['id']}: {esc(c['event']['label'])}</b> {esc(c['terrain'])}, {esc(c['name'])}<br>" + "".join(
                f'<a href="../{s}"><img src="../{s}" style="width:32%" loading="lazy"></a>' for s in c["shots"]) + "</div>")
    page("drivelab.html", "DriveLab pictures", "".join(b) + "</div>", foot)


def torque_figures(ms):
    """Torque against speed for the three leg motor types and the wheel, from a spread of runs."""
    plt = mpl()
    import motor
    pick = [m for m in ms if m["block"] in ("A1", "A2", "A3", "E") and (m["id"] % 4 == 0)][:900]
    data = {k: [] for k in ("hip", "thigh", "calf", "wheel")}
    at_max = defaultdict(list)
    for m in pick:
        D = load_run(m)
        jn = D["joints"]
        dq, tau = np.array(D["rec"]["dq"], float), np.array(D["rec"]["tau"], float)
        for k in data:
            ix = [i for i, n in enumerate(jn) if k in n]
            data[k].append(np.stack([dq[:, ix].ravel(), tau[:, ix].ravel()], 1)[::3])
        eff = np.array([77.4 if "calf" in n else (14.0 if "wheel" in n else 38.7) for n in jn])
        full = np.abs(tau) >= 0.97 * eff
        if "wheel" not in jn[0]:
            at_max[(m["terrain"], m["cmd"][0])].append(full.mean(0))
    fig, axes = plt.subplots(1, 4, figsize=(17, 4.2))
    for ax, (k, v) in zip(axes, data.items()):
        if not v:
            continue
        x = np.concatenate(v)
        hb = ax.hexbin(x[:, 0], x[:, 1], gridsize=70, bins="log", cmap="viridis", mincnt=1)
        cb = fig.colorbar(hb, ax=ax, fraction=0.04)
        cb.ax._is_cbar = True
        cb.set_label("number of 50 Hz samples in the hexagon (log colour scale)", fontsize=7)
        if k != "wheel":
            red = 2.0 if k == "calf" else 1.0
            w = np.linspace(-25 / red, 25 / red, 400)
            lo, hi = motor.bench_limits(w, np.full_like(w, red))
            ax.plot(w, hi, "r", lw=1)
            ax.plot(w, lo, "r", lw=1)
        ax.set_title(f"{k}: applied torque against speed", fontsize=9)
        ax.set_xlabel("joint speed (rad/s)", fontsize=8)
        ax.set_ylabel("applied torque (N·m)", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "torque_speed.png", dpi=110)
    plt.close(fig)
    joints = [f"{l} {p}" for l in common.LEGS for p in ("hip", "thigh", "calf", "wheel")]
    vx = sorted({k[1] for k in at_max})
    M = [[100 * mean([a[j] for (t, v), arr in at_max.items() if v == s for a in arr]) for s in vx] for j in range(16)]
    return ("<h2>Torque-speed, all joints (red: bench limit for the legs)</h2>" + img("torque_speed.png") +
            (("<h2>Time at maximum torque (% of the time, 50 Hz samples)</h2>" + heat("at_max.png", joints, [f"{v:g}" for v in vx], M, "joint × commanded vx", "{:.0f}", cl="% of 50 Hz samples with |torque| at 97 % of the joint's peak torque or more")) if vx else ""))


def path_page(ms, foot):
    plt = mpl()
    cm = [m for m in ms if m["block"] in ("A1", "A2", "A3") and "path" in m["stability"]]
    b = []
    for t in ("flat", "grass", "gravel", "r15_h000", "r15_h090", "r25_h000", "r25_h090"):
        g = [m for m in cm if m["terrain"] == t and m["rep"] == 0 and m["cmd"][1] == 0]
        vs = sorted({m["cmd"][0] for m in g if m["cmd"][0] != 0})[:12]
        if not vs:
            continue
        cols = 4
        rows = math.ceil(len(vs) / cols)
        fig, axes = plt.subplots(rows, cols, figsize=(14, 3.1 * rows), squeeze=False)
        for ax in axes.ravel():
            ax.axis("off")
        for ax, v in zip(axes.ravel(), vs):
            ax.axis("on")
            for m in (m for m in g if m["cmd"][0] == v):
                tr = np.array(m["stability"]["path"]["trace"], float)
                wz = m["cmd"][2]
                line = ax.plot(tr[:, 1], tr[:, 0], label=f"wz {wz:g}")[0]
                tt = np.linspace(0, 6.0, 200)
                ix = v * tt if wz == 0 else v / wz * np.sin(wz * tt)
                iy = 0 * tt if wz == 0 else v / wz * (1 - np.cos(wz * tt))
                ax.plot(iy, ix, ls="--", lw=0.8, color=line.get_color())
            ax.set_title(f"vx {v:g}", fontsize=9)
            ax.set_xlabel("sideways y (m), left positive; axis reversed so left is drawn left", fontsize=7)
            ax.set_ylabel("forward x (m) from the command start", fontsize=7)
            ax.set_aspect("equal", adjustable="datalim")
            ax.invert_xaxis()
            ax.grid(alpha=0.3)
            ax.legend(fontsize=6)
        fig.suptitle(f"{t}: actual (solid) and intended (dashed) path from the start of the command, seen from above, metres", fontsize=10)
        fig.tight_layout()
        fig.savefig(FIG / f"path_{t}.png", dpi=100)
        plt.close(fig)
        b.append(img(f"path_{t}.png"))
    vxs = sorted({m["cmd"][0] for m in cm})
    for key, label, f_ in (("r_ratio", "actual radius / intended radius (turning)", "{:.2f}"), ("dir_err_deg", "mean |direction of travel error| (deg)", "{:.1f}"),
                           ("drift_m", "mean |sideways drift| over 3 s when going straight or sideways (m)", "{:.2f}"), ("curvature", "mean |curvature| when no turn is commanded (1/m)", "{:.3f}")):
        val = lambda m, key=key: (None if m["stability"]["path"].get(key) is None else (m["stability"]["path"][key] if key == "r_ratio" else abs(m["stability"]["path"][key])))
        b.append(heat(f"p_{key}.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs, val), label, f_,
                      vmax=3 if key == "r_ratio" else None))
    flat = [m for m in cm if m["terrain"] == "flat" and m["rep"] == 0 and m["cmd"][1] == 0 and m["cmd"][2] != 0]
    b.append("<h2>Radius, flat</h2><div class='scroll'>" + table(["vx", "wz", "intended m", "actual m", "ratio"], [[m["cmd"][0], m["cmd"][2], m["stability"]["path"].get("r_intended"), m["stability"]["path"].get("r_actual"), m["stability"]["path"].get("r_ratio")] for m in sorted(flat, key=lambda m: m["cmd"])]) + "</div>")
    b.append("<h2>Cost of transport (added item)</h2><p class='note'>Positive motor work (sum over joints of max(torque × speed, 0)) divided by robot weight (with payload) × distance, over the settled 3 s. "
             "The challenge statement gives E/(m·g·d); counting only positive work, with no energy returned, is an assumption of this report.</p>")
    b.append(heat("cot.png", TER, [f"{v:g}" for v in vxs], grid_of(cm, lambda m: m["terrain"], lambda m: m["cmd"][0], TER, vxs, lambda m: m["stability"].get("cot")), "cost of transport", "{:.2f}",
                  cl="cost of transport, dimensionless: positive motor work / (weight × distance)"))
    page("path.html", "Path radius, direction and cost of transport", "".join(b), foot)


def clips_page(clips, foot):
    items = sorted(clips.values(), key=lambda c: (c["reason"], c["id"]))

    def opts(key):
        return "<select data-k='%s'><option value=''>all %s</option>%s</select> " % (key, key, "".join(
            f"<option>{esc(v)}</option>" for v in sorted({c[key] for c in items})))
    body = [f"<p>{len(items)} clips. {opts('reason')}{opts('terrain')}{opts('block')}<span id='n'></span></p><div class='grid'>"]
    for c in items:
        body.append(f"<div class='card' data-reason='{esc(c['reason'])}' data-terrain='{esc(c['terrain'])}' data-block='{esc(c['block'])}'>"
                    f"<video src='../{c['video']}' controls preload='none' poster='../{c['shots'][1]}'></video>" if c["shots"] else
                    f"<div class='card' data-reason='{esc(c['reason'])}' data-terrain='{esc(c['terrain'])}' data-block='{esc(c['block'])}'><video src='../{c['video']}' controls preload='metadata'></video>")
        body.append(f"<br><b>{esc(c['reason'])}</b> · run {c['id']} · {esc(c['terrain'])} · {esc(c['name'])} · {esc(c['payload'])} · {c['latency']:g} ms</div>")
    body.append("</div><script>const S=[...document.querySelectorAll('select')];function f(){let n=0;document.querySelectorAll('.card').forEach(c=>{"
                "const ok=S.every(s=>!s.value||c.dataset[s.dataset.k]===s.value);c.style.display=ok?'':'none';n+=ok});"
                "document.getElementById('n').textContent=n+' shown'}S.forEach(s=>s.onchange=f);f()</script>")
    page("clips.html", "Video clips", "".join(body), foot)


if __name__ == "__main__":
    workers = int(sys.argv[1])
    FIG.mkdir(parents=True, exist_ok=True)
    common.load_drivelab()
    ms = load_metrics()
    clips = clip_index()
    allc = cases.make()
    sel = common.selected_ids()
    if sel is not None:
        allc = [c for c in allc if c["id"] in sel]
    ran = {m["block"] for m in ms}                       # a report lists only the blocks this policy was run on
    allc = [c for c in allc if c["block"] in ran]
    planned = Counter(c["block"] for c in allc)
    sha = hashlib.sha256(common.POLICY.read_bytes()).hexdigest()
    errors = len({f.name.split(".")[0] for f in (RES / "errors").glob("[0-9]*.txt")} - {f.name for f in (RES / "done").iterdir()})
    foot = (f"Policy: {common.LABEL}, commit {common.COMMIT}, final.pt sha256 {sha}. Protocol {common.PROTOCOL}. {len(ms)} of {len(allc)} planned runs finished; "
            f"{errors} cases failed with a script error and have no result. Simulation only (MuJoCo with DriveLab's stepping of the organisers' evaluator loop, "
            "policy at 50 Hz; 21 Nov bench torque limit on the leg joints, braking side = driving curve mirrored (team rule 4 Dec; before: flat); wheels on the simulator law). True gravity and no sensor noise unless a block says so. "
            "Thresholds: low body 0.30 m, tip 70 deg, roll and pitch 17 deg relative to the ground. 25 deg ramps may be steeper than the motors can climb. "
            "Not covered: the real robot, the organisers' own motor law, rough terrain beyond gravel, retraining. "
            "Additions to the protocol: block El (brakes after a 14 s run-up); block H feeds the policy a gravity estimate from a simple Mahony-type filter written for this test "
            "(kp 0.5), not the back-tester's own; the 30 s runs are done with and without sensor noise. The 3 s 'settled stretch' is the end of a 6 s hold, in which the top commands are still accelerating. "
            "On gravel, a wheel counts as touching when it is below the sand surface. Test-side fixes, DriveLab files unchanged: TorchScript optimiser off "
            "and joint stiffness and damping passed in this MuJoCo's format so that the water, loose-box and sandbag payloads load.")
    (REP / "run_settings.json").write_text(json.dumps(dict(sha256=sha, protocol=common.PROTOCOL, thresholds=common.LIM, planned=planned, done=len(ms))))
    (RES / "index.json").write_text(json.dumps([{k: m.get(k) for k in ("id", "block", "terrain", "name", "cmd", "payload", "latency", "sensor_delay", "noise", "rep", "fell", "data")}
                                                | {"events": sorted({e["id"] for e in m["events"]})} for m in ms]))
    (RES / "metrics_all.json").write_text(json.dumps(ms, separators=(",", ":")))
    failed = []
    with Pool(workers) as pool:
        for name, fn in (("events", lambda: events_pages(ms, clips, foot, planned)), ("gait", lambda: gait_pages(ms, clips, foot, pool)),
                         ("stability", lambda: stability_page(ms, foot)), ("path", lambda: path_page(ms, foot)),
                         ("erratic", lambda: erratic_page(ms, foot)), ("clips", lambda: clips_page(clips, foot))):
            try:
                fn()
                print("page", name, "done", flush=True)
            except Exception:  # noqa: BLE001
                failed.append(name)
                print("page", name, "FAILED\n" + traceback.format_exc(), flush=True)
    print(f"report finished: {len(ms)} runs, {len(clips)} clips, failed pages: {failed or 'none'}", flush=True)
