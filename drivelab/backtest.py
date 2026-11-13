#!/usr/bin/env python3
"""DriveLab backtester: scripted, headless runs of a deploy policy with a measured report.

Same physics and policy loop as the live DriveLab (Sim from drivelab.py: the organisers'
build_context and per-step loop), driven by a fixed command script instead of a stick.

    # from the repo root, dhav env
    python drivelab/backtest.py sprint                         # 100 m dash on w19_football_field
    python drivelab/backtest.py sprint --vx 0.3                # controlled run at a set speed
    python drivelab/backtest.py sprint --world flat --payload 10
    python drivelab/backtest.py push --push-n 250 400 600      # lateral push mid-sprint, one run per force
    python drivelab/backtest.py sprint --world flat --profile realistic   # latency + IMU filter + gyro bias
    python drivelab/backtest.py sprint --world flat --overspeed coast     # one realism option on its own

Tests
  sprint  stand still for --settle s (zero command: standing start), then step the command to
          (vx, 0, 0) and hold it until the base is --finish m along its spawn heading, it falls
          (tilt >= 70 deg), or --timeout. Drift is measured on every sprint.
  push    a sprint with a lateral force on the base: --push-n N for --push-dur s when the base
          passes --push-at m. Several forces = several runs (find where it falls).

Realism (drivelab/realism.md): --profile ideal is the organisers' loop as received (default);
--profile realistic adds 5 ms command latency, an IMU attitude filter and a 0.01 rad/s yaw-gyro bias.
Any option can be set on its own and overrides the profile.

Output: drivelab/logs/backtest/<time>_<test>_<world>[_push<N>][_<profile>]/
  report.html  metrics.json  timeseries.csv  fig_*.png
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import html
import io
import json
import math
import os
import sys
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np

# macOS: the organisers' driver sets MUJOCO_GL=egl when there is no DISPLAY, and egl does not exist
# on macOS, so importing it fails. An explicit MUJOCO_GL wins in the driver; glfw is macOS's default.
if sys.platform == "darwin":
    os.environ.setdefault("MUJOCO_GL", "glfw")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from realism import PROFILES  # noqa: E402


# ============================================================================ one run
def run_one(a, push_n: float = 0.0) -> Path:
    sys.path.insert(0, str(Path(a.repo).expanduser() / "scripts"))
    import sim2sim_mujoco_dhav1w as smod  # organisers' evaluator

    import drivelab
    from metrics import Recorder

    world = resolve_world(a.world, a)
    realism = make_realism(a)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sim = drivelab.Sim(smod, str(Path(a.policy).expanduser().resolve()), world, a.payload, 0.0,
                           realism=None if realism == PROFILES["ideal"] else realism)
    for line in buf.getvalue().splitlines():
        if line.startswith(("[WARN]", "[ERROR]")):
            print(line)
    tw = (sim.c.deploy_cfg or {}).get("twist_command") or {}
    vx_env = float(tw["lin_vel_x"][1]) if tw.get("lin_vel_x") else None
    vx = a.vx if a.vx is not None else vx_env
    if vx is None:
        raise SystemExit("deploy.yaml has no twist_command.lin_vel_x; pass --vx")
    if vx_env is not None and vx > vx_env and not a.unlock:
        raise SystemExit(f"--vx {vx} is above the trained envelope ({vx_env} m/s from deploy.yaml); "
                         "add --unlock to run it anyway")
    rec = Recorder(sim, a.repo, a.payload)
    pose = np.asarray(sim.c.cmd_pose, np.float32)
    dt = sim.decimation * sim.model.opt.timestep
    zero = np.zeros(3, np.float32)
    cmd_run = np.array([vx, 0.0, 0.0], np.float32)
    d, b = sim.data, sim.base_id
    timeout = a.timeout if a.timeout else a.settle + 3.0 * a.finish / max(vx, 0.05) + 10.0
    push = {"on": False, "done": False, "t_on": None, "vec": np.zeros(3), "applied": False}
    side = 1.0 if a.push_side == "left" else -1.0

    def before():
        if push["on"]:
            d.xfrc_applied[b, :3] += push["vec"]
            push["applied"] = True

    def after():
        if push["applied"]:
            d.xfrc_applied[b, :3] -= push["vec"]
            push["applied"] = False
        rec.on_substep()

    tag = (f"{datetime.now():%Y%m%d_%H%M%S}_{a.test}_{Path(world).stem}" + (f"_push{push_n:g}" if push_n else "")
           + ("" if realism == PROFILES["ideal"] else f"_{a.label or a.profile}"))
    out = Path(a.out).expanduser() / tag
    out.mkdir(parents=True, exist_ok=True)
    print(f"[backtest] {a.test}: world {Path(world).stem}, vx {vx} m/s, payload {a.payload} kg"
          + (f", push {push_n:g} N {a.push_side} for {a.push_dur} s at x={a.push_at} m" if push_n else "")
          + ("" if realism == PROFILES["ideal"] else f", realism {realism.as_dict()}")
          + f"  -> {out}")
    # standing start: zero command while the robot settles; the spawn frame is taken after it
    n_settle = int(round(a.settle / dt))
    for _ in range(n_settle):
        sim.step(zero, pose, None, on_substep=after, before_substep=before)
    rec.reset_origin()
    t_cmd = 0.0
    wall0 = time.perf_counter()
    end_reason = "timeout"
    k = 0
    while True:
        row = rec.sample(cmd_run if k > 0 else zero, push_n if push["on"] else 0.0, with_eps=not a.no_eps)
        if rec.t_fall_tilt is not None:
            end_reason = "fall (tilt >= 70 deg)"
            break
        if row["x"] >= a.finish:
            end_reason = "finish"
            break
        if row["t"] >= timeout - a.settle:
            break
        if push_n and not push["done"]:
            if not push["on"] and row["x"] >= a.push_at:
                R = d.xmat[b].reshape(3, 3)
                left = np.array([-R[1, 0], R[0, 0], 0.0])
                left /= max(np.linalg.norm(left), 1e-9)
                push.update(on=True, t_on=row["t"], vec=side * push_n * left)
            elif push["on"] and row["t"] - push["t_on"] >= a.push_dur - 1e-9:
                push.update(on=False, done=True)
        sim.step(cmd_run, pose, None, on_substep=after, before_substep=before)
        k += 1
        if k % 500 == 0:
            print(f"  t={row['t']:6.1f}s x={row['x']:6.1f}m v={row['v_fwd']:+.2f} tilt={row['tilt_deg']:4.1f}"
                  f"  ({row['t'] / (time.perf_counter() - wall0):.2f}x real time)", flush=True)
    summ = rec.summary(a.finish, t_cmd)
    meta = {"test": a.test, "end_reason": end_reason, "world": Path(world).stem, "world_path": world,
            "policy": str(Path(a.policy).expanduser().resolve()), "payload_kg": a.payload,
            "command": {"vx": vx, "vy": 0.0, "wz": 0.0, "profile": "zero during settle, then a step to vx (no ramp)",
                        "trained_vx_max": vx_env},
            "settle_s": a.settle, "finish_m": a.finish, "timeout_s": timeout,
            "push": ({"force_N": push_n, "duration_s": a.push_dur, "at_x_m": a.push_at, "side": a.push_side,
                      "applied_at_s": push["t_on"], "frame": "horizontal, perpendicular to the base heading, at the base body"}
                     if push_n else None),
            "realism": {"profile": a.profile, **realism.as_dict()},
            "sim_dt_s": float(sim.model.opt.timestep), "policy_dt_s": dt, "wall_s": time.perf_counter() - wall0,
            "joint_limits_soft_factor": rec.soft_factor}
    res = {"meta": meta, "summary": summ}
    (out / "metrics.json").write_text(json.dumps(res, indent=2, default=_json_default))
    write_csv(out / "timeseries.csv", rec.rows)
    figs = make_figures(out, rec, res)
    (out / "report.html").write_text(report_html(res, figs, rec))
    print_summary(res)
    print(f"[backtest] report: {out / 'report.html'}")
    return out


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, float) and not math.isfinite(o):
        return None
    return str(o)


def make_realism(a):
    """The --profile preset, with any explicitly given option overriding it."""
    over = {k: v for k, v in {
        "action_delay_s": None if a.delay_ms is None else a.delay_ms / 1000.0,
        "overspeed": a.overspeed, "target_clamp": True if a.target_clamp else None,
        "imu_tau_s": a.imu_tau, "gyro_bias": None if a.gyro_bias is None else tuple(a.gyro_bias),
        "integrator": a.integrator, "impratio": a.impratio}.items() if v is not None}
    return replace(PROFILES[a.profile], **over)


def resolve_world(w: str, a) -> str:
    if w in ("flat", "flat (organisers)"):
        import drivelab
        flat = drivelab.organisers_flat(a.repo)
        if flat is None:
            raise SystemExit("organisers' flat scene missing; build it: python scripts/_scene_builder.py flat")
        return str(flat)
    p = Path(w).expanduser()
    if p.is_file():
        return str(p.resolve())
    for d in a.worlds:
        cands = sorted(Path(d).expanduser().glob(f"{w}*.xml"))
        if cands:
            return str(cands[0].resolve())
    raise SystemExit(f"world {w!r} not found (looked in {a.worlds}); build it: python drivelab/make_worlds.py --only {w}")


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})


def print_summary(res):
    s, m = res["summary"], res["meta"]
    st, dr, en = s["stability"], s["drift"], s["energy"]
    f = lambda x, n=2: "-" if x is None else f"{x:.{n}f}"  # noqa: E731
    print(f"  end: {m['end_reason']}   V_max {f(s['v_max_mps'])} m/s   V_avg {f(s['v_avg_mps'])} m/s   "
          f"time to {m['finish_m']:g} m {f(s['time_to_finish_s'], 1)} s")
    print(f"  drift: lateral {f(dr['lateral_at_end_m'])} m, heading {f(dr['heading_change_deg'], 1)} deg, "
          f"veer {f(dr['veer_m_per_10m'])} m/10 m")
    print(f"  max tilt {f(st['max_tilt_deg'], 1)} deg (margin {f(st['min_eps_tilt_deg'], 1)}), fell: "
          f"{st['fell_tilt_ge_70']}")
    if "epsilon" in s:
        e = s["epsilon"]
        print(f"  eps_self min {f(e['min_eps_self_m'] * 1000, 1)} mm ({e['min_eps_self_pair']}), "
              f"eps_ground min {f(None if e['min_eps_ground_m'] is None else e['min_eps_ground_m'] * 1000, 1)} mm")
    print(f"  COT (mech, robot mass) {f(en['cot_mech_robot_mass'], 3)}   (with payload) {f(en['cot_mech_total_mass'], 3)}"
          f"   mean power {f(en['mean_mech_power_W'], 1)} W")


# ============================================================================ figures
# Categorical slots (reference palette, light mode), fixed order: one colour per leg everywhere.
LEG_COL = {"FL": "#2a78d6", "FR": "#eb6834", "RL": "#1baf7a", "RR": "#eda100"}
INK, INK2, GRID, LIMIT, SOFT = "#0b0b0b", "#52514e", "#e4e3df", "#e34948", "#6250d6"
CMD = "#52514e"
ACT = "#2a78d6"


def _style(plt):
    plt.rcParams.update({
        "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "axes.edgecolor": GRID,
        "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 1.6, "font.size": 9, "axes.titlesize": 10,
        "axes.titleweight": "bold", "legend.frameon": False, "legend.fontsize": 8,
    })


def make_figures(out: Path, rec, res) -> list[tuple[str, str, str]]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    _style(plt)
    rows = rec.rows
    col = lambda k: np.array([r[k] for r in rows], float)  # noqa: E731
    t = col("t")
    s, meta = res["summary"], res["meta"]
    figs = []
    fall_t = s["stability"]["fell_at_s_tilt"]

    def mark(ax):
        if meta["push"] and meta["push"]["applied_at_s"] is not None:
            t0 = meta["push"]["applied_at_s"]
            ax.axvspan(t0, t0 + meta["push"]["duration_s"], color=LIMIT, alpha=0.15, lw=0)
        if fall_t is not None:
            ax.axvline(fall_t, color=LIMIT, lw=1, ls="--")

    def save(fig, name, title, caption):
        fig.tight_layout()
        fig.savefig(out / name, dpi=130)
        plt.close(fig)
        figs.append((name, title, caption))

    # 1. speed: V_max and V_avg
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.plot(t, col("cmd_vx"), color=CMD, ls="--", lw=1.2, label="command vx")
    ax.plot(t, col("v_fwd"), color=ACT, label="speed along spawn heading")
    ax.plot(t, col("vx_b"), color=LEG_COL["RL"], lw=1, alpha=0.8, label="body-frame vx (evaluator)")
    ax.axhline(s["v_max_mps"], color=INK2, lw=0.8, ls=":")
    ax.annotate(f"V_max {s['v_max_mps']:.2f} m/s", (s["v_max_at_s"], s["v_max_mps"]), xytext=(4, 4),
                textcoords="offset points", color=INK, fontsize=8)
    if s["v_avg_mps"] is not None:
        ax.axhline(s["v_avg_mps"], color=LEG_COL["FR"], lw=1)
        ax.annotate(f"V_avg {s['v_avg_mps']:.2f} m/s", (t[-1], s["v_avg_mps"]), xytext=(-90, -12),
                    textcoords="offset points", color=INK, fontsize=8)
    mark(ax)
    ax.set_xlabel("time since command [s]")
    ax.set_ylabel("m/s")
    ax.legend(loc="lower right", ncol=3)
    save(fig, "fig_speed.png", "Speed: V_max and V_avg",
         "V_max = highest speed along the spawn heading after the command starts. "
         f"V_avg = {meta['finish_m']:g} m / time to cross the finish (distance / time if it did not finish).")

    # 2. drift
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.0))
    a1.plot(col("x"), col("y"), color=ACT)
    a1.axhline(0, color=INK2, lw=0.8)
    a1.set_xlabel("distance along spawn heading [m]")
    a1.set_ylabel("lateral offset [m] (+ = left)")
    a1.set_title("path")
    a2.plot(col("x"), col("yaw_rel_deg"), color=LEG_COL["FR"])
    a2.set_xlabel("distance along spawn heading [m]")
    a2.set_ylabel("heading change [deg]")
    a2.set_title("heading")
    save(fig, "fig_drift.png", "Drift (command vy = wz = 0)",
         f"Lateral offset at the end {s['drift']['lateral_at_end_m']:+.2f} m, heading change "
         f"{s['drift']['heading_change_deg']:+.1f} deg.")

    # 3. attitude vs the 70 deg limit
    fig, ax = plt.subplots(figsize=(9, 3.0))
    ax.plot(t, col("roll_deg"), color=LEG_COL["FL"], label="roll")
    ax.plot(t, col("pitch_deg"), color=LEG_COL["FR"], label="pitch")
    ax.plot(t, col("tilt_deg"), color=INK2, lw=1.2, label="tilt (body z vs world z)")
    for v in (70, -70):
        ax.axhline(v, color=LIMIT, lw=1)
    ax.annotate("θ_max 70° (run ends)", (t[0], 70), xytext=(2, -11), textcoords="offset points", color=LIMIT, fontsize=8)
    lim = max(20.0, min(80.0, 1.3 * max(s["stability"]["max_tilt_deg"], 5)))
    ax.set_ylim(-lim if lim < 70 else -80, lim if lim < 70 else 80)
    mark(ax)
    ax.set_xlabel("time since command [s]")
    ax.set_ylabel("deg")
    ax.legend(loc="upper right", ncol=3)
    save(fig, "fig_attitude.png", "Attitude and the 70° fall limit",
         f"Max tilt {s['stability']['max_tilt_deg']:.1f}° (margin ε_tilt {s['stability']['min_eps_tilt_deg']:.1f}°). "
         "The 70° lines are off-scale when the run stays far from them.")

    # 4. joint angles, 12 leg joints (rows = joint type, cols = leg)
    fig, axs = plt.subplots(3, 4, figsize=(11, 6.2), sharex=True)
    for li, leg in enumerate(rec.limits[i]["name"].split("_")[0] for i in range(0, 16, 4)):
        for ti, ty in enumerate(["hip", "thigh", "calf"]):
            i = 4 * li + ti
            L = rec.limits[i]
            ax = axs[ti, li]
            ax.plot(t, col(f"q_{L['name']}"), color=LEG_COL[leg], lw=1.3)
            ax.axhline(L["q_default"], color=INK2, lw=0.8, ls=":")
            if L["q_phys"]:
                for v in L["q_phys"]:
                    ax.axhline(v, color=LIMIT, lw=1)
            if L["q_soft"]:
                for v in L["q_soft"]:
                    ax.axhline(v, color=SOFT, lw=1, ls="--")
            j = s["joints"][L["name"]]
            ax.set_title(f"{leg} {ty} · range {j['q_range']:.2f} rad", fontsize=8.5)
            if li == 0:
                ax.set_ylabel("q [rad]")
            mark(ax)
    for ax in axs[-1]:
        ax.set_xlabel("t [s]")
    save(fig, "fig_joint_angles.png", "Joint angles through the run (12 leg joints)",
         "Red = MJCF hard stop, violet dashed = training soft limit (hard range × "
         f"{rec.soft_factor:g}), dotted = standing pose. y-axes include the limits, so small motions look flat.")

    # 5. joint speeds, all 16
    fig, axs = plt.subplots(4, 4, figsize=(11, 7.0), sharex=True)
    for li, leg in enumerate(["FL", "FR", "RL", "RR"]):
        for ti, ty in enumerate(["hip", "thigh", "calf", "wheel"]):
            i = 4 * li + ti
            L = rec.limits[i]
            ax = axs[ti, li]
            ax.plot(t, col(f"dq_{L['name']}"), color=LEG_COL[leg], lw=1.1)
            if L["v_nl"]:
                for v in (L["v_nl"], -L["v_nl"]):
                    ax.axhline(v, color=LIMIT, lw=1)
            if L["v_rated"]:
                for v in (L["v_rated"], -L["v_rated"]):
                    ax.axhline(v, color=SOFT, lw=1, ls="--")
            j = s["joints"][L["name"]]
            ax.set_title(f"{leg} {ty} · max |ω| {j['omega_max_abs']:.1f}", fontsize=8.5)
            if li == 0:
                ax.set_ylabel("ω [rad/s]")
            mark(ax)
    for ax in axs[-1]:
        ax.set_xlabel("t [s]")
    save(fig, "fig_joint_speeds.png", "Joint speeds ω (all 16)",
         "Red = motor no-load speed from deploy.yaml (drive torque reaches 0). Violet dashed on wheels = "
         "WHEEL_MAX_SPEED from dhav1w_constants.py.")

    # 6. wheels: rolling speed vs centre speed, slip
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.2))
    for w in ["FL", "FR", "RL", "RR"]:
        a1.plot(t, col(f"rim_{w}_mps"), color=LEG_COL[w], lw=1.1, label=f"{w} ω·r")
        a2.plot(t, col(f"slip_{w}"), color=LEG_COL[w], lw=1.0, label=w)
    a1.plot(t, col("v_hdg"), color=INK, lw=1.2, ls="--", label="base speed")
    a1.set_ylabel("m/s")
    a1.set_title("wheel rolling speed vs base speed")
    a1.legend(ncol=3)
    a2.set_ylim(-1.05, 1.05)
    a2.set_ylabel("slip ratio")
    a2.set_title("longitudinal slip (+ = wheel spins faster than it travels)")
    a2.legend(ncol=4)
    for ax in (a1, a2):
        ax.set_xlabel("t [s]")
        mark(ax)
    save(fig, "fig_wheels.png", "Wheel speed and slip",
         "Slip = (ω·r − v_centre) / max(|ω·r|, |v_centre|, 0.05 m/s), along the current heading.")

    # 7. load transfer and COM
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(11, 3.2))
    for w in ["FL", "FR", "RL", "RR"]:
        a1.plot(t, col(f"load_{w}_N"), color=LEG_COL[w], lw=1.0, label=w)
    a1.set_ylabel("N")
    a1.set_title("normal load per wheel")
    a1.legend(ncol=4)
    a2.plot(t, col("load_front_share"), color=LEG_COL["FL"], label="front share")
    a2.plot(t, col("load_left_share"), color=LEG_COL["FR"], label="left share")
    a2.axhline(0.5, color=INK2, lw=0.8, ls=":")
    a2.set_ylim(0, 1)
    a2.set_title("weight share")
    a2.legend()
    a3.plot(t, col("com_fwd_rel"), color=LEG_COL["FL"], label="forward / half wheelbase")
    a3.plot(t, col("com_left_rel"), color=LEG_COL["FR"], label="left / half track")
    a3.axhline(0, color=INK2, lw=0.8)
    a3.set_title("COM relative to the wheel centres")
    a3.legend()
    for ax in (a1, a2, a3):
        ax.set_xlabel("t [s]")
        mark(ax)
    save(fig, "fig_load_com.png", "Weight transfer and COM during the run",
         "Loads are contact normal forces averaged over each 20 ms policy step (Bekker soil load on soft media). ±1 on the COM chart = the COM is "
         "above the line through a pair of wheel centres.")

    # 8. epsilon
    if "eps_self_m" in rows[0]:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.0))
        a1.plot(t, 1000 * col("eps_self_m"), color=ACT)
        a1.axhline(0, color=LIMIT, lw=1)
        a1.set_ylabel("mm")
        a1.set_title("ε_self: closest two robot parts")
        eg = col("eps_ground_m")
        a2.plot(t, 1000 * np.where(np.isfinite(eg), eg, np.nan), color=LEG_COL["FR"])
        a2.axhline(0, color=LIMIT, lw=1)
        a2.set_ylabel("mm")
        a2.set_title("ε_ground: trunk underside to ground")
        for ax in (a1, a2):
            ax.set_xlabel("t [s]")
            mark(ax)
        e = s["epsilon"]
        save(fig, "fig_epsilon.png", "Near-collision margins ε",
             f"Smallest ε_self {1000 * e['min_eps_self_m']:.1f} mm ({html.escape(e['min_eps_self_pair'])}); "
             f"{e['pairs_checked']} shape pairs checked every policy step. 0 = touching.")

    # 9. power and COT
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.0))
    a1.plot(t, col("p_mech_W"), color=ACT, lw=1.0)
    a1.set_ylabel("W")
    a1.set_title("mechanical power Σ|τ·ω|")
    path = col("path_m")
    e = col("e_mech_J")
    with np.errstate(divide="ignore", invalid="ignore"):
        cot = np.where(path > 1.0, (e - e[0]) / (rec.mass_robot * 9.81 * path), np.nan)
    a2.plot(t, cot, color=LEG_COL["FR"])
    a2.set_title("running COT = E / (m g d), robot mass")
    for ax in (a1, a2):
        ax.set_xlabel("t [s]")
        mark(ax)
    en = s["energy"]
    save(fig, "fig_power_cot.png", "Power and cost of transport",
         f"COT over the commanded window: {_f(en['cot_mech_robot_mass'], 3)} with robot mass "
         f"{en['mass_robot_kg']:.1f} kg, {_f(en['cot_mech_total_mass'], 3)} with payload.")

    # 10. torque-speed operating points against the DC-motor envelope
    fig, axs = plt.subplots(1, 4, figsize=(12, 3.2))
    for k, ty in enumerate(["hip", "thigh", "calf", "wheel"]):
        ax, L = axs[k], rec.limits[k]
        if L["v_nl"] and L["sat"]:
            vc = L["v_corner"] or 2 * L["v_nl"]
            w = np.linspace(-1.1 * vc, 1.1 * vc, 200)
            v = np.clip(w, -vc, vc)
            hi = np.minimum(L["sat"] * (1 - v / L["v_nl"]), L["effort"])
            lo = np.maximum(L["sat"] * (-1 - v / L["v_nl"]), -L["effort"])
            ax.fill_between(w, lo, hi, color=ACT, alpha=0.12, lw=0)
            ax.plot(w, hi, color=ACT, lw=1)
            ax.plot(w, lo, color=ACT, lw=1)
        for li, leg in enumerate(["FL", "FR", "RL", "RR"]):
            n = rec.limits[4 * li + k]["name"]
            ax.scatter(col(f"dq_{n}"), col(f"tau_{n}"), s=3, color=LEG_COL[leg], alpha=0.5, lw=0, label=leg)
        sat = np.mean([s["joints"][rec.limits[4 * li + k]["name"]]["saturated_frac"] for li in range(4)])
        ax.set_title(f"{ty} · saturated {100 * sat:.1f}% of samples", fontsize=9)
        ax.set_xlabel("ω [rad/s]")
        if k == 0:
            ax.set_ylabel("τ [N·m]")
            ax.legend(markerscale=4)
    save(fig, "fig_torque_speed.png", "Actuator operating points (organisers' DC-motor model)",
         "Shaded = torque the motor can give at each speed (deploy.yaml values, scripts/_actuator.py law). "
         "Points on the edge are saturated.")
    return figs


def _f(x, n=2):
    return "-" if x is None else f"{x:.{n}f}"


# ============================================================================ report
def report_html(res, figs, rec) -> str:
    e = html.escape
    s, m = res["summary"], res["meta"]
    st, dr, en = s["stability"], s["drift"], s["energy"]
    eps = s.get("epsilon", {})
    tiles = [
        ("V_max", f"{_f(s['v_max_mps'])} m/s"), ("V_avg", f"{_f(s['v_avg_mps'])} m/s"),
        (f"time to {m['finish_m']:g} m", f"{_f(s['time_to_finish_s'], 1)} s"),
        ("max tilt", f"{_f(st['max_tilt_deg'], 1)}°"), ("lateral drift", f"{_f(dr['lateral_at_end_m'])} m"),
        ("COT (robot mass)", _f(en["cot_mech_robot_mass"], 3)),
        ("min ε_self", f"{_f(None if not eps else 1000 * eps['min_eps_self_m'], 1)} mm"),
        ("end", m["end_reason"]),
    ]
    tile_html = "".join(f'<div class="tile"><div class="k">{e(k)}</div><div class="v">{e(v)}</div></div>' for k, v in tiles)
    jrows = ""
    for L in rec.limits:
        j = s["joints"][L["name"]]
        jrows += (f"<tr><td>{e(L['name'])}</td><td>{_f(j.get('q_min'), 3)}</td><td>{_f(j.get('q_max'), 3)}</td>"
                  f"<td>{_f(j.get('q_range'), 3)}</td><td>{_f(j.get('min_margin_to_hard_stop_rad'), 3)}</td>"
                  f"<td>{_f(j['omega_max_abs'], 1)}</td><td>{_f(100 * j['omega_max_frac_of_no_load'], 0) if 'omega_max_frac_of_no_load' in j else '-'}%</td>"
                  f"<td>{_f(100 * j['saturated_frac'], 1)}%</td><td>{_f(j['energy_abs_J'], 0)}</td></tr>")
    fig_html = "".join(f'<section><h2>{e(t)}</h2><img src="{n}" alt="{e(t)}"><p class="cap">{c}</p></section>'
                       for n, t, c in figs)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>DriveLab Backtest</title>
<style>
:root{{--bg:#fcfcfb;--panel:#f3f2ef;--ink:#0b0b0b;--ink2:#52514e;--line:#e4e3df;--bad:#c62828}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#1a1a19;--panel:#242423;--ink:#f0efec;--ink2:#c3c2b7;--line:#3a3a38}}}}
:root[data-theme="dark"]{{--bg:#1a1a19;--panel:#242423;--ink:#f0efec;--ink2:#c3c2b7;--line:#3a3a38}}
body{{background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,sans-serif;margin:0;padding:16px;max-width:1200px}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:15px;margin:22px 0 6px}} .dim,.cap{{color:var(--ink2);font-size:13px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:14px 0}}
.tile{{background:var(--panel);border-radius:8px;padding:8px 10px}} .tile .k{{color:var(--ink2);font-size:12px}}
.tile .v{{font:600 18px ui-monospace,monospace}}
img{{width:100%;background:#fcfcfb;border:1px solid var(--line);border-radius:6px}}
table{{border-collapse:collapse;font:12px ui-monospace,monospace;width:100%;overflow-x:auto;display:block}}
td,th{{padding:3px 6px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
td:first-child,th:first-child{{text-align:left}} th{{color:var(--ink2);font-weight:500}}
pre{{background:var(--panel);padding:8px;border-radius:6px;overflow-x:auto;font-size:12px}}
</style></head><body>
<h1>DriveLab backtest · {e(m['test'])} · {e(m['world'])}</h1>
<div class="dim">policy {e(m['policy'])}<br>command vx {m['command']['vx']} m/s ({e(m['command']['profile'])}),
payload {m['payload_kg']} kg, settle {m['settle_s']} s, finish {m['finish_m']:g} m<br>realism {e(json.dumps(m['realism']))}
{('<br>push ' + str(m['push']['force_N']) + ' N ' + m['push']['side'] + ' for ' + str(m['push']['duration_s']) + ' s at x = ' + str(m['push']['at_x_m']) + ' m (shaded red on the charts)') if m['push'] else ''}</div>
<div class="tiles">{tile_html}</div>
<h2>Stability</h2><div class="dim">fall rule A (tilt ≥ 70°): {st['fell_tilt_ge_70']} · fall rule B (|roll| or |pitch| ≥ 70°, problem-statement wording): {st['fell_roll_or_pitch_ge_70']} ·
max |roll| {_f(st['max_abs_roll_deg'], 1)}° · max |pitch| {_f(st['max_abs_pitch_deg'], 1)}° · min ε_ground {_f(None if not eps or eps.get('min_eps_ground_m') is None else 1000 * eps['min_eps_ground_m'], 1)} mm</div>
{fig_html}
<h2>Joints</h2>
<table><tr><th>joint</th><th>q min</th><th>q max</th><th>range</th><th>margin to hard stop</th><th>max |ω|</th><th>of no-load</th><th>saturated</th><th>|τω| energy [J]</th></tr>{jrows}</table>
<h2>All numbers</h2><pre>{e(json.dumps(res, indent=2, default=_json_default))}</pre>
</body></html>"""


# ============================================================================ CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("test", choices=["sprint", "push"])
    ap.add_argument("--policy", default=str(REPO / "submission/final.pt"), help="final.pt with deploy.yaml next to it")
    ap.add_argument("--repo", default=str(REPO), help="repo whose scripts/sim2sim_mujoco_dhav1w.py defines the physics")
    ap.add_argument("--worlds", nargs="*", default=[str(HERE / "worlds")])
    ap.add_argument("--world", default="w19", help="world name prefix, a path, or 'flat' (organisers' scene_flat.xml)")
    ap.add_argument("--vx", type=float, default=None, help="sprint command [m/s]; default: deploy.yaml lin_vel_x max")
    ap.add_argument("--unlock", action="store_true", help="allow --vx above the trained envelope")
    ap.add_argument("--payload", type=float, default=0.0, help="kg mounted on the base (organisers' payload option)")
    ap.add_argument("--settle", type=float, default=1.0, help="zero-command standing time before the step [s]")
    ap.add_argument("--finish", type=float, default=100.0, help="finish distance along the spawn heading [m]")
    ap.add_argument("--timeout", type=float, default=None, help="sim seconds; default settle + 3 x finish / vx + 10")
    ap.add_argument("--push-n", type=float, nargs="*", default=[250.0], help="push forces [N]; one run each")
    ap.add_argument("--push-dur", type=float, default=0.1, help="push duration [s]")
    ap.add_argument("--push-at", type=float, default=50.0, help="push when the base passes this distance [m]")
    ap.add_argument("--push-side", choices=["left", "right"], default="left")
    ap.add_argument("--no-eps", action="store_true", help="skip the ε clearance checks (faster)")
    ap.add_argument("--out", default=str(HERE / "logs" / "backtest"))
    g = ap.add_argument_group("realism (drivelab/realism.md); an option given here overrides --profile")
    g.add_argument("--profile", choices=sorted(PROFILES), default="ideal",
                   help="ideal = the organisers' loop as received; realistic = latency + IMU filter + gyro bias")
    g.add_argument("--delay-ms", type=float, help="command latency: targets reach the motor PD this late [ms]")
    g.add_argument("--overspeed", choices=["brake", "coast", "clamp"],
                   help="torque above no-load speed: brake (organisers), coast (driver tripped), clamp (full brake)")
    g.add_argument("--target-clamp", action="store_true", help="clip leg position targets to the joint range")
    g.add_argument("--imu-tau", type=float, help="IMU attitude-filter time constant [s]; 0 = true orientation")
    g.add_argument("--gyro-bias", type=float, nargs=3, metavar=("X", "Y", "Z"), help="gyro bias [rad/s]")
    g.add_argument("--integrator", choices=["euler", "implicitfast", "rk4"], help="override the MJCF integrator")
    g.add_argument("--impratio", type=float, help="override the MJCF impratio")
    g.add_argument("--label", help="output-folder suffix for a custom realism mix (default: the profile name)")
    a = ap.parse_args()
    if a.test == "sprint":
        run_one(a)
    else:
        for f in a.push_n:
            run_one(a, push_n=f)


if __name__ == "__main__":
    main()
