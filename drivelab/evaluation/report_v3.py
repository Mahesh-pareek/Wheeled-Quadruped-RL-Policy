"""Section 14b of the full report: protocol v3 terrain features (holes, runways, step waves, features on ramps) and the
terrain-change analysis. Only written when the results contain v3 runs (blocks I to M), so earlier reports are unchanged.

Terrain changes (block J): each world changes surface at 20 m and again at 60 m along the path. For every boundary the robot
crosses, "before" is its steady state 3 s to 0.5 s before the boundary and "after" is the last 3 s on the new surface
(before the next boundary or the brake). The settling time is the first time after the boundary from which, for 1 s, the
forward speed stays within max(5 %, 0.1 m/s) of the "after" mean and the roll and pitch rate RMS stays within 1.5 times the
"after" value. Between the boundary and that moment ("the transition") the report gives the speed dip, the largest change of
pitch and roll from their "before" means, the sideways drift and the heading change."""
import gzip
import json
import math
from collections import defaultdict

import numpy as np

import fig_gaitshape as gs
import terrains_v3 as T3

V3 = ("I", "J", "K", "L", "M")
DT = 0.02


def _arr(rec, k, i0=0, i1=None):
    return np.array(rec[k][i0:i1], float)


def transition_rows(m, res):
    """one dict per boundary the run crossed"""
    D = json.load(gzip.open(res / m["data"], "rt"))
    rec = D["rec"]
    t = _arr(rec, "t")
    pos = _arr(rec, "pos")
    v = _arr(rec, "v")[:, 0]
    roll, pitch, yaw = _arr(rec, "roll"), _arr(rec, "pitch"), _arr(rec, "yaw")
    rates = _arr(rec, "rates")
    con = _arr(rec, "contact")
    i_end = D.get("i_brake") or len(t)
    fell = m["fell"]
    bounds = T3.transitions_of(m["terrain"])
    xs = pos[:, 0] - pos[D["i_cmd"], 0]
    out = []
    for k, (xb, sa, sb) in enumerate(bounds):
        hit = np.flatnonzero(xs[:i_end] >= xb)
        if not hit.size:
            continue
        ib = int(hit[0])
        nxt = np.flatnonzero(xs[:i_end] >= bounds[k + 1][0]) if k + 1 < len(bounds) else np.array([], int)
        ie = int(nxt[0]) if nxt.size else i_end
        if fell is not None:
            ie = min(ie, int(fell / DT))
        b0, b1 = max(ib - int(3 / DT), 0), max(ib - int(0.5 / DT), 1)
        a0, a1 = max(ie - int(3 / DT), ib), ie
        row = dict(run=m["id"], world=m["terrain"], vx=m["cmd"][0], boundary=f"{sa} → {sb} at {xb:g} m", x=xb,
                   v_before=float(v[b0:b1].mean()), tipped=fell is not None and fell <= t[ie - 1] + 1e-9)
        settled_after = (a1 - a0) >= int(2.5 / DT) and (a0 - ib) >= int(1 / DT)
        if settled_after:
            va = float(v[a0:a1].mean())
            rr = np.sqrt((rates[a0:a1, :2] ** 2).mean(0))
            tol = max(0.05 * abs(va), 0.1)
            win = int(1 / DT)
            settle = None
            for i in range(ib, a0):
                seg = slice(i, i + win)
                if np.all(np.abs(v[seg] - va) <= tol) and np.all(np.sqrt((rates[seg, :2] ** 2).mean(0)) <= 1.5 * rr + 1e-3):
                    settle = i
                    break
            iS = settle if settle is not None else a0
            row.update(v_after=va, settled=settle is not None, settle_s=(iS - ib) * DT, settle_m=float(xs[iS] - xs[ib]),
                       dip=float(min(v[ib:iS + 1].min(), va) - min(row["v_before"], va)),
                       d_pitch=float(np.abs(pitch[ib:iS + 1] - pitch[b0:b1].mean()).max()),
                       d_roll=float(np.abs(roll[ib:iS + 1] - roll[b0:b1].mean()).max()),
                       drift=float(pos[iS, 1] - pos[ib, 1]), d_heading=math.degrees(float(yaw[iS] - yaw[ib])),
                       contact_before=con[b0:b1].mean(0).tolist(), contact_after=con[a0:a1].mean(0).tolist(),
                       i=(b0, b1, ib, iS, a0, a1))
        else:
            row.update(v_after=None, settled=False, note="not enough time on the new surface in this run")
        out.append(row)
    return out, rec, xs


def section(D, ms, res, save, mpl, table, heat, esc, fmt=lambda x, f="{:.2f}": "-" if x is None else f.format(x)):
    g = [m for m in ms if m["block"] in V3]
    if not g:
        return
    plt = mpl()
    D.h1("terrain3", "14b. Terrain features and terrain changes (protocol v3)")
    D.what("Protocol v3 adds, after every v2 case: potholes and bumps up to 10 cm with varied size, depth and density (block I), "
           "terrain changes within one world (J), concave and convex runways 2.4 m wide with only straight commands and brakes (K), "
           "continuous step up / step down as square waves of several heights, periods and duty cycles, also with random variation (L), "
           "and holes, bumps and steps on 15° and 25° ramps (M). Body height for the low-body event is measured down to the local "
           "ground under the robot. Worlds are generated from code with fixed seeds (terrains_v3.py), so every policy meets the same ground.")
    # ---- per world
    D.h2("t3-worlds", "14b.1 Every v3 world")
    rows = []
    for w in [w for w in T3.SPECS if any(m["terrain"] == w for m in g)]:
        s = [m for m in g if m["terrain"] == w]
        has = lambda m, e: any(x["id"] == e for x in m["events"])  # noqa: E731
        reach = [m["stability"]["reach"]["achieved"][0] for m in s if (m["stability"].get("reach") and m["cmd"][0] == 3 and m["cmd"][2] == 0)]
        rows.append([w, s[0]["block"], esc(T3.SPECS[w]["desc"]), len(s), sum(m["fell"] is not None for m in s), sum(has(m, "E1") for m in s),
                     sum(has(m, "E3") for m in s), sum(has(m, "E4") for m in s), sum(has(m, "E5") for m in s),
                     fmt(float(np.mean(reach)) if reach else None)])
    D.add("<div class='scroll'>" + table(["world", "block", "what", "runs", "tipped", "low body", "self-collision", "roll > 17°", "pitch > 17°",
                                          "speed reached at a 3 m/s command (m/s)"], rows) + "</div>")
    for blk, title in (("I", "holes and bumps"), ("K", "runways"), ("L", "step waves"), ("M", "features on ramps")):
        s = [m for m in g if m["block"] == blk and m["cmd"][2] == 0 and m["after"][0] == 0]
        ws = [w for w in T3.SPECS if any(m["terrain"] == w for m in s)]
        vxs = sorted({m["cmd"][0] for m in s})
        if not ws:
            continue
        M = [[np.mean([float(any(e["severity"] == "fall" for e in m["events"])) * 100 for m in s if m["terrain"] == w and m["cmd"][0] == v] or [np.nan])
              for v in vxs] for w in ws]
        D.add(heat(f"t3_{blk}_fall.png", ws, [f"{v:g}" for v in vxs], M, f"{title}: % of runs with a fall event", "{:.0f}", vmax=100,
                   yl="world (see the table above)", cl="% of runs with a fall event (low body or tipped over)"))
    # ---- terrain changes
    J = [m for m in g if m["block"] == "J"]
    if not J:
        return
    D.h2("t3-trans", "14b.2 What happens at a change of terrain")
    D.what("For every boundary the robot crosses: its steady state before (3 s to 0.5 s before the boundary), its steady state on the new "
           "surface (the last 3 s there), and the transition in between. Settled = for 1 s the forward speed stays within max(5 %, 0.1 m/s) of "
           "the new steady speed and the roll and pitch rate RMS within 1.5 times the new steady value.")
    allrows, traces = [], defaultdict(list)
    for m in sorted(J, key=lambda m: (m["terrain"], m["cmd"][0])):
        rs, rec, xs = transition_rows(m, res)
        for r in rs:
            allrows.append(r)
            if r.get("i"):
                b0, b1, ib, iS, a0, a1 = r["i"]
                j0, j1 = max(ib - int(4 / DT), 0), a1
                traces[(m["terrain"], r["x"])].append((m["cmd"][0], xs[j0:j1] - r["x"], np.array(rec["v"][j0:j1], float)[:, 0],
                                                      np.array(rec["pitch"][j0:j1], float), np.array(rec["roll"][j0:j1], float),
                                                      np.array(rec["pos"][j0:j1], float)[:, 1] - rec["pos"][ib][1], float(xs[iS] - r["x"])))
    D.add("<div class='scroll'>" + table(
        ["world", "boundary", "command vx", "speed before", "speed after", "settled", "settling time (s)", "settling distance (m)", "speed dip (m/s)",
         "largest pitch change (°)", "largest roll change (°)", "sideways drift (m)", "heading change (°)", "wheels on ground before / after (%)"],
        [[r["world"], r["boundary"], r["vx"], fmt(r["v_before"]), fmt(r.get("v_after")), "yes" if r.get("settled") else ("tipped" if r["tipped"] else "no"),
          fmt(r.get("settle_s"), "{:.1f}"), fmt(r.get("settle_m"), "{:.1f}"), fmt(r.get("dip")), fmt(r.get("d_pitch"), "{:.1f}"), fmt(r.get("d_roll"), "{:.1f}"),
          fmt(r.get("drift")), fmt(r.get("d_heading"), "{:.1f}"),
          ("-" if not r.get("contact_before") else f"{100 * np.mean(r['contact_before']):.0f} / {100 * np.mean(r['contact_after']):.0f}")]
         for r in allrows]) + "</div>")
    cmap = plt.get_cmap("viridis")
    for (w, xb), tr in sorted(traces.items()):
        fig, axes = plt.subplots(1, 4, figsize=(18, 3.6))
        for k, (vx, dx, v, p, rl, y, xs_settle) in enumerate(sorted(tr, key=lambda q: q[0])):
            c = cmap(0.85 * k / max(len(tr) - 1, 1))
            for a, val in zip(axes, (v, p, rl, y)):
                a.plot(dx, val, c=c, lw=1, label=f"vx {vx:g}")
            for a in axes:
                a.axvline(xs_settle, c=c, ls=":", lw=1)
        bound = next(b for b in T3.transitions_of(w) if b[0] == xb)
        for a, lab in zip(axes, ("forward speed (m/s)", "pitch (°, nose-down negative)", "roll (°, left side up positive)", "sideways position from the boundary (m)")):
            a.axvline(0, c="black", lw=1.2)
            a.set_xlabel("distance from the boundary along the path (m)", fontsize=8)
            a.set_ylabel(lab, fontsize=8)
            a.grid(alpha=0.3)
        axes[0].legend(fontsize=7, title="command (m/s)")
        fig.suptitle(f"{w}: {bound[1]} → {bound[2]} at {xb:g} m (solid black line = boundary, dotted = settled, one colour per command)", fontsize=10)
        fig.tight_layout()
        D.add(save(fig, f"t3_tr_{w}_{int(xb)}.png"))
    # wheel loop before and after, ground frame, 3 m/s
    for w in sorted({m["terrain"] for m in J}):
        m = next((m for m in J if m["terrain"] == w and m["cmd"][0] == 3), None)
        rs = [r for r in (transition_rows(m, res)[0] if m else []) if r.get("i")]
        if not rs:
            continue
        D_ = json.load(gzip.open(res / m["data"], "rt"))
        rec = D_["rec"]
        fig, axes = plt.subplots(len(rs), 4, figsize=(16, 3.4 * len(rs)), squeeze=False)
        for row, r in enumerate(rs):
            b0, b1, ib, iS, a0, a1 = r["i"]
            for sl, col, lab in ((slice(b0, b1), "#1f77b4", "before"), (slice(ib, iS), "#d62728", "transition"), (slice(a0, a1), "#2ca02c", "after")):
                if sl.stop - sl.start < 5:
                    continue
                G = gs.to_ground(rec, sl.start, sl.stop)
                for L in range(4):
                    axes[row, L].plot(G[:, L, 1, 0], G[:, L, 1, 2], ".", ms=2, c=col, label=lab)
            for L in range(4):
                a = axes[row, L]
                a.axhline(0, c="#7f4f24", lw=1.2)
                a.set_title(f"{gs.LEGS[L]} wheel, {r['boundary']}", fontsize=8)
                a.set_xlabel(gs.FRAMES["ground"]["x"], fontsize=7)
                a.set_ylabel(gs.FRAMES["ground"]["z"], fontsize=7)
                a.set_aspect("equal", adjustable="datalim")
                a.grid(alpha=0.2)
            axes[row, 0].legend(fontsize=7, markerscale=4)
        fig.suptitle(f"{w}, command 3 m/s: wheel centre paths in the ground frame (hip held only in x, ground = 0), before, during and after each change", fontsize=10)
        fig.tight_layout()
        D.add(save(fig, f"t3_loop_{w}.png"))


def _regime_group(m):
    n, t = m["name"], m["terrain"]
    if "push" in n:
        return f"push {m['push']['force']} N ({t})"
    if m["payload"] != "P0":
        return f"payload {m['payload']} ({t})"
    if "delay" in n:
        return f"{'sensor' if 'sensor' in n else 'motor'} delay {int(m['sensor_delay'] or m['latency'])} ms ({t})"
    if "brake" in n:
        return f"brake to {int(m['after'][0])} ({t})"
    if t.startswith("obj_"):
        return f"loose objects, {t[4:]}"
    if t.startswith("fast_"):
        return t[5:].replace("pot_", "holes/bumps ").replace("sq_", "steps ")
    kind = "straight" if m["cmd"][1] == 0 and m["cmd"][2] == 0 else ("turn" if m["cmd"][2] else "sideways")
    return f"{t}, {kind}"


def regime_section(D, ms, save, mpl, table, heat, esc):
    g = [m for m in ms if m["block"] == "R"]
    if not g:
        return
    D.h1("regime", "14c. The 4-7 m/s regime (protocol v5)")
    D.what("Every command from 4 to 7 m/s in 0.5 m/s steps, held 12 s so the robot is really at speed (brakes after a 14 s run-up): "
           "straight, turns (±0.5, ±1 rad/s) and sideways (±0.5 m/s) on flat, grass and gravel; 8 payloads; pushes of 150, 250 and 300 N "
           "while cruising; motor delay 10 and 20 ms and sensor delay 10 ms; brakes to 0 and to -1; holes, bumps and step waves up to "
           "10 cm; and loose balls, blocks and logs up to 10 cm high that move when hit. Each cell is the share of runs in that condition "
           "at that commanded speed.")
    vxs = sorted({m["cmd"][0] for m in g})
    groups = sorted({_regime_group(m) for m in g})
    def grid(f):
        return [[(np.mean([f(m) for m in g if _regime_group(m) == k and m["cmd"][0] == v]) * 100) if any(_regime_group(m) == k and m["cmd"][0] == v for m in g) else np.nan
                 for v in vxs] for k in groups]
    fall = lambda m: float(any(e["severity"] == "fall" for e in m["events"]))  # noqa: E731
    D.add(heat("r5_fall.png", groups, [f"{v:g}" for v in vxs], grid(fall), "4-7 m/s: % of runs with a fall event", "{:.0f}", vmax=100,
               yl="condition (terrain in brackets)", cl="% of runs with a fall event (body below 0.30 m or tipped over)"))
    D.add(heat("r5_tip.png", groups, [f"{v:g}" for v in vxs], grid(lambda m: float(m["fell"] is not None)), "4-7 m/s: % of runs that tipped over", "{:.0f}",
               vmax=100, yl="condition (terrain in brackets)", cl="% of runs that tipped over (70° or more)"))
    D.add(heat("r5_tilt.png", groups, [f"{v:g}" for v in vxs], grid(lambda m: float(any(e["id"] in ("E4", "E5") for e in m["events"]))),
               "4-7 m/s: % of runs with roll or pitch beyond 17°", "{:.0f}", vmax=100, yl="condition (terrain in brackets)",
               cl="% of runs with roll or pitch beyond 17° (relative to the ground)"))
    sg = [m for m in g if _regime_group(m).endswith("straight")]
    terr = sorted({m["terrain"] for m in sg})
    M = [[np.mean([m["stability"]["reach"]["achieved"][0] for m in sg if m["terrain"] == t and m["cmd"][0] == v and m["stability"].get("reach")] or [np.nan])
          for v in vxs] for t in terr]
    D.add(heat("r5_speed.png", terr, [f"{v:g}" for v in vxs], M, "4-7 m/s, straight: forward speed reached (m/s), mean of the last 3 s of 12 s",
               "{:.2f}", "viridis", cl="forward speed reached (m/s)"))
    rows = []
    for k in groups:
        s = [m for m in g if _regime_group(m) == k]
        rows.append([esc(k), len(s), sum(m["fell"] is not None for m in s), int(sum(fall(m) for m in s)),
                     sum(any(e["id"] == "E3" for e in m["events"]) for m in s), sum(any(e["id"] in ("E4", "E5") for e in m["events"]) for m in s)])
    D.add(table(["condition", "runs", "tipped", "any fall event", "self-collision", "roll or pitch > 17°"], rows))
