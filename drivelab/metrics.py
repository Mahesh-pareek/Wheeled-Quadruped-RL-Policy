"""DriveLab backtest measurements: what one run did, beyond the live dashboard.

Recorder hooks into Sim.step():
  * on_substep()  after EVERY physics substep (0.5 ms): mechanical energy, max tilt / roll / pitch,
                  and the first moment the 70 deg fall limit is crossed.
  * sample(cmd)   once per 50 Hz policy step: one row of the time series.

What it measures (the definitions are the contract; document.md says where each one came from):

  speed      forward speed = base linear velocity along the spawn heading (world frame);
             body-frame vx as the evaluator reports it is kept too.
  drift      lateral offset from the spawn line, heading change, veer per 10 m.
  tilt       roll, pitch (organisers' convention) and tilt = angle between body z and world z.
             Two fall rules are reported: tilt >= 70 deg (DriveLab / Stride rule) and
             |roll| >= 70 or |pitch| >= 70 (the wording of the problem statement).
  joints     q and omega of all 16 joints; per-joint range and margin to the MJCF hard stop and the
             training soft limit (hard range x soft_joint_pos_limit_factor).
  wheels     rolling speed omega x r of each wheel against its centre speed -> longitudinal slip.
  load       per-wheel normal force (MuJoCo contact force; Bekker load on soft media), averaged over
             the 0.5 ms substeps of each policy step; front / left load share, and the whole-robot COM relative to the centre of the four wheel centres.
  epsilon    eps_self   = smallest distance between two robot collision shapes that MuJoCo would
                          let collide (not the same body, not parent-child): the gap between the two
                          closest points; <= 0 means touching.
             eps_ground = smallest vertical gap from the underside of the trunk to the ground.
             eps_tilt   = 70 deg - tilt.
  actuator   applied torque against the organisers' DC-motor window at the current speed; time
             spent on the window edge (saturated) per joint.
  energy     mechanical work = sum over joints of |tau * omega| dt (same definition as
             scripts/_analytics.py), split legs / wheels; also positive work only.
  COT        E / (m g d) from the problem statement, with d = path length of the base in xy.
             m is reported both as robot only and robot + payload.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

G = 9.81
FALL_DEG = 70.0
LEGS = ["FL", "FR", "RL", "RR"]
TYPES = ["hip", "thigh", "calf", "wheel"]


def _tilt_deg(xmat_row9) -> float:
    return math.degrees(math.acos(max(-1.0, min(1.0, float(xmat_row9[8])))))


class Recorder:
    def __init__(self, sim, repo: str, payload_kg: float = 0.0):
        import mujoco

        import drivelab

        self.mj, self.sim = mujoco, sim
        m, d = sim.model, sim.data
        self.m, self.d = m, d
        self.payload_kg = float(payload_kg)
        self.root = int(m.body_rootid[sim.base_id])
        self.mass_total = float(m.body_subtreemass[self.root])          # includes a mounted payload
        self.mass_robot = self.mass_total - self.payload_kg
        # joint limits: reuse DriveLab's own reader (same numbers as the joint monitor)
        shim = SimpleNamespace(sim=sim, smod=sim.smod, a=SimpleNamespace(repo=repo), limits_cache=None)
        self.limits = drivelab.Lab.joint_limits(shim)
        self.soft_factor = shim.limits_cache["soft_factor"]
        # geometry
        self.wheel_g = np.array([mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n) for n in sim.smod.FOOT_GEOM_NAMES])
        self.wheel_b = m.geom_bodyid[self.wheel_g]
        self.wheel_r = m.geom_size[self.wheel_g, 0].astype(float)
        self.coll = np.where(sim.robot_geom & (m.geom_contype > 0))[0]
        self.is_robot = sim.robot_geom
        self.trunk_g = [g for g in self.coll if m.geom_bodyid[g] == sim.base_id]
        par = m.body_parentid
        self.pairs = []
        for i, a in enumerate(self.coll):
            for b in self.coll[i + 1:]:
                ba, bb = m.geom_bodyid[a], m.geom_bodyid[b]
                if ba == bb or par[ba] == bb or par[bb] == ba:
                    continue
                if not ((m.geom_contype[a] & m.geom_conaffinity[b]) or (m.geom_contype[b] & m.geom_conaffinity[a])):
                    continue
                self.pairs.append((int(a), int(b)))
        self.gname = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom{g}" for g in range(m.ngeom)]
        self.solid = (m.geom_contype > 0) | (m.geom_conaffinity > 0)
        self._f6 = np.zeros(6)
        self._fromto = np.zeros(6)
        self._gid = np.zeros(1, np.int32)
        self._v6 = np.zeros(6)
        self.dt = float(m.opt.timestep)
        self.nj = sim.nj
        self.legs_mask = np.array([i % 4 != 3 for i in range(self.nj)])
        self.reset_origin()

    # ------------------------------------------------------------------ frames
    def reset_origin(self):
        """Spawn frame = where the base is and which way it faces now (call when the command starts)."""
        d, sim = self.d, self.sim
        self.o_xy = d.xpos[sim.base_id][:2].copy()
        R = d.xmat[sim.base_id].reshape(3, 3)
        self.o_yaw = math.atan2(R[1, 0], R[0, 0])
        self.fwd0 = np.array([math.cos(self.o_yaw), math.sin(self.o_yaw), 0.0])
        self.left0 = np.array([-self.fwd0[1], self.fwd0[0], 0.0])
        self.rows: list[dict] = []
        self.e_abs = np.zeros(self.nj)      # J, |tau w| per joint
        self.e_pos = np.zeros(self.nj)      # J, positive work only
        self.max_tilt = self.max_roll = self.max_pitch = 0.0
        self.t_fall_tilt = self.t_fall_rp = None
        self.path = 0.0
        self._last_xy = self.o_xy.copy()
        self._load_acc = np.zeros(4)
        self._load_n = 0
        self.t0 = float(d.time)

    # ------------------------------------------------------------------ every 0.5 ms
    def on_substep(self):
        d, sim = self.d, self.sim
        p = d.qfrc_actuator[sim.dof_idx] * d.qvel[sim.dof_idx]
        self.e_abs += np.abs(p) * self.dt
        self.e_pos += np.maximum(p, 0.0) * self.dt
        self._load_acc += self.wheel_loads()            # averaged per policy step in sample()
        self._load_n += 1
        tilt = _tilt_deg(d.xmat[sim.base_id])
        r, pch = (math.degrees(x) for x in self._roll_pitch())
        self.max_tilt = max(self.max_tilt, tilt)
        self.max_roll = max(self.max_roll, abs(r))
        self.max_pitch = max(self.max_pitch, abs(pch))
        t = float(d.time) - self.t0
        if self.t_fall_tilt is None and tilt >= FALL_DEG:
            self.t_fall_tilt = t
        if self.t_fall_rp is None and (abs(r) >= FALL_DEG or abs(pch) >= FALL_DEG):
            self.t_fall_rp = t

    def _roll_pitch(self):
        rpy = self.sim.smod._rpy_from_rot(self.sim.smod._rot_from_quat(self.d.xquat[self.sim.base_id]))
        return float(rpy[0]), float(rpy[1])

    # ------------------------------------------------------------------ pieces
    def wheel_loads(self) -> np.ndarray:
        """Normal force on each wheel from the ground [N] (0 when airborne)."""
        m, d = self.m, self.d
        out = np.zeros(4)
        n = d.ncon
        if n:
            g1, g2 = d.contact.geom1[:n], d.contact.geom2[:n]
            for ci in np.nonzero(np.isin(g1, self.wheel_g) ^ np.isin(g2, self.wheel_g))[0]:
                other = g2[ci] if g1[ci] in self.wheel_g else g1[ci]
                if self.is_robot[other]:
                    continue
                w = int(np.nonzero(self.wheel_g == (g1[ci] if g1[ci] in self.wheel_g else g2[ci]))[0][0])
                self.mj.mj_contactForce(m, d, int(ci), self._f6)
                out[w] += abs(float(self._f6[0]))
        media = getattr(self.sim, "media", None)
        if media is not None:
            out += media.load                                 # Bekker load on sand / mud / snow
        return out

    def eps_self(self):
        """(distance, pair) of the closest two robot shapes allowed to collide."""
        d = self.d
        n = d.ncon
        touching = {}                                     # real self-contacts this step: pair -> deepest dist
        if n:
            g1, g2 = d.contact.geom1[:n], d.contact.geom2[:n]
            for ci in np.nonzero(self.is_robot[g1] & self.is_robot[g2])[0]:
                k = (min(int(g1[ci]), int(g2[ci])), max(int(g1[ci]), int(g2[ci])))
                touching[k] = min(touching.get(k, math.inf), float(d.contact.dist[ci]))
        best, who = math.inf, None
        for a, b in self.pairs:
            dist = self.mj.mj_geomDistance(self.m, d, a, b, 0.25, self._fromto)
            if dist <= 1e-9:
                # mj_geomDistance on box-box pairs sometimes returns 0 (or a spurious negative) while its
                # own closest points are centimetres apart (seen in MuJoCo 3.10). Trust a <= 0 value only
                # if MuJoCo really has a contact for this pair; otherwise use the closest-point distance.
                k = (min(a, b), max(a, b))
                if k in touching:
                    dist = touching[k]
                else:
                    gap = float(np.linalg.norm(self._fromto[3:] - self._fromto[:3]))
                    if gap <= 0:
                        continue                          # no usable answer for this pair this step
                    dist = gap
            if dist < best:
                best, who = dist, (a, b)
        if who is None:
            return math.inf, ""
        return best, f"{self.gname[who[0]]} | {self.gname[who[1]]}".replace("_collision", "")

    def _ray_ground(self, pt) -> float:
        """Vertical distance from pt down to the first solid non-robot geom (inf if none)."""
        p = np.array(pt, float)
        down = np.array([0.0, 0.0, -1.0])
        total = 0.0
        for _ in range(8):
            dist = self.mj.mj_ray(self.m, self.d, p, down, None, 1, -1, self._gid)
            if dist < 0:
                return math.inf
            g = int(self._gid[0])
            if not self.is_robot[g] and self.solid[g]:
                return total + dist
            step = dist + 1e-4                                # passed a robot / visual-only geom: continue
            p = p + down * step
            total += step
        return math.inf

    def eps_ground(self) -> float:
        d, m = self.d, self.m
        best = math.inf
        for g in self.trunk_g:
            if m.geom_type[g] != 6:                            # boxes only (the trunk is boxes)
                continue
            c, R, s = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3), m.geom_size[g]
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        corner = c + R @ (np.array([sx, sy, sz]) * s)
                        best = min(best, self._ray_ground(corner))
        return best

    # ------------------------------------------------------------------ every 50 Hz policy step
    def sample(self, cmd, push_n: float = 0.0, with_eps: bool = True):
        d, m, sim = self.d, self.m, self.sim
        t = float(d.time) - self.t0
        b = sim.base_id
        R = d.xmat[b].reshape(3, 3)
        xy = d.xpos[b][:2]
        rel = xy - self.o_xy
        self.path += float(np.linalg.norm(xy - self._last_xy))
        self._last_xy = xy.copy()
        self.mj.mj_objectVelocity(m, d, self.mj.mjtObj.mjOBJ_BODY, b, self._v6, 0)
        v_world = self._v6[3:].copy()
        yaw = math.atan2(R[1, 0], R[0, 0])
        hdg = np.array([math.cos(yaw), math.sin(yaw), 0.0])
        rot = sim.smod._rot_from_quat(d.xquat[b])
        v_body = sim.smod.root_link_lin_vel_b(d, b, rot)
        roll, pitch = self._roll_pitch()
        # wheels: centre speed along the heading vs rolling speed omega x (r * up)
        rim, ctr = np.zeros(4), np.zeros(4)
        for i, wb in enumerate(self.wheel_b):
            self.mj.mj_objectVelocity(m, d, self.mj.mjtObj.mjOBJ_BODY, int(wb), self._v6, 0)
            ctr[i] = float(self._v6[3:] @ hdg)
            rim[i] = float(np.cross(self._v6[:3], [0.0, 0.0, self.wheel_r[i]]) @ hdg)
        slip = (rim - ctr) / np.maximum(np.maximum(np.abs(rim), np.abs(ctr)), 0.05)
        # load share and COM relative to the wheel centres
        load = self._load_acc / self._load_n if self._load_n else self.wheel_loads()
        self._load_acc[:] = 0.0
        self._load_n = 0
        ltot = float(load.sum())
        wc = d.xpos[self.wheel_b]
        centre = wc[:, :2].mean(axis=0)
        com = d.subtree_com[self.root][:2]
        side = np.array([-hdg[1], hdg[0]])
        half_base = 0.5 * float(np.linalg.norm(wc[[0, 1], :2].mean(0) - wc[[2, 3], :2].mean(0)))
        half_track = 0.5 * float(np.linalg.norm(wc[[0, 2], :2].mean(0) - wc[[1, 3], :2].mean(0)))
        dcom = com - centre
        q = d.qpos[sim.qpos_idx]
        dq = d.qvel[sim.dof_idx]
        lo, hi = sim.c.actuator.limits(np.asarray(dq, float))
        tau = np.asarray(sim.tau_app, float)
        eff = np.array([L["effort"] for L in self.limits])
        sat = (tau >= hi - 0.02 * eff) | (tau <= lo + 0.02 * eff)
        p_mech = float(np.sum(np.abs(d.qfrc_actuator[sim.dof_idx] * dq)))
        row = {
            "t": t, "cmd_vx": float(cmd[0]), "cmd_vy": float(cmd[1]), "cmd_wz": float(cmd[2]),
            "x": float(rel @ self.fwd0[:2]), "y": float(rel @ self.left0[:2]), "z": float(d.xpos[b][2]),
            "path_m": self.path,
            "v_fwd": float(v_world @ self.fwd0), "v_hdg": float(v_world @ hdg),
            "vx_b": float(v_body[0]), "vy_b": float(v_body[1]), "vz_b": float(v_body[2]),
            "wz_b": float((rot.T @ d.cvel[b][:3])[2]),
            "yaw_rel_deg": math.degrees(math.remainder(yaw - self.o_yaw, 2 * math.pi)),
            "roll_deg": math.degrees(roll), "pitch_deg": math.degrees(pitch), "tilt_deg": _tilt_deg(d.xmat[b]),
            "load_total_N": ltot,
            "load_front_share": float(load[:2].sum() / ltot) if ltot > 1 else math.nan,
            "load_left_share": float(load[[0, 2]].sum() / ltot) if ltot > 1 else math.nan,
            "com_fwd_m": float(dcom @ hdg[:2]), "com_left_m": float(dcom @ side),
            "com_fwd_rel": float(dcom @ hdg[:2]) / half_base if half_base > 1e-3 else math.nan,
            "com_left_rel": float(dcom @ side) / half_track if half_track > 1e-3 else math.nan,
            "p_mech_W": p_mech, "e_mech_J": float(self.e_abs.sum()), "push_N": push_n,
        }
        for i, w in enumerate(LEGS):
            row[f"load_{w}_N"] = float(load[i])
            row[f"rim_{w}_mps"] = float(rim[i])
            row[f"ctr_{w}_mps"] = float(ctr[i])
            row[f"slip_{w}"] = float(slip[i])
        for i, L in enumerate(self.limits):
            n = L["name"]
            row[f"q_{n}"] = float(q[i])
            row[f"dq_{n}"] = float(dq[i])
            row[f"tau_{n}"] = float(tau[i])
            row[f"sat_{n}"] = int(sat[i])
        if with_eps:
            es, pair = self.eps_self()
            row["eps_self_m"], row["eps_self_pair"] = es, pair
            row["eps_ground_m"] = self.eps_ground()
        row["eps_tilt_deg"] = FALL_DEG - row["tilt_deg"]
        self.rows.append(row)
        return row

    # ------------------------------------------------------------------ summary
    def summary(self, finish_x: float | None, t_cmd_start: float) -> dict:
        rows = self.rows
        if not rows:
            return {}
        col = lambda k: np.array([r[k] for r in rows], float)  # noqa: E731
        t, x, y, v = col("t"), col("x"), col("y"), col("v_fwd")
        moving = t >= t_cmd_start
        out: dict = {"duration_s": float(t[-1]), "command_start_s": t_cmd_start}
        # speed
        i_max = int(np.argmax(np.where(moving, v, -np.inf)))
        out["v_max_mps"] = float(v[i_max])
        out["v_max_at_s"] = float(t[i_max])
        out["v_max_vx_body_mps"] = float(np.max(col("vx_b")[moving]))
        t_fin = None
        if finish_x is not None and np.any(x >= finish_x):
            k = int(np.argmax(x >= finish_x))
            t_fin = float(np.interp(finish_x, x[k - 1:k + 1], t[k - 1:k + 1])) if k else float(t[k])
            out["finish_x_m"] = finish_x
            out["time_to_finish_s"] = t_fin - t_cmd_start
            out["v_avg_mps"] = finish_x / (t_fin - t_cmd_start)
        else:
            dur = float(t[-1] - t_cmd_start)
            out["finish_x_m"] = finish_x
            out["time_to_finish_s"] = None
            out["v_avg_mps"] = float(x[-1] / dur) if dur > 0 else None
            out["v_avg_note"] = "did not reach the finish: average = distance covered / time commanded"
        reach = np.nonzero(moving & (v >= 0.9 * out["v_max_mps"]))[0]
        out["time_to_90pct_vmax_s"] = float(t[reach[0]] - t_cmd_start) if len(reach) else None
        # drift
        out["drift"] = {
            "lateral_at_end_m": float(y[-1]), "lateral_max_abs_m": float(np.max(np.abs(y))),
            "heading_change_deg": float(col("yaw_rel_deg")[-1]),
            "veer_m_per_10m": float(10 * y[-1] / x[-1]) if abs(x[-1]) > 0.5 else None,
            "distance_along_spawn_heading_m": float(x[-1]), "path_length_m": self.path,
        }
        # stability
        fell_tilt, fell_rp = self.t_fall_tilt is not None, self.t_fall_rp is not None
        out["stability"] = {
            "fell_tilt_ge_70": fell_tilt, "fell_at_s_tilt": self.t_fall_tilt,
            "fell_roll_or_pitch_ge_70": fell_rp, "fell_at_s_roll_pitch": self.t_fall_rp,
            "max_tilt_deg": self.max_tilt, "max_abs_roll_deg": self.max_roll, "max_abs_pitch_deg": self.max_pitch,
            "min_eps_tilt_deg": FALL_DEG - self.max_tilt,
        }
        if "eps_self_m" in rows[0]:
            es = col("eps_self_m")
            k = int(np.argmin(es))
            eg = col("eps_ground_m")
            out["epsilon"] = {
                "min_eps_self_m": float(es[k]), "min_eps_self_pair": rows[k]["eps_self_pair"],
                "min_eps_self_at_s": float(t[k]), "self_touch_samples": int(np.sum(es <= 0)),
                "min_eps_ground_m": float(np.min(eg)) if np.isfinite(eg).any() else None,
                "min_eps_ground_at_s": float(t[int(np.argmin(eg))]) if np.isfinite(eg).any() else None,
                "pairs_checked": len(self.pairs),
            }
        # joints
        joints = {}
        for i, L in enumerate(self.limits):
            n = L["name"]
            qq, ww = col(f"q_{n}")[moving], col(f"dq_{n}")[moving]
            j = {"omega_max_abs": float(np.max(np.abs(ww))),
                 "omega_rms": float(np.sqrt(np.mean(ww ** 2))),
                 "saturated_frac": float(np.mean(col(f"sat_{n}")[moving])),
                 "energy_abs_J": float(self.e_abs[i]), "energy_pos_J": float(self.e_pos[i])}
            if L["v_nl"]:
                j["omega_max_frac_of_no_load"] = j["omega_max_abs"] / L["v_nl"]
            if L["kind"] == "position":
                j.update({"q_min": float(qq.min()), "q_max": float(qq.max()), "q_range": float(qq.max() - qq.min()),
                          "q_std": float(qq.std())})
                if L["q_phys"]:
                    j["min_margin_to_hard_stop_rad"] = float(min(qq.min() - L["q_phys"][0], L["q_phys"][1] - qq.max()))
                if L["q_soft"]:
                    j["outside_soft_limit_frac"] = float(np.mean((qq < L["q_soft"][0]) | (qq > L["q_soft"][1])))
            joints[n] = j
        out["joints"] = joints
        # wheels / load
        out["wheels"] = {w: {"slip_mean": float(np.nanmean(col(f"slip_{w}")[moving])),
                             "slip_abs_p95": float(np.nanpercentile(np.abs(col(f"slip_{w}")[moving]), 95)),
                             "rim_speed_max_mps": float(np.max(np.abs(col(f"rim_{w}_mps")[moving]))),
                             "load_mean_N": float(np.mean(col(f"load_{w}_N")[moving]))} for w in LEGS}
        fs = col("load_front_share")[moving]
        out["load"] = {"front_share_mean": float(np.nanmean(fs)), "front_share_min": float(np.nanmin(fs)),
                       "front_share_max": float(np.nanmax(fs)),
                       "com_fwd_rel_range": [float(np.nanmin(col("com_fwd_rel")[moving])),
                                             float(np.nanmax(col("com_fwd_rel")[moving]))]}
        # energy / COT over the commanded part of the run, up to the finish (or the end)
        e_tot, e_pos = float(self.e_abs.sum()), float(self.e_pos.sum())
        e_legs = float(self.e_abs[self.legs_mask].sum())
        end = t_fin if t_fin is not None else float(t[-1])
        win = (t >= t_cmd_start) & (t <= end)
        e_win = float(col("e_mech_J")[win][-1] - col("e_mech_J")[win][0]) if win.sum() > 1 else 0.0
        d_win = float(col("path_m")[win][-1] - col("path_m")[win][0]) if win.sum() > 1 else 0.0
        cot = lambda e, mass: e / (mass * G * d_win) if d_win > 0.5 else None  # noqa: E731
        out["energy"] = {
            "whole_run_mech_abs_J": e_tot, "whole_run_mech_pos_J": e_pos,
            "whole_run_legs_J": e_legs, "whole_run_wheels_J": e_tot - e_legs,
            "window": f"command start -> {'finish' if t_fin is not None else 'end of run'}",
            "window_mech_abs_J": e_win, "window_path_m": d_win,
            "mean_mech_power_W": e_win / (end - t_cmd_start) if end > t_cmd_start else None,
            "mass_robot_kg": self.mass_robot, "mass_with_payload_kg": self.mass_total,
            "cot_mech_robot_mass": cot(e_win, self.mass_robot),
            "cot_mech_total_mass": cot(e_win, self.mass_total),
        }
        return out
