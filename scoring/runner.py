"""Run one scenario for one policy in DriveLab (the organisers' evaluator physics) and save everything the web app
shows: metrics.json, timeseries.json (50 Hz), actuator.json, replay.bin (3D replay), scene.json (+ shared meshes).

    from scoring.runner import run_scenario
    run_scenario(policy="final.pt", scenario=SCENARIOS["dash_flat_ideal"], out=Path(...), drivelab=..., repo=...)
"""
import contextlib
import hashlib
import io
import json
import math
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from .monitor import KINDS, MeasuredActuator, Monitor
from .scenarios import REALISM

TS_COLS = ["t", "cmd_vx", "cmd_vy", "cmd_wz", "x", "y", "z", "path_m", "v_fwd", "vx_b", "vy_b", "vz_b", "wz_b",
           "roll_deg", "pitch_deg", "yaw_rel_deg", "tilt_deg", "load_front_share", "p_mech_W", "push_N"]


def clean(o):
    """JSON-safe: NaN / inf -> None (browsers reject NaN in JSON), numpy -> Python."""
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    return o


def dumps(o, indent=None):
    return json.dumps(clean(o), indent=indent, separators=None if indent else (",", ":"), allow_nan=False)


def sha16(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def _import_drivelab(drivelab, repo):
    drivelab, repo = Path(drivelab).resolve(), Path(repo).resolve()
    for p in (str(drivelab), str(repo / "scripts")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import drivelab as dl  # noqa: E402
    import metrics  # noqa: E402
    import realism  # noqa: E402
    import sim2sim_mujoco_dhav1w as smod  # noqa: E402
    return dl, metrics, realism, smod


def resolve_world(dl, key, repo, worlds_dir):
    if key == "flat":
        p = dl.organisers_flat(repo)
        if p is None:
            raise RuntimeError("organisers' scene_flat.xml missing")
        return str(p)
    cands = sorted(Path(worlds_dir).glob(f"{key}*.xml"))
    if not cands:
        raise RuntimeError(f"world {key} not found in {worlds_dir}")
    return str(cands[0].resolve())


def _realism(realism_mod, key):
    opts = dict(REALISM[key])
    if not opts:
        return None
    base = realism_mod.PROFILES[opts.pop("profile", "ideal")]
    return replace(base, **opts)


def _export_scene(sim, scenes_root, world_key, mesh_cell=0.004):
    """Static meshes / height fields once per world (shared by every run on it)."""
    root = Path(scenes_root) / world_key
    root.mkdir(parents=True, exist_ok=True)
    sc = sim.scene_json()
    for g in sc["static"] + sc["dynamic"]:
        if g["mesh"] >= 0 and not (root / f"mesh_{g['mesh']}.bin").exists():
            (root / f"mesh_{g['mesh']}.bin").write_bytes(sim.mesh_bytes(g["mesh"], mesh_cell))
        if g["hfield"] >= 0 and not (root / f"hfield_{g['hfield']}.bin").exists():
            (root / f"hfield_{g['hfield']}.bin").write_bytes(sim.hfield_bytes(g["hfield"]))
    return sc


def run_scenario(policy, scenario, out, drivelab, repo, motor="dc", scenes_root=None, label=None, verbose=True):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    dl, metrics_mod, realism_mod, smod = _import_drivelab(drivelab, repo)
    worlds_dir = Path(drivelab).resolve() / "worlds"
    world = resolve_world(dl, scenario["world"], repo, worlds_dir)
    realism = _realism(realism_mod, scenario["realism"])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sim = dl.Sim(smod, str(Path(policy).resolve()), world, float(scenario.get("payload", 0.0)), 0.0,
                     realism=realism)
    rec = metrics_mod.Recorder(sim, str(repo), float(scenario.get("payload", 0.0)))
    kinds = [L["type"] for L in rec.limits]
    if motor == "measured":
        sim.c.actuator = MeasuredActuator(sim.c.actuator, kinds)
    tw = (sim.c.deploy_cfg or {}).get("twist_command") or {}
    vx_max = float(tw["lin_vel_x"][1]) if tw.get("lin_vel_x") else 2.0
    pose = np.asarray(sim.c.cmd_pose, np.float32)
    dt = sim.decimation * sim.model.opt.timestep
    d, b = sim.data, sim.base_id
    push_cfg = scenario.get("push")
    push = {"on": False, "done": False, "t_on": None, "vec": np.zeros(3), "applied": False}
    mon_ref = {"m": None}

    def before():
        if mon_ref["m"] is not None:
            mon_ref["m"].pre_substep()
        if push["on"]:
            d.xfrc_applied[b, :3] += push["vec"]
            push["applied"] = True

    def after():
        if push["applied"]:
            d.xfrc_applied[b, :3] -= push["vec"]
            push["applied"] = False
        rec.on_substep()
        if mon_ref["m"] is not None:
            mon_ref["m"].substep()

    zero = np.zeros(3, np.float32)
    for _ in range(int(round(1.0 / dt))):                       # 1 s standing settle
        sim.step(zero, pose, None, on_substep=after, before_substep=before)
    rec.reset_origin()
    mon = Monitor(sim, rec.limits, sim.model.opt.timestep)
    mon_ref["m"] = mon
    scenes_root = Path(scenes_root) if scenes_root else out.parent.parent / "_scenes"
    world_key = Path(world).stem
    scene = _export_scene(sim, scenes_root, world_key)
    n_dyn = len(sim.dyn)

    sched = sorted(scenario["schedule"], key=lambda s: (s.get("at_s", 1e9), s.get("at_x", 1e9)))
    seg = {"vx": 0.0, "vy": 0.0, "wz": 0.0}
    applied = set()
    end = scenario["end"]
    timeout = float(end.get("timeout_s", 40.0))
    finish_x = end.get("finish_x")
    frames, extra = [], {"q": [], "dq": [], "tau": [], "tgt": [], "act": [], "load": []}
    end_reason, k = "timeout", 0
    t_stop_cmd, t_stopped, x_stop_cmd = None, None, None
    min_clear, min_pair = math.inf, ""
    launch_pitch = 0.0
    wall0 = time.perf_counter()
    while True:
        t = k * dt
        x = rec.rows[-1]["x"] if rec.rows else 0.0
        for i, s in enumerate(sched):
            if i in applied:
                continue
            if ("at_s" in s and t >= s["at_s"]) or ("at_x" in s and x >= s["at_x"]):
                seg = {kk: (vx_max if s[kk] == "max" else float(s[kk])) for kk in ("vx", "vy", "wz")}
                applied.add(i)
                if scenario["kind"] == "brake" and seg["vx"] == 0.0 and t_stop_cmd is None and t > 0:
                    t_stop_cmd, x_stop_cmd = t, x
        cmd = np.array([seg["vx"], seg["vy"], seg["wz"]], np.float32)
        row = rec.sample(cmd if k > 0 else zero, push_cfg["force_N"] if (push_cfg and push["on"]) else 0.0,
                         with_eps=False)
        if k % 10 == 0:
            es, pair = rec.eps_self()
            if es < min_clear:
                min_clear, min_pair = es, pair
        if t <= 3.0:
            launch_pitch = max(launch_pitch, abs(row["pitch_deg"]))
        frames.append(np.concatenate([d.geom_xpos[sim.dyn], d.geom_xmat[sim.dyn]], axis=1).astype(np.float32).ravel())
        extra["q"].append(d.qpos[sim.qpos_idx].astype(np.float32))
        extra["dq"].append(d.qvel[sim.dof_idx].astype(np.float32))
        extra["tau"].append(np.asarray(sim.tau_app, np.float32))
        extra["tgt"].append(np.asarray(sim.targets, np.float32))
        extra["act"].append(np.asarray(sim.actions, np.float32))
        extra["load"].append(np.array([row.get(f"load_{w}_N", 0.0) for w in ("FL", "FR", "RL", "RR")], np.float32))
        if rec.t_fall_tilt is not None:
            end_reason = "fall"
            break
        if finish_x is not None and row["x"] >= finish_x:
            end_reason = "finish"
            break
        if t_stop_cmd is not None and t_stopped is None and abs(row["v_fwd"]) < 0.2:
            t_stopped = t
        if t_stopped is not None and t - t_stopped >= float(end.get("after_stop_s", 3.0)):
            end_reason = "stopped"
            break
        if t >= timeout:
            break
        if push_cfg and not push["done"]:
            trig = (row["t"] >= push_cfg["at_s"]) if "at_s" in push_cfg else (row["x"] >= push_cfg["at_x"])
            if not push["on"] and trig:
                R = d.xmat[b].reshape(3, 3)
                left = np.array([-R[1, 0], R[0, 0], 0.0])
                left /= max(np.linalg.norm(left), 1e-9)
                side = 1.0 if push_cfg.get("side", "left") == "left" else -1.0
                push.update(on=True, t_on=row["t"], vec=side * push_cfg["force_N"] * left)
            elif push["on"] and row["t"] - push["t_on"] >= push_cfg["duration_s"] - 1e-9:
                push.update(on=False, done=True)
        sim.step(cmd, pose, None, on_substep=after, before_substep=before)
        k += 1
    wall = time.perf_counter() - wall0
    summ = rec.summary(finish_x, 0.0)
    mres = mon.result()
    mres["self_collision"]["min_clearance_mm"] = None if not math.isfinite(min_clear) else round(1000 * min_clear, 2)
    mres["self_collision"]["min_clearance_pair"] = min_pair
    # wheel support from DriveLab's per-step averaged wheel loads (per-substep contact force chatters 0 <-> full load)
    loads = np.stack(extra["load"])
    mres["support"] = {"one_wheel_pct": round(100.0 * float(np.mean((loads > 20.0).sum(axis=1) <= 1)), 2),
                       "two_or_less_pct": round(100.0 * float(np.mean((loads > 20.0).sum(axis=1) <= 2)), 2),
                       "airborne_pct": round(100.0 * float(np.mean((loads > 20.0).sum(axis=1) == 0)), 2)}
    rows = rec.rows
    ts = {c: [round(float(r.get(c, 0.0)), 4) for r in rows] for c in TS_COLS}
    for kk, arr in extra.items():
        ts[kk] = np.round(np.stack(arr), 4).tolist()
    # scenario-specific measures
    spec = {"launch_pitch_deg": round(launch_pitch, 2)}
    v = np.array(ts["v_fwd"])
    if scenario["kind"] == "brake" and t_stop_cmd is not None:
        i0 = int(t_stop_cmd / dt)
        spec.update(stop_cmd_s=round(t_stop_cmd, 2), speed_at_stop_cmd=round(float(v[min(i0, len(v) - 1)]), 2),
                    stop_time_s=None if t_stopped is None else round(t_stopped - t_stop_cmd, 2),
                    stop_distance_m=round(float(ts["x"][-1] - x_stop_cmd), 2) if t_stopped else None,
                    brake_pitch_max_deg=round(float(np.max(np.abs(ts["pitch_deg"][i0:]))), 2),
                    brake_tilt_max_deg=round(float(np.max(ts["tilt_deg"][i0:])), 2))
    if scenario["kind"] == "turn":
        cmdw, w = np.array(ts["cmd_wz"]), np.array(ts["wz_b"])
        on = np.abs(cmdw) > 0.1
        if on.any():
            spec.update(yaw_rate_track_err=round(float(np.mean(np.abs(w[on] - cmdw[on]))), 3),
                        turn_roll_max_deg=round(float(np.max(np.abs(np.array(ts["roll_deg"])[on]))), 2))
    if scenario["kind"] in ("lateral", "spin", "maneuver"):
        # tracking after each command change has had 1 s to settle; segments at near-zero forward command only
        cvx, cvy, cwz = (np.array(ts[c]) for c in ("cmd_vx", "cmd_vy", "cmd_wz"))
        vxb, vyb, wzb = (np.array(ts[c]) for c in ("vx_b", "vy_b", "wz_b"))
        cmdv = np.stack([cvx, cvy, cwz], 1)
        change = np.r_[0, np.nonzero(np.any(np.diff(cmdv, axis=0) != 0, axis=1))[0] + 1]
        since = np.zeros(len(cvx))
        for i, c0 in enumerate(change):
            c1 = change[i + 1] if i + 1 < len(change) else len(cvx)
            since[c0:c1] = np.arange(c1 - c0) * dt
        settled = since >= 1.0
        lat = settled & (np.abs(cvy) > 0.05) & (np.abs(cvx) < 0.5) & (np.abs(cwz) < 0.05)
        spin = settled & (np.abs(cwz) > 0.05) & (np.abs(cvx) < 0.5) & (np.abs(cvy) < 0.05)
        yaw = np.unwrap(np.radians(np.array(ts["yaw_rel_deg"])))
        px, py = np.array(ts["x"]), np.array(ts["y"])
        seg_start = np.zeros(len(cvx), int)               # index where each sample's command segment began
        for i, c0 in enumerate(change):
            c1 = change[i + 1] if i + 1 < len(change) else len(cvx)
            seg_start[c0:c1] = c0
        if lat.any():
            # heading drift relative to the start of each sideways segment (a preceding spin is not drift)
            spec.update(lateral_track_rmse=round(float(np.sqrt(np.mean((vyb[lat] - cvy[lat]) ** 2))), 3),
                        lateral_speed_ratio=round(float(np.mean(np.abs(vyb[lat])) / np.mean(np.abs(cvy[lat]))), 3),
                        lateral_fwd_leak=round(float(np.mean(np.abs(vxb[lat]))), 3),
                        lateral_yaw_drift_deg=round(float(np.degrees(np.max(np.abs(yaw[lat] - yaw[seg_start[lat]])))), 2))
        if spin.any():
            # position drift relative to where each spin segment started (earlier sideways travel is not drift)
            spec.update(yaw_rate_track_err=round(float(np.mean(np.abs(wzb[spin] - cwz[spin]))), 3),
                        yaw_track_rmse=round(float(np.sqrt(np.mean((wzb[spin] - cwz[spin]) ** 2))), 3),
                        spin_rate_ratio=round(float(np.mean(np.abs(wzb[spin])) / np.mean(np.abs(cwz[spin]))), 3),
                        spin_pos_drift_m=round(float(np.max(np.hypot(px[spin] - px[seg_start[spin]],
                                                                     py[spin] - py[seg_start[spin]]))), 3))
        spec["maneuver_tilt_max_deg"] = round(float(np.max(ts["tilt_deg"])), 2)
    if scenario["kind"] == "stand":
        xy = np.hypot(np.array(ts["x"]), np.array(ts["y"]))
        spec.update(stand_drift_m=round(float(xy[-1]), 3),
                    stand_joint_speed_rms=round(float(np.sqrt(np.mean(np.square(np.array(ts["dq"])[:, [i for i in range(16) if i % 4 != 3]])))), 3))
    meta = {"policy": str(Path(policy).resolve()), "policy_sha": sha16(policy), "label": label,
            "scenario": scenario, "motor": motor, "world_path": world, "world_key": world_key,
            "vx_max": vx_max, "dt": dt, "sim_dt": float(sim.model.opt.timestep), "n_dyn": n_dyn,
            "frames": len(frames), "end_reason": end_reason, "wall_s": round(wall, 1),
            "joint_names": rec.limits and [L["name"] for L in rec.limits], "joint_kinds": kinds,
            "limits": rec.limits, "created": time.strftime("%Y-%m-%d %H:%M:%S")}
    (out / "meta.json").write_text(dumps(meta, indent=1))
    (out / "metrics.json").write_text(dumps({"end_reason": end_reason, "drivelab": summ, "monitor": mres,
                                             "scenario": spec}, indent=1))
    (out / "timeseries.json").write_text(dumps(ts))
    (out / "actuator.json").write_text(dumps(mon.actuator()))
    (out / "scene.json").write_text(dumps(scene))
    arr = np.stack(frames).astype("<f4")
    (out / "replay.bin").write_bytes(np.array([arr.shape[0], n_dyn], "<u4").tobytes() + arr.tobytes())
    if verbose:
        print(f"[score] {scenario['name']}: {end_reason}, t100 {summ.get('time_to_finish_s')}, "
              f"vmax {summ.get('v_max_mps'):.2f}, self-contact {mres['self_collision']['contact_time_ms']} ms, "
              f"wall {wall:.0f}s", flush=True)
    return out
