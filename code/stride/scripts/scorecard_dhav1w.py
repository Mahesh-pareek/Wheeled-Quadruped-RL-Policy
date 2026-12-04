"""Team scorecard for DHAV-1W high-speed policies.

A fixed, deterministic battery that mirrors what the problem statement says is
judged, so two checkpoints can be compared on one number (plus the parts that
make it up). It reuses the repo's sim2sim controller (``eval_policy_dhav1w``),
so the policy sees exactly the deploy.yaml contract it will see on scoring.

What is tested (all in the 2 kHz eval MJCF, policy at 50 Hz):

  1. SPEED LADDER   flat, nominal. Stand 0.5 s, ramp the forward command over
                    1 s, hold 10 s, with a simple "driver" steering to hold the
                    lane. The fastest command that finishes without falling
                    (and with peak tilt under TILT_MARGIN) is the policy's
                    OPERATING COMMAND -- what a driver would hold in the dash.
  2. 100 m DASH     from standing at the operating command, under 7 conditions:
                    nominal; 5 kg payload with COM at +14 cm z and three x/y
                    offsets of 7 cm; low friction; 10 cm bump lane; and a
                    combined 10 kg stress case. The 10 kg case is recorded as a
                    diagnostic only because the brief assigns it no points.
  3. PUSHES         250 N for 0.1 s (the rule-book push), left/right/front/back,
                    while cruising at 50% and 100% of the operating command,
                    and supplemental 10 kg left/right cases. The 10 kg cases
                    are logged but excluded from score and safety gate.
  4. YAW AT SPEED   cruising at the operating command, wz = +-0.5 and +-1.0
                    for 3 s. Score = achieved/commanded yaw rate (capped at 1)
                    times survival.
  5. TRACKING       hidden-sim proxy: fixed vx / vy / wz commands, 8 s each,
                    exp(-err^2 / 0.25) kernel on the steady-state error.

A FALL is: absolute roll or pitch >= 70 deg, any modeled robot self-contact,
trunk-ground contact, base below 0.12 m, or non-finite state. These are
quantitative proxies; subjective erratic-motion judging needs human review.

One challenge-aligned technical proxy (out of 100):
    dash quality = mean(0.5 * normalized speed + 0.5 * signed-COT quality)
    sim quality  = mean(push pass rate, yaw score, tracking score, harsh-dash
                        survival)
    technical points = 60 * dash quality + 25 * sim quality
    total = 100 * technical points / 85, unless the safety gate fails (then 0)
The 60/25 categories follow the problem statement. Its exact speed/COT split is
not published, so the equal split and normalizations are transparent local
assumptions. The 5% novelty and 10% report portions are not simulator scores.

Usage::

    python scripts/scorecard_dhav1w.py --policy logs/.../model_5000.pt
    python scripts/scorecard_dhav1w.py --policy a.pt b.pt c.pt     # leaderboard
    python scripts/scorecard_dhav1w.py --leaderboard                # from cache
    python scripts/scorecard_dhav1w.py --policy a.pt --quick        # fewer runs

Results: analysis/scorecard/<run>__<ckpt>/{scorecard.json,runs.csv} and
analysis/scorecard/leaderboard.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
if os.name == "nt":
    # sim2sim_mujoco_dhav1w sets MUJOCO_GL=egl when DISPLAY is unset (a Linux
    # assumption); on Windows 'egl' is invalid and the spawned workers inherit
    # it. A dummy DISPLAY skips that branch; we never render.
    os.environ.pop("MUJOCO_GL", None)
    os.environ.setdefault("DISPLAY", ":0")
import numpy as np

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO = _SCRIPT_DIR.parent
sys.path.insert(0, str(_SCRIPT_DIR))

import mujoco  # noqa: E402

import _scene_builder as scenebuild  # noqa: E402
import eval_policy_dhav1w as ev  # noqa: E402
import sim2sim_mujoco_dhav1w as drv  # noqa: E402

NUM_JOINTS = drv.NUM_JOINTS
WHEEL_COLS = drv.WHEEL_COLUMN_IDX
OUT_ROOT = _REPO / "analysis" / "scorecard"
SCENE_DIR = scenebuild.ROBOT_XML_DIR  # scenes must sit next to dhav1w.xml (include path)

# ----------------------------------------------------------------- settings
DASH_POINTS = 60.0
SIM_POINTS = 25.0
BACKTESTED_POINTS = DASH_POINTS + SIM_POINTS
V_NORM = 4.0            # dash avg speed that earns full dash points [m/s]
FALL_TILT_DEG = 70.0    # hardware safety trip
TILT_MARGIN_DEG = 45.0  # operating command must stay under this peak tilt
MIN_BASE_Z = 0.12
PUSH_N, PUSH_S = 250.0, 0.1
DASH_DIST = 100.0
DASH_TIMEOUT = 120.0    # s; slower than 0.83 m/s average = DNF
LANE_HALF = 5.0         # m; a dash that strays further from y=0 is out of its lane = DNF
                        # (also the half-width of the bump strip)
LADDER = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
NOMINAL_MU = 0.8
# Training sensor-noise levels (env_cfgs.py), used by the stress dash.
NOISE = {"ang_vel": 0.2, "grav": 0.05, "jpos": 0.01, "jvel": 0.5}


# ----------------------------------------------------------------- scenes
def _bump_lane_scene(height: float, seed: int = 0) -> Path:
    """Flat floor + a 1..115 m x +-5 m field of half-buried spheres (as the
    repo's 'uneven' scene, but long enough for a dash)."""
    name = f"scene_scorecard_lane_h{int(round(height * 100)):02d}.xml"
    path = SCENE_DIR / name
    if path.exists():
        return path
    rng = np.random.default_rng(seed)
    spacing, rad = 0.55, 0.28
    bumps, k = [], 0
    for x in np.arange(1.5, 115.0, spacing):
        for y in np.arange(-5.0, 5.0 + 1e-9, spacing):
            px = x + rng.uniform(-0.35, 0.35) * spacing
            py = y + rng.uniform(-0.35, 0.35) * spacing
            h = rng.uniform(0.35, 1.0) * height
            r = rad * rng.uniform(0.8, 1.4)
            bumps.append(f'    <geom name="bump_{k}" type="sphere" size="{r:.3f}" '
                         f'pos="{px:.3f} {py:.3f} {h - r:.4f}" material="stair" '
                         f'contype="1" conaffinity="1"/>')
            k += 1
    xml = (scenebuild._scene_header("dhav1w_scorecard_lane")
           + "  <worldbody>\n" + scenebuild._SCENE_LIGHT + scenebuild._FLOOR_GEOM
           + "\n".join(bumps) + "\n  </worldbody>\n</mujoco>\n")
    return scenebuild.write_scene(xml, name)


def _scene_path(terrain: str) -> Path:
    if terrain == "flat":
        # resolve_scene() REWRITES the file on every call, so parallel workers
        # would read it half-written. The parent builds it once (evaluate()).
        p = SCENE_DIR / "scene_flat.xml"
        return p if p.exists() and p.stat().st_size else scenebuild.resolve_scene("flat")
    if terrain.startswith("lane"):
        return _bump_lane_scene(float(terrain.split(":")[1]))
    raise ValueError(terrain)


def _load(terrain: str, payload_kg: float, payload_pos, mu: float) -> mujoco.MjModel:
    spec = mujoco.MjSpec.from_file(str(_scene_path(terrain)))
    if payload_kg:
        body = spec.body("base").add_body(name="sc_payload", pos=list(payload_pos))
        g = body.add_geom(name="sc_payload_geom", type=mujoco.mjtGeom.mjGEOM_BOX,
                          size=[0.10, 0.08, 0.05], contype=0, conaffinity=0)
        g.mass = float(payload_kg)
    model = spec.compile()
    # The evaluator's terrain geoms have higher contact priority than wheels.
    # Set the world-side coefficient so these scorecard conditions reach the
    # actual contacts under MuJoCo's priority rule.
    world_geoms = model.geom_bodyid == 0
    model.geom_friction[world_geoms, 0] = mu
    return model


def _roll_pitch_deg(rot):
    """Return body roll and pitch in degrees from body-to-world rotation."""
    roll = math.atan2(float(rot[2, 1]), float(rot[2, 2]))
    pitch = math.asin(max(-1.0, min(1.0, -float(rot[2, 0]))))
    return math.degrees(roll), math.degrees(pitch)


def _has_self_contact(model, data):
    """True when any active contact pair joins two robot-owned geoms."""
    for contact in data.contact[:data.ncon]:
        if model.geom_bodyid[contact.geom1] != 0 and model.geom_bodyid[contact.geom2] != 0:
            return True
    return False


# ----------------------------------------------------------------- worker
_RT = None
_MODELS: dict = {}


def _init_worker(policy_path: str):
    global _RT
    import torch
    torch.set_num_threads(1)
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        ap = argparse.ArgumentParser()
        ev.add_actuator_args(ap)  # same defaults as eval_policy_dhav1w (DC motor law)
        _RT = ev.build_runtime("sc", policy_path, None, False, None,
                               actuator_args=ap.parse_args([]))


def _yaw_of(q):
    w, x, y, z = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def run_episode(job: dict) -> dict:
    """One rollout. job keys: name, kind, terrain, payload_kg, payload_pos, mu,
    cmd_vx, duration, ramp, stand, steer, wz_events [(t0,t1,wz)], vy, push
    (t0, dir_body xyz), delay_ticks, noise, stop_at_x."""
    import torch
    rt = _RT
    key = (job["terrain"], job["payload_kg"], tuple(job["payload_pos"]), job["mu"])
    if key not in _MODELS:
        m = _load(*key)
        _MODELS[key] = (m, mujoco.MjData(m), ev.index_model(m))
    model, data, idx = _MODELS[key]
    rng = np.random.default_rng(job.get("seed", 0))

    sim_dt = model.opt.timestep
    dec = max(1, int(round(rt.policy_dt / sim_dt)))
    pos_mask = np.array([k == "position" for k in rt.per_joint_kind], dtype=bool)
    qi = np.asarray(idx.qpos_idx, dtype=int)
    di = np.asarray(idx.dof_idx, dtype=int)
    base = idx.base_id
    trunk_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "trunk_collision")
    pose_cmd = np.asarray(job.get("pose", rt.cmd_pose), dtype=np.float32)

    mujoco.mj_resetData(model, data)
    if hasattr(rt.policy, "reset"):
        rt.policy.reset()
    qa = idx.floating_base_qadr
    data.qpos[qa + 2] = rt.spawn_z
    data.qpos[qa + 3] = 1.0
    data.qpos[qi] = rt.default_joint_pos
    if job.get("initial_joint_jitter", 0.0):
        jitter = float(job["initial_joint_jitter"])
        data.qpos[qi[pos_mask]] += rng.uniform(-jitter, jitter, int(pos_mask.sum()))
        data.qpos[qa + 2] += rng.uniform(0.0, 0.005)
    mujoco.mj_forward(model, data)

    hist = np.zeros(rt.num_obs_history, dtype=np.float32)
    primed = False
    last_action = np.zeros(NUM_JOINTS, dtype=np.float32)
    targets = rt.default_joint_pos.copy()
    targets[[i for i in range(NUM_JOINTS) if rt.per_joint_kind[i] == "velocity"]] = 0.0
    pending = []  # delayed action queue
    delay = int(job.get("delay_ticks", 0))

    T = job["duration"]
    steps = int(T / sim_dt)
    push = job.get("push")
    push_f = None
    t_cross = None
    lost_lane = False
    peak_tilt = 0.0
    max_roll_abs = 0.0
    max_pitch_abs = 0.0
    self_collision = False
    fell = False
    fall_t = None
    fall_reason = None
    start_x = float(data.xpos[base, 0])
    energy_abs = 0.0
    energy_signed = 0.0
    energy_finite = True
    finish_energy_abs = None
    finish_energy_signed = None
    log_t, log_vx, log_vy, log_wz, log_x, log_y = [], [], [], [], [], []
    diagnostics = bool(job.get("gait_diagnostics", False))
    joint_work_abs = np.zeros(NUM_JOINTS)
    joint_work_signed = np.zeros(NUM_JOINTS)
    diagnostic_q, diagnostic_dq, diagnostic_contacts = [], [], []
    log_pose = []
    guard_observations = []
    wheel_geoms = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"{leg}_wheel_collision")
                   for leg in ("FL", "FR", "RL", "RR")} if diagnostics else set()
    cmd = np.zeros(3, dtype=np.float32)

    for step in range(steps):
        t = step * sim_dt
        if step % dec == 0:
            for t0, t1, pose_value in job.get("pose_events", []):
                if t0 <= t < t1:
                    pose_cmd = np.asarray(pose_value, dtype=np.float32)
            jpos = data.qpos[qi].astype(np.float32)
            jvel = data.qvel[di].astype(np.float32)
            rot = drv._rot_from_quat(data.xquat[base])
            grav = (rot.T @ np.array([0.0, 0.0, -1.0])).astype(np.float32)
            angv = (rot.T @ data.cvel[base][:3]).astype(np.float32)
            linv = drv.root_link_lin_vel_b(data, base, rot)
            px, py, pz = data.xpos[base]
            psi = _yaw_of(data.xquat[base])

            # --- command (driver)
            stand, ramp = job.get("stand", 0.5), job.get("ramp", 1.0)
            if t < stand:
                vx = 0.0
            elif t < stand + ramp:
                vx = job["cmd_vx"] * (t - stand) / ramp
            else:
                vx = job["cmd_vx"]
            for (t0, t1, commanded_vx) in job.get("vx_events", []):
                if t0 <= t < t1:
                    vx = commanded_vx
            wz = 0.0
            if job.get("steer"):
                # Hold the x-axis lane: aim back toward y=0, P on heading.
                want = max(-0.3, min(0.3, -0.3 * py))
                err = (want - psi + math.pi) % (2 * math.pi) - math.pi
                wz = max(-0.6, min(0.6, 2.0 * err))
            for (t0, t1, w) in job.get("wz_events", []):
                if t0 <= t < t1:
                    wz = w
            cmd[:] = (vx, job.get("vy", 0.0), wz)

            log_t.append(t); log_vx.append(float(linv[0])); log_vy.append(float(linv[1]))
            log_wz.append(float(angv[2])); log_x.append(float(px)); log_y.append(float(py))
            if "pose" in job or "pose_events" in job:
                roll_deg_now, pitch_deg_now = _roll_pitch_deg(rot)
                log_pose.append([float(pz), math.radians(pitch_deg_now), math.radians(roll_deg_now)])
            if diagnostics:
                diagnostic_q.append(jpos.copy())
                diagnostic_dq.append(jvel.copy())
                touching = set()
                for contact in data.contact[:data.ncon]:
                    if contact.geom1 in wheel_geoms and model.geom_bodyid[contact.geom2] == 0:
                        touching.add(contact.geom1)
                    if contact.geom2 in wheel_geoms and model.geom_bodyid[contact.geom1] == 0:
                        touching.add(contact.geom2)
                diagnostic_contacts.append(len(touching))
            if job.get("stop_at_x"):
                if abs(py) > LANE_HALF:
                    lost_lane = True
                    break

            # --- observation (mirrors ev.rollout)
            jrel = jpos - rt.default_joint_pos
            jrel[WHEEL_COLS] = 0.0
            o_ang, o_grav, o_jpos, o_jvel = angv, grav, jrel, jvel
            if job.get("noise"):
                o_ang = angv + rng.uniform(-1, 1, 3) * NOISE["ang_vel"]
                o_grav = grav + rng.uniform(-1, 1, 3) * NOISE["grav"]
                o_jpos = jrel + rng.uniform(-1, 1, NUM_JOINTS) * NOISE["jpos"]
                o_jpos[WHEEL_COLS] = 0.0
                o_jvel = jvel + rng.uniform(-1, 1, NUM_JOINTS) * NOISE["jvel"]

            def term(n, raw, s=1.0):
                c = rt.term_clips.get(n)
                if c is not None:
                    raw = np.clip(raw, c[0], c[1])
                return raw * s
            parts = [term("velocity_commands", cmd), term("base_ang_vel", o_ang, rt.ang_vel_scale),
                     term("projected_gravity", o_grav), term("joint_pos_rel", o_jpos),
                     term("joint_vel_rel", o_jvel, rt.joint_vel_scale),
                     term("last_action", last_action)]
            if rt.has_pose_cmd:
                parts.append(term("pose_commands", pose_cmd))
            cur = np.concatenate(parts).astype(np.float32)
            if not primed and rt.backfill_history:
                hist = np.tile(cur, rt.num_obs_history // rt.num_one_step_obs)
            else:
                hist = np.concatenate([cur, hist[: rt.num_obs_history - rt.num_one_step_obs]])
            primed = True
            if not rt.is_v2:
                hist = np.clip(hist, -100, 100)
            net_in = drv._policy_input(hist.astype(np.float32), rt.history_layout,
                                       rt.num_one_step_obs, rt.has_pose_cmd)
            if job.get("guard_diagnostics"):
                gravity_history = net_in[36:54].reshape(6,3)
                gyro_history = net_in[18:36].reshape(6,3) / .25
                prediction = gravity_history[:-1] + .02 * np.cross(gravity_history[:-1], gyro_history[:-1])
                guard_observations.append([float(np.linalg.norm(prediction-gravity_history[1:],axis=1).max()),
                    float(np.linalg.norm(gravity_history[-1,:2])), float(np.linalg.norm(gyro_history[-1,:2]))])
            with torch.no_grad():
                x = torch.from_numpy(net_in).unsqueeze(0)
                # Stock rsl-rl MLP checkpoint or a TorchScript policy export.
                a = rt.policy.act_inference(x) if rt.kind == "mlp" else rt.policy(x)
            act = a.squeeze(0).numpy().astype(np.float32)
            if not np.all(np.isfinite(act)):
                fell, fall_t, fall_reason = True, t, "non_finite_action"
                break
            if rt.raw_action_clip is not None:
                act = np.clip(act, -rt.raw_action_clip, rt.raw_action_clip)
            last_action = act.copy()
            pending.append(act)
            applied = pending.pop(0) if len(pending) > delay else np.zeros(NUM_JOINTS, np.float32)
            for ai in range(NUM_JOINTS):
                j = int(rt.action_to_joint[ai])
                if rt.per_joint_kind[j] == "position":
                    v = rt.default_joint_pos[j] + applied[ai] * rt.per_joint_scale[j]
                else:
                    v = applied[ai] * rt.per_joint_scale[j]
                targets[j] = min(max(v, rt.target_lo[j]), rt.target_hi[j])

            # --- push (world-frame force from a body-frame direction)
            if push is not None:
                t0, d = push
                if t0 <= t < t0 + PUSH_S:
                    push_f = rot @ (np.asarray(d, dtype=float) * PUSH_N)
                else:
                    push_f = None
            data.xfrc_applied[base, :3] = 0.0 if push_f is None else push_f

        previous_x = float(data.xpos[base, 0])
        previous_energy_abs = energy_abs
        previous_energy_signed = energy_signed
        q = data.qpos[qi]
        dq = data.qvel[di]
        tau = np.where(pos_mask, rt.kp * (targets - q) - rt.kd * dq, rt.kd * (targets - dq))
        tau = rt.actuator.clip(tau, dq)[0]
        data.ctrl[idx.act_idx] = np.where(np.isfinite(tau), tau, 0.0)
        mujoco.mj_step(model, data)
        energy = tau * data.qvel[di]
        if np.isfinite(energy).all():
            energy_abs += float(np.abs(energy).sum()) * sim_dt
            energy_signed += float(energy.sum()) * sim_dt
            if diagnostics:
                joint_work_abs += np.abs(energy) * sim_dt
                joint_work_signed += energy * sim_dt
        else:
            energy_finite = False

        # Evaluate safety at physics rate, including self-contact and the
        # clarified independent roll/pitch limits.
        rot_after = drv._rot_from_quat(data.xquat[base])
        roll_deg, pitch_deg = _roll_pitch_deg(rot_after)
        max_roll_abs = max(max_roll_abs, abs(roll_deg))
        max_pitch_abs = max(max_pitch_abs, abs(pitch_deg))
        peak_tilt = max(peak_tilt, abs(roll_deg), abs(pitch_deg))
        trunk_hit = any(
            (c.geom1 == trunk_gid and model.geom_bodyid[c.geom2] == 0)
            or (c.geom2 == trunk_gid and model.geom_bodyid[c.geom1] == 0)
            for c in data.contact[:data.ncon]
        )
        self_collision = _has_self_contact(model, data)
        if abs(roll_deg) >= FALL_TILT_DEG or abs(pitch_deg) >= FALL_TILT_DEG:
            fall_reason = "tilt_limit"
        elif self_collision:
            fall_reason = "self_collision"
        elif trunk_hit:
            fall_reason = "trunk_ground_contact"
        elif float(data.xpos[base, 2]) < MIN_BASE_Z:
            fall_reason = "base_below_minimum"
        elif not (np.isfinite(data.qpos).all() and np.isfinite(data.qvel).all()
                  and np.isfinite(data.xpos[base]).all()):
            fall_reason = "non_finite_state"
        if fall_reason is not None:
            fell, fall_t = True, t + sim_dt
            break

        target_x = job.get("stop_at_x")
        current_x = float(data.xpos[base, 0])
        if target_x is not None and previous_x < target_x <= current_x:
            fraction = (target_x - previous_x) / max(current_x - previous_x, 1e-12)
            t_cross = t + fraction * sim_dt
            finish_energy_abs = previous_energy_abs + fraction * (energy_abs - previous_energy_abs)
            finish_energy_signed = previous_energy_signed + fraction * (energy_signed - previous_energy_signed)
            break

    data.xfrc_applied[base, :3] = 0.0
    tt = np.asarray(log_t)
    vx = np.asarray(log_vx)
    wzl = np.asarray(log_wz)
    vyl = np.asarray(log_vy)
    res = {k: job[k] for k in ("name", "kind", "cmd_vx")}
    res["score_included"] = bool(job.get("score_included", True))
    end_x = float(data.xpos[base, 0])
    progress = max(0.0, end_x - start_x)
    cot_abs = (energy_abs / (idx.mass * 9.81 * progress)
               if energy_finite and progress >= 0.1 else None)
    cot_signed = (energy_signed / (idx.mass * 9.81 * progress)
                  if energy_finite and progress >= 0.1 else None)
    cot_abs_100m = (finish_energy_abs / (idx.mass * 9.81 * DASH_DIST)
                    if energy_finite and finish_energy_abs is not None else None)
    cot_signed_100m = (finish_energy_signed / (idx.mass * 9.81 * DASH_DIST)
                       if energy_finite and finish_energy_signed is not None else None)
    res["self_contact_pairs"] = [[mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, c.geom1),
                                   mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, c.geom2)]
                                  for c in data.contact[:data.ncon]
                                  if self_collision and model.geom_bodyid[c.geom1] != 0 and model.geom_bodyid[c.geom2] != 0]
    res.update(fell=fell, fall_t=fall_t, fall_reason=fall_reason,
               self_collision=self_collision, peak_tilt_deg=peak_tilt,
               max_roll_abs_deg=max_roll_abs, max_pitch_abs_deg=max_pitch_abs,
               mechanical_energy_abs_J=energy_abs if energy_finite else None,
               mechanical_energy_signed_J=energy_signed if energy_finite else None,
               useful_progress_m=progress, mass_kg=idx.mass,
               cot_abs=cot_abs, cot_signed=cot_signed,
               cot_abs_100m=cot_abs_100m, cot_signed_100m=cot_signed_100m,
               x_end=end_x,
               max_abs_y=float(np.max(np.abs(log_y))) if log_y else 0.0,
               max_vx=float(np.max(vx)) if len(vx) else 0.0)
    # steady window: last 4 s of logged data
    w = tt >= (tt[-1] - 4.0) if len(tt) else np.array([], bool)
    res["steady_vx"] = float(np.mean(vx[w])) if w.any() else 0.0
    forward_velocity = np.diff(np.asarray(log_x)) / np.maximum(np.diff(tt), 1e-9)
    world_window = tt[1:] >= (tt[-1] - 4.0) if len(tt) > 1 else np.array([], bool)
    res["steady_forward_world_mps"] = float(np.mean(forward_velocity[world_window])) if world_window.any() else 0.0
    res["elapsed_sim_s"] = float(data.time)
    window = max(1, int(round(1.0 / rt.policy_dt)))
    res["top_forward_1s_mps"] = (float(np.max(np.convolve(forward_velocity,
        np.ones(window) / window, mode="valid"))) if len(forward_velocity) >= window else None)
    res["terminal_lateral_m"] = float(data.xpos[base, 1])
    res["terminal_yaw_rad"] = float(_yaw_of(data.xquat[base]))
    res["sim_dt"] = float(sim_dt)
    if guard_observations:
        res["guard_observation_quantiles"] = {"columns":["innovation","tilt","angular_rate"],
            "quantiles":[.5,.9,.99,1.0], "values":np.quantile(guard_observations,[.5,.9,.99,1.0],axis=0).tolist()}
    if "pose" in job and w.any():
        res["pose_command"] = pose_cmd.tolist()
        res["mean_pose_z_pitch_roll"] = np.mean(np.asarray(log_pose)[w], axis=0).tolist()
    if "pose_events" in job:
        res["pose_segments"] = []
        for t0, t1, target in job["pose_events"]:
            mask = (tt >= t0 + 1.0) & (tt < t1)
            res["pose_segments"].append({"start_s": t0, "end_s": t1, "command": target,
                "mean_pose_z_pitch_roll": np.mean(np.asarray(log_pose)[mask], axis=0).tolist() if mask.any() else None})
    if diagnostics and w.any():
        dq = np.asarray(diagnostic_dq)[w]
        q = np.asarray(diagnostic_q)[w]
        contacts = np.asarray(diagnostic_contacts)[w]
        res["gait_diagnostics"] = {
            "window": "last four seconds for kinematics and contacts; whole episode for work",
            "leg_joint_velocity_rms_rad_s": float(np.sqrt(np.mean(dq[:, pos_mask] ** 2))),
            "leg_joint_range_rad": np.ptp(q[:, pos_mask], axis=0).tolist(),
            "wheel_joint_velocity_rms_rad_s": float(np.sqrt(np.mean(dq[:, ~pos_mask] ** 2))),
            "leg_abs_work_J": float(joint_work_abs[pos_mask].sum()),
            "wheel_abs_work_J": float(joint_work_abs[~pos_mask].sum()),
            "leg_signed_work_J": float(joint_work_signed[pos_mask].sum()),
            "wheel_signed_work_J": float(joint_work_signed[~pos_mask].sum()),
            "leg_abs_work_fraction": float(joint_work_abs[pos_mask].sum() / max(joint_work_abs.sum(), 1e-9)),
            "all_wheels_airborne_fraction": float(np.mean(contacts == 0)),
            "mean_wheels_touching_ground": float(np.mean(contacts)),
            "work_note": "Mechanical joint work; not electrical energy or a direct measure of propulsive contribution",
        }
    if job["kind"] == "dash":
        res["dash_time"] = t_cross
        res["lost_lane"] = lost_lane
        res["dash_avg_v"] = (DASH_DIST / t_cross) if (t_cross and not fell) else 0.0
    if job["kind"] == "yaw":
        t0, t1, wcmd = job["wz_events"][0]
        m = (tt >= t0 + 1.0) & (tt < t1)
        got = float(np.mean(wzl[m])) if m.any() else 0.0
        res["wz_cmd"], res["wz_got"] = wcmd, got
        res["yaw_score"] = 0.0 if fell else max(0.0, min(1.0, got / wcmd))
        res["speed_kept"] = float(np.mean(vx[m]) / job["cmd_vx"]) if m.any() else 0.0
    if job["kind"] == "track":
        m = tt >= 3.0
        ex = vx[m] - job["cmd_vx"]; ey = vyl[m] - job.get("vy", 0.0)
        ez = wzl[m] - job["wz_events"][0][2] if job.get("wz_events") else wzl[m]
        lin = float(np.mean(np.exp(-(ex ** 2 + ey ** 2) / 0.25))) if m.any() else 0.0
        ang = float(np.mean(np.exp(-(ez ** 2) / 0.25))) if m.any() else 0.0
        res["track_score"] = 0.0 if fell else 0.5 * (lin + ang)
        res["tracking_mean_velocity_b"] = ([float(np.mean(vx[m])), float(np.mean(vyl[m])), float(np.mean(wzl[m]))]
                                          if m.any() else None)
        res["tracking_rmse"] = ([float(np.sqrt(np.mean(error ** 2))) for error in (ex, ey, ez)]
                                if m.any() else None)
    if job["kind"] == "transition":
        segments = []
        for t0, t1, commanded_vx in job["vx_events"]:
            mask = (tt >= t0 + min(1.0, (t1 - t0) / 2.0)) & (tt < t1)
            segments.append({"start_s": t0, "end_s": t1, "command_mps": commanded_vx,
                "vx_rmse": float(np.sqrt(np.mean((vx[mask] - commanded_vx) ** 2))) if mask.any() else None,
                "vy_rms": float(np.sqrt(np.mean(vyl[mask] ** 2))) if mask.any() else None})
        res["transition_segments"] = segments
    return res


# ----------------------------------------------------------------- batteries
def _job(name, kind, cmd_vx, duration, **kw):
    j = dict(name=name, kind=kind, cmd_vx=cmd_vx, duration=duration, terrain="flat",
             payload_kg=0.0, payload_pos=(0.0, 0.0, 0.0), mu=NOMINAL_MU,
             score_included=kind != "ladder")
    j.update(kw)
    return j


def ladder_jobs(quick):
    lad = LADDER[::2] if quick else LADDER
    return [_job(f"ladder_{v:g}", "ladder", v, 11.5, steer=True) for v in lad]


def operating_candidates(ladder):
    """Safe ladder rungs, fastest steady speed first. The driver tries them in
    this order and keeps the first that completes the nominal 100 m dash --
    a real driver backs off when the robot cannot hold the lane at full stick."""
    safe = [r for r in ladder if not r["fell"] and r["peak_tilt_deg"] <= TILT_MARGIN_DEG]
    return sorted(safe, key=lambda r: -r["steady_vx"])


def main_jobs(v, quick):
    P5, P10 = 5.0, 10.0
    def dash(name, score_included=True, **kw):
        return _job(name, "dash", v, DASH_TIMEOUT, steer=True,
                    stop_at_x=DASH_DIST, score_included=score_included, **kw)
    jobs = [
        dash("dash_nominal"),
        dash("dash_5kg_center", payload_kg=P5, payload_pos=(0.0, 0.0, 0.14)),
        dash("dash_5kg_front_left", payload_kg=P5, payload_pos=(0.07, 0.07, 0.14)),
        dash("dash_5kg_rear_right", payload_kg=P5, payload_pos=(-0.07, -0.07, 0.14)),
        dash("dash_mu0.4", mu=0.4),
        dash("dash_bumps10cm", terrain="lane:0.10"),
        dash("dash_stress_10kg", score_included=False, payload_kg=P10,
             payload_pos=(0.07, -0.07, 0.14), mu=0.5,
             delay_ticks=1, noise=True, seed=1),
    ]
    if quick:
        jobs = [jobs[0], jobs[1], jobs[4]]
    dirs = {"left": (0, 1, 0), "right": (0, -1, 0), "front": (1, 0, 0), "back": (-1, 0, 0)}
    for frac in ((1.0,) if quick else (0.5, 1.0)):
        for dn, d in dirs.items():
            jobs.append(_job(f"push_{dn}_{int(frac*100)}pct", "push", v * frac, 9.0,
                             push=(5.0, d)))
    for dn in ("left", "right"):
        jobs.append(_job(f"push_{dn}_10kg", "push", v, 9.0, push=(5.0, dirs[dn]),
                         payload_kg=P10, payload_pos=(0.0, 0.0, 0.14),
                         score_included=False))
    for w in ((1.0, -1.0) if quick else (0.5, -0.5, 1.0, -1.0)):
        jobs.append(_job(f"yaw_{w:+g}", "yaw", v, 8.0, wz_events=[(4.0, 7.0, w)]))
    track = [(-1.0, 0, 0), (0.5, 0, 0), (1.0, 0, 0), (2.0, 0, 0), (0, 0.5, 0), (0, -0.5, 0),
             (0, 1.0, 0), (0, 0, 1.0), (0, 0, -1.0), (1.0, 0, 0.5)]
    if quick:
        track = track[:4] + track[7:9]
    for (tx, ty, tw) in track:
        jobs.append(_job(f"track_{tx:g}_{ty:g}_{tw:g}", "track", tx, 8.0, vy=ty, ramp=0.0,
                         wz_events=[(0.0, 99.0, tw)] if tw else []))
    return jobs


# ----------------------------------------------------------------- scoring
def score(op, rows):
    scored_rows = [r for r in rows if r.get("score_included", True)]
    dash = [r for r in scored_rows if r["kind"] == "dash"]
    push = [r for r in scored_rows if r["kind"] == "push"]
    yaw = [r for r in scored_rows if r["kind"] == "yaw"]
    trk = [r for r in scored_rows if r["kind"] == "track"]
    nominal = next(r for r in dash if r["name"] == "dash_nominal")
    dash_v = float(np.mean([r["dash_avg_v"] for r in dash]))
    for row in dash:
        complete = row["dash_avg_v"] > 0 and row.get("cot_signed_100m") is not None
        row["dash_speed_quality"] = min(1.0, max(0.0, row["dash_avg_v"] / V_NORM)) if complete else 0.0
        cot = row.get("cot_signed_100m")
        row["dash_cot_quality"] = 1.0 / (1.0 + max(0.0, cot)) if complete else 0.0
        row["dash_quality"] = 0.5 * (row["dash_speed_quality"] + row["dash_cot_quality"])
    dash_speed_quality = float(np.mean([r["dash_speed_quality"] for r in dash]))
    dash_cot_quality = float(np.mean([r["dash_cot_quality"] for r in dash]))
    dash_quality = float(np.mean([r["dash_quality"] for r in dash]))
    harsh = [r for r in dash if r["name"] != "dash_nominal"]
    parts = {
        "push_pass": float(np.mean([not r["fell"] for r in push])),
        "yaw": float(np.mean([r["yaw_score"] for r in yaw])),
        "tracking": float(np.mean([r["track_score"] for r in trk])),
        "harsh_dash_survival": float(np.mean([r["dash_avg_v"] > 0 for r in harsh])),
    }
    sim = float(np.mean(list(parts.values())))
    safe = (nominal["dash_avg_v"] > 0) and all(not r["fell"] for r in push)
    dash_points = DASH_POINTS * dash_quality
    sim_points = SIM_POINTS * sim
    technical_points = dash_points + sim_points
    total = 100.0 * technical_points / BACKTESTED_POINTS if safe else 0.0
    return {
        "total": round(total, 2),
        "score_name": "Challenge-aligned technical proxy score (0–100)",
        "scorecard_version": 3,
        "operating_cmd": op["cmd_vx"], "ladder_top_steady_vx": op["steady_vx"],
        "dash_nominal_time_s": nominal["dash_time"] if nominal["dash_avg_v"] else None,
        "dash_nominal_avg_v": nominal["dash_avg_v"],
        "dash_mean_avg_v": dash_v,
        "dash_points_60": round(dash_points, 4),
        "sim_points_25": round(sim_points, 4),
        "technical_points_85": round(technical_points, 4),
        "dash_speed_quality": dash_speed_quality,
        "dash_cot_quality": dash_cot_quality,
        "dash_quality": dash_quality,
        "falls": int(sum(r["fell"] for r in rows)), "runs": len(rows),
        "scored_runs": len(scored_rows), "diagnostic_runs": len(rows) - len(scored_rows),
        "safety_gate": bool(safe), "sim_quality": sim, **parts,
        "dash_cot_abs_mean": float(np.mean([
            r["cot_abs"] for r in dash if r.get("cot_abs") is not None
        ])) if any(r.get("cot_abs") is not None for r in dash) else None,
        "dash_cot_signed_mean": float(np.mean([
            r["cot_signed"] for r in dash if r.get("cot_signed") is not None
        ])) if any(r.get("cot_signed") is not None for r in dash) else None,
        "dash_cot_abs_100m_mean": float(np.mean([
            r["cot_abs_100m"] for r in dash if r.get("cot_abs_100m") is not None
        ])) if any(r.get("cot_abs_100m") is not None for r in dash) else None,
        "dash_cot_signed_100m_mean": float(np.mean([
            r["cot_signed_100m"] for r in dash if r.get("cot_signed_100m") is not None
        ])) if any(r.get("cot_signed_100m") is not None for r in dash) else None,
    }


# ----------------------------------------------------------------- driver
def _pool(policy, workers):
    return ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                               initargs=(policy,))


def evaluate(policy: str, workers: int, quick: bool) -> dict:
    p = Path(policy).resolve()
    # exported/policy_N.pt -> name the result after the run, not "exported"
    run_dir = p.parent.parent if p.parent.name == "exported" else p.parent
    tag = f"{run_dir.name}__{p.stem}" + ("__quick" if quick else "")
    out = OUT_ROOT / tag
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    # Build scenes once, before workers race to write/read them.
    scenebuild.resolve_scene("flat")
    _bump_lane_scene(0.10)
    with _pool(str(p), workers) as ex:
        ladder = list(ex.map(run_episode, ladder_jobs(quick)))
        print(f"[sc] {tag}: ladder " + ", ".join(
            f"{r['cmd_vx']:g}->{r['steady_vx']:.2f}{'X' if r['fell'] else ''}" for r in ladder))
        cands = operating_candidates(ladder)
        # Nominal dash at each candidate, in parallel; take the fastest that finishes.
        trials = list(ex.map(run_episode, [main_jobs(c["cmd_vx"], True)[0] for c in cands]))
        op, backed_off = None, []
        for c, tr in zip(cands, trials):
            if tr["dash_avg_v"] > 0:
                op = c
                break
            why = "fell" if tr["fell"] else ("left lane" if tr["lost_lane"] else "timeout")
            backed_off.append(f"{c['cmd_vx']:g} ({why})")
        if backed_off:
            print("[sc] nominal dash failed at: " + ", ".join(backed_off))
        if op is None:
            rows = ladder + trials
            for row in rows:
                row["score_included"] = False
            res = {"policy": str(p), "tag": tag,
                   "score_name": "Challenge-aligned technical proxy score (0–100)",
                   "scorecard_version": 3, "total": 0.0,
                   "technical_points_85": 0.0, "dash_points_60": 0.0, "sim_points_25": 0.0,
                   "safety_gate": False, "falls": int(sum(r["fell"] for r in ladder + trials)),
                   "runs": len(rows), "scored_runs": 0, "diagnostic_runs": len(rows),
                   "note": "no ladder speed completes the nominal 100 m dash"}
        else:
            print(f"[sc] operating command {op['cmd_vx']:g} m/s (steady {op['steady_vx']:.2f})")
            rows = ladder + list(ex.map(run_episode, main_jobs(op["cmd_vx"], quick)))
            res = {"policy": str(p), "tag": tag, **score(op, [r for r in rows if r["kind"] != "ladder"]),
                   "backed_off_from": backed_off}
    res["wall_s"] = round(time.time() - t0, 1)
    res["quick_battery"] = bool(quick)
    res["score_definition"] = {
        "dash_quality": "mean over declared 100 m dashes of 0.5*speed_quality + 0.5*signed_COT_quality; failed dashes count as zero",
        "speed_quality": "min(1, dash average speed / 4.0 m/s)",
        "signed_COT_quality": "1 / (1 + max(signed COT over the completed 100 m, 0)); lower is better",
        "sim_quality": "mean(push pass rate, yaw tracking quality, command tracking quality, harsh dash survival)",
        "technical_points_85": "60*dash_quality + 25*sim_quality",
        "safety_gate": "nominal 100 m dash must finish and every score-included push must avoid instrumented safety failure; no additive safety points",
        "total": "0 if safety_gate fails, else 100*technical_points_85/85",
        "supplemental_cases": "10 kg payload runs are recorded as diagnostics and excluded from score components and the safety gate because the brief assigns them no evaluation points",
        "proxy_notice": "60/25 are the backtestable challenge categories; speed/COT split and normalizations are team assumptions. Novelty/report portions are not simulator-scored. This is not the organizer's hidden score.",
    }
    keys = sorted({k for r in rows for k in r})
    with open(out / "runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (out / "scorecard.json").write_text(json.dumps(res, indent=2))
    return res


LB_KEYS = ["tag", "total", "dash_nominal_time_s", "dash_nominal_avg_v", "dash_mean_avg_v",
           "dash_points_60", "sim_points_25", "dash_cot_signed_100m_mean",
           "operating_cmd", "falls", "safety_gate", "push_pass", "yaw", "tracking",
           "harsh_dash_survival"]


def leaderboard():
    def fmt(v):
        if isinstance(v, float):
            return f"{v:.2f}"
        return "-" if v is None else str(v)

    all_rows = [json.loads(p.read_text()) for p in OUT_ROOT.glob("*/scorecard.json")]
    current_rows = [r for r in all_rows if r.get("scorecard_version") == 3]
    for quick in (False, True):
        rows = [r for r in current_rows if bool(r.get("quick_battery")) is quick]
        rows.sort(key=lambda r: -r.get("total", 0))
        path = OUT_ROOT / ("leaderboard_quick.csv" if quick else "leaderboard.csv")
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=LB_KEYS, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        widths = [max(len(k), *(len(fmt(r.get(k))) for r in rows)) for k in LB_KEYS] if rows else []
        label = "quick leaderboard" if quick else "full leaderboard"
        print("\n" + label)
        if rows:
            print("  ".join(k.ljust(wd) for k, wd in zip(LB_KEYS, widths)))
            for r in rows:
                print("  ".join(fmt(r.get(k)).ljust(wd) for k, wd in zip(LB_KEYS, widths)))
        print(f"[sc] {label}: {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--policy", nargs="*", default=[])
    # Each worker imports torch (~1.5 GB committed on Windows); 3 fits beside a
    # running training job on a 16 GB machine. Raise it when nothing else runs.
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--quick", action="store_true", help="smaller battery (~1/3 the runs)")
    ap.add_argument("--leaderboard", action="store_true", help="only print the cached leaderboard")
    args = ap.parse_args()
    for pol in args.policy:
        r = evaluate(pol, args.workers, args.quick)
        print(json.dumps(r, indent=2))
    leaderboard()


if __name__ == "__main__":
    main()
