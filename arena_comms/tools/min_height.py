#!/usr/bin/env python3
"""Per-case minimum base height above the ground directly below the base (user rule: > 0.3 m), and settled
forward-speed tracking error (user rule: within +-0.5 m/s, +-0.8 m/s acceptable) -> analysis/vx_tracking.json.

    python -I min_height.py <suite_out_dir> [--limit 0.3]

For each case: reads scenario.json (model) and analysis/timeseries_policy.csv (base_x, base_y, base_z, policy
rate), loads the scene in MuJoCo with the robot moved out of the way, and casts a ray straight down from the
base position to the static scene geometry. Writes analysis/min_base_height.json:
{min_base_height_m, t_at_min_s, time_below_limit_s, limit_m}. Run it before raw CSVs are pruned.
"""
import csv, glob, json, os, sys
import numpy as np
import mujoco

def ground_fn(model_path, cache={}):
    if model_path not in cache:
        m = mujoco.MjModel.from_xml_path(model_path); d = mujoco.MjData(m)
        fj = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
        for j in fj:                                   # park every free body far away so rays only see the scene
            a = m.jnt_qposadr[j]; d.qpos[a:a + 3] = [1e4, 1e4, 1e3]
        mujoco.mj_forward(m, d)
        gid = np.zeros(1, dtype=np.int32); down = np.array([0.0, 0.0, -1.0])
        def ground(x, y, z):
            p = np.array([x, y, z + 0.05])
            dist = mujoco.mj_ray(m, d, p, down, None, 1, -1, gid)
            return None if dist < 0 else p[2] - dist
        cache[model_path] = ground
    return cache[model_path]

SETTLE_CMD_S, SETTLE_PUSH_S = 2.0, 1.5   # skip after each command change / shove (user rule: settled vx within +-0.5, +-0.8 ok)


G = 9.81


def grip_at(t, sc, rand):
    """Friction scale in force at time t: the randomised/scenario base, overridden by friction_timeline entries."""
    mu = float(rand.get("friction_scale", sc.get("friction_scale", 1.0)))
    for e in sc.get("friction_timeline", []):
        if t >= float(e["time_s"]):
            mu = float(e["scale"])
    return mu


def vx_tracking(rows, sc, rand=None):
    """Settled forward-speed error, cmd_vx - v_x (body), on samples >= 2 s after any command change and
    >= 1.5 s after any shove start. Returns mean signed error, |mean|, p90 |error| and the grade."""
    changes = [0.0] + [float(e["time_s"]) for e in sc.get("command_timeline", [])]
    pushes = [float(i["start_s"]) for i in sc.get("impulses", [])] + (
        [float(sc["push_start_s"])] if sc.get("push_start_s") is not None else [])
    err, feas = [], []
    for r in rows:
        t = float(r["t"])
        if any(0 <= t - c < SETTLE_CMD_S for c in changes) or any(0 <= t - q < SETTLE_PUSH_S for q in pushes):
            continue
        cmd, wz = float(r["cmd_vx"]), abs(float(r.get("cmd_wz") or 0))
        err.append(cmd - float(r["v_x"]))
        # grip-feasible command: a turn at vx, wz needs vx*wz <= mu*g of lateral grip (mu ~ friction scale, approx.)
        vmax = grip_at(t, sc, rand or {}) * G / wz if wz > 1e-3 else float("inf")
        feas.append(min(abs(cmd), vmax) * (1 if cmd >= 0 else -1) - float(r["v_x"]))
    if not err:
        return {"vx_settled_n": 0}
    grade = lambda a: "target" if a <= 0.5 else "acceptable" if a <= 0.8 else "fail"
    e = np.array(err); m = float(e.mean()); a = abs(m)
    fe = float(np.mean(feas)); capped = sum(abs(x - y) > 1e-9 for x, y in zip(err, feas))
    return {"vx_settled_n": len(err), "vx_settled_mean_err": round(m, 3), "vx_settled_abs_mean": round(a, 3),
            "vx_settled_p90_abs": round(float(np.percentile(np.abs(e), 90)), 3), "vx_grade": grade(a),
            "vx_feasible_mean_err": round(fe, 3), "vx_feasible_grade": grade(abs(fe)),
            "vx_grip_capped_frac": round(capped / len(err), 3)}


def brake_context(rows):
    """Brake attribution: brake time = first step where cmd_vx falls > 1 m/s below its running max; speed at the brake;
    peak |pitch| / |roll| (deg) and their times after it; final time and speed (a fall ends the run early)."""
    import math
    mx, tb, vb = -1e9, None, None
    for r in rows:
        c = float(r["cmd_vx"]); mx = max(mx, c)
        if tb is None and c < mx - 1.0:
            tb, vb = float(r["t"]), float(r["v_x"])
    if tb is None:
        return {"brake_t": None}
    after = [r for r in rows if float(r["t"]) >= tb]
    deg = lambda r, k: abs(math.degrees(float(r[k])))
    pk = max(after, key=lambda r: deg(r, "pitch")); rk = max(after, key=lambda r: deg(r, "roll"))
    return {"brake_t": tb, "vx_at_brake": round(vb, 3),
            "peak_pitch_deg": round(math.degrees(float(pk["pitch"])), 2), "peak_pitch_dt": round(float(pk["t"]) - tb, 3),
            "peak_roll_deg": round(math.degrees(float(rk["roll"])), 2), "peak_roll_dt": round(float(rk["t"]) - tb, 3),
            "t_end": float(rows[-1]["t"]), "vx_end": round(float(rows[-1]["v_x"]), 3)}


def run(out_dir, limit=0.3):
    n = 0
    for c in sorted(glob.glob(os.path.join(out_dir, "cases/*/"))):
        ts = os.path.join(c, "analysis/timeseries_policy.csv")
        if not os.path.exists(ts):
            continue
        sc = json.load(open(os.path.join(c, "scenario.json")))
        g = ground_fn(sc["scenario"].get("model") or json.load(open(os.path.join(c, "case_summary.json")))["model"])
        rows = list(csv.DictReader(open(ts)))
        best = (float("inf"), None); below = 0.0
        dt = float(rows[1]["t"]) - float(rows[0]["t"]) if len(rows) > 1 else 0.02
        for r in rows:
            x, y, z = (float(r[k]) for k in ("base_x", "base_y", "base_z"))
            gz = g(x, y, z)
            if gz is None:
                continue
            h = z - gz
            if h < best[0]:
                best = (h, float(r["t"]))
            if h < limit:
                below += dt
        json.dump({"min_base_height_m": None if best[1] is None else round(best[0], 4), "t_at_min_s": best[1],
                   "time_below_limit_s": round(below, 3), "limit_m": limit},
                  open(os.path.join(c, "analysis/min_base_height.json"), "w"))
        json.dump(brake_context(rows), open(os.path.join(c, "analysis/brake_context.json"), "w"))
        json.dump(vx_tracking(rows, sc["scenario"], sc.get("randomization", {}).get("randomized", {})),
                  open(os.path.join(c, "analysis/vx_tracking.json"), "w"))
        n += 1
    print(f"min_height: {n} cases in {out_dir}")

if __name__ == "__main__":
    a = sys.argv[1:]
    lim = float(a[a.index("--limit") + 1]) if "--limit" in a else 0.3
    run(a[0], lim)
