"""DriveLab event recorder: self-collisions and tilt (roll / pitch) excursions.

All detectors run after EVERY physics substep (0.5 ms), so onset times are exact to 0.5 ms.

  SELF-COLLISION   a MuJoCo contact between two geoms of the robot itself (MuJoCo already drops
                   parent-child pairs, so what is left is real: leg vs leg, wheel vs trunk, ...).
                   Ends after CLEAR_S of contact-free sim time.
  TILT LEFT/RIGHT  roll has moved more than the roll threshold (default 20 deg) away from the
                   robot's own STANDING roll ("home", measured while it stands after spawn).
                   Sign convention: roll > 0 = right side down = TILT RIGHT.
  PITCH NOSE-DOWN  same for pitch (default 18 deg, switched OFF by default); pitch > 0 = nose down.
  / NOSE-UP        Tilt events end once back inside (threshold - HYST_DEG) for CLEAR_S.

Each event is saved in logs/<session>/events/evNNN_<kind>_t<time>/:
    chase.png  closeup_side.png  closeup_front.png   MuJoCo render AT the onset substep
                                                      (self-collision: touching shapes in red)
    browser_view.png                                  what the first open browser showed
    event.json                                        everything, machine-readable
    report.html                                       one page: photos + command + full state
and one row per event in logs/<session>/events/events.csv.
"""

from __future__ import annotations

import csv
import html
import json
import math
import struct
import threading
import zlib
from datetime import datetime
from pathlib import Path

import numpy as np

CLEAR_S = 0.10          # quiet sim time that closes an event
HYST_DEG = 2.0          # tilt must come back this far inside the threshold to count as recovered
HOME_WINDOW = (0.5, 1.0)  # s after spawn over which the standing (home) attitude is averaged
IMG_W, IMG_H = 640, 480
J = ["FL_hip", "FL_thigh", "FL_calf", "FL_wheel", "FR_hip", "FR_thigh", "FR_calf", "FR_wheel",
     "RL_hip", "RL_thigh", "RL_calf", "RL_wheel", "RR_hip", "RR_thigh", "RR_calf", "RR_wheel"]
KINDS = {
    "self_collision":  {"title": "SELF-COLLISION",  "color": "#ff5c6c"},
    "tilt_left":       {"title": "TILT LEFT",       "color": "#ffb347"},
    "tilt_right":      {"title": "TILT RIGHT",      "color": "#ffb347"},
    "pitch_nose_down": {"title": "PITCH NOSE-DOWN", "color": "#c084fc"},
    "pitch_nose_up":   {"title": "PITCH NOSE-UP",   "color": "#c084fc"},
    "wheel_overspeed": {"title": "WHEEL OVERSPEED", "color": "#38bdf8"},   # the limit (rad/s) is in each event's detail
}
WHEEL_CAP = 33.0        # rad/s, default event limit (organiser rule 33-35 rad/s; user default 33, 4 Dec)


def write_png(path: Path, img: np.ndarray) -> None:
    """RGB uint8 HxWx3 -> PNG, no extra dependencies."""
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def short(name: str) -> str:
    return name.replace("_collision", "")


def roll_pitch_deg(q):
    """(roll, pitch) in degrees from a wxyz quaternion, same convention as the organisers' driver."""
    w, x, y, z = (float(v) for v in q)
    roll = math.atan2(2 * (y * z + w * x), 1 - 2 * (x * x + y * y))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (w * y - x * z))))
    return math.degrees(roll), math.degrees(pitch)


# ============================================================================ recorder
class EventLog:
    def __init__(self, sim, out_dir: Path, meta: dict, on_onset=None):
        import mujoco

        self.mj = mujoco
        self.sim, self.out, self.meta, self.on_onset = sim, Path(out_dir), meta, on_onset
        self.events: list[dict] = []
        self.renderer = None
        self.render_error = None
        self.cmd = np.zeros(3)
        self.pose = np.zeros(3)
        self.io_lock = threading.Lock()

    # ------------------------------------------------------------------ state snapshot
    def state(self):
        sim, d = self.sim, self.sim.data
        smod = sim.smod
        rot = smod._rot_from_quat(d.xquat[sim.base_id])
        v = smod.root_link_lin_vel_b(d, sim.base_id, rot)
        w = rot.T @ d.cvel[sim.base_id][:3]
        rpy = smod._rpy_from_rot(rot)
        g = rot.T @ np.array([0.0, 0.0, -1.0])
        wheels, illegal, selfc = sim.contacts()
        r = lambda a, k=4: [round(float(x), k) for x in a]  # noqa: E731
        lo, hi = (sim.win_lo, sim.win_hi) if hasattr(sim, "win_lo") else sim.c.actuator.limits(d.qvel[sim.dof_idx])
        tdes = getattr(sim, "tau_des", None)
        return {
            "cmd": {"vx": round(float(self.cmd[0]), 4), "vy": round(float(self.cmd[1]), 4),
                    "wz": round(float(self.cmd[2]), 4)},
            "pose_cmd": {"dh_m": round(float(self.pose[0]), 4), "pitch_rad": round(float(self.pose[1]), 4),
                         "roll_rad": round(float(self.pose[2]), 4)},
            "base_pos_m": r(d.xpos[sim.base_id]),
            "lin_vel_body_mps": r(v), "ang_vel_body_radps": r(w),
            "speed_mps": round(float(np.linalg.norm(v[:2])), 4),
            "rpy_deg": [round(math.degrees(float(x)), 3) for x in rpy],
            "tilt_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, -float(g[2]))))), 3),
            "wheel_contact": dict(zip(["FL", "FR", "RL", "RR"], wheels)), "illegal_contacts": illegal,
            "self_contacts": selfc,
            "medium": sim.media.state() if getattr(sim, "media", None) is not None else None,
            "joints": {j: {"q_rad": round(float(d.qpos[sim.qpos_idx[i]]), 4),
                           "q_target": round(float(sim.targets[i]), 4),
                           "dq_radps": round(float(d.qvel[sim.dof_idx[i]]), 3),
                           "tau_Nm": round(float(d.ctrl[sim.act_idx[i]]), 2) if sim.act_idx[i] >= 0 else None,
                           "tau_wanted_Nm": round(float(tdes[i]), 2) if tdes is not None else None,
                           "tau_min_Nm": round(float(lo[i]), 2), "tau_max_Nm": round(float(hi[i]), 2),
                           "action": round(float(sim.actions[i]), 4)} for i, j in enumerate(J)},
        }

    # ------------------------------------------------------------------ lifecycle
    def open_event(self, kind, label, detail, highlight=(), focus=None):
        d = self.sim.data
        k = len(self.events) + 1
        t = float(d.time)
        name = f"ev{k:03d}_{kind}_t{t:08.3f}"
        ev = {"id": k, "name": name, "kind": kind, "title": KINDS[kind]["title"], "label": label,
              "color": KINDS[kind]["color"], "t_onset_s": round(t, 4), "policy_step": int(self.sim.ps),
              "wall_time": datetime.now().isoformat(timespec="milliseconds"), **self.meta,
              "state_at_onset": self.state(), "detail": detail, "last_t": t, "open": True, "images": []}
        self.events.append(ev)
        edir = self.out / name
        edir.mkdir(parents=True, exist_ok=True)
        ev["images"] = self._render(edir, highlight, focus)
        self.write(ev)
        s = ev["state_at_onset"]
        print(f"[{ev['title']}] #{k} t={t:.4f}s  {label}  cmd=({s['cmd']['vx']:+.2f},{s['cmd']['vy']:+.2f},"
              f"{s['cmd']['wz']:+.2f})  v=({s['lin_vel_body_mps'][0]:+.2f},{s['lin_vel_body_mps'][1]:+.2f})  "
              f"rpy=({s['rpy_deg'][0]:+.1f},{s['rpy_deg'][1]:+.1f})  -> {edir}", flush=True)
        if self.on_onset:
            self.on_onset(ev)
        return ev

    def close_event(self, ev, label=None):
        if not ev["open"]:
            return
        ev["open"] = False
        if label:
            ev["label"] = label
        ev["t_end_s"] = round(ev["last_t"], 4)
        ev["duration_ms"] = round(1000 * (ev["last_t"] - ev["t_onset_s"]) + 1000 * self.sim.model.opt.timestep, 1)
        self.write(ev)
        self.out.mkdir(parents=True, exist_ok=True)
        new = not (self.out / "events.csv").exists()
        with open(self.out / "events.csv", "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["id", "kind", "label", "t_onset_s", "duration_ms", "cmd_vx", "cmd_vy", "cmd_wz",
                            "vx_b", "vy_b", "wz_b", "roll_deg", "pitch_deg", "tilt_deg", "world", "payload_kg",
                            "detail", "folder"])
            s = ev["state_at_onset"]
            w.writerow([ev["id"], ev["kind"], ev["label"], ev["t_onset_s"], ev["duration_ms"], s["cmd"]["vx"],
                        s["cmd"]["vy"], s["cmd"]["wz"], *s["lin_vel_body_mps"][:2], s["ang_vel_body_radps"][2],
                        *s["rpy_deg"][:2], s["tilt_deg"], ev["world"], ev["payload_kg"],
                        json.dumps(ev["detail"], separators=(",", ":")), ev["name"]])

    def open_events(self):
        return [e for e in self.events if e["open"]]

    def close_all(self):
        for e in self.open_events():
            self.close_event(e)

    def summary(self, ev) -> dict:
        s = ev["state_at_onset"]
        return {"id": ev["id"], "name": ev["name"], "kind": ev["kind"], "title": ev["title"], "label": ev["label"],
                "color": ev["color"], "t": ev["t_onset_s"], "open": ev["open"], "dur_ms": ev.get("duration_ms"),
                "end": ev.get("t_end_s"), "detail": ev["detail"],
                "cmd": [s["cmd"]["vx"], s["cmd"]["vy"], s["cmd"]["wz"]], "v": s["lin_vel_body_mps"],
                "w": s["ang_vel_body_radps"], "rpy": s["rpy_deg"], "tilt": s["tilt_deg"], "images": ev["images"]}

    # ------------------------------------------------------------------ images
    def _render(self, edir: Path, highlight, focus) -> list[str]:
        if self.render_error:
            return []
        m = self.sim.model
        saved = (m.geom_rgba.copy(), m.geom_group.copy(), m.geom_matid.copy())
        try:
            return self._shots(edir, highlight, focus)
        except Exception as e:  # noqa: BLE001  (no GL context: browser snapshot still works)
            self.render_error = f"{type(e).__name__}: {e}"
            print(f"[drivelab] event images disabled ({self.render_error}); "
                  f"try starting with MUJOCO_GL=egl. Browser snapshots are still saved.")
            return []
        finally:
            m.geom_rgba[:], m.geom_group[:], m.geom_matid[:] = saved   # model back exactly as it was

    def _shots(self, edir: Path, highlight, focus) -> list[str]:
        mj, m, d, sim = self.mj, self.sim.model, self.sim.data, self.sim
        if self.renderer is None:
            self.renderer = mj.Renderer(m, IMG_H, IMG_W)
        opt = mj.MjvOption()
        opt.flags[mj.mjtVisFlag.mjVIS_CONTACTPOINT] = 1
        for g in highlight:            # collision shapes (normally hidden group 3) shown red for the shots
            m.geom_rgba[g] = (1.0, 0.1, 0.15, 0.9)
            m.geom_group[g] = 0
            m.geom_matid[g] = -1
        base = d.xpos[sim.base_id]
        look = base if focus is None else np.asarray(focus)
        close = 0.75 if focus is not None else 1.3
        yaw = math.degrees(sim.smod._rpy_from_rot(sim.smod._rot_from_quat(d.xquat[sim.base_id]))[2])
        shots = [("chase.png", base, 2.4, yaw, -22),
                 ("closeup_side.png", look, close, yaw + 90, -12),
                 ("closeup_front.png", look, close, yaw + 180, -8)]
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        out = []
        for fn, lk, dist, az, el in shots:
            cam.lookat[:] = lk
            cam.distance, cam.azimuth, cam.elevation = dist, az, el
            self.renderer.update_scene(d, camera=cam, scene_option=opt)
            write_png(edir / fn, self.renderer.render())
            out.append(fn)
        return out

    # ------------------------------------------------------------------ files
    def write(self, ev):
        with self.io_lock:
            edir = self.out / ev["name"]
            js = {k: v for k, v in ev.items() if k not in ("last_t", "open")}
            (edir / "event.json").write_text(json.dumps(js, indent=2))
            (edir / "report.html").write_text(report_html(ev, (edir / "browser_view.png").exists()))

    def add_browser_view(self, ev_id: int, png: bytes) -> bool:
        ev = next((e for e in self.events if e["id"] == ev_id), None)
        if ev is None or not png.startswith(b"\x89PNG"):
            return False
        p = self.out / ev["name"] / "browser_view.png"
        if p.exists():
            return False
        p.write_bytes(png)
        self.write(ev)
        return True

    def close(self):
        self.close_all()
        if self.renderer is not None:
            try:
                self.renderer.close()
            except Exception:  # noqa: BLE001
                pass
            self.renderer = None


# ============================================================================ detectors
class SelfCollisionDetector:
    def __init__(self, log: EventLog):
        import mujoco

        self.log, self.sim, self.mj = log, log.sim, mujoco
        m = self.sim.model
        self.names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom{g}" for g in range(m.ngeom)]
        self.rg = self.sim.robot_geom
        self.f6 = np.zeros(6)
        self.ev = None
        self.enabled = True

    def check(self):
        d = self.sim.data
        n = d.ncon
        idx = np.nonzero(self.rg[d.contact.geom1[:n]] & self.rg[d.contact.geom2[:n]])[0] if n else ()
        if len(idx) and self.enabled:
            if self.ev is None:
                pairs = self._pairs(idx, {})
                hit = {int(d.contact[ci].geom1) for ci in idx} | {int(d.contact[ci].geom2) for ci in idx}
                focus = np.mean([d.contact[ci].pos for ci in idx], axis=0)
                self.ev = self.log.open_event("self_collision", " · ".join(pairs), {"pairs": pairs},
                                              highlight=hit, focus=focus)
            else:
                self._pairs(idx, self.ev["detail"]["pairs"])
            self.ev["last_t"] = float(d.time)
        elif self.ev is not None and d.time - self.ev["last_t"] > CLEAR_S:
            self.log.close_event(self.ev, " · ".join(self.ev["detail"]["pairs"]))
            self.ev = None

    def _pairs(self, idx, pairs):
        m, d = self.sim.model, self.sim.data
        for ci in idx:
            c = d.contact[ci]
            key = " | ".join(sorted((short(self.names[c.geom1]), short(self.names[c.geom2]))))
            self.mj.mj_contactForce(m, d, int(ci), self.f6)
            p = pairs.setdefault(key, {"first_t": round(float(d.time), 4), "substeps": 0, "max_pen_mm": 0.0,
                                       "max_force_N": 0.0, "pos": [round(float(x), 4) for x in c.pos]})
            p["substeps"] += 1
            p["max_pen_mm"] = round(max(p["max_pen_mm"], max(0.0, -float(c.dist)) * 1000.0), 2)
            p["max_force_N"] = round(max(p["max_force_N"], abs(float(self.f6[0]))), 1)
        return pairs


class WheelOverspeedDetector:
    """Organiser wheel-speed cap (4 Dec): an event while any wheel turns faster than WHEEL_CAP; per wheel the peak speed,
    the time above the cap, and whether it happened with the wheel on the ground (normal force > 1 N) or in the air."""

    def __init__(self, log: EventLog, cap=WHEEL_CAP):
        import mujoco

        self.log, self.sim, self.cap, self.ev, self.enabled = log, log.sim, float(cap), None, True
        m = self.sim.model
        self.wheels = []
        for jid in range(m.njnt):
            name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, jid) or ""
            if "wheel" in name:
                self.wheels.append((short(name.replace("_joint", "")), int(m.jnt_dofadr[jid])))
        self.last_t = 0.0
        self.quiet_s = 1.0      # one event per stretch of overspeed: closes after 1 s below the cap (not every stride)

    def check(self):
        d = self.sim.data
        t = float(d.time)
        over = [(n, abs(float(d.qvel[a]))) for n, a in self.wheels if abs(float(d.qvel[a])) > self.cap]
        if over and self.enabled:
            try:
                wc = self.sim.wheel_contact()
                ground = [x is not None and x.get("force", 1.0) > 1.0 for x in wc]
            except Exception:  # noqa: BLE001
                ground = [None] * len(self.wheels)
            gmap = {n: ground[k] if k < len(ground) else None for k, (n, _) in enumerate(self.wheels)}
            if self.ev is None:
                det = {"cap_rad_s": self.cap, "wheels": {}}
                self.ev = self.log.open_event("wheel_overspeed", "", det)
            W = self.ev["detail"]["wheels"]
            for n, w in over:
                e = W.setdefault(n, {"peak_rad_s": 0.0, "time_over_s": 0.0, "on_ground_s": 0.0, "first_t": round(t, 4)})
                e["peak_rad_s"] = round(max(e["peak_rad_s"], w), 2)
                e["time_over_s"] = round(e["time_over_s"] + self.sim.model.opt.timestep, 4)
                if gmap.get(n):
                    e["on_ground_s"] = round(e["on_ground_s"] + self.sim.model.opt.timestep, 4)
            self.last_t = t
        elif self.ev is not None and t - self.last_t > self.quiet_s:
            W = self.ev["detail"]["wheels"]
            self.log.close_event(self.ev, f"> {self.ev['detail']['cap_rad_s']:g} rad/s: " +
                                 " · ".join(f"{n} {v['peak_rad_s']:.1f}" for n, v in W.items()))
            self.ev = None


class TiltDetector:
    """Roll / pitch excursions beyond a threshold from the robot's own standing attitude."""

    def __init__(self, log: EventLog, roll_thr=20.0, pitch_thr=18.0, roll_on=True, pitch_on=False):
        self.log, self.sim = log, log.sim
        self.thr = {"roll": float(roll_thr), "pitch": float(pitch_thr)}
        self.on = {"roll": bool(roll_on), "pitch": bool(pitch_on)}
        self.home = None                    # (roll, pitch) standing attitude [deg]
        self._acc = []
        self.ev = {"roll": None, "pitch": None}
        self.quiet_since = {"roll": None, "pitch": None}
        self.now = (0.0, 0.0)

    def rehome(self):
        """Use the current attitude as the standing reference from now on."""
        self.home = self.now
        self._acc = []

    def config(self, roll_thr=None, pitch_thr=None, roll_on=None, pitch_on=None):
        if roll_thr is not None:
            self.thr["roll"] = max(1.0, float(roll_thr))
        if pitch_thr is not None:
            self.thr["pitch"] = max(1.0, float(pitch_thr))
        if roll_on is not None:
            self.on["roll"] = bool(roll_on)
        if pitch_on is not None:
            self.on["pitch"] = bool(pitch_on)

    def check(self):
        d = self.sim.data
        t = float(d.time)
        r, p = roll_pitch_deg(d.xquat[self.sim.base_id])
        self.now = (r, p)
        if self.home is None:                       # learn the standing attitude after spawn
            if HOME_WINDOW[0] <= t <= HOME_WINDOW[1]:
                self._acc.append((r, p))
            elif t > HOME_WINDOW[1]:
                a = np.array(self._acc) if self._acc else np.array([[r, p]])
                self.home = (float(a[:, 0].mean()), float(a[:, 1].mean()))
            return
        for axis, val, h in (("roll", r, self.home[0]), ("pitch", p, self.home[1])):
            dev = val - h
            ev = self.ev[axis]
            if ev is None:
                if self.on[axis] and abs(dev) > self.thr[axis]:
                    if axis == "roll":
                        kind = "tilt_right" if dev > 0 else "tilt_left"
                    else:
                        kind = "pitch_nose_down" if dev > 0 else "pitch_nose_up"
                    det = {"axis": axis, "threshold_deg": self.thr[axis], "home_deg": round(h, 2),
                           "onset_deg": round(val, 2), "onset_dev_deg": round(dev, 2),
                           "peak_dev_deg": round(dev, 2), "peak_t": round(t, 4)}
                    self.ev[axis] = self.log.open_event(kind, self._label(axis, det), det)
                    self.quiet_since[axis] = None
                continue
            det = ev["detail"]
            if abs(dev) > abs(det["peak_dev_deg"]) and np.sign(dev) == np.sign(det["peak_dev_deg"]):
                det["peak_dev_deg"], det["peak_t"] = round(dev, 2), round(t, 4)
            if abs(dev) > self.thr[axis] - HYST_DEG:
                ev["last_t"] = t
                self.quiet_since[axis] = None
            else:
                if self.quiet_since[axis] is None:
                    self.quiet_since[axis] = t
                if t - self.quiet_since[axis] > CLEAR_S:
                    self.log.close_event(ev, self._label(axis, det))
                    self.ev[axis] = None

    @staticmethod
    def _label(axis, det):
        word = "roll" if axis == "roll" else "pitch"
        return (f"{word} {det['home_deg'] + det['peak_dev_deg']:+.1f}° = {det['peak_dev_deg']:+.1f}° from standing "
                f"{det['home_deg']:+.1f}° (limit ±{det['threshold_deg']:.0f}°)")

    def state(self):
        return {"home": [round(x, 2) for x in self.home] if self.home else None,
                "now": [round(x, 2) for x in self.now], "thr": self.thr, "on": self.on}


# ============================================================================ report
def media_row(md) -> str:
    if not md or not md.get("medium"):
        return ""
    return (f"<tr><th>medium</th><td colspan=3>{html.escape(md['medium'])} · sinkage FL/FR/RL/RR "
            f"{' / '.join(str(x) for x in md['sink_mm'])} mm · water {' / '.join(str(x) for x in md['water_mm'])} mm"
            f" · parts in ground {md['plough_parts']}</td></tr>")


def detail_card(ev) -> str:
    e = html.escape
    det = ev["detail"]
    if ev["kind"] == "self_collision":
        rows = "".join(f"<tr><td>{e(k)}</td><td>{p['first_t']:.4f}</td><td>{p['substeps']}</td>"
                       f"<td>{p['max_pen_mm']:.2f}</td><td>{p['max_force_N']:.1f}</td></tr>" for k, p in det["pairs"].items())
        return ("<div class=card><div class=dim>touching pairs (over the whole event)</div><table>"
                "<tr><th>pair</th><th>first t [s]</th><th>substeps</th><th>max penetration [mm]</th>"
                f"<th>max normal force [N]</th></tr>{rows}</table></div>")
    if ev["kind"] == "wheel_overspeed":
        rows = "".join(f"<tr><td>{e(k)}</td><td>{w['first_t']:.4f}</td><td>{w['peak_rad_s']:.2f}</td><td>{w['time_over_s']:.4f}</td>"
                       f"<td>{w['on_ground_s']:.4f}</td></tr>" for k, w in det.get("wheels", {}).items())
        return (f"<div class=card><div class=dim>wheels above the organiser cap of {det.get('cap_rad_s', 35.0):.0f} rad/s "
                "(over the whole event; on ground = normal force &gt; 1 N)</div><table>"
                "<tr><th>wheel</th><th>first t [s]</th><th>peak [rad/s]</th><th>time over [s]</th><th>of it on ground [s]</th></tr>"
                f"{rows}</table></div>")
    if "axis" not in det:
        return f"<div class=card><pre>{e(json.dumps(det, indent=1))}</pre></div>"
    ax = det["axis"]
    return (f"<div class=card><div class=dim>{ax} excursion</div><table>"
            f"<tr><th>standing ({ax} at rest)</th><td>{det['home_deg']:+.2f}°</td></tr>"
            f"<tr><th>threshold</th><td>±{det['threshold_deg']:.1f}° from standing</td></tr>"
            f"<tr><th>{ax} at onset</th><td>{det['onset_deg']:+.2f}° ({det['onset_dev_deg']:+.2f}° from standing)</td></tr>"
            f"<tr><th>peak deviation</th><td>{det['peak_dev_deg']:+.2f}° at t = {det['peak_t']:.4f} s</td></tr>"
            "<tr><th>sign convention</th><td>roll &gt; 0 = right side down; pitch &gt; 0 = nose down</td></tr>"
            "</table></div>")


def report_html(ev: dict, has_browser: bool) -> str:
    e = html.escape
    s = ev["state_at_onset"]
    imgs = ([("browser_view.png", "browser view (what you saw)")] if has_browser else []) + \
        [(f, f.replace(".png", "").replace("_", " ")) for f in ev["images"]]
    img_html = "".join(f'<figure><img src="{f}"><figcaption>{e(c)}</figcaption></figure>' for f, c in imgs) \
        or "<p class=dim>no images (renderer unavailable and no browser was open)</p>"
    joints = "".join(f"<tr><td>{j}</td><td>{v['q_rad']:+.4f}</td><td>{v['q_target']:+.4f}</td><td>{v['dq_radps']:+.3f}</td>"
                     f"<td>{'' if v['tau_Nm'] is None else format(v['tau_Nm'], '+.2f')}</td>"
                     f"<td>{v['tau_min_Nm']:+.1f} … {v['tau_max_Nm']:+.1f}</td>"
                     f"<td>{v['action']:+.4f}</td></tr>" for j, v in s["joints"].items())
    c, pc = s["cmd"], s["pose_cmd"]
    v, w, rpy = s["lin_vel_body_mps"], s["ang_vel_body_radps"], s["rpy_deg"]
    wc = " ".join(f'<span class="{ "ok" if on else "bad"}">{k}</span>' for k, on in s["wheel_contact"].items())
    dur = (f"{ev['duration_ms']:.1f} ms (ended t={ev['t_end_s']:.4f} s)" if "duration_ms" in ev
           else "still ongoing when saved")
    col = ev["color"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(ev['title'].title())} #{ev['id']}</title><style>
body{{background:#0d1117;color:#dfe6ee;font:14px system-ui,sans-serif;margin:0;padding:16px}}
h1{{color:{col};margin:0 0 2px}} h2{{margin:0 0 6px;font-size:15px;font-weight:500}} .dim{{color:#8b98a8}} .ok{{color:#4ade80}} .bad{{color:#ff5c6c}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin:12px 0}}
figure{{margin:0}} img{{width:100%;border:1px solid #2a3441;border-radius:8px}} figcaption{{color:#8b98a8;font-size:12px}}
table{{border-collapse:collapse;font:12px ui-monospace,monospace;width:100%}} td,th{{padding:3px 6px;border-bottom:1px solid #1f2731;text-align:right}}
td:first-child,th:first-child{{text-align:left}} th{{color:#8b98a8;font-weight:500}}
.card{{background:#151b23;border:1px solid #2a3441;border-radius:8px;padding:10px;margin-bottom:12px}} .big{{font:600 18px ui-monospace,monospace;color:#ffb347}}
</style></head><body>
<h1>{e(ev['title'])} #{ev['id']} at t = {ev['t_onset_s']:.4f} s</h1>
<h2>{e(ev['label'])}</h2>
<div class=dim>{e(ev['wall_time'])} · policy step {ev['policy_step']} · world <b>{e(ev['world'])}</b> · payload {ev['payload_kg']} kg · duration {dur}<br>policy {e(ev['policy'])}</div>
<div class=grid>{img_html}</div>
<div class=grid>
<div class=card><div class=dim>command being sent</div><div class=big>vx {c['vx']:+.3f} · vy {c['vy']:+.3f} · wz {c['wz']:+.3f}</div>
<div class=dim>pose cmd: Δh {pc['dh_m']:+.3f} m · pitch {math.degrees(pc['pitch_rad']):+.1f}° · roll {math.degrees(pc['roll_rad']):+.1f}°</div></div>
<div class=card><table>
<tr><th>body velocity</th><td>vx {v[0]:+.3f}</td><td>vy {v[1]:+.3f}</td><td>vz {v[2]:+.3f} m/s</td></tr>
<tr><th>angular velocity</th><td>wx {w[0]:+.3f}</td><td>wy {w[1]:+.3f}</td><td>wz {w[2]:+.3f} rad/s</td></tr>
<tr><th>attitude</th><td>roll {rpy[0]:+.2f}°</td><td>pitch {rpy[1]:+.2f}°</td><td>yaw {rpy[2]:+.2f}°</td></tr>
<tr><th>tilt / height</th><td>{s['tilt_deg']:.2f}°</td><td>z {s['base_pos_m'][2]:.3f} m</td><td>speed {s['speed_mps']:.3f} m/s</td></tr>
<tr><th>position</th><td>x {s['base_pos_m'][0]:+.2f}</td><td>y {s['base_pos_m'][1]:+.2f}</td><td>m</td></tr>
<tr><th>wheels on ground</th><td colspan=3>{wc} · illegal contacts {s['illegal_contacts']} · self contacts {s['self_contacts']}</td></tr>{media_row(s.get('medium'))}</table></div></div>
{detail_card(ev)}
<div class=card><div class=dim>joints at onset (torque window = what the motor could give at that joint speed)</div><table>
<tr><th>joint</th><th>q [rad]</th><th>q target</th><th>dq [rad/s]</th><th>τ applied [N·m]</th><th>τ window [N·m]</th><th>policy action</th></tr>{joints}</table></div>
</body></html>"""
