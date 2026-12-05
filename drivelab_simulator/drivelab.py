#!/usr/bin/env python3
"""DriveLab: live testbench for DHAV-1W deploy policies (laptop + phone over Wi-Fi).

The physics/policy loop reuses the ORGANISERS' evaluator setup verbatim
(`build_context` from scripts/sim2sim_mujoco_dhav1w.py of the submission repo: deploy.yaml
parsing, joint order, obs clips/scales, history layout, raw-action clip, motor clip, spawn,
payload) and re-implements only its per-step loop, line for line. One difference by default:
the 12 leg joints are limited by the 21 Nov bench torque-speed curve (motor.py) instead of the
evaluator's linear law; run with --motor sim to drive exactly what the scorer runs.
No motor noise, no command filtering: the command you send is written into the observation on
the next 50 Hz policy step exactly as sent.

Rendering happens in the BROWSER (three.js, WebGL): the server streams only state (~50 Hz
JSON over Server-Sent Events), never images. That keeps the laptop CPU on physics and lets a
phone on the same Wi-Fi drive and watch at full frame rate.

    python drivelab_simulator/drivelab.py                                  # drives submission/final.pt
    python drivelab_simulator/drivelab.py --policy path/to/final.pt        # any other policy

Run it from the repo root (or pass --repo). Then open the printed URLs (laptop: http://127.0.0.1:8770, phone: http://<laptop-ip>:8770).
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import math
import os
import re
import socket
import struct
import sys
import threading
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from html import escape as html_escape
from urllib.parse import parse_qs, quote, unquote, urlparse

import numpy as np

# The organisers' script picks MUJOCO_GL=egl when there is no DISPLAY, and EGL does not exist on macOS.
# Choose glfw there before mujoco is imported. An explicit MUJOCO_GL still wins.
if sys.platform == "darwin":
    os.environ.setdefault("MUJOCO_GL", "glfw")

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from events import KINDS, EventLog, SelfCollisionDetector, TiltDetector, WheelOverspeedDetector  # noqa: E402
from jointlog import JointLimitLog, TorqueHold  # noqa: E402
from clips import ClipRecorder  # noqa: E402
from dash import Dash  # noqa: E402
import gait  # noqa: E402
from media import Media  # noqa: E402
import contact
import motor as motorlim  # noqa: E402
import evalui  # noqa: E402
import payload as plmod  # noqa: E402

WEB = HERE / "web"
LOGS = HERE / "logs"

# ---------------------------------------------------------------- recordings browser (4 Dec 2026)
WHEEL_ARMATURE = None       # --wheel-armature: wheel joint armature (e.g. 20 = wheels effectively locked, as in pc-b's locked-wheel trot training)
REC_JOBS: dict = {}          # "<session>/<clip>" -> "rendering" | "done" | "error: ..."
REC_EXT = {".html": "text/html; charset=utf-8", ".png": "image/png", ".mp4": "video/mp4", ".json": "application/json",
           ".csv": "text/csv; charset=utf-8"}


def rec_dir(session: str, clip: str):
    """The clip folder, or None if the names don't resolve to a clip inside LOGS (no path tricks)."""
    if not session or not clip or "/" in session or "/" in clip or session.startswith(".") or clip.startswith("."):
        return None
    d = (LOGS / session / "clips" / clip).resolve()
    return d if d.is_dir() and LOGS.resolve() in d.parents and (d / "clip.json").is_file() else None


def rec_list(limit: int = 200) -> list:
    out = []
    for cj in sorted(LOGS.glob("*/clips/*/clip.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        try:
            J = json.loads(cj.read_text())
        except Exception:  # noqa: BLE001
            continue
        d = cj.parent; pol = Path(J.get("policy") or "")
        model = pol.parent.parent.name if pol.parent.name == "submission" else (pol.stem or "?")
        key = f"{d.parent.parent.name}/{d.name}"
        out.append({"session": d.parent.parent.name, "clip": d.name, "kind": J.get("kind"), "label": J.get("label") or "",
                    "note": J.get("note") or "", "model": model, "world": J.get("world"), "motor": J.get("motor"),
                    "when": (J.get("wall_start") or "").replace("T", " "), "duration_s": J.get("duration_s"),
                    "events": len(J.get("events") or []),
                    "ready": (d / "clip_view.html").is_file() and (d / "clip_video.mp4").is_file(),
                    "job": REC_JOBS.get(key, "")})
    return out


def rec_render(session: str, clip: str) -> str:
    """Start rendering a clip's video + page in the background (once); returns the job state."""
    d = rec_dir(session, clip)
    if d is None:
        return "error: no such clip"
    key = f"{session}/{clip}"
    if REC_JOBS.get(key) == "rendering":
        return "rendering"

    def work():
        import subprocess
        env = dict(os.environ, MUJOCO_GL=os.environ.get("MUJOCO_GL", "egl"))
        try:
            for tool in ("clip_video.py", "clip_page.py"):
                r = subprocess.run([sys.executable, "-I", str(HERE / "tools" / tool), str(d)], env=env,
                                   capture_output=True, text=True, timeout=900)
                if r.returncode:
                    REC_JOBS[key] = f"error: {tool}: {(r.stderr or r.stdout).strip().splitlines()[-1:]}"
                    return
            REC_JOBS[key] = "done"
        except Exception as exc:  # noqa: BLE001
            REC_JOBS[key] = f"error: {exc!r}"

    REC_JOBS[key] = "rendering"
    threading.Thread(target=work, daemon=True).start()
    return "rendering"
VENDOR = Path.home() / ".cache" / "drivelab" / "vendor"
THREE_VER = "0.160.0"
VENDOR_FILES = {
    "three.module.min.js": f"https://cdn.jsdelivr.net/npm/three@{THREE_VER}/build/three.module.min.js",
    "OrbitControls.js": f"https://cdn.jsdelivr.net/npm/three@{THREE_VER}/examples/jsm/controls/OrbitControls.js",
}
DEADMAN_S = 0.5          # no command message for this long -> command zeroed (link lost)
TILT_FALL_DEG = 70.0     # challenge safety limit


# ============================================================================ helpers
def lan_ips() -> list[str]:
    ips = set()
    with contextlib.suppress(OSError):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    with contextlib.suppress(OSError):
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    return sorted(ip for ip in ips if not ip.startswith("127."))


def fetch_vendor() -> bool:
    """Cache three.js locally once, so a phone without internet still gets the page."""
    VENDOR.mkdir(parents=True, exist_ok=True)
    ok = True
    for name, url in VENDOR_FILES.items():
        p = VENDOR / name
        if p.is_file() and p.stat().st_size > 1000:
            continue
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                p.write_bytes(r.read())
            print(f"[drivelab] cached {name}")
        except Exception as e:  # noqa: BLE001
            print(f"[drivelab] could not cache {name} ({e}); browsers will load it from the CDN")
            ok = False
    return ok


def mat2quat(m: np.ndarray) -> list[float]:
    """3x3 rotation -> (w, x, y, z)."""
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        return [0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    if i == 0:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        return [(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s]
    if i == 1:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        return [(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s]
    s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
    return [(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s]


def decimate_mesh(v: np.ndarray, f: np.ndarray, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """Vertex clustering on a `cell` grid: merges near vertices, drops collapsed faces.
    Cuts the 4 x 900 kB wheel meshes to a fraction for phones; shape is kept to ~cell."""
    if cell <= 0 or len(v) < 2000:
        return v, f
    key = np.floor(v / cell).astype(np.int64)
    _, inv, counts = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    nv = counts.shape[0]
    acc = np.zeros((nv, 3))
    np.add.at(acc, inv, v)
    nv_pos = (acc / counts[:, None]).astype(np.float32)
    nf = inv[f]
    keep = (nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])
    return nv_pos, nf[keep].astype(np.uint32)


# ============================================================================ simulation
class Sim:
    """One episode on one world. Built by the organisers' build_context(); stepped by step()."""

    def __init__(self, smod, policy: str, world: str, payload, spawn_surface_z: float, motor: str = motorlim.DEFAULT):
        import mujoco

        self.smod = smod
        # payload: a payload.py config dict, or (old style) a mass in kg = rigid crate at the nominal mount
        if not isinstance(payload, dict):
            payload = {"type": "rigid" if payload else "none", "mass": float(payload or 0.0)}
        self.payload_cfg = plmod.clean(payload)
        argv = ["-m", world, "-p", policy]
        if spawn_surface_z:
            argv += ["--spawn-surface-z", f"{spawn_surface_z}"]
        args = smod._build_parser().parse_args(argv)
        # mount our payload model through the organisers' own loader hook (child bodies of base)
        orig_loader, desc = smod.load_model, {}

        def loader(path, payload_kg=0.0, payload_com_z=0.10):
            if self.payload_cfg["type"] == "none":
                return orig_loader(path, 0.0, payload_com_z)
            spec = mujoco.MjSpec.from_file(path)
            desc.update(plmod.add_to_spec(spec, self.payload_cfg))
            return spec.compile()

        smod.load_model = loader
        try:
            self.c = c = smod.build_context(args)
        finally:
            smod.load_model = orig_loader
        self.payload_desc = desc
        self.world, self.payload = world, (self.payload_cfg["mass"] if self.payload_cfg["type"] != "none" else 0.0)
        self.model, self.data = c.model, c.data
        self.nj = smod.NUM_JOINTS
        self.qpos_idx, self.dof_idx = np.asarray(c.qpos_idx), np.asarray(c.dof_idx)
        self.act_idx = np.asarray(c.act_idx, dtype=np.intp)
        self.is_pos = np.asarray(c._is_position_joint)
        self.kp, self.kd = np.asarray(c.kp_arr, float), np.asarray(c.kd_arr, float)
        self.default_q = np.asarray(c.default_joint_pos, np.float32)
        self.targets = np.asarray(c.targets, np.float64).copy()
        self.last_action = np.zeros(self.nj, np.float32)
        self.obs_history = np.zeros(c.num_obs_history, np.float32)
        self.primed = False
        self.decimation = int(c.decimation)
        self.policy = c.torch_policy
        self.base_id = c.base_id
        self.base_dof = int(c.base_dof_adr)
        self.wheel_cols = list(smod.WHEEL_COLUMN_IDX)
        self.motor = motor
        self.joint_law = motorlim.apply(c.actuator, smod.POLICY_JOINT_NAMES, motor)
        self.tau_app = np.zeros(self.nj)
        self.tau_des = np.zeros(self.nj)    # last substep's PD request, before the motor clip
        self.dq_clip = np.zeros(self.nj)    # joint speed the last clip was computed with
        self.win_lo, self.win_hi = c.actuator.limits(self.dq_clip)   # ...and the window it used
        self.actions = np.zeros(self.nj, np.float32)
        self.ps = 0
        if hasattr(self.policy, "reset"):
            with contextlib.suppress(Exception):
                self.policy.reset()
        self._index_geoms()
        self._init_clearance()
        self._init_floorproj()
        self.payload_rt = (plmod.PayloadRuntime(self, self.payload_cfg, self.payload_desc)
                           if self.payload_cfg["type"] != "none" else None)
        self.media = Media.from_model(self)       # sand / water physics if the world declares it
        if self.media is not None:
            print(f"[drivelab] media world: {len(self.media.sand)} sand patch(es), "
                  f"{len(self.media.water)} water zone(s) -> extra terramechanics/hydro forces on")

    # ---------------------------------------------------------------- geometry for the browser
    def _index_geoms(self):
        import mujoco

        m = self.model
        if WHEEL_ARMATURE is not None:   # locked-wheel mode (training-only setting of some policies; not the organisers' physics)
            for j in range(m.njnt):
                if "wheel" in (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or ""):
                    m.dof_armature[m.jnt_dofadr[j]] = float(WHEEL_ARMATURE)
        root = m.body_rootid
        robot_root = root[self.base_id]
        self.robot_geom = np.array([root[m.geom_bodyid[g]] == robot_root for g in range(m.ngeom)])
        wheel_ids = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in self.smod.FOOT_GEOM_NAMES]
        self.wheel_geom = np.zeros(m.ngeom, bool)
        self.wheel_geom[[g for g in wheel_ids if g >= 0]] = True
        self.wheel_ids = [int(g) for g in wheel_ids]            # FL, FR, RL, RR
        visible = (m.geom_group <= 2) & (m.geom_rgba[:, 3] > 0.01)
        # geoms whose body moves (anything under a free joint) are streamed every frame
        moving = np.array([m.body_dofnum[root[m.geom_bodyid[g]]] > 0 for g in range(m.ngeom)])
        self.dyn = np.where(visible & moving)[0]
        self.static = np.where(visible & ~moving)[0]
        # loose objects (free bodies that are not the robot): track how far they get knocked
        self.obj_bodies = np.array([b for b in range(1, m.nbody)
                                    if m.body_rootid[b] == b and b != robot_root and m.body_dofnum[b] == 6], int)
        self.obj_home = self.data.xpos[self.obj_bodies].copy() if self.obj_bodies.size else None
        self.obj_hit = np.zeros(len(self.obj_bodies), bool)

    def scene_json(self) -> dict:
        m, d = self.model, self.data

        def rgba(g):
            mid = m.geom_matid[g]
            return [round(float(x), 3) for x in (m.mat_rgba[mid] if mid >= 0 else m.geom_rgba[g])]

        def desc(g, with_pose):
            t = int(m.geom_type[g])
            o = {"id": int(g), "type": t, "size": [float(x) for x in m.geom_size[g]], "rgba": rgba(g),
                 "mesh": int(m.geom_dataid[g]) if t == 7 else -1,
                 "hfield": int(m.geom_dataid[g]) if t == 1 else -1,
                 "robot": bool(self.robot_geom[g])}
            if with_pose:
                o["pos"] = [float(x) for x in d.geom_xpos[g]]
                o["quat"] = mat2quat(d.geom_xmat[g].reshape(3, 3))
            return o

        return {"static": [desc(g, True) for g in self.static],
                "dynamic": [desc(g, False) for g in self.dyn],
                "base_body": int(self.base_id)}

    def mesh_bytes(self, mid: int, cell: float) -> bytes:
        m = self.model
        va, vn = m.mesh_vertadr[mid], m.mesh_vertnum[mid]
        fa, fn = m.mesh_faceadr[mid], m.mesh_facenum[mid]
        v = np.asarray(m.mesh_vert[va:va + vn], np.float32)
        f = np.asarray(m.mesh_face[fa:fa + fn], np.uint32)
        v, f = decimate_mesh(v, f, cell)
        return struct.pack("<II", len(v), len(f)) + v.astype("<f4").tobytes() + f.astype("<u4").tobytes()

    def hfield_bytes(self, hid: int) -> bytes:
        m = self.model
        nr, nc = int(m.hfield_nrow[hid]), int(m.hfield_ncol[hid])
        adr = m.hfield_adr[hid]
        z = np.asarray(m.hfield_data[adr:adr + nr * nc], np.float32).reshape(nr, nc)
        if nr * nc > 60000:   # browser copy only: every 2nd sample (physics keeps the full grid)
            ri = np.unique(np.round(np.linspace(0, nr - 1, (nr + 1) // 2)).astype(int))
            ci = np.unique(np.round(np.linspace(0, nc - 1, (nc + 1) // 2)).astype(int))
            z = z[np.ix_(ri, ci)]
            nr, nc = len(ri), len(ci)
        z = z.ravel()
        sx, sy, top, bot = (float(x) for x in m.hfield_size[hid])
        return struct.pack("<IIffff", nr, nc, sx, sy, top, bot) + z.astype("<f4").tobytes()

    # ---------------------------------------------------------------- one 50 Hz policy step
    def step(self, cmd_vel: np.ndarray, cmd_pose: np.ndarray, kick: np.ndarray | None, on_substep=None):
        """Exactly the organisers' _rollout(): obs -> policy -> targets, then `decimation`
        physics substeps of PD + motor clip (the limit set by motor.py). Only additions: optional base velocity kick."""
        import mujoco
        import torch

        smod, c, d = self.smod, self.c, self.data
        jpos = d.qpos[self.qpos_idx].astype(np.float32)
        jvel = d.qvel[self.dof_idx].astype(np.float32)
        rot = smod._rot_from_quat(d.xquat[self.base_id])
        proj_grav = (rot.T @ np.array([0.0, 0.0, -1.0])).astype(np.float32)
        ang_vel = (rot.T @ d.cvel[self.base_id][:3]).astype(np.float32)
        jpr = jpos - self.default_q
        jpr[self.wheel_cols] = 0.0
        jv_obs = jvel[c.legacy_jvel_perm] if c.legacy_jvel_perm is not None else jvel

        def term(name, raw, scale=1.0):
            clip = c.term_clips.get(name)
            if clip is not None:
                raw = np.clip(raw, clip[0], clip[1])
            return raw * scale

        parts = [term("velocity_commands", cmd_vel), term("base_ang_vel", ang_vel, c.ang_vel_scale),
                 term("projected_gravity", proj_grav), term("joint_pos_rel", jpr),
                 term("joint_vel_rel", jv_obs, c.joint_vel_scale), term("last_action", self.last_action)]
        if c.has_pose_cmd:
            parts.append(term("pose_commands", cmd_pose))
        cur = np.concatenate(parts).astype(np.float32)
        n1, nh = c.num_one_step_obs, c.num_obs_history
        if not self.primed:
            est = getattr(self.policy, "estimator", None)
            if hasattr(est, "reset"):
                est.reset()
            self.obs_history = (np.tile(cur, nh // n1) if c.backfill_history
                                else np.concatenate([cur, self.obs_history[:nh - n1]]))
            self.primed = True
        else:
            self.obs_history = np.concatenate([cur, self.obs_history[:nh - n1]])
        if not c.is_v2:
            self.obs_history = np.clip(self.obs_history, -100.0, 100.0)
        self.obs_history = self.obs_history.astype(np.float32)
        net_in = smod._policy_input(self.obs_history, c.history_layout, n1, c.has_pose_cmd)
        with torch.no_grad():
            x = torch.from_numpy(net_in).unsqueeze(0)
            a = self.policy.act_inference(x) if c.torch_policy_kind == "mlp" else self.policy(x)
            actions = a.squeeze(0).cpu().numpy().astype(np.float32)
        if not np.all(np.isfinite(actions)):
            actions = np.zeros(self.nj, np.float32)
        if c.raw_action_clip is not None:
            actions = np.clip(actions, -c.raw_action_clip, c.raw_action_clip)
        self.last_action = actions.copy()
        self.actions = actions
        for ai in range(self.nj):
            j = int(c.action_to_joint[ai])
            raw = float(actions[ai])
            tgt = (float(self.default_q[j]) + raw * float(c.per_joint_scale[j])
                   if c.per_joint_kind[j] == "position" else raw * float(c.per_joint_scale[j]))
            self.targets[j] = float(np.clip(tgt, c.target_lo[j], c.target_hi[j]))
        if kick is not None:
            d.qvel[self.base_dof:self.base_dof + 3] += kick
        ps = getattr(self, "push_state", None)        # force push (problem statement: 250 N for 0.1 s)
        if ps is not None and ps.get("t0") is None:   # direction fixed at the start, from the heading then
            R0 = d.xmat[self.base_id].reshape(3, 3)
            yw = math.atan2(R0[1, 0], R0[0, 0])
            dx, dy, dz = (list(ps["dir"]) + [0.0])[:3]     # heading frame: x forward, y left, z up
            u = np.array([math.cos(yw) * dx - math.sin(yw) * dy, math.sin(yw) * dx + math.cos(yw) * dy, dz])
            ps["F"] = ps["force"] * u / max(float(np.linalg.norm(u)), 1e-9)
            ps["t0"] = float(d.time)
        for _ in range(self.decimation):
            q, dq = d.qpos[self.qpos_idx], d.qvel[self.dof_idx]
            tau_des = np.where(self.is_pos, self.kp * (self.targets - q) + self.kd * (-dq),
                               self.kd * (self.targets - dq))
            tau, wlo, whi = c.actuator.clip(tau_des, dq)
            self.tau_des, self.dq_clip, self.win_lo, self.win_hi = tau_des, np.array(dq, float), wlo, whi
            self.tau_sub = tau                     # applied during this substep (for 2 kHz clip data)
            ok = np.isfinite(tau) & (self.act_idx >= 0)
            d.ctrl[self.act_idx[ok]] = tau[ok]
            if self.media is not None:
                self.media.apply()    # sand / water forces for this substep (xfrc_applied)
            if self.payload_rt is not None:
                self.payload_rt.apply()   # sloshing / shifting payload random forcing
            wrench = None
            if ps is not None and float(d.time) < ps["t0"] + ps["dur"]:
                R = d.xmat[self.base_id].reshape(3, 3)
                pw = d.xpos[self.base_id] + R @ np.array(ps["point"])
                wrench = np.concatenate([ps["F"], np.cross(pw - d.xipos[self.base_id], ps["F"])])
                d.xfrc_applied[self.base_id] += wrench
                ps["pw"] = pw
            mujoco.mj_step(self.model, d)
            if wrench is not None:
                d.xfrc_applied[self.base_id] -= wrench   # leave sand / water forcing untouched
            if on_substep is not None:
                on_substep()          # event detectors (self-collision, tilt), every 0.5 ms substep
        self.tau_app = tau
        self.ps += 1
        return rot, proj_grav, ang_vel, jpos, jvel

    def wheel_contact(self) -> list:
        """Per wheel: None while airborne, else the axle -> ground contact point vector and angles (contact.py)."""
        import mujoco

        R = self.smod._rot_from_quat(self.data.xquat[self.base_id])
        return contact.measure(mujoco, self.model, self.data, self.wheel_ids, self.robot_geom, R)

    def wheel_edge_deg(self) -> float:
        """Angle from straight down to the rim edge of the wheel cylinder (side angle)."""
        size = self.model.geom_size[self.wheel_ids[0]]
        return math.degrees(math.atan2(float(size[1]), float(size[0])))

    # ---------------------------------------------------------------- self-collision clearance
    def _init_clearance(self):
        """Robot collision geoms that can meet another leg or the trunk, grouped per leg."""
        import mujoco

        m = self.model
        gid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)  # noqa: E731
        self.cl_leg = {}
        for leg in LEGS:
            parts = [(f"{leg}_{p}", gid(f"{leg}_{p}_collision{s}")) for p, s in
                     (("thigh", "1"), ("calf", "2"), ("calf", "3"))] + [(f"{leg}_wheel", gid(f"{leg}_wheel_collision"))]
            self.cl_leg[leg] = [(n, g) for n, g in parts if g >= 0]
        self.cl_trunk = [g for g in (gid(n) for n in ("trunk_collision", "trunk_front_left_collision",
                         "trunk_front_right_collision", "trunk_rear_left_collision", "trunk_rear_right_collision")) if g >= 0]
        self.cl_ok = all(self.cl_leg[leg] for leg in LEGS)
        self.cl_last = None

    # ---------------------------------------------------------------- floor projection + leg side views
    FP_PARTS = ("hip", "thigh", "knee", "wheel")      # hip = abduction joint, thigh = hip-pitch joint, knee = calf joint

    def _init_floorproj(self):
        """Joint anchors per leg: hip (abduction), thigh (hip pitch), knee (calf), wheel (axle)."""
        import mujoco

        m = self.model
        jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)  # noqa: E731
        self.fp_j = [[jid(f"{leg}_{j}_joint") for j in ("hip", "thigh", "calf", "wheel")] for leg in LEGS]
        self.fp_ok = min(min(r) for r in self.fp_j) >= 0
        tg = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "trunk_collision")
        self.fp_trunk = (tg, m.geom_size[tg].copy()) if tg >= 0 else None
        wg = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "FL_wheel_collision")
        self.fp_wheel_r = round(100 * float(m.geom_size[wg][0]), 1) if wg >= 0 else None
        self.fp_home = None        # standing offsets [leg][thigh/knee/wheel] -> (x, y, z) m, BODY frame, from the hip
        self.fp_acc = []
        self.fp_t0 = float(self.data.time)

    def fp_rehome(self):
        """Use the current leg offsets as the standing reference."""
        self.fp_home = None
        self.fp_acc = []
        self.fp_t0 = float(self.data.time) - 2.0      # next floorproj() call takes the current state
        self._fp_take_now = True

    def floorproj(self):
        """Top view in the HEADING frame (origin under the base, x forward, y left, yaw removed; roll and pitch
        kept) and per-leg side views in the BODY frame with the leg's hip joint fixed at the origin.
        The standing reference is the average leg pose 0.5-1.0 s after spawn (or the moment of re-home)."""
        if not self.fp_ok:
            return None
        d = self.data
        R = self.smod._rot_from_quat(d.xquat[self.base_id])
        yaw = math.atan2(R[1, 0], R[0, 0])
        c, s = math.cos(yaw), math.sin(yaw)
        o = d.xpos[self.base_id]

        def h(p):
            dx, dy = p[0] - o[0], p[1] - o[1]
            return [round(100 * (c * dx + s * dy), 1), round(100 * (-s * dx + c * dy), 1)]

        pts, off = [], []
        for row in self.fp_j:
            A = [np.array(d.xanchor[j]) for j in row]
            pts.append([v for a in A for v in h(a)])
            off.append([R.T @ (A[k] - A[0]) for k in (1, 2, 3)])
        # standing reference
        tt = float(d.time) - self.fp_t0
        if self.fp_home is None:
            if getattr(self, "_fp_take_now", False):
                self.fp_home = [[v.copy() for v in leg] for leg in off]
                self._fp_take_now = False
            elif 0.5 <= tt <= 1.0:
                self.fp_acc.append(off)
            elif tt > 1.0 and self.fp_acc:
                n = len(self.fp_acc)
                self.fp_home = [[sum(f[L][k] for f in self.fp_acc) / n for k in range(3)] for L in range(4)]
                self.fp_acc = []
        out = {"pts": pts, "com": h(d.subtree_com[self.base_id]), "wheel_r": self.fp_wheel_r,
               "side": [[round(100 * float(x), 1) for v in leg for x in v] for leg in off],
               "home": None, "ref": None, "dev": None}
        if self.fp_home is not None:
            out["home"] = [[round(100 * float(x), 1) for v in leg for x in v] for leg in self.fp_home]
            ref = []
            for L in range(4):
                hip = d.xanchor[self.fp_j[L][0]]
                ref.append([v for k in range(3) for v in h(hip + R @ self.fp_home[L][k])])
            out["ref"] = ref
            out["dev"] = [[round(100 * float(np.linalg.norm(off[L][k] - self.fp_home[L][k])), 1) for k in range(3)]
                          for L in range(4)]
        if self.fp_trunk is not None:
            g, sz = self.fp_trunk
            gx, gm = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3)
            out["trunk"] = [h(gx + gm @ np.array([a * sz[0], b * sz[1], 0.0]))
                            for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        return out

    def clearance(self):
        """Surface-to-surface gaps [cm] (negative = overlapping): wheel to wheel for the 6 wheel pairs, the
        closest thigh/calf/wheel parts for the 6 leg pairs, and the closest calf/wheel to the trunk."""
        if not self.cl_ok:
            return None
        import mujoco

        m, d, D = self.model, self.data, 0.5
        if not hasattr(mujoco, "mj_geomDistance"):        # needs mujoco >= 3.2
            print(f"[drivelab] mujoco {mujoco.__version__} has no mj_geomDistance: clearance plot off")
            self.cl_ok = False
            return None
        dist = lambda a, b: mujoco.mj_geomDistance(m, d, a, b, D, None)  # noqa: E731
        wheel = {leg: dict(self.cl_leg[leg])[f"{leg}_wheel"] for leg in LEGS}
        ww, lp, lpn = [], [], []
        for a, b in LEG_PAIRS:
            ww.append(round(100 * dist(wheel[a], wheel[b]), 2))
            best, bn = D, ""
            for na, ga in self.cl_leg[a]:
                for nb, gb in self.cl_leg[b]:
                    x = dist(ga, gb)
                    if x < best:
                        best, bn = x, f"{na} | {nb}"
            lp.append(round(100 * best, 2))
            lpn.append(bn)
        tb, tn = D, ""
        for leg in LEGS:
            for n, g in self.cl_leg[leg][1:]:          # calf and wheel vs the trunk boxes
                for gt in self.cl_trunk:
                    x = dist(g, gt)
                    if x < tb:
                        tb, tn = x, f"{n} | trunk"
        i = int(np.argmin(lp))
        closest = (lp[i], lpn[i]) if lp[i] <= 100 * tb else (round(100 * tb, 2), tn)
        self.cl_last = {"ww": ww, "lp": lp, "lpn": lpn, "trunk": round(100 * tb, 2), "trunk_n": tn,
                        "min": closest[0], "min_n": closest[1]}
        return self.cl_last

    # ---------------------------------------------------------------- telemetry
    def objects(self):
        """Loose-object summary: how many moved > 5 cm from where they started, are moving now, max shove."""
        if not self.obj_bodies.size:
            return None
        d = self.data
        disp = np.linalg.norm(d.xpos[self.obj_bodies][:, :2] - self.obj_home[:, :2], axis=1)
        self.obj_hit |= disp > 0.05
        vel = np.linalg.norm(d.cvel[self.obj_bodies][:, 3:], axis=1)
        return {"n": int(len(self.obj_bodies)), "knocked": int(self.obj_hit.sum()),
                "moving": int((vel > 0.2).sum()), "max_disp_m": round(float(disp.max()), 2),
                "max_speed": round(float(vel.max()), 2)}

    def contacts(self):
        d = self.data
        wheel_down = [False] * 4
        illegal = selfc = 0
        wheel_list = list(np.where(self.wheel_geom)[0])
        for i in range(d.ncon):
            g1, g2 = d.contact[i].geom1, d.contact[i].geom2
            r1, r2 = self.robot_geom[g1], self.robot_geom[g2]
            if r1 and r2:
                selfc += 1
            elif r1 or r2:
                g = g1 if r1 else g2
                if self.wheel_geom[g]:
                    wheel_down[wheel_list.index(g)] = True
                else:
                    illegal += 1
        return wheel_down, illegal, selfc


# ============================================================================ server state
class Lab:
    def __init__(self, a):
        self.a = a
        sys.path.insert(0, str(Path(a.repo).expanduser() / "scripts"))
        import sim2sim_mujoco_dhav1w as smod  # organisers' evaluator

        self.smod = smod
        self.policy = str(Path(a.policy).expanduser().resolve())
        self.worlds = self._find_worlds()
        self.world_key = a.world if a.world in self.worlds else next(iter(self.worlds))
        self.payload_cfg = plmod.clean({"type": a.payload_type or ("rigid" if a.payload else "none"),
                                        "mass": a.payload or 8.0, "x": a.payload_x / 100, "y": a.payload_y / 100,
                                        "z": a.payload_z / 100, "fill": a.payload_fill, "cans": a.payload_cans,
                                        "chaos": a.payload_chaos})
        self.payload = self.payload_cfg["mass"] if self.payload_cfg["type"] != "none" else 0.0
        self.lock = threading.Lock()
        self.cmd = np.zeros(3, np.float32)
        self.pose = np.zeros(3, np.float32)
        self.cmd_t = 0.0
        self.cmd_from = "-"
        self.deadman = False
        self.kick = None
        self.push_req = None
        self.requests: list[dict] = []
        self.paused = False
        self.frame = b""
        self.frame_seq = 0
        self.frame_cv = threading.Condition()
        self.scene_ver = 0
        self.sim: Sim | None = None
        self.mesh_cache: dict = {}
        self.log_rows: list = []
        self.log_path = None
        self.session = None
        self.evlog = None
        self.det_sc = self.det_tilt = None
        self.jlog = None
        self.thold = None                  # share of the run each actuator holds its maximum torque
        self.clips = None
        self.clip_sub_on = True
        self.ev_pause = False
        self.ev_cfg = {"roll_thr": float(a.roll_thr), "pitch_thr": float(a.pitch_thr),
                       "roll_on": True, "pitch_on": not a.no_pitch_events, "selfcol_on": True,
                       "wheel_on": True, "wheel_thr": float(a.wheel_cap)}
        self.limits_cache = None
        self.dash: Dash | None = None      # the 100 m dash that is running now
        self.dash_n = 0
        self.dash_saved: list[dict] = []   # finished dashes (all sessions of this run), newest last
        self.dash_threads: list[threading.Thread] = []
        self.gait_n = 0
        self.gait_saved: list[dict] = []   # gait clips (all sessions of this run), newest last
        self.gait_threads: list[threading.Thread] = []
        self.contact_n = 0
        self.contact_saved: list[dict] = []   # contact maps (all sessions of this run), newest last
        self.contact_threads: list[threading.Thread] = []
        self.status = "starting"
        self._build()
        self.pose[:] = np.asarray(self.sim.c.cmd_pose, np.float32)  # descriptor nominal (deviation 0)

    def _find_worlds(self) -> dict:
        w = {}
        repo = Path(self.a.repo).expanduser()
        flat = repo / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
        if flat.is_file():
            w["flat (organisers)"] = str(flat)
        for d in self.a.worlds:
            for p in sorted(Path(d).expanduser().glob("*.xml")):
                w[p.stem] = str(p.resolve())
        if not w:
            raise SystemExit("no worlds found; pass --worlds <dir with scene .xml files>")
        return w

    def _build(self):
        if self.dash is not None:
            self.dash.finish("aborted", "reset / world or payload change")
            self._dash_done()
        self._flush_log()
        if self.clips is not None:
            self.clips.close("reset / world or payload change")
        path = self.worlds[self.world_key]
        pc = self.payload_cfg
        print(f"[drivelab] building world '{self.world_key}' (payload: "
              + (f"{plmod.TYPES[pc['type']]}, {pc['mass']:.1f} kg, COM offset x {100 * pc['x']:+.1f} "
                 f"y {100 * pc['y']:+.1f} z {100 * pc['z']:+.1f} cm)" if pc["type"] != "none" else "none)"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.sim = Sim(self.smod, self.policy, path, self.payload_cfg, 0.0, motor=self.a.motor)
        for line in buf.getvalue().splitlines():
            if line.startswith(("[WARN]", "[ERROR]", "[drivelab]")):
                print(line)
        self.mesh_cache = {}
        self.scene_ver += 1
        self.session = LOGS / f"{datetime.now():%Y%m%d_%H%M%S}_{self.world_key.replace(' ', '_')}"
        self.session.mkdir(parents=True, exist_ok=True)
        self.log_path = self.session / "telemetry.csv"
        self.log_rows = []
        if self.evlog is not None:
            self.evlog.close()
        if self.jlog is not None:
            self.jlog.close()
        self.evlog = EventLog(self.sim, self.session / "events",
                              {"world": self.world_key, "payload_kg": self.payload, "payload": dict(self.payload_cfg),
                               "policy": self.policy, "motor": self.a.motor},
                              on_onset=self._on_event)
        self.det_sc = SelfCollisionDetector(self.evlog)
        self.det_sc.enabled = self.ev_cfg["selfcol_on"]
        cfg = self.ev_cfg
        self.det_tilt = TiltDetector(self.evlog, cfg["roll_thr"], cfg["pitch_thr"], cfg["roll_on"], cfg["pitch_on"])
        self.det_wheel = WheelOverspeedDetector(self.evlog, cfg["wheel_thr"])
        self.det_wheel.enabled = bool(cfg["wheel_on"])
        self.limits_cache = None
        self.jlog = JointLimitLog(self.sim, self.session,
                                  {"world": self.world_key, "payload": dict(self.payload_cfg), "policy": self.policy,
                                   "motor": self.a.motor},
                                  self.joint_limits())
        self.thold = TorqueHold(self.sim.c.actuator.effort, self.sim.model.opt.timestep)
        self.clips = ClipRecorder(self.session, LOG_COLS, J,
                                  {"world": self.world_key, "payload": dict(self.payload_cfg), "policy": self.policy,
                                   "motor": self.a.motor},
                                  sub_dt=self.sim.model.opt.timestep)
        self.clips.sub_on = self.clip_sub_on
        self.clips.meta_hooks = {"evlog": self.evlog, "jlog": self.jlog}
        self.status = "running"

    def _dash_done(self):
        d, self.dash = self.dash, None
        if d is None or d.outcome is None:
            return
        self.dash_saved.append(d.entry)
        self.dash_saved = self.dash_saved[-30:]
        self.dash_threads = [t for t in self.dash_threads if t.is_alive()] + [d.thread]

    def _dash_state(self):
        return {"active": self.dash.state() if self.dash is not None else None,
                "writing": sum(1 for t in self.dash_threads if t.is_alive()),
                "saved": [{k: e[k] for k in ("id", "name", "session", "outcome", "reason", "status", "png", "mp4", "gait", "contact")}
                          | {"summary": {k: v for k, v in (e.get("summary") or {}).items() if k != "joints"}}
                          for e in self.dash_saved[-12:]]}

    def gait_clip(self, length_s: float):
        """Gait clip: heat map of the last `length_s` seconds (from the clip ring buffer), written in the
        background to logs/<session>/gait/gaitNNN_t<time>/ (gait.png + gait.json)."""
        length_s = max(1.0, min(float(length_s), 30.0))
        t_now = float(self.sim.data.time)
        rows = [r for t, r in list(self.clips.rows) if t >= t_now - length_s - 1e-9]
        if len(rows) < 10:
            print("[gait] not enough recorded yet (paused or just reset?) - not saved", flush=True)
            return
        self.gait_n += 1
        n = self.gait_n
        ix = {c: i for i, c in enumerate(LOG_COLS)}
        col = lambda names: [[float(r[ix[c]]) for c in names] for r in rows]  # noqa: E731
        T = [float(r[ix["t"]]) for r in rows]
        try:
            side = np.array(col([f"leg_{l}_{p}_{a}_cm" for l in LEGS for p in ("knee", "wheel") for a in "xyz"]),
                            float).reshape(-1, 4, 2, 3)
        except ValueError:
            print("[gait] no leg side-view data in this model - not saved", flush=True)
            return
        CMD = col(["cmd_vx", "cmd_vy", "cmd_wz"])
        V = col(["vx_b", "vy_b"])
        name = f"gait{n:03d}_t{T[-1]:08.2f}"
        out = self.session / "gait" / name
        pc = self.payload_cfg
        pl_txt = "no payload" if pc["type"] == "none" else f"payload {pc['type']} {pc['mass']:.1f} kg"
        sp = [math.hypot(*v) for v in V]
        meta = {"id": n, "name": name, "session": self.session.name, "world": self.world_key, "payload": dict(pc),
                "policy_file": Path(self.policy).name, "motor": self.a.motor,
                "t_start": T[0], "t_end": T[-1], "length_s": length_s,
                "speed_mean_mps": round(sum(sp) / len(sp), 3), "speed_max_mps": round(max(sp), 3),
                "cmd_vx_range": [min(c[0] for c in CMD), max(c[0] for c in CMD)]}
        entry = {"id": n, "name": name, "session": self.session.name, "t_end": round(T[-1], 2), "length_s": length_s,
                 "speed_mean_mps": meta["speed_mean_mps"], "status": "writing", "png": False, "folder": str(out)}

        def work():
            try:
                out.mkdir(parents=True, exist_ok=True)
                pts = {leg: {"knee": side[:, L, 0].round(2).tolist(), "wheel": side[:, L, 1].round(2).tolist()}
                       for L, leg in enumerate(LEGS)}
                (out / "gait.json").write_text(json.dumps({**meta, "frame": "base body frame, cm, origin at the leg's "
                                                           "hip (abduction joint); x forward, y left, z up",
                                                           "t": T, "cmd": CMD, "v_body_xy": V, **pts},
                                                          separators=(",", ":")))
                gait.render(out / "gait.png", [t - T[-1] for t in T], side,
                            f"Gait clip #{n} · last {length_s:g} s before t = {T[-1]:.2f} s · {self.world_key} · "
                            f"{pl_txt} · {meta['policy_file']}",
                            f"time relative to the press [s] · speed mean {meta['speed_mean_mps']:.2f} / max "
                            f"{meta['speed_max_mps']:.2f} m/s · cmd vx {meta['cmd_vx_range'][0]:.2f} .. "
                            f"{meta['cmd_vx_range'][1]:.2f} m/s · one block per {gait.SPEED_BAND:g} m/s band of "
                            f"forward speed", gait.speed_groups([v[0] for v in V]))
                entry["png"], entry["status"] = True, "saved"
                print(f"[gait] #{n} saved -> {out}", flush=True)
            except Exception as e:  # noqa: BLE001  (never take the simulator down)
                entry["status"] = f"failed: {e}"
                print(f"[gait] #{n} could not be saved: {e}", flush=True)

        print(f"[gait] #{n}: last {length_s:g} s before t={T[-1]:.2f}s", flush=True)
        th = threading.Thread(target=work, daemon=False)
        th.start()
        self.gait_threads = [t for t in self.gait_threads if t.is_alive()] + [th]
        self.gait_saved = (self.gait_saved + [entry])[-30:]

    def _gait_state(self):
        return {"writing": sum(1 for t in self.gait_threads if t.is_alive()),
                "saved": [{k: e[k] for k in ("id", "name", "session", "t_end", "length_s", "speed_mean_mps",
                                             "status", "png")} for e in self.gait_saved[-12:]]}

    def contact_report(self, length_s: float):
        """Contact map: contact time and contact direction of every wheel over the last `length_s` seconds (from
        the clip ring buffer), written in the background to logs/<session>/contact/contactNNN_t<time>/."""
        length_s = max(1.0, min(float(length_s), 30.0))
        t_now = float(self.sim.data.time)
        rows = [r for t, r in list(self.clips.rows) if t >= t_now - length_s - 1e-9]
        if len(rows) < 10:
            print("[contact] not enough recorded yet (paused or just reset?) - not saved", flush=True)
            return
        self.contact_n += 1
        n = self.contact_n
        ix = {c: i for i, c in enumerate(LOG_COLS)}
        T = np.array([float(r[ix["t"]]) for r in rows])
        vx = np.array([float(r[ix["vx_b"]]) for r in rows])
        down = np.array([[bool(int(r[ix[f"wheel_{l}"]])) for l in LEGS] for r in rows])
        num = lambda x: float("nan") if x == "" else float(x)  # noqa: E731
        values = {k: np.array([[num(r[ix[f"contact_{l}_{k}_deg"]]) for l in LEGS] for r in rows])
                  for k in contact.ANGLE_KEYS}
        vec = np.array([[[num(r[ix[f"contact_{l}_{a}_cm"]]) for a in "xyz"] for l in LEGS] for r in rows])
        ang = np.stack([values["fore"], values["side"]], axis=2)
        groups = [(f"whole window (last {T[-1] - T[0]:.1f} s)", np.ones(len(T), bool))] + gait.speed_groups(vx)
        name = f"contact{n:03d}_t{T[-1]:08.2f}"
        out = self.session / "contact" / name
        pc = self.payload_cfg
        pl_txt = "no payload" if pc["type"] == "none" else f"payload {pc['type']} {pc['mass']:.1f} kg"
        summary = contact.summarise(down, ang, groups)
        pct = {l: summary[0]["wheels"][l]["contact_pct"] for l in LEGS}
        meta = {"id": n, "name": name, "session": self.session.name, "world": self.world_key, "payload": dict(pc),
                "policy_file": Path(self.policy).name, "motor": self.a.motor,
                "t_start": float(T[0]), "t_end": float(T[-1]),
                "length_s": length_s, "contact_pct": pct}
        entry = {"id": n, "name": name, "session": self.session.name, "t_end": round(float(T[-1]), 2),
                 "length_s": length_s, "contact_pct": pct, "status": "writing", "png": False, "folder": str(out)}
        edge, world = self.sim.wheel_edge_deg(), self.world_key

        def work():
            try:
                out.mkdir(parents=True, exist_ok=True)
                clean = lambda a: np.where(np.isfinite(a), a.astype(object), None).tolist()  # noqa: E731
                doc = {**meta, "definition": contact.__doc__, "t": T.tolist(), "vx_body": vx.tolist(),
                       "summary": summary,
                       "wheels": {l: {"contact": down[:, L].tolist(),
                                      **{f"{k}_deg": clean(values[k][:, L]) for k in contact.ANGLE_KEYS},
                                      "axle_to_contact_body_cm": clean(vec[:, L])} for L, l in enumerate(LEGS)}}
                (out / "contact.json").write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False))
                contact.render(out / "contact.png", down, ang, groups,
                               f"Wheel contact map #{n} · last {length_s:g} s before t = {T[-1]:.2f} s · {world} · "
                               f"{pl_txt} · {meta['policy_file']}",
                               f"one block for the whole window, then one per {gait.SPEED_BAND:g} m/s band of "
                               f"forward speed", edge)
                entry["png"], entry["status"] = True, "saved"
                print(f"[contact] #{n} saved -> {out}", flush=True)
            except Exception as e:  # noqa: BLE001  (never take the simulator down)
                entry["status"] = f"failed: {e}"
                print(f"[contact] #{n} could not be saved: {e}", flush=True)

        print(f"[contact] #{n}: last {length_s:g} s before t={T[-1]:.2f}s", flush=True)
        th = threading.Thread(target=work, daemon=False)
        th.start()
        self.contact_threads = [t for t in self.contact_threads if t.is_alive()] + [th]
        self.contact_saved = (self.contact_saved + [entry])[-30:]

    def _push_state(self, sim):
        """The current or last force push, for the arrow in the 3-D view (shown for 1.5 s after it ends)."""
        ps = getattr(sim, "push_state", None)
        if ps is None or ps.get("t0") is None or "pw" not in ps:
            return None
        t = float(sim.data.time)
        if t > ps["t0"] + ps["dur"] + 1.5:
            return None
        return {"p": [round(float(x), 4) for x in ps["pw"]], "F": [round(float(x), 2) for x in ps["F"]],
                "force": ps["force"], "dur": ps["dur"], "label": ps["label"],
                "on": t < ps["t0"] + ps["dur"], "t": round(t - ps["t0"], 3)}

    def _contact_state(self):
        return {"writing": sum(1 for t in self.contact_threads if t.is_alive()),
                "saved": [{k: e[k] for k in ("id", "name", "session", "t_end", "length_s", "contact_pct",
                                             "status", "png")} for e in self.contact_saved[-12:]]}

    def _on_event(self, ev):
        if self.ev_pause:
            self.paused = True        # freeze within one policy step of the onset for inspection

    def _substep(self):
        self.det_sc.check()
        self.det_tilt.check()
        try:
            self.det_wheel.check()
        except Exception as exc:  # noqa: BLE001   never let the wheel-cap event stop the sim
            self.det_wheel.enabled = False
            print(f"[drivelab] wheel overspeed detector disabled: {exc!r}", flush=True)
        self.thold.add(self.sim.tau_sub, self.sim.tau_des)
        if self.dash is not None:
            self.dash.on_sub()
        if self.clips is not None and self.clips.sub_on:
            s, d = self.sim, self.sim.data
            self.clips.push_sub(float(d.time), d.qpos[s.qpos_idx], d.qvel[s.dof_idx],
                                getattr(s, "tau_sub", s.tau_app), s.tau_des)

    def joint_limits(self):
        """Per-joint limits for the browser: physical (MJCF hard stops, motor curve) and software
        (training soft limits, deploy.yaml target clips)."""
        if self.limits_cache is not None:
            return self.limits_cache["joints"]
        import mujoco

        sim, m, c = self.sim, self.sim.model, self.sim.c
        act = c.actuator
        const = Path(self.a.repo).expanduser() / "xterra_loco/mjlab/assets/dhav1w/dhav1w_constants.py"
        txt = const.read_text() if const.is_file() else ""
        rx = lambda k, dflt: float(re.search(rf"{k}\s*=\s*([0-9.]+)", txt).group(1)) if re.search(  # noqa: E731
            rf"{k}\s*=\s*([0-9.]+)", txt) else dflt
        soft_f = rx("soft_joint_pos_limit_factor", 0.9)
        wheel_max = rx("WHEEL_MAX_SPEED", 40.0)
        out = []
        for i, full in enumerate(self.smod.POLICY_JOINT_NAMES):
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, full)
            lo, hi = (float(x) for x in m.jnt_range[jid])
            limited = bool(m.jnt_limited[jid]) and hi > lo
            mid, half = (lo + hi) / 2, (hi - lo) / 2
            kind = c.per_joint_kind[i]
            tlo, thi = float(c.target_lo[i]), float(c.target_hi[i])
            fin = lambda x: x if math.isfinite(x) else None  # noqa: E731
            out.append({
                "name": J[i], "kind": kind, "type": ["hip", "thigh", "calf", "wheel"][i % 4],
                "q_default": float(sim.default_q[i]),
                "q_phys": [lo, hi] if limited else None,
                "q_soft": [mid - half * soft_f, mid + half * soft_f] if limited else None,
                "q_soft_src": f"training soft limit = hard range x {soft_f:g} (dhav1w_constants)",
                "v_nl": fin(float(act.v_nl[i])), "v_corner": fin(float(act.v_corner[i])),
                "effort": float(act.effort[i]), "sat": fin(float(act.sat[i])),
                "law": sim.joint_law[i],
                "curve": motorlim.curve(full) if sim.joint_law[i] == "bench" else None,
                "v_rated": wheel_max if i % 4 == 3 else None,
                "v_soft": [fin(tlo), fin(thi)] if kind == "velocity" and (math.isfinite(tlo) or math.isfinite(thi)) else None,
                "v_soft_src": "deploy.yaml wheel velocity-target clip" if kind == "velocity" else None,
            })
        self.limits_cache = {"joints": out, "soft_factor": soft_f}
        return out

    def _flush_log(self, final=True):
        if self.log_path is None or not self.log_rows:
            return
        new = not self.log_path.exists()
        with open(self.log_path, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(LOG_COLS)
            w.writerows(self.log_rows)
        self.log_rows = []

    # ---------------------------------------------------------------- sim thread
    def run(self):
        dt = None
        next_t = time.perf_counter()
        fps_t, fps_n, rtf = time.perf_counter(), 0, 1.0
        while True:
            with self.lock:
                reqs, self.requests = self.requests, []
            for r in reqs:
                if r["op"] == "reset":
                    self._build()
                elif r["op"] == "world" and r.get("world") in self.worlds:
                    self.world_key = r["world"]
                    self._build()
                elif r["op"] == "payload":
                    cfg = r.get("cfg") or {"type": "rigid" if float(r.get("kg", 0)) > 0 else "none",
                                           "mass": float(r.get("kg", 0))}
                    self.payload_cfg = plmod.clean(cfg)
                    self.payload = self.payload_cfg["mass"] if self.payload_cfg["type"] != "none" else 0.0
                    self._build()
                elif r["op"] == "pause":
                    self.paused = bool(r.get("on", not self.paused))
                elif r["op"] == "ev_pause":
                    self.ev_pause = bool(r.get("on", not self.ev_pause))
                elif r["op"] == "ev_cfg":
                    for k in ("roll_thr", "pitch_thr", "roll_on", "pitch_on", "selfcol_on", "wheel_on", "wheel_thr"):
                        if k in r:
                            self.ev_cfg[k] = r[k]
                    self.det_tilt.config(self.ev_cfg["roll_thr"], self.ev_cfg["pitch_thr"],
                                         self.ev_cfg["roll_on"], self.ev_cfg["pitch_on"])
                    self.det_sc.enabled = bool(self.ev_cfg["selfcol_on"])
                    self.det_wheel.cap = max(1.0, float(self.ev_cfg["wheel_thr"]))
                    self.det_wheel.enabled = bool(self.ev_cfg["wheel_on"])
                elif r["op"] == "rehome":
                    self.det_tilt.rehome()
                    self.sim.fp_rehome()
                elif r["op"] == "fp_rehome":
                    self.sim.fp_rehome()
                elif r["op"] == "clip":
                    self.clips.request_clip(float(self.sim.data.time), r.get("pre", 10), r.get("post", 5),
                                            str(r.get("label", "")), str(r.get("note", "")))
                elif r["op"] == "rec":
                    on = bool(r.get("on", self.clips.rec is None))
                    if on:
                        self.clips.rec_start(float(self.sim.data.time), str(r.get("label", "")), str(r.get("note", "")))
                    else:
                        self.clips.rec_stop()
                elif r["op"] in ("dash", "dash_abort"):
                    if self.dash is not None:
                        self.dash.finish("aborted", "aborted by the user")
                        self._dash_done()
                    elif r["op"] == "dash":
                        self.dash_n += 1
                        self.dash = Dash(self, self.dash_n, float(r.get("vmax", 10.0)), float(r.get("ramp", 2.0)), J)
                elif r["op"] == "gait":
                    self.gait_clip(float(r.get("len", 5.0)))
                elif r["op"] == "contact":
                    self.contact_report(float(r.get("len", 10.0)))
                elif r["op"] == "clip_cfg":
                    self.clip_sub_on = bool(r.get("sub_on", self.clip_sub_on))
                    if self.clips.rec is None:
                        self.clips.sub_on = self.clip_sub_on
            sim = self.sim
            dt = sim.decimation * sim.model.opt.timestep
            if self.paused:
                time.sleep(0.05)
                next_t = time.perf_counter()
                self._publish(sim, None, rtf)
                continue
            with self.lock:
                if time.time() - self.cmd_t > DEADMAN_S and np.any(self.cmd != 0):
                    self.cmd[:] = 0.0
                    self.deadman = True
                cmd, pose = self.cmd.copy(), self.pose.copy()
                kick, self.kick = self.kick, None
                push, self.push_req = self.push_req, None
            if push is not None:
                sim.push_state = push
                print(f"[PUSH] t={float(sim.data.time):.3f}s {push['force']:.0f} N for {push['dur']:.2f} s "
                      f"at {push['label']} (body point {push['point']}), direction {push['dir']}", flush=True)
            if self.dash is not None:
                cmd = self.dash.command()          # manual inputs are ignored during a dash
            self.evlog.cmd, self.evlog.pose = cmd, pose
            out = sim.step(cmd, pose, kick, on_substep=self._substep)
            if self.dash is not None:
                self.dash.on_step(cmd, pose)
                if self.dash.outcome is not None:
                    self._dash_done()
            v_b = sim.smod.root_link_lin_vel_b(sim.data, sim.base_id, sim.smod._rot_from_quat(sim.data.xquat[sim.base_id]))
            self.jlog.check(cmd, v_b, [e["title"] for e in self.evlog.open_events()])
            fps_n += 1
            now = time.perf_counter()
            if now - fps_t > 1.0:
                rtf = fps_n * dt / (now - fps_t)
                fps_t, fps_n = now, 0
            self._publish(sim, out, rtf, cmd, pose)
            next_t += dt
            sleep = next_t - time.perf_counter()
            if sleep > 0:
                time.sleep(sleep)
            elif sleep < -0.25:  # running slower than real time: do not try to catch up
                next_t = time.perf_counter()

    def _publish(self, sim: Sim, out, rtf, cmd=None, pose=None):
        d = sim.data
        # Everything is published at ONE instant: the state after the last physics substep. (The values
        # `out` carries are the observation the policy saw at the START of the 20 ms step; mixing those
        # with the end-of-step torque made torque and speed come from moments 20 ms apart.)
        rot = sim.smod._rot_from_quat(d.xquat[sim.base_id])
        proj_grav = rot.T @ np.array([0.0, 0.0, -1.0])
        ang_vel = rot.T @ d.cvel[sim.base_id][:3]
        jpos, jvel = d.qpos[sim.qpos_idx], d.qvel[sim.dof_idx]
        if out is None:
            cmd, pose = self.cmd, self.pose
        v = sim.smod.root_link_lin_vel_b(d, sim.base_id, rot)
        tlo, thi = sim.win_lo, sim.win_hi     # the window the applied torque was actually clipped to
        tdes = sim.tau_des
        rpy = sim.smod._rpy_from_rot(rot)
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, -float(proj_grav[2])))))
        wheels, illegal, selfc = sim.contacts()
        wc = sim.wheel_contact()
        p = d.xpos[sim.base_id]
        geo = np.concatenate([d.geom_xpos[sim.dyn], d.geom_xmat[sim.dyn]], axis=1)
        msg = {
            "t": round(float(d.time), 3), "rtf": round(rtf, 2), "scene": self.scene_ver,
            "world": self.world_key, "payload": self.payload, "paused": self.paused,
            "cmd": [round(float(x), 3) for x in cmd], "pose": [round(float(x), 3) for x in pose],
            "pos": [round(float(x), 4) for x in p], "v": [round(float(x), 4) for x in v],
            "w": [round(float(x), 4) for x in ang_vel],
            "rpy": [round(math.degrees(float(x)), 3) for x in rpy], "tilt": round(tilt, 2),
            "fall": tilt >= TILT_FALL_DEG, "wheels": wheels, "illegal": illegal, "self": selfc,
            "wc": [None if c is None else [c["fore"], c["side"]] for c in wc],
            "q": [round(float(x), 4) for x in jpos], "dq": [round(float(x), 3) for x in jvel],
            "tau": [round(float(x), 2) for x in sim.tau_app],
            "tgt": [round(float(x), 4) for x in sim.targets],
            "tlo": [round(float(x), 2) for x in tlo], "thi": [round(float(x), 2) for x in thi],
            "tdes": [round(float(x), 2) for x in tdes],
            "dqc": [round(float(x), 3) for x in sim.dq_clip],
            "act": [round(float(x), 3) for x in sim.actions],
            "deadman": self.deadman, "from": self.cmd_from,
            "geo": np.round(geo, 4).ravel().tolist(),
            "ev": self._ev_state(),
            "thold": self.thold.state(),
            "media": sim.media.state() if sim.media is not None else None,
            "obj": sim.objects(),
            "pl": sim.payload_rt.state() if sim.payload_rt is not None else None,
            "cl": sim.clearance(),
            "fp": sim.floorproj(),
            "clips": self.clips.state(float(d.time)) if self.clips is not None else None,
            "dash": self._dash_state(),
            "gait": self._gait_state(),
            "contact": self._contact_state(),
            "bq": [round(float(x), 5) for x in d.xquat[sim.base_id]],
            "push": self._push_state(sim),
        }
        data = ("data: " + json.dumps(msg, separators=(",", ":")) + "\n\n").encode()
        with self.frame_cv:
            self.frame = data
            self.frame_seq += 1
            self.frame_cv.notify_all()
        if out is not None:
            row = ([msg["t"], *msg["cmd"], *msg["pose"], *msg["pos"], *msg["v"], *msg["w"],
                                  *msg["rpy"], msg["tilt"], int(msg["fall"]), *[int(x) for x in wheels],
                                  illegal, selfc, self.payload, *msg["q"], *msg["dq"], *msg["tau"], *msg["act"],
                                  *(msg["media"]["sink_mm"] if msg["media"] else [0] * 4),
                                  *(msg["media"]["water_mm"] if msg["media"] else [0] * 4),
                                  msg["media"]["medium"] if msg["media"] else "",
                                  msg["media"]["plough_parts"] if msg["media"] else 0,
                                  *msg["tgt"], *msg["tlo"], *msg["thi"],
                                  self.payload_cfg["type"], *((msg["pl"] or {}).get("com_cm") or [0, 0, 0]),
                                  (msg["pl"] or {}).get("slams", 0),
                                  *((msg["cl"] or {}).get("ww") or [""] * 6), *((msg["cl"] or {}).get("lp") or [""] * 6),
                                  (msg["cl"] or {}).get("trunk", ""), (msg["cl"] or {}).get("min_n", ""),
                                  *msg["tdes"], *msg["dqc"],
                                  *fp_row(msg["fp"]), *contact.row(wc)])
            self.log_rows.append(row)
            if self.clips is not None:
                self.clips.push_row(float(msg["t"]), row)
            if len(self.log_rows) >= 250:
                self._flush_log()

    def _ev_state(self):
        lg = self.evlog
        if lg is None:
            return None
        return {"open": [lg.summary(e) for e in lg.open_events()], "n": len(lg.events),
                "last": lg.summary(lg.events[-1]) if lg.events else None,
                "pause_on": self.ev_pause, "cfg": self.ev_cfg, "tilt": self.det_tilt.state(),
                "render": lg.render_error is None}


LEGS = ("FL", "FR", "RL", "RR")
LEG_PAIRS = (("FL", "RL"), ("FR", "RR"), ("FL", "FR"), ("RL", "RR"), ("FL", "RR"), ("FR", "RL"))
J = ["FL_hip", "FL_thigh", "FL_calf", "FL_wheel", "FR_hip", "FR_thigh", "FR_calf", "FR_wheel",
     "RL_hip", "RL_thigh", "RL_calf", "RL_wheel", "RR_hip", "RR_thigh", "RR_calf", "RR_wheel"]
LOG_COLS = (["t", "cmd_vx", "cmd_vy", "cmd_wz", "pose_h", "pose_pitch", "pose_roll", "x", "y", "z",
             "vx_b", "vy_b", "vz_b", "wx_b", "wy_b", "wz_b", "roll_deg", "pitch_deg", "yaw_deg", "tilt_deg",
             "fall", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "illegal_contacts", "self_contacts",
             "payload_kg"] + [f"q_{j}" for j in J] + [f"dq_{j}" for j in J] + [f"tau_{j}" for j in J]
            + [f"act_{j}" for j in J]
            + [f"sink_mm_{w}" for w in ("FL", "FR", "RL", "RR")] + [f"water_mm_{w}" for w in ("FL", "FR", "RL", "RR")]
            + ["medium", "parts_in_sand"]
            + [f"target_{j}" for j in J] + [f"tau_min_{j}" for j in J] + [f"tau_max_{j}" for j in J]
            + ["payload_type", "payload_com_x_cm", "payload_com_y_cm", "payload_com_z_cm", "payload_slams"]
            + [f"gap_wheel_{a}_{b}_cm" for a, b in LEG_PAIRS] + [f"gap_legs_{a}_{b}_cm" for a, b in LEG_PAIRS]
            + ["gap_legs_trunk_cm", "closest_pair"]
            + [f"tau_wanted_{j}" for j in J] + [f"dq_at_clip_{j}" for j in J]
            + [f"floor_{l}_{p}_{a}_cm" for l in LEGS for p in ("hip", "thigh", "knee", "wheel") for a in ("x", "y")]
            + ["floor_com_x_cm", "floor_com_y_cm"]
            + [f"leg_{l}_{p}_{a}_cm" for l in LEGS for p in ("thigh", "knee", "wheel") for a in ("x", "y", "z")]
            + [f"dev_{l}_{p}_cm" for l in LEGS for p in ("thigh", "knee", "wheel")]
            + contact.COLS)


def fp_row(fp):
    """Telemetry values for the floor projection / leg side views (same order as the column names)."""
    if not fp:
        return [""] * (32 + 2 + 36 + 12)
    dev = [v for leg in fp["dev"] for v in leg] if fp["dev"] else [""] * 12
    return [v for row in fp["pts"] for v in row] + fp["com"] + [v for leg in fp["side"] for v in leg] + dev


# ============================================================================ HTTP
def make_handler(lab: Lab, vendor_local: bool):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # quiet
            pass

        def _send(self, code, body: bytes, ctype: str, cache=False):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=200):
            self._send(code, json.dumps(obj).encode(), "application/json")

        def do_GET(self):
            u = urlparse(self.path)
            path = u.path
            got = evalui.handle_get(lab.evalmgr, path, parse_qs(u.query), WEB) if lab.evalmgr else None
            if got is not None:
                return self._send(got[0], got[1], got[2])
            if path in ("/", "/index.html"):
                html = (WEB / "index.html").read_text()
                three = "/vendor/three.module.min.js" if vendor_local else VENDOR_FILES["three.module.min.js"]
                orbit = "/vendor/OrbitControls.js" if vendor_local else VENDOR_FILES["OrbitControls.js"]
                html = html.replace("__THREE__", three).replace("__ORBIT__", orbit)
                return self._send(200, html.encode(), "text/html; charset=utf-8")
            if path == "/recordings":
                return self._json({"recordings": rec_list()})
            if path == "/recview":
                q = parse_qs(u.query); se, cl = q.get("s", [""])[0], q.get("c", [""])[0]
                d = rec_dir(se, cl)
                if d is None:
                    return self._send(404, b"no such recording", "text/plain")
                if q.get("redo", ["0"])[0] == "1" and REC_JOBS.get(f"{se}/{cl}") != "rendering":
                    for fn in ("clip_video.mp4", "clip_video_side.mp4", "clip_view.html"):
                        (d / fn).unlink(missing_ok=True)
                    REC_JOBS.pop(f"{se}/{cl}", None)
                if (d / "clip_view.html").is_file() and (d / "clip_video.mp4").is_file():
                    self.send_response(302)
                    self.send_header("Location", f"/rec/{quote(se)}/{quote(cl)}/clip_view.html")
                    self.end_headers()
                    return
                st = REC_JOBS.get(f"{se}/{cl}") or rec_render(se, cl)
                if st == "done":
                    st = rec_render(se, cl)     # files were removed meanwhile: render again
                try:
                    CJ = json.loads((d / "clip.json").read_text()); pol = Path(CJ.get("policy") or "")
                    model = pol.parent.parent.name if pol.parent.name == "submission" else pol.stem
                    ttl = f"Rendering {cl.split('_')[0]} · {model} · {CJ.get('world')} · {(CJ.get('wall_start') or '').replace('T', ' ')}"
                except Exception:  # noqa: BLE001
                    ttl = f"Rendering {cl}"
                err = st.startswith("error")
                body = (f"<!doctype html><meta charset='utf-8'>{'' if err else '<meta http-equiv=refresh content=2>'}"
                        f"<title>{html_escape(ttl)}</title><body style='font-family:sans-serif;margin:40px'>"
                        f"<h2>{html_escape(ttl)}</h2><p>{html_escape(st)}</p>"
                        + ("" if err else "<p>Rendering the video (kinematic replay of the recording) and its page; this tab switches "
                                          "to it when ready (about 10–40 s).</p>") + "</body>")
                return self._send(500 if err else 200, body.encode(), "text/html; charset=utf-8")
            if path.startswith("/rec/"):
                parts = [unquote(x) for x in path.split("/")[2:]]
                if len(parts) == 3:
                    d = rec_dir(parts[0], parts[1]); fn = parts[2]
                    ext = Path(fn).suffix.lower()
                    if d is not None and "/" not in fn and not fn.startswith(".") and ext in REC_EXT and (d / fn).is_file():
                        data = (d / fn).read_bytes()
                        rng = self.headers.get("Range")
                        if ext == ".mp4" and rng and rng.startswith("bytes="):
                            a0, _, b0 = rng[6:].partition("-")
                            a1 = int(a0) if a0 else 0; b1 = min(int(b0) if b0 else len(data) - 1, len(data) - 1)
                            part = data[a1:b1 + 1]
                            self.send_response(206)
                            self.send_header("Content-Type", REC_EXT[ext]); self.send_header("Accept-Ranges", "bytes")
                            self.send_header("Content-Range", f"bytes {a1}-{b1}/{len(data)}")
                            self.send_header("Content-Length", str(len(part))); self.end_headers()
                            self.wfile.write(part)
                            return
                        return self._send(200, data, REC_EXT[ext])
                return self._send(404, b"not found", "text/plain")
            if path in ("/joints", "/joints.html"):
                html_j = (WEB / "joints.html").read_text()
                return self._send(200, html_j.encode(), "text/html; charset=utf-8")
            if path == "/joints.js":
                return self._send(200, (WEB / "joints.js").read_bytes(), "text/javascript")
            if path == "/app.js":
                return self._send(200, (WEB / "app.js").read_bytes(), "text/javascript")
            if path.startswith("/vendor/"):
                p = VENDOR / Path(path).name
                if p.is_file():
                    return self._send(200, p.read_bytes(), "text/javascript", cache=True)
                return self._send(404, b"", "text/plain")
            if path == "/info":
                c = lab.sim.c
                dep = c.deploy_cfg or {}
                return self._json({"worlds": list(lab.worlds), "world": lab.world_key, "payload": lab.payload,
                                   "policy": lab.policy, "twist": dep.get("twist_command"),
                                   "pose": dep.get("pose_command"), "has_pose": bool(c.has_pose_cmd),
                                   "scene": lab.scene_ver, "deadman_s": DEADMAN_S, "joints": J,
                                   "pose_now": [float(x) for x in lab.pose],
                                   "log": str(lab.session), "limits": lab.joint_limits(),
                                   "motor": lab.a.motor, "motor_text": motorlim.TEXT[lab.a.motor], "wheel_armature": WHEEL_ARMATURE,
                                   "soft_factor": (lab.limits_cache or {}).get("soft_factor"),
                                   "kinds": KINDS, "ev_cfg": lab.ev_cfg,
                                   "payload_cfg": lab.payload_cfg, "payload_types": plmod.TYPES,
                                   "payload_desc": lab.sim.payload_desc})
            if path == "/events":
                mon = lab.evlog
                return self._json({"session": str(lab.session), "render": mon.render_error is None,
                                   "render_error": mon.render_error,
                                   "events": [mon.summary(e) for e in mon.events]})
            if path.startswith("/ev/"):
                parts = path.split("/")
                if len(parts) == 4 and lab.evlog is not None:
                    name, fn = parts[2], parts[3]
                    if name in {e["name"] for e in lab.evlog.events} and fn in (
                            "report.html", "event.json", "chase.png", "closeup_side.png",
                            "closeup_front.png", "browser_view.png"):
                        f = lab.evlog.out / name / fn
                        if f.is_file():
                            ct = {"html": "text/html; charset=utf-8", "json": "application/json",
                                  "png": "image/png"}[fn.rsplit(".", 1)[1]]
                            return self._send(200, f.read_bytes(), ct)
                return self._send(404, b"not found", "text/plain")
            if path.startswith("/dash/"):
                parts = path.split("/")
                fn_ok = ("dash_side.png", "dash_gait.png", "dash_contact.png", "dash.json", "dash.mp4", "substeps.csv.gz")
                if len(parts) == 4 and parts[2].isdigit() and parts[3] in fn_ok:
                    e = next((e for e in lab.dash_saved if e["id"] == int(parts[2])), None)
                    f = Path(e["folder"]) / parts[3] if e is not None else None
                    if f is not None and f.is_file():
                        ct = {"png": "image/png", "json": "application/json", "mp4": "video/mp4",
                              "gz": "application/gzip"}[parts[3].rsplit(".", 1)[1]]
                        return self._send(200, f.read_bytes(), ct)
                return self._send(404, b"not found", "text/plain")
            if path.startswith("/contact/"):
                parts = path.split("/")
                if len(parts) == 4 and parts[2].isdigit() and parts[3] in ("contact.png", "contact.json"):
                    e = next((e for e in lab.contact_saved if e["id"] == int(parts[2])), None)
                    f = Path(e["folder"]) / parts[3] if e is not None else None
                    if f is not None and f.is_file():
                        return self._send(200, f.read_bytes(), "image/png" if parts[3].endswith("png") else "application/json")
                return self._send(404, b"not found", "text/plain")
            if path.startswith("/gait/"):
                parts = path.split("/")
                if len(parts) == 4 and parts[2].isdigit() and parts[3] in ("gait.png", "gait.json"):
                    e = next((e for e in lab.gait_saved if e["id"] == int(parts[2])), None)
                    f = Path(e["folder"]) / parts[3] if e is not None else None
                    if f is not None and f.is_file():
                        return self._send(200, f.read_bytes(), "image/png" if parts[3].endswith("png") else "application/json")
                return self._send(404, b"not found", "text/plain")
            if path == "/scene":
                return self._json(dict(lab.sim.scene_json(), scene=lab.scene_ver))
            if path.startswith("/mesh/"):
                mid = int(path.split("/")[-1])
                key = ("m", lab.scene_ver, mid)
                if key not in lab.mesh_cache:
                    lab.mesh_cache[key] = lab.sim.mesh_bytes(mid, lab.a.mesh_cell)
                return self._send(200, lab.mesh_cache[key], "application/octet-stream")
            if path.startswith("/hfield/"):
                return self._send(200, lab.sim.hfield_bytes(int(path.split("/")[-1])), "application/octet-stream")
            if path == "/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                rate = float(parse_qs(u.query).get("hz", ["50"])[0])
                min_dt, last_seq, last_t = 1.0 / max(1.0, min(rate, 60.0)), -1, 0.0
                try:
                    while True:
                        with lab.frame_cv:
                            lab.frame_cv.wait_for(lambda: lab.frame_seq != last_seq, timeout=1.0)
                            frame, last_seq = lab.frame, lab.frame_seq
                        now = time.perf_counter()
                        if now - last_t < min_dt:
                            time.sleep(min_dt - (now - last_t))
                        last_t = time.perf_counter()
                        self.wfile.write(frame or b": idle\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            return self._send(404, b"not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(n)
            if self.path.startswith("/snapshot"):
                ev_id = int(parse_qs(urlparse(self.path).query).get("id", ["0"])[0])
                if lab.evlog is not None and n < 20_000_000:
                    lab.evlog.add_browser_view(ev_id, raw)
                return self._send(204, b"", "text/plain")
            body = json.loads(raw or b"{}")
            if self.path.startswith("/evalapi/") and lab.evalmgr is not None:
                got = evalui.handle_post(lab.evalmgr, self.path, body)
                return self._json(got) if got is not None else self._send(404, b"", "text/plain")
            if self.path == "/cmd":
                # values are applied exactly as sent (no ramp, no filter, no clamp beyond the
                # evaluator's own deploy.yaml term clip inside the observation)
                with lab.lock:
                    if "v" in body:
                        lab.cmd[:] = [float(x) for x in body["v"]]
                        lab.cmd_t = time.time()
                        lab.cmd_from = self.client_address[0]
                        lab.deadman = False
                    if "pose" in body:
                        lab.pose[:] = [float(x) for x in body["pose"]]
                return self._send(204, b"", "text/plain")
            if self.path == "/control":
                op = body.get("op")
                if op == "kick":
                    with lab.lock:
                        lab.kick = np.array(body.get("v", [0, 0, 0]), float)
                elif op == "push":
                    req = dict(force=min(max(float(body.get("force", 250)), 0.0), 1000.0),
                               dur=min(max(float(body.get("dur", 0.1)), 0.005), 2.0),
                               point=[float(x) for x in body.get("point", [0, 0, 0])][:3],
                               dir=[float(x) for x in body.get("dir", [0, -1])][:3],
                               label=str(body.get("label", ""))[:60])
                    with lab.lock:
                        lab.push_req = req
                else:
                    with lab.lock:
                        lab.requests.append(body)
                return self._send(204, b"", "text/plain")
            return self._send(404, b"", "text/plain")

    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=str(REPO),
                    help="organisers' repo whose scripts/sim2sim_mujoco_dhav1w.py defines the physics "
                         "(default: the repo this folder sits in)")
    ap.add_argument("--policy", default=None,
                    help="final.pt, with deploy.yaml next to it (default: <repo>/submission/final.pt)")
    ap.add_argument("--worlds", nargs="*", default=[str(HERE / "worlds")],
                    help="folders with world .xml files, built by make_worlds.py (default: drivelab_simulator/worlds)")
    ap.add_argument("--world", default="flat (organisers)")
    ap.add_argument("--payload", type=float, default=0.0, help="payload mass [kg] (with no --payload-type: rigid)")
    ap.add_argument("--payload-type", default=None, choices=list(plmod.TYPES), help="see payload.py")
    ap.add_argument("--payload-x", type=float, default=0.0, help="COM offset fore/aft [cm], -5..5")
    ap.add_argument("--payload-y", type=float, default=0.0, help="COM offset left(+)/right(-) [cm], -7..7")
    ap.add_argument("--payload-z", type=float, default=0.0, help="COM offset up [cm], 0..14 (above the 10 cm mount)")
    ap.add_argument("--payload-fill", type=float, default=0.5, help="water: fill fraction 0.1..0.9")
    ap.add_argument("--payload-cans", type=int, default=1, help="water: number of cans 1..3")
    ap.add_argument("--payload-chaos", type=float, default=0.3, help="water/sandbag: irregular forcing 0..1")
    ap.add_argument("--wheel-armature", type=float, default=None,
                    help="set the wheel joints' armature (e.g. 20 locks the wheels, as in locked-wheel training); NOT the organisers' physics")
    ap.add_argument("--motor", default=motorlim.DEFAULT, choices=motorlim.LAWS,
                    help="leg torque limit: bench = 21 Nov bench curve (default), sim = the evaluator's law; see motor.py")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--roll-thr", type=float, default=17.0, help="TILT LEFT/RIGHT event: |roll - standing roll| [deg]")
    ap.add_argument("--pitch-thr", type=float, default=17.0, help="PITCH event: |pitch - standing pitch| [deg]")
    ap.add_argument("--wheel-cap", type=float, default=33.0, help="WHEEL OVERSPEED event: any wheel faster than this [rad/s] "
                    "(organiser rule 33-35; also settable in the events tab)")
    ap.add_argument("--pitch-events", action="store_true", help="old flag: pitch events are now on by default")
    ap.add_argument("--no-pitch-events", action="store_true", help="start with pitch events switched off")
    ap.add_argument("--mesh-cell", type=float, default=0.004,
                    help="mesh simplification grid for the browser [m]; 0 = full detail")
    a = ap.parse_args()
    a.policy = a.policy or str(Path(a.repo).expanduser() / "submission" / "final.pt")
    global WHEEL_ARMATURE
    WHEEL_ARMATURE = a.wheel_armature

    vendor_local = fetch_vendor()
    lab = Lab(a)
    lab.evalmgr = evalui.EvalManager(lab.policy, Path(a.repo).expanduser().resolve())
    threading.Thread(target=lab.run, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(lab, vendor_local))
    srv.daemon_threads = True
    print("\n[drivelab] ready")
    print(f"  laptop : http://127.0.0.1:{a.port}")
    for ip in lan_ips():
        print(f"  phone  : http://{ip}:{a.port}   (same Wi-Fi)")
    print(f"  policy : {lab.policy}")
    print(f"  motors : {motorlim.TEXT[a.motor]}  (--motor {a.motor})")
    print(f"  worlds : {', '.join(lab.worlds)}")
    print(f"  logs   : {LOGS}/<session>/telemetry.csv (50 Hz) + events/ (one folder per event)")
    print(f"  joints : http://127.0.0.1:{a.port}/joints  (joint monitor: q, omega, torque with limits)")
    print(f"  eval   : http://127.0.0.1:{a.port}/eval    (evaluation: run each test or the full protocol on a policy)")
    print("  gait   : Gait clip button or key G -> <session>/gait/gaitNNN_t<time>/gait.png (last 5 s, side view)")
    print("  contact: Contact map button or key T -> <session>/contact/contactNNN_t<time>/contact.png (last 10 s)")
    print("  dash   : 100 m dash button or key M (Esc aborts) -> <session>/dash/dashNNN_<time>/")
    print(f"  joint log: <session>/joint_events.jsonl + joint_summary.json  (read: python {HERE / 'jointlog.py'} <session>)")
    print("  stop   : Ctrl+C\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if lab.dash is not None:
            lab.dash.finish("aborted", "DriveLab stopped")
            lab._dash_done()
        for t in lab.dash_threads + lab.gait_threads:
            if t.is_alive():
                print("[dash] waiting for the dash files to be written ...", flush=True)
                t.join(timeout=300)
        lab._flush_log()
        if lab.evlog is not None:
            lab.evlog.close_all()
        if lab.jlog is not None:
            lab.jlog.close()
        if lab.clips is not None:
            lab.clips.close("DriveLab stopped")
        print("[drivelab] stopped")
        os._exit(0)


if __name__ == "__main__":
    main()
