#!/usr/bin/env python3
"""DriveLab: live testbench for DHAV-1W deploy policies (laptop + phone over Wi-Fi).

The physics/policy loop reuses the ORGANISERS' evaluator setup verbatim
(`build_context` from scripts/sim2sim_mujoco_dhav1w.py of the submission repo: deploy.yaml
parsing, joint order, obs clips/scales, history layout, raw-action clip, DC-motor torque-speed
curve, spawn, payload) and re-implements only its per-step loop, line for line, so what you
drive is what the scorer runs. No motor noise, no command filtering: the command you send is
written into the observation on the next 50 Hz policy step exactly as sent.

Rendering happens in the BROWSER (three.js, WebGL): the server streams only state (~50 Hz
JSON over Server-Sent Events), never images. That keeps the laptop CPU on physics and lets a
phone on the same Wi-Fi drive and watch at full frame rate.

    conda activate dhav
    python drivelab/drivelab.py --policy submission/final.pt      # from the repo root

then open the printed URLs (laptop: http://127.0.0.1:8770, phone: http://<laptop-ip>:8770).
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
from urllib.parse import parse_qs, urlparse

import numpy as np

# macOS: the organisers' driver sets MUJOCO_GL=egl when there is no DISPLAY, and egl does not exist
# on macOS, so importing it fails. An explicit MUJOCO_GL wins in the driver; glfw is macOS's default.
if sys.platform == "darwin":
    os.environ.setdefault("MUJOCO_GL", "glfw")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from events import KINDS, EventLog, SelfCollisionDetector, TiltDetector  # noqa: E402
from media import Media  # noqa: E402
from realism import RealismState  # noqa: E402

WEB = HERE / "web"
LOGS = HERE / "logs"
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


def organisers_flat(repo) -> Path | None:
    """The organisers' flat scene. It is generated (and gitignored, `xmls/scene_*`), so a fresh clone
    doesn't have it: build it with their own scripts/_scene_builder.py if it is missing."""
    repo = Path(repo).expanduser()
    flat = repo / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
    if not flat.is_file():
        try:
            sys.path.insert(0, str(repo / "scripts"))
            import _scene_builder
            _scene_builder.resolve_scene("flat")
            print(f"[drivelab] generated the organisers' flat scene: {flat}")
        except Exception as e:  # noqa: BLE001
            print(f"[drivelab] no organisers' flat scene and could not build it ({type(e).__name__}: {e})")
    return flat if flat.is_file() else None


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

    def __init__(self, smod, policy: str, world: str, payload_kg: float, spawn_surface_z: float,
                 realism=None):
        import mujoco  # noqa: F401  (imported by the driver too)

        self.smod = smod
        argv = ["-m", world, "-p", policy]
        if payload_kg:
            argv += ["--payload-kg", f"{payload_kg}"]
        if spawn_surface_z:
            argv += ["--spawn-surface-z", f"{spawn_surface_z}"]
        args = smod._build_parser().parse_args(argv)
        self.c = c = smod.build_context(args)
        self.world, self.payload = world, payload_kg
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
        self.tau_app = np.zeros(self.nj)
        self.actions = np.zeros(self.nj, np.float32)
        self.ps = 0
        if hasattr(self.policy, "reset"):
            with contextlib.suppress(Exception):
                self.policy.reset()
        self._index_geoms()
        # realism.Realism options (backtest.py --profile); None = the organisers' loop exactly
        self.rs = RealismState(realism, self) if realism is not None else None
        self.media = Media.from_model(self)       # sand / water physics if the world declares it
        if self.media is not None:
            print(f"[drivelab] media world: {len(self.media.sand)} sand patch(es), "
                  f"{len(self.media.water)} water zone(s) -> extra terramechanics/hydro forces on")

    # ---------------------------------------------------------------- geometry for the browser
    def _index_geoms(self):
        import mujoco

        m = self.model
        root = m.body_rootid
        robot_root = root[self.base_id]
        self.robot_geom = np.array([root[m.geom_bodyid[g]] == robot_root for g in range(m.ngeom)])
        wheel_ids = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in self.smod.FOOT_GEOM_NAMES]
        self.wheel_geom = np.zeros(m.ngeom, bool)
        self.wheel_geom[[g for g in wheel_ids if g >= 0]] = True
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
    def step(self, cmd_vel: np.ndarray, cmd_pose: np.ndarray, kick: np.ndarray | None, on_substep=None,
             before_substep=None):
        """Exactly the organisers' _rollout(): obs -> policy -> targets, then `decimation`
        physics substeps of PD + DC-motor clip. Only additions: optional base velocity kick, optional
        hooks around each substep (backtest.py uses `before_substep` for timed pushes), and the
        realism options (self.rs; None leaves every line as the organisers wrote it)."""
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
        g_obs, w_obs = self.rs.observe(proj_grav, ang_vel) if self.rs else (proj_grav, ang_vel)

        def term(name, raw, scale=1.0):
            clip = c.term_clips.get(name)
            if clip is not None:
                raw = np.clip(raw, clip[0], clip[1])
            return raw * scale

        parts = [term("velocity_commands", cmd_vel), term("base_ang_vel", w_obs, c.ang_vel_scale),
                 term("projected_gravity", g_obs), term("joint_pos_rel", jpr),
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
        for _ in range(self.decimation):
            q, dq = d.qpos[self.qpos_idx], d.qvel[self.dof_idx]
            tgt = self.rs.targets(self.targets) if self.rs else self.targets
            tau_des = np.where(self.is_pos, self.kp * (tgt - q) + self.kd * (-dq),
                               self.kd * (tgt - dq))
            tau = self.rs.clip(c.actuator, tau_des, dq) if self.rs else c.actuator.clip(tau_des, dq)[0]
            ok = np.isfinite(tau) & (self.act_idx >= 0)
            d.ctrl[self.act_idx[ok]] = tau[ok]
            if self.media is not None:
                self.media.apply()    # sand / water forces for this substep (xfrc_applied)
            if before_substep is not None:
                before_substep()      # e.g. an external push force, added after the media forces
            mujoco.mj_step(self.model, d)
            if self.rs is not None:
                r = smod._rot_from_quat(d.xquat[self.base_id])
                self.rs.after_substep(r, r.T @ d.cvel[self.base_id][:3], d.qvel[self.base_dof:self.base_dof + 3],
                                      self.model.opt.gravity)
            if on_substep is not None:
                on_substep()          # event detectors (self-collision, tilt), every 0.5 ms substep
        self.tau_app = tau
        self.ps += 1
        return rot, proj_grav, ang_vel, jpos, jvel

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
        m, d = self.model, self.data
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
        self.payload = float(a.payload)
        self.lock = threading.Lock()
        self.cmd = np.zeros(3, np.float32)
        self.pose = np.zeros(3, np.float32)
        self.cmd_t = 0.0
        self.cmd_from = "-"
        self.deadman = False
        self.kick = None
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
        self.ev_pause = False
        self.ev_cfg = {"roll_thr": float(a.roll_thr), "pitch_thr": float(a.pitch_thr),
                       "roll_on": True, "pitch_on": not a.no_pitch_events, "selfcol_on": True}
        self.limits_cache = None
        self.status = "starting"
        self._build()
        self.pose[:] = np.asarray(self.sim.c.cmd_pose, np.float32)  # descriptor nominal (deviation 0)

    def _find_worlds(self) -> dict:
        w = {}
        flat = organisers_flat(self.a.repo)
        if flat is not None:
            w["flat (organisers)"] = str(flat)
        for d in self.a.worlds:
            for p in sorted(Path(d).expanduser().glob("*.xml")):
                w[p.stem] = str(p.resolve())
        if not w:
            raise SystemExit("no worlds found; pass --worlds <dir with scene .xml files>")
        return w

    def _build(self):
        self._flush_log()
        path = self.worlds[self.world_key]
        print(f"[drivelab] building world '{self.world_key}' (payload {self.payload} kg)")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.sim = Sim(self.smod, self.policy, path, self.payload, 0.0)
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
        self.evlog = EventLog(self.sim, self.session / "events",
                              {"world": self.world_key, "payload_kg": self.payload, "policy": self.policy},
                              on_onset=self._on_event)
        self.det_sc = SelfCollisionDetector(self.evlog)
        self.det_sc.enabled = self.ev_cfg["selfcol_on"]
        cfg = self.ev_cfg
        self.det_tilt = TiltDetector(self.evlog, cfg["roll_thr"], cfg["pitch_thr"], cfg["roll_on"], cfg["pitch_on"])
        self.limits_cache = None
        self.status = "running"

    def _on_event(self, ev):
        if self.ev_pause:
            self.paused = True        # freeze within one policy step of the onset for inspection

    def _substep(self):
        self.det_sc.check()
        self.det_tilt.check()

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
                    self.payload = max(0.0, min(30.0, float(r.get("kg", 0))))
                    self._build()
                elif r["op"] == "pause":
                    self.paused = bool(r.get("on", not self.paused))
                elif r["op"] == "ev_pause":
                    self.ev_pause = bool(r.get("on", not self.ev_pause))
                elif r["op"] == "ev_cfg":
                    for k in ("roll_thr", "pitch_thr", "roll_on", "pitch_on", "selfcol_on"):
                        if k in r:
                            self.ev_cfg[k] = r[k]
                    self.det_tilt.config(self.ev_cfg["roll_thr"], self.ev_cfg["pitch_thr"],
                                         self.ev_cfg["roll_on"], self.ev_cfg["pitch_on"])
                    self.det_sc.enabled = bool(self.ev_cfg["selfcol_on"])
                elif r["op"] == "rehome":
                    self.det_tilt.rehome()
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
            self.evlog.cmd, self.evlog.pose = cmd, pose
            out = sim.step(cmd, pose, kick, on_substep=self._substep)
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
        if out is None:
            rot = sim.smod._rot_from_quat(d.xquat[sim.base_id])
            proj_grav = rot.T @ np.array([0.0, 0.0, -1.0])
            ang_vel = rot.T @ d.cvel[sim.base_id][:3]
            jpos, jvel = d.qpos[sim.qpos_idx], d.qvel[sim.dof_idx]
            cmd, pose = self.cmd, self.pose
        else:
            rot, proj_grav, ang_vel, jpos, jvel = out
        v = sim.smod.root_link_lin_vel_b(d, sim.base_id, rot)
        tlo, thi = sim.c.actuator.limits(np.asarray(jvel, float))   # DC-motor torque window at this speed
        rpy = sim.smod._rpy_from_rot(rot)
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, -float(proj_grav[2])))))
        wheels, illegal, selfc = sim.contacts()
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
            "q": [round(float(x), 4) for x in jpos], "dq": [round(float(x), 3) for x in jvel],
            "tau": [round(float(x), 2) for x in sim.tau_app],
            "tgt": [round(float(x), 4) for x in sim.targets],
            "tlo": [round(float(x), 2) for x in tlo], "thi": [round(float(x), 2) for x in thi],
            "act": [round(float(x), 3) for x in sim.actions],
            "deadman": self.deadman, "from": self.cmd_from,
            "geo": np.round(geo, 4).ravel().tolist(),
            "ev": self._ev_state(),
            "media": sim.media.state() if sim.media is not None else None,
            "obj": sim.objects(),
        }
        data = ("data: " + json.dumps(msg, separators=(",", ":")) + "\n\n").encode()
        with self.frame_cv:
            self.frame = data
            self.frame_seq += 1
            self.frame_cv.notify_all()
        if out is not None:
            self.log_rows.append([msg["t"], *msg["cmd"], *msg["pose"], *msg["pos"], *msg["v"], *msg["w"],
                                  *msg["rpy"], msg["tilt"], int(msg["fall"]), *[int(x) for x in wheels],
                                  illegal, selfc, self.payload, *msg["q"], *msg["dq"], *msg["tau"], *msg["act"],
                                  *(msg["media"]["sink_mm"] if msg["media"] else [0] * 4),
                                  *(msg["media"]["water_mm"] if msg["media"] else [0] * 4),
                                  msg["media"]["medium"] if msg["media"] else "",
                                  msg["media"]["plough_parts"] if msg["media"] else 0,
                                  *msg["tgt"], *msg["tlo"], *msg["thi"]])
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


J = ["FL_hip", "FL_thigh", "FL_calf", "FL_wheel", "FR_hip", "FR_thigh", "FR_calf", "FR_wheel",
     "RL_hip", "RL_thigh", "RL_calf", "RL_wheel", "RR_hip", "RR_thigh", "RR_calf", "RR_wheel"]
LOG_COLS = (["t", "cmd_vx", "cmd_vy", "cmd_wz", "pose_h", "pose_pitch", "pose_roll", "x", "y", "z",
             "vx_b", "vy_b", "vz_b", "wx_b", "wy_b", "wz_b", "roll_deg", "pitch_deg", "yaw_deg", "tilt_deg",
             "fall", "wheel_FL", "wheel_FR", "wheel_RL", "wheel_RR", "illegal_contacts", "self_contacts",
             "payload_kg"] + [f"q_{j}" for j in J] + [f"dq_{j}" for j in J] + [f"tau_{j}" for j in J]
            + [f"act_{j}" for j in J]
            + [f"sink_mm_{w}" for w in ("FL", "FR", "RL", "RR")] + [f"water_mm_{w}" for w in ("FL", "FR", "RL", "RR")]
            + ["medium", "parts_in_sand"]
            + [f"target_{j}" for j in J] + [f"tau_min_{j}" for j in J] + [f"tau_max_{j}" for j in J])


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
            if path in ("/", "/index.html"):
                html = (WEB / "index.html").read_text()
                three = "/vendor/three.module.min.js" if vendor_local else VENDOR_FILES["three.module.min.js"]
                orbit = "/vendor/OrbitControls.js" if vendor_local else VENDOR_FILES["OrbitControls.js"]
                html = html.replace("__THREE__", three).replace("__ORBIT__", orbit)
                return self._send(200, html.encode(), "text/html; charset=utf-8")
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
                                   "soft_factor": (lab.limits_cache or {}).get("soft_factor"),
                                   "kinds": KINDS, "ev_cfg": lab.ev_cfg})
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
                else:
                    with lab.lock:
                        lab.requests.append(body)
                return self._send(204, b"", "text/plain")
            return self._send(404, b"", "text/plain")

    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--policy", required=True, help="final.pt (deploy.yaml must sit next to it)")
    ap.add_argument("--repo", default=str(HERE.parent),
                    help="organisers' repo whose scripts/sim2sim_mujoco_dhav1w.py defines the physics")
    ap.add_argument("--worlds", nargs="*", default=[str(HERE / "worlds")],
                    help="folders with world .xml files (your testbench library)")
    ap.add_argument("--world", default="flat (organisers)")
    ap.add_argument("--payload", type=float, default=0.0)
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--roll-thr", type=float, default=18.0, help="TILT LEFT/RIGHT event: |roll - standing roll| [deg]")
    ap.add_argument("--pitch-thr", type=float, default=18.0, help="PITCH event: |pitch - standing pitch| [deg]")
    ap.add_argument("--no-pitch-events", action="store_true", help="start with pitch events switched off")
    ap.add_argument("--mesh-cell", type=float, default=0.004,
                    help="mesh simplification grid for the browser [m]; 0 = full detail")
    a = ap.parse_args()

    vendor_local = fetch_vendor()
    lab = Lab(a)
    threading.Thread(target=lab.run, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", a.port), make_handler(lab, vendor_local))
    srv.daemon_threads = True
    print("\n[drivelab] ready")
    print(f"  laptop : http://127.0.0.1:{a.port}")
    for ip in lan_ips():
        print(f"  phone  : http://{ip}:{a.port}   (same Wi-Fi)")
    print(f"  policy : {lab.policy}")
    print(f"  worlds : {', '.join(lab.worlds)}")
    print(f"  logs   : {LOGS}/<session>/telemetry.csv (50 Hz) + events/ (one folder per event)")
    print(f"  joints : http://127.0.0.1:{a.port}/joints  (joint monitor: q, omega, torque with limits)")
    print("  stop   : Ctrl+C\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        lab._flush_log()
        if lab.evlog is not None:
            lab.evlog.close_all()
        print("[drivelab] stopped")
        os._exit(0)


if __name__ == "__main__":
    main()
