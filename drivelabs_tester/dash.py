"""DriveLab 100 m dash: a scripted straight-line sprint and stop, recorded in full.

Button "100 m dash" (key M; the same button or Esc aborts). Uses the world, payload and policy that are
loaded now. The command is generated here, manual inputs are ignored while the dash runs:

  settle   command 0 until the robot is at rest (|v| < 0.05 m/s) for 1 s (at most 15 s), then the start
           position and heading are recorded: forward distance = displacement along that heading
  accel    forward command ramps 0 -> full scale vx at `ramp` m/s^2 (default 2), then held; vy = yaw rate = 0
  brake    once 100 m are covered: command 0
  rest     |v| < 0.05 m/s; the dash ends after 1 s of rest, or 20 s after the brake point
Outcome: completed | aborted (button / Esc / reset / world change / 100 m not reached in 120 s) |
fell (tilt >= 70 deg, the challenge limit DriveLab already uses).

While it runs only states are recorded (every 50 Hz policy step, plus every 0.5 ms substep). After it ends a
background thread replays the recorded qpos into a COPY of the model and writes

  logs/<session>/dash/dashNNN_<YYYYMMDD_HHMMSS>/
    dash.json         every policy step (phase, commands, base state, CoM, payload, 16 joints, actions,
                      contacts, traced points, qpos) + events / joint-limit episodes + a summary block
    substeps.csv.gz   2 kHz q, dq, tau, tau_wanted (same format as the clips)
    dash_gait.png     side-view gait plot (knee and wheel paths in the body frame) per 5 s segment (see gait.py)
    dash_contact.png  contact time of each wheel and the axle -> contact point direction maps (see contact.py)
    dash_side.png     ~10 side-view MuJoCo renders over the whole run with the traced points' paths drawn on
                      them (projected with the render camera itself), and a height-vs-distance plot under it
    dash.mp4          side-view tracking video, 30 fps (needs imageio + imageio-ffmpeg; skipped otherwise)
"""

from __future__ import annotations

import copy
import csv
import gzip
import hashlib
import json
import math
import threading
from datetime import datetime
from pathlib import Path

import numpy as np

import contact
import gait
from events import roll_pitch_deg

DIST_M = 100.0
REST_V = 0.05            # m/s: "at rest"
REST_S = 1.0             # s of rest that ends settle / the dash
SETTLE_MAX_S = 15.0
BRAKE_MAX_S = 20.0
ACCEL_MAX_S = 120.0
FALL_DEG = 70.0
SAT_FRAC = 0.01          # same rule as jointlog.py: clipped by more than 1 % of peak torque

LEGS = ("FL", "FR", "RL", "RR")
# hip = abduction joint, knee = calf joint, wheel = wheel axle (DriveLab's floor-projection naming)
LEG_PARTS = (("hip", "hip"), ("knee", "calf"), ("wheel", "wheel"))
LEG_COLORS = {"FL": "#E69F00", "FR": "#56B4E9", "RL": "#009E73", "RR": "#D55E00"}   # Okabe-Ito
PART_STYLE = {"hip": "-", "knee": "--", "wheel": ":"}

PANEL_W, PANEL_H = 480, 360
N_PANELS = 10
CAM_DIST, CAM_ELEV = 2.6, -5.0
VID_W, VID_H, VID_FPS = 1280, 720, 30


class Dash:
    """One dash. Driven from the DriveLab sim thread: command() before each policy step, on_step() after it,
    on_sub() after every physics substep. finish() hands the recording to a background writer."""

    def __init__(self, lab, n: int, vmax: float, ramp: float, joints: list[str]):
        import mujoco

        self.joints = list(joints)

        self.mj = mujoco
        self.lab, self.sim = lab, lab.sim
        sim = self.sim
        self.id = n
        self.vmax = max(0.1, float(vmax))
        self.ramp = max(0.05, float(ramp))
        self.dt = sim.decimation * sim.model.opt.timestep
        self.model = copy.deepcopy(sim.model)            # the writer renders from this, never from the live model
        self.wall = datetime.now()
        self.name = f"dash{n:03d}_{self.wall:%Y%m%d_%H%M%S}"
        self.session = lab.session
        self.out = lab.session / "dash" / self.name
        self.meta = {"world": lab.world_key, "payload": dict(lab.payload_cfg),
                     "policy_file": Path(lab.policy).name, "motor": sim.motor}
        self.policy_path = lab.policy
        self.phase = "settle"
        self.t_phase = float(sim.data.time)
        self.t_rest = None
        self.t_begin = float(sim.data.time)
        self.t0 = None                                  # accel start (time zero of the run)
        self.p0 = self.h0 = None                        # start xy, heading unit vector
        self.yaw0 = 0.0
        self.roll0 = self.pitch0 = 0.0
        self.t_brake = None
        self.settle_timeout = False
        self.n_accel = 0
        self.outcome = None
        self.reason = ""
        self.steps: list[dict] = []
        self.qpos: list[np.ndarray] = []
        self.sub_t: list[float] = []
        self.sub_v: list[np.ndarray] = []
        self.dist = 0.0
        self.speed = 0.0
        m = sim.model
        name2id = lambda kind, s: mujoco.mj_name2id(m, kind, s)  # noqa: E731
        self.jids = {(leg, p): name2id(mujoco.mjtObj.mjOBJ_JOINT, f"{leg}_{j}_joint")
                     for leg in LEGS for p, j in LEG_PARTS}
        pb = name2id(mujoco.mjtObj.mjOBJ_BODY, "dl_payload")
        self.payload_body = pb if pb >= 0 else None
        self.trace_names = (["com", "base"] + (["payload"] if self.payload_body is not None else [])
                            + [f"{leg}_{p}" for leg in LEGS for p, _ in LEG_PARTS])
        print(f"[dash] #{n} started: settle, then 0 -> {self.vmax:g} m/s at {self.ramp:g} m/s^2, "
              f"brake at {DIST_M:g} m", flush=True)

    # ------------------------------------------------------------------ driving
    def command(self) -> np.ndarray:
        if self.phase == "accel":
            self.n_accel += 1
            return np.array([min(self.vmax, self.ramp * self.n_accel * self.dt), 0.0, 0.0], np.float32)
        return np.zeros(3, np.float32)

    def traced(self, d) -> dict:
        b = self.sim.base_id
        pts = {"com": d.subtree_com[b], "base": d.xpos[b]}
        if self.payload_body is not None:
            pts["payload"] = d.subtree_com[self.payload_body]
        for (leg, p), jid in self.jids.items():
            pts[f"{leg}_{p}"] = d.xanchor[jid] if jid >= 0 else d.xpos[b]
        return {k: [round(float(x), 5) for x in v] for k, v in pts.items()}

    def on_sub(self):
        s, d = self.sim, self.sim.data
        self.sub_t.append(float(d.time))
        self.sub_v.append(np.concatenate([d.qpos[s.qpos_idx], d.qvel[s.dof_idx],
                                          getattr(s, "tau_sub", s.tau_app), s.tau_des]).astype(np.float32))

    def on_step(self, cmd, pose):
        """Record the state at the end of this policy step, then advance the phase."""
        s, d, smod = self.sim, self.sim.data, self.sim.smod
        t = float(d.time)
        rot = smod._rot_from_quat(d.xquat[s.base_id])
        yaw = math.atan2(rot[1, 0], rot[0, 0])
        roll, pitch = roll_pitch_deg(d.xquat[s.base_id])
        proj_grav = rot.T @ np.array([0.0, 0.0, -1.0])
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, -float(proj_grav[2])))))
        v_w = np.array(d.qvel[s.base_dof:s.base_dof + 3], float)
        v_b = smod.root_link_lin_vel_b(d, s.base_id, rot)
        w_b = rot.T @ d.cvel[s.base_id][:3]
        speed = float(np.linalg.norm(v_w))
        self.speed = float(math.hypot(v_w[0], v_w[1]))
        p = d.xpos[s.base_id]
        if self.p0 is not None:
            self.dist = float(np.dot(p[:2] - self.p0, self.h0))
        wheels, illegal, selfc = s.contacts()
        q, dq = d.qpos[s.qpos_idx], d.qvel[s.dof_idx]
        r = lambda a, n=4: [round(float(x), n) for x in a]  # noqa: E731
        self.steps.append({
            "t": round(t, 4), "t_run": None if self.t0 is None else round(t - self.t0, 4), "phase": self.phase,
            "cmd": r(cmd), "pose_cmd": r(pose),
            "dist_m": round(self.dist, 4),
            "base": {"pos": r(p, 5), "quat": r(d.xquat[s.base_id], 5), "vel_world": r(v_w), "vel_body": r(v_b),
                     "rpy_deg": [round(roll, 3), round(pitch, 3), round(math.degrees(yaw), 3)],
                     "tilt_deg": round(tilt, 3), "ang_vel_body": r(w_b)},
            "com": r(d.subtree_com[s.base_id], 5),
            "payload_pos": r(d.subtree_com[self.payload_body], 5) if self.payload_body is not None else None,
            "joints": {"q": r(q), "dq": r(dq, 3), "tau": r(s.tau_app, 3), "tau_wanted": r(s.tau_des, 3),
                       "dq_at_clip": r(s.dq_clip, 3)},
            "actions": r(s.actions),
            "contacts": {"wheels": [bool(x) for x in wheels], "illegal": int(illegal), "self": int(selfc),
                         "wheel_contact": dict(zip(LEGS, s.wheel_contact()))},
            "traced": self.traced(d),
            "qpos": [round(float(x), 6) for x in d.qpos],
        })
        self.qpos.append(np.array(d.qpos, float))
        # ---- phase machine
        if tilt >= FALL_DEG:
            return self.finish("fell", f"tilt {tilt:.0f} deg >= {FALL_DEG:g}")
        rest = speed < REST_V
        if self.phase == "settle":
            self.t_rest = (self.t_rest if self.t_rest is not None else t) if rest else None
            timeout = t - self.t_phase >= SETTLE_MAX_S
            if (self.t_rest is not None and t - self.t_rest >= REST_S - 1e-9) or timeout:
                self.settle_timeout = timeout and not (self.t_rest is not None and t - self.t_rest >= REST_S - 1e-9)
                self.p0 = np.array(p[:2], float)
                self.yaw0 = yaw
                self.h0 = np.array([math.cos(yaw), math.sin(yaw)])
                self.roll0, self.pitch0 = roll, pitch
                self.t0 = t
                self.dist = 0.0
                self.steps[-1]["t_run"] = 0.0
                self._go("accel", t)
        elif self.phase == "accel":
            if self.dist >= DIST_M:
                self.t_brake = t
                self._go("brake", t)
            elif t - self.t0 > ACCEL_MAX_S:
                return self.finish("aborted", f"{DIST_M:g} m not reached in {ACCEL_MAX_S:g} s")
        elif self.phase in ("brake", "rest"):
            if rest:
                if self.phase == "brake":
                    self._go("rest", t)
                    self.t_rest = t
                elif t - self.t_rest >= REST_S - 1e-9:
                    return self.finish("completed", "at rest")
            elif self.phase == "rest":
                self._go("brake", t)
            if t - self.t_brake >= BRAKE_MAX_S:
                return self.finish("completed", f"{BRAKE_MAX_S:g} s after the brake point (not at rest)")
        return None

    def _go(self, phase, t):
        back = phase == "brake" and self.phase == "rest"     # moved again after stopping: not worth a log line
        self.phase, self.t_phase = phase, t
        if phase != "settle" and not back:
            print(f"[dash] #{self.id} {phase} at t={t:.2f}s, {self.dist:.1f} m, {self.speed:.2f} m/s", flush=True)

    def state(self) -> dict:
        return {"id": self.id, "phase": self.phase, "dist_m": round(self.dist, 1), "speed": round(self.speed, 2),
                "t_run": None if self.t0 is None else round(float(self.sim.data.time) - self.t0, 1),
                "vmax": self.vmax, "ramp": self.ramp}

    # ------------------------------------------------------------------ end
    def finish(self, outcome: str, reason: str = ""):
        """Stop driving; cut everything the writer needs now, write the files in a background thread."""
        if self.outcome is not None:
            return self.entry
        self.outcome, self.reason = outcome, reason
        t_end = self.steps[-1]["t"] if self.steps else float(self.sim.data.time)
        clips = getattr(self.lab, "clips", None)
        t_from = self.t0 if self.t0 is not None else self.t_begin
        events = clips._events_in(t_from, t_end) if clips is not None else []
        jeps = clips._joint_eps_in(t_from, t_end) if clips is not None else []
        effort = np.asarray(self.sim.c.actuator.effort, float)
        self.entry = {"id": self.id, "name": self.name, "session": self.session.name, "outcome": outcome,
                      "reason": reason, "status": "writing", "summary": None, "png": False, "mp4": False,
                      "gait": False, "contact": False,
                      "folder": str(self.out)}
        print(f"[dash] #{self.id} {outcome} ({reason}); writing files in the background -> {self.out}", flush=True)
        th = threading.Thread(target=self._write, args=(events, jeps, effort, list(self.joints)),
                              daemon=False)
        th.start()
        self.thread = th
        return self.entry

    # ------------------------------------------------------------------ writer thread
    def _write(self, events, jeps, effort, joints):
        try:
            self.out.mkdir(parents=True, exist_ok=True)
            summary = self._summary(effort, joints)
            summary["n_events"] = len(events)
            summary["n_joint_limit_episodes"] = len(jeps)
            self.entry["summary"] = summary
            self._write_substeps(joints)
            render = {"png": None, "gait_png": None, "contact_png": None, "mp4": None}
            doc = {"name": self.name, "kind": "100m_dash", "session": self.session.name,
                   "wall_start": self.wall.isoformat(timespec="seconds"), **self.meta,
                   "policy_sha256": summary["policy_sha256"], "dt_policy_s": self.dt,
                   "joints": joints, "traced_points": self.trace_names,
                   "traced_point_notes": "hip = abduction joint anchor, knee = calf joint anchor, wheel = wheel axle; "
                                         "com = robot (base subtree) centre of mass; payload = payload subtree CoM",
                   "frames": "world frame (z up); vel_body / ang_vel_body in the base frame; "
                             "dist_m = displacement along the start heading",
                   "roll_sign": "roll > 0 = right side down (same as the TILT events)",
                   "wheel_contact_definition": contact.__doc__,
                   "summary": summary, "render": render, "events": events, "joint_limit_episodes": jeps,
                   "steps": self.steps}
            (self.out / "dash.json").write_text(json.dumps(doc, separators=(",", ":")))
            try:
                self._side_png()
                render["png"] = "ok"
                self.entry["png"] = True
            except Exception as e:  # noqa: BLE001
                render["png"] = f"{type(e).__name__}: {e}"
                print(f"[dash] #{self.id} dash_side.png failed: {render['png']}", flush=True)
            try:
                doc["gait_side_body_cm"] = self._gait_png()
                render["gait_png"] = "ok"
                self.entry["gait"] = True
            except Exception as e:  # noqa: BLE001
                render["gait_png"] = f"{type(e).__name__}: {e}"
                print(f"[dash] #{self.id} dash_gait.png failed: {render['gait_png']}", flush=True)
            try:
                self._contact_png()
                render["contact_png"] = "ok"
                self.entry["contact"] = True
            except Exception as e:  # noqa: BLE001
                render["contact_png"] = f"{type(e).__name__}: {e}"
                print(f"[dash] #{self.id} dash_contact.png failed: {render['contact_png']}", flush=True)
            try:
                msg = self._video()
                render["mp4"] = msg
                self.entry["mp4"] = msg == "ok"
            except Exception as e:  # noqa: BLE001
                render["mp4"] = f"{type(e).__name__}: {e}"
                print(f"[dash] #{self.id} dash.mp4 failed: {render['mp4']}", flush=True)
            (self.out / "dash.json").write_text(json.dumps(doc, separators=(",", ":")))
            self.entry["status"] = "saved"
            print(f"[dash] #{self.id} saved -> {self.out}", flush=True)
        except Exception as e:  # noqa: BLE001  (never take the simulator down)
            self.entry["status"] = f"failed: {e}"
            print(f"[dash] #{self.id} could not be saved: {e}", flush=True)

    def _summary(self, effort, joints) -> dict:
        S = self.steps
        run = [s for s in S if s["t_run"] is not None]
        sha = hashlib.sha256()
        with open(self.policy_path, "rb") as f:
            for blk in iter(lambda: f.read(1 << 20), b""):
                sha.update(blk)
        out = {"outcome": self.outcome, "reason": self.reason, "world": self.meta["world"],
               "payload": self.meta["payload"], "policy_file": self.meta["policy_file"],
               "policy_sha256": sha.hexdigest(), "vmax_cmd_mps": self.vmax, "ramp_mps2": self.ramp,
               "settle_s": round((self.t0 if self.t0 is not None else S[-1]["t"]) - self.t_begin, 3) if S else None,
               "settle_timeout": self.settle_timeout}
        if not run:
            return out
        sp = [math.hypot(*s["base"]["vel_world"][:2]) for s in run]
        i_top = int(np.argmax(sp))
        brake = [s for s in run if s["phase"] in ("brake", "rest")]
        out.update({
            "time_to_100m_s": round(self.t_brake - self.t0, 3) if self.t_brake is not None else None,
            "top_speed_mps": round(sp[i_top], 3), "top_speed_t_s": run[i_top]["t_run"],
            "top_speed_dist_m": round(run[i_top]["dist_m"], 2),
            "final_dist_m": round(run[-1]["dist_m"], 2), "duration_s": run[-1]["t_run"],
        })
        if brake and self.t_brake is not None:
            d_b = next(s["dist_m"] for s in run if s["t"] >= self.t_brake)
            t_stop = None
            rests = [k for k, s in enumerate(run) if s["t"] >= self.t_brake and s["phase"] == "rest"]
            if rests and self.outcome == "completed" and "at rest" in self.reason:
                k = rests[-1]
                while k > 0 and run[k - 1]["phase"] == "rest":
                    k -= 1
                t_stop = run[k]["t"]
            dr = [s["base"]["rpy_deg"][0] - self.roll0 for s in brake]
            k = int(np.argmax(np.abs(dr)))
            out.update({
                "brake_speed_mps": round(next(sp[j] for j, s in enumerate(run) if s["t"] >= self.t_brake), 3),
                "braking_distance_m": round(run[-1]["dist_m"] - d_b, 3),
                "braking_time_s": round(t_stop - self.t_brake, 3) if t_stop is not None else None,
                "braking_max_roll_change_deg": round(float(dr[k]), 2),
                "braking_tip_side": ("right" if dr[k] > 0 else "left") if abs(dr[k]) >= 1.0 else "none (< 1 deg)",
                "braking_max_roll_t_s": brake[k]["t_run"],
            })
        roll = [abs(s["base"]["rpy_deg"][0]) for s in run]
        pitch = [abs(s["base"]["rpy_deg"][1]) for s in run]
        out.update({"max_abs_roll_deg": round(max(roll), 2), "max_abs_pitch_deg": round(max(pitch), 2),
                    "start_roll_deg": round(self.roll0, 2), "start_pitch_deg": round(self.pitch0, 2)})
        tau = np.array([s["joints"]["tau"] for s in run])
        want = np.array([s["joints"]["tau_wanted"] for s in run])
        sat = np.abs(want - tau) > SAT_FRAC * effort[None, :]
        out["joints"] = {j: {"max_abs_tau": round(float(np.abs(tau[:, i]).max()), 2),
                             "max_abs_tau_wanted": round(float(np.abs(want[:, i]).max()), 2),
                             "saturated_pct": round(100 * float(sat[:, i].mean()), 1)} for i, j in enumerate(joints)}
        out["saturation_rule"] = f"|tau_wanted - tau| > {SAT_FRAC:g} x peak torque, per 50 Hz policy step"
        down, ang, groups = self._contact_data(run)
        blocks = contact.summarise(down, ang, groups)
        out["wheel_contact_pct"] = {leg: blocks[0]["wheels"][leg]["contact_pct"] for leg in LEGS}
        out["wheel_contact"] = blocks
        return out

    def _write_substeps(self, joints):
        if not self.sub_t:
            return
        head = ["t"] + [f"{k}_{j}" for k in ("q", "dq", "tau", "tau_wanted") for j in joints]
        with gzip.open(self.out / "substeps.csv.gz", "wt", newline="", compresslevel=3) as gz:
            w = csv.writer(gz)
            w.writerow(head)
            for t, v in zip(self.sub_t, self.sub_v):
                w.writerow([f"{t:.4f}"] + [f"{x:.4g}" for x in v])

    # ------------------------------------------------------------------ rendering helpers
    def _renderer(self, w, h):
        mj = self.mj
        m = self.model
        m.vis.global_.offwidth = max(int(m.vis.global_.offwidth), w)
        m.vis.global_.offheight = max(int(m.vis.global_.offheight), h)
        return mj.Renderer(m, h, w)

    def _cam(self, base_xy, z_look):
        mj = self.mj
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = [base_xy[0], base_xy[1], z_look]
        cam.distance = CAM_DIST
        cam.azimuth = math.degrees(self.yaw0) + 90.0    # looking at the robot's right side; run goes left -> right
        cam.elevation = CAM_ELEV
        return cam

    @staticmethod
    def _projector(scene, w, h):
        """World -> pixel with the render camera's own pose and frustum (exactly what MuJoCo drew)."""
        c = scene.camera[0]
        pos, fwd, up = np.array(c.pos), np.array(c.forward), np.array(c.up)
        right = np.cross(fwd, up)
        near, top, bot = c.frustum_near, c.frustum_top, c.frustum_bottom
        cen, wid = c.frustum_center, c.frustum_width
        if wid <= 0:                                    # MuJoCo leaves it 0: width follows the viewport aspect
            wid = 0.5 * (top - bot) * w / h

        def proj(P):
            P = np.asarray(P, float).reshape(-1, 3) - pos
            z = P @ fwd
            with np.errstate(divide="ignore", invalid="ignore"):
                x, y = (P @ right) * near / z, (P @ up) * near / z
            u = (x - (cen - wid)) / (2 * wid) * w
            v = (top - y) / (top - bot) * h
            return u, v, z

        half_w = CAM_DIST * wid / near                  # visible half-width at the look-at depth [m]
        return proj, half_w

    def _side_png(self):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import patheffects
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg

        mj = self.mj
        run = [k for k, s in enumerate(self.steps) if s["t_run"] is not None]
        if not run:
            raise RuntimeError("no run recorded (aborted during settle)")
        S = self.steps
        i0, i1 = run[0], run[-1]
        T = np.array([S[k]["t_run"] for k in run])
        snap_t = list(np.linspace(T[0], T[-1], N_PANELS))
        idx = [run[int(np.argmin(np.abs(T - t)))] for t in snap_t]
        idx[0], idx[-1] = i0, i1
        kb = None
        if self.t_brake is not None:
            kb = next(k for k in run if S[k]["t"] >= self.t_brake)
            j = int(np.argmin([abs(S[k]["t"] - S[kb]["t"]) for k in idx[1:-1]])) + 1
            idx[j] = kb
        idx = sorted(set(idx))
        z_look = float(S[i0]["base"]["pos"][2])
        data = mj.MjData(self.model)
        rend = self._renderer(PANEL_W, PANEL_H)
        imgs, projs = [], []
        try:
            for k in idx:
                data.qpos[:] = self.qpos[k]
                mj.mj_forward(self.model, data)
                cam = self._cam(S[k]["base"]["pos"][:2], z_look)
                rend.update_scene(data, camera=cam)
                imgs.append(rend.render().copy())
                projs.append(self._projector(rend.scene, PANEL_W, PANEL_H))
        finally:
            rend.close()
        dist = np.array([S[k]["dist_m"] for k in run])
        P = {n: np.array([S[k]["traced"][n] for k in run]) for n in self.trace_names}

        def style(n):
            if n == "com":
                return {"color": "black", "ls": "-", "lw": 1.8}
            if n == "base":
                return {"color": "#808080", "ls": "-", "lw": 1.8}
            if n == "payload":
                return {"color": "magenta", "ls": "-", "lw": 1.8}
            leg, part = n.split("_")
            return {"color": LEG_COLORS[leg], "ls": PART_STYLE[part], "lw": 1.5}

        n = len(idx)
        pw, ph, dpi = PANEL_W / 100, PANEL_H / 100, 100
        lab_h, top_h, plot_h, leg_h, gap = 0.45, 0.75, 3.4, 0.9, 0.35
        W = n * pw
        H = top_h + lab_h + ph + gap + plot_h + 0.6 + leg_h
        fig = Figure(figsize=(W, H), dpi=dpi)
        FigureCanvasAgg(fig)
        sm = self.entry.get("summary") or {}
        pl = self.meta["payload"]
        pl_txt = "no payload" if pl.get("type") == "none" else f"payload {pl.get('type')} {pl.get('mass', 0):.1f} kg"
        fig.text(0.005, 1 - 0.32 / H, f"100 m dash #{self.id} · {self.meta['world']} · {pl_txt} · "
                 f"{self.meta['policy_file']} ({(sm.get('policy_sha256') or '')[:8]}) · outcome: {self.outcome}",
                 fontsize=15, weight="bold", va="center")
        bits = [f"time to 100 m {sm['time_to_100m_s']:.2f} s" if sm.get("time_to_100m_s") is not None else None,
                f"top speed {sm['top_speed_mps']:.2f} m/s at {sm['top_speed_t_s']:.1f} s" if "top_speed_mps" in sm else None,
                f"braking {sm['braking_distance_m']:.2f} m" + (f" in {sm['braking_time_s']:.2f} s"
                                                             if sm.get("braking_time_s") is not None else "")
                if "braking_distance_m" in sm else None,
                f"max |roll| {sm['max_abs_roll_deg']:.1f}°, max |pitch| {sm['max_abs_pitch_deg']:.1f}°"
                if "max_abs_roll_deg" in sm else None,
                f"braking roll {sm['braking_max_roll_change_deg']:+.1f}° ({sm['braking_tip_side']})"
                if "braking_tip_side" in sm else None,
                f"ramp {self.ramp:g} m/s², cmd max {self.vmax:g} m/s"]
        fig.text(0.005, 1 - 0.62 / H, "   ·   ".join(b for b in bits if b), fontsize=12, va="center")
        y_img = 1 - (top_h + lab_h + ph) / H
        halo = [patheffects.Stroke(linewidth=3.2, foreground="white", alpha=0.85), patheffects.Normal()]
        for p, (k, img, (proj, half_w)) in enumerate(zip(idx, imgs, projs)):
            ax = fig.add_axes([p * pw / W, y_img, pw / W, ph / H])
            ax.imshow(img, interpolation="nearest")
            ax.set_xlim(0, PANEL_W)
            ax.set_ylim(PANEL_H, 0)
            ax.set_xticks([])
            ax.set_yticks([])
            d0 = S[k]["dist_m"]
            m = (dist >= d0 - 1.15 * half_w) & (dist <= d0 + 1.15 * half_w)
            for nme in self.trace_names:
                u, v, z = proj(P[nme][m])
                ok = z > 0.05
                st = style(nme)
                ax.plot(u[ok], v[ok], color=st["color"], ls=st["ls"], lw=st["lw"], path_effects=halo)
            s = S[k]
            sp = math.hypot(*s["base"]["vel_world"][:2])
            tag = " · START" if k == i0 else " · BRAKE" if k == kb else " · END" if k == i1 else ""
            fig.text((p + 0.5) * pw / W, 1 - (top_h + lab_h / 2) / H,
                     f"{p + 1}: {d0:.1f} m · {s['t_run']:.2f} s · {sp:.2f} m/s{tag}",
                     fontsize=11, ha="center", va="center")
        # ---- full-run height vs distance
        L, R = 0.045, 0.99
        y_plot = (0.6 + leg_h) / H
        ax = fig.add_axes([L, y_plot, R - L, plot_h / H])
        for nme in self.trace_names:
            st = style(nme)
            ax.plot(dist, P[nme][:, 2], color=st["color"], ls=st["ls"], lw=st["lw"] * 0.8, label=nme)
        x_lo, x_hi = min(0.0, float(dist.min())), float(dist.max()) + 1.0
        ax.set_xlim(x_lo, x_hi)
        z_all = np.concatenate([P[nme][:, 2] for nme in self.trace_names])
        z_lo, z_hi = float(z_all.min()), float(z_all.max())
        box_w, box_h = (R - L) * W, plot_h                # inches
        e_raw = (box_h / max(z_hi - z_lo + 0.06, 0.05)) / (box_w / (x_hi - x_lo))
        mag = 10 ** math.floor(math.log10(e_raw))
        exag = max(x for x in (mag, 2 * mag, 5 * mag) if x <= e_raw)
        z_span = box_h / (box_w / (x_hi - x_lo)) / exag
        zc = (z_lo + z_hi) / 2
        ax.set_ylim(zc - z_span / 2, zc + z_span / 2)
        ax.set_xlabel("forward distance from the start [m]", fontsize=12)
        ax.set_ylabel(f"height [m]\n(vertical exaggeration ×{exag:g})", fontsize=12)
        ax.grid(alpha=0.3)
        for p, k in enumerate(idx):
            ax.axvline(S[k]["dist_m"], color="#555555", lw=0.8, ls=(0, (2, 3)))
            ax.text(S[k]["dist_m"], zc + z_span / 2, f" {p + 1}", fontsize=10, va="top", ha="left", color="#333333")
        if self.t_brake is not None:
            ax.axvline(DIST_M, color="red", lw=1.6, ls="--")
            ax.text(DIST_M, zc - z_span / 2, f" {DIST_M:g} m: brake", color="red", fontsize=11, va="bottom", ha="left")
        h_, l_ = ax.get_legend_handles_labels()
        fig.legend(h_, l_, loc="lower center", ncol=min(len(l_), 15), fontsize=11, frameon=False,
                   bbox_to_anchor=(0.5, 0.05 / H * 2), title="traced points · leg colour: FL orange, FR sky blue, "
                   "RL green, RR vermilion · line: hip solid, knee dashed, wheel dotted · CoM black, base grey, "
                   "payload magenta · panels: paths over the distance each panel shows", title_fontsize=11)
        fig.savefig(self.out / "dash_side.png", dpi=dpi)

    def _gait_png(self) -> dict:
        """dash_gait.png; returns the plotted points (cm, body frame, hip at 0) for curve fitting."""
        run = [s for s in self.steps if s["t_run"] is not None]
        if len(run) < 2:
            raise RuntimeError("no run recorded (aborted during settle)")
        tr = [s["traced"] for s in run]
        side = gait.body_side([s["base"]["quat"] for s in run], [[p[f"{l}_hip"] for l in LEGS] for p in tr],
                              [[p[f"{l}_knee"] for l in LEGS] for p in tr], [[p[f"{l}_wheel"] for l in LEGS] for p in tr])
        vx = np.array([s["base"]["vel_body"][0] for s in run])
        braking = np.array([s["phase"] in ("brake", "rest") for s in run])
        groups = gait.speed_groups(vx, keep=~braking)
        if braking.sum() >= 2:
            groups.append((f"braking (all speeds, from the {DIST_M:g} m point to rest)", braking))
        sm = self.entry.get("summary") or {}
        pl = self.meta["payload"]
        pl_txt = "no payload" if pl.get("type") == "none" else f"payload {pl.get('type')} {pl.get('mass', 0):.1f} kg"
        gait.render(self.out / "dash_gait.png", [s["t_run"] for s in run], side,
                    f"100 m dash #{self.id} gait · {self.meta['world']} · {pl_txt} · {self.meta['policy_file']} "
                    f"({(sm.get('policy_sha256') or '')[:8]}) · {self.outcome}",
                    f"one block per {gait.SPEED_BAND:g} m/s band of forward speed while accelerating / cruising, "
                    "braking in the last block · 50 Hz policy steps", groups)
        r = lambda a: [[round(float(x), 2) for x in v] for v in a]  # noqa: E731
        return {"t_run": [s["t_run"] for s in run], "vx_body": [round(float(v), 3) for v in vx],
                "phase": [s["phase"] for s in run], "frame": "base body frame, cm, origin at the leg's hip "
                "(abduction joint); x forward, y left, z up",
                **{leg: {"knee": r(side[:, L, 0]), "wheel": r(side[:, L, 1])} for L, leg in enumerate(LEGS)}}

    @staticmethod
    def _contact_data(run):
        """Contact on/off, fore and side angles, and the blocks (whole run, speed bands, braking)."""
        down = np.array([s["contacts"]["wheels"] for s in run], bool)
        ang = np.array([[[np.nan, np.nan] if s["contacts"]["wheel_contact"][l] is None else
                         [s["contacts"]["wheel_contact"][l]["fore"], s["contacts"]["wheel_contact"][l]["side"]]
                         for l in LEGS] for s in run], float)
        vx = np.array([s["base"]["vel_body"][0] for s in run])
        braking = np.array([s["phase"] in ("brake", "rest") for s in run])
        groups = [("whole run", np.ones(len(run), bool))] + gait.speed_groups(vx, keep=~braking)
        if braking.sum() >= 2:
            groups.append((f"braking (all speeds, from the {DIST_M:g} m point to rest)", braking))
        return down, ang, groups

    def _contact_png(self):
        run = [s for s in self.steps if s["t_run"] is not None]
        if len(run) < 2:
            raise RuntimeError("no run recorded (aborted during settle)")
        down, ang, groups = self._contact_data(run)
        sm = self.entry.get("summary") or {}
        pl = self.meta["payload"]
        pl_txt = "no payload" if pl.get("type") == "none" else f"payload {pl.get('type')} {pl.get('mass', 0):.1f} kg"
        contact.render(self.out / "dash_contact.png", down, ang, groups,
                       f"100 m dash #{self.id} wheel contact · {self.meta['world']} · {pl_txt} · "
                       f"{self.meta['policy_file']} ({(sm.get('policy_sha256') or '')[:8]}) · {self.outcome}",
                       f"whole run, then one block per {gait.SPEED_BAND:g} m/s band of forward speed while "
                       "accelerating / cruising, braking in the last block", self.sim.wheel_edge_deg())

    def _video(self) -> str:
        try:
            import imageio.v2 as imageio
        except ImportError:
            return "skipped: imageio not installed"
        try:
            import imageio_ffmpeg  # noqa: F401  (availability check only)
        except ImportError:
            return "skipped: imageio-ffmpeg not installed"
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            Image = None
        mj = self.mj
        S = self.steps
        if not S:
            return "skipped: nothing recorded"
        T = np.array([s["t"] for s in S])
        times = np.arange(T[0], T[-1] + 1e-9, 1.0 / VID_FPS)
        z_look = float(S[0]["base"]["pos"][2]) if self.t0 is None else float(
            next(s for s in S if s["t_run"] is not None)["base"]["pos"][2])
        data = mj.MjData(self.model)
        rend = self._renderer(VID_W, VID_H)
        w = imageio.get_writer(self.out / "dash.mp4", fps=VID_FPS, codec="libx264", quality=7,
                               pixelformat="yuv420p", macro_block_size=16)
        try:
            for t in times:
                k = int(np.searchsorted(T, t))
                k = min(max(k, 0), len(S) - 1)
                data.qpos[:] = self.qpos[k]
                mj.mj_forward(self.model, data)
                rend.update_scene(data, camera=self._cam(S[k]["base"]["pos"][:2], z_look))
                img = rend.render()
                if Image is not None:
                    im = Image.fromarray(img)
                    s = S[k]
                    sp = math.hypot(*s["base"]["vel_world"][:2])
                    tr = "-" if s["t_run"] is None else f"{s['t_run']:.2f}"
                    ImageDraw.Draw(im).text((12, 10), f"dash #{self.id}  {s['phase']}  t {tr} s  "
                                            f"{s['dist_m']:.1f} m  {sp:.2f} m/s  cmd {s['cmd'][0]:.2f}",
                                            fill=(255, 255, 255))
                    img = np.asarray(im)
                w.append_data(img)
        finally:
            w.close()
            rend.close()
        return "ok"
