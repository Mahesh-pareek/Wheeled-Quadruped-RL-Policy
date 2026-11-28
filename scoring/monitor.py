"""Per-substep physical monitor: motor load, motor speed, torque-speed operating points, joint angles, safety,
power. Runs inside DriveLab's 0.5 ms physics loop (the organisers' evaluator physics).

Joint order is the policy order: FL hip, thigh, calf, wheel, FR ..., RL ..., RR ...
Reference limits (DHAV-1W, measured o40 curve from the host, 26 Nov 2026):
  hip/thigh  peak 40 N m, motoring curve tau(w) = min(38.71, 53.34 - 0.9759 w - 0.04997 w^2), zero at 24.3 rad/s,
             corner (end of the 38.71 N m plateau) 9.9 rad/s
  knee       x2 torque at half speed: peak 80 N m, zero at 12.15 rad/s, corner 4.95 rad/s
  wheel      14 N m, rated 40 rad/s, no-load 45 rad/s
Braking-side behaviour is unmeasured: the +-40 / 80 N m clamp is assumed and flagged.
"""
import math

import numpy as np

PLATEAU, C0, C1, C2 = 38.71, 53.34, 0.9759, 0.04997
LEGS = ("FL", "FR", "RL", "RR")
KINDS = ("hip", "thigh", "calf", "wheel")
TAU_LIM = {"hip": 40.0, "thigh": 40.0, "calf": 80.0, "wheel": 14.0}
V_ZERO = {"hip": 24.3, "thigh": 24.3, "calf": 12.15, "wheel": 45.0}
V_CORNER = {"hip": 9.9, "thigh": 9.9, "calf": 4.95, "wheel": 40.0}
RATIO = {"hip": 1.0, "thigh": 1.0, "calf": 2.0, "wheel": 1.0}
HIST_BINS = 48
HIST_RANGE = {"hip": (30.0, 45.0), "thigh": (30.0, 45.0), "calf": (16.0, 90.0), "wheel": (50.0, 16.0)}  # (|w| max, |tau| max)


def measured_cap(speed, ratio):
    """Motoring torque the measured o40 curve allows at joint speed |w| (knee: ratio 2)."""
    w = np.abs(speed) * ratio
    return ratio * np.clip(np.minimum(PLATEAU, C0 - C1 * w - C2 * w * w), 0.0, None)


class MeasuredActuator:
    """Drop-in for the evaluator's ActuatorModel: legs follow the measured o40 curve (motoring), braking keeps the
    +-effort clamp; wheels keep the evaluator's DC model. Used for the 'measured' motor mode."""

    def __init__(self, base, kinds):
        self.base = base
        self.leg = np.array([k != "wheel" for k in kinds])
        self.ratio = np.array([RATIO[k] for k in kinds])
        self.effort = np.asarray(base.effort, float)

    def limits(self, dq):
        dq = np.asarray(dq, float)
        lo, hi = self.base.limits(dq)
        cap = measured_cap(dq, self.ratio)
        brake = self.effort
        # motoring side: same sign as dq; braking side: opposite sign
        hi_m = np.where(dq >= 0, cap, brake)
        lo_m = np.where(dq >= 0, -brake, -cap)
        return np.where(self.leg, lo_m, lo), np.where(self.leg, hi_m, hi)

    def clip(self, tau_desired, dq):
        lo, hi = self.limits(dq)
        return np.clip(np.asarray(tau_desired, float), lo, hi), lo, hi

    def __getattr__(self, name):
        return getattr(self.base, name)


class Monitor:
    def __init__(self, sim, limits, dt):
        import mujoco
        self.mj = mujoco
        self.sim, self.m, self.d, self.dt = sim, sim.model, sim.data, float(dt)
        self.names = [L["name"] for L in limits]
        self.kinds = [L["type"] for L in limits]
        nj = len(self.names)
        self.leg = np.array([k != "wheel" for k in self.kinds])
        self.ratio = np.array([RATIO[k] for k in self.kinds])
        self.tlim = np.array([TAU_LIM[k] for k in self.kinds])
        self.vzero = np.array([V_ZERO[k] for k in self.kinds])
        self.vcorner = np.array([V_CORNER[k] for k in self.kinds])
        hard = [L["q_phys"] or [-math.inf, math.inf] for L in limits]
        soft = [L["q_soft"] or [-math.inf, math.inf] for L in limits]
        self.hlo, self.hhi = np.array([h[0] for h in hard]), np.array([h[1] for h in hard])
        self.slo, self.shi = np.array([s[0] for s in soft]), np.array([s[1] for s in soft])
        z = np.zeros(nj)
        self.n = 0
        self.qmin, self.qmax = z + np.inf, z - np.inf
        self.out_soft = z.copy()
        self.vpeak, self.v2 = z.copy(), z.copy()
        self.over_corner, self.over_zero = z.copy(), z.copy()
        self.tpeak, self.t2, self.tabs = z.copy(), z.copy(), z.copy()
        self.at_limit, self.over_meas, self.meas_peak = z.copy(), z.copy(), z.copy()
        self.motoring, self.braking = z.copy(), z.copy()
        self.sign_flips, self._last_sign = z.copy(), np.zeros(nj)
        self.dtau_peak, self._last_tau = z.copy(), None
        self.stop_hits, self.stop_hit_speed = z.copy(), z.copy()
        self._at_stop = np.zeros(nj, bool)
        # sliding RMS windows (heat proxy): exponential averages of tau^2 with 1 s and 10 s time constants
        self.ms1, self.ms10, self.rms1_peak, self.rms10_peak = z.copy(), z.copy(), z.copy(), z.copy()
        self.e_motor, self.e_brake = z.copy(), z.copy()
        self.p_total_peak, self.p_brake_peak = 0.0, 0.0
        self.one_wheel = 0
        self.hist = {k: np.zeros((HIST_BINS, HIST_BINS), np.int64) for k in KINDS}
        self.scatter = {k: [] for k in KINDS}
        self.sc_sub, self.sc_pairs, self.events, self._ev = 0, {}, [], None
        self.max_pen, self.max_force = 0.0, 0.0
        self.gname = [mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom{g}" for g in range(self.m.ngeom)]
        self.is_robot = sim.robot_geom
        self.wheel_geom = sim.wheel_geom
        self.f6 = np.zeros(6)
        self.t0 = float(self.d.time)
        self.dq_pre = None

    def pre_substep(self):
        """Joint speed the actuator law sees when it sets this substep's torque (call before mj_step). Torque is
        classified (motoring / braking, measured-curve capability, power, operating point) against THIS speed:
        at a hard-stop impact the joint speed reverses inside the substep, and judging the torque against the
        post-step speed would turn a legal braking torque into an impossible 'motoring' one."""
        self.dq_pre = self.d.qvel[self.sim.dof_idx].copy()

    def substep(self):
        sim, d = self.sim, self.d
        q, dq_post = d.qpos[sim.qpos_idx], d.qvel[sim.dof_idx]
        dq = self.dq_pre if self.dq_pre is not None else dq_post
        tau = d.qfrc_actuator[sim.dof_idx]
        self.n += 1
        t = float(d.time) - self.t0
        # angles
        self.qmin, self.qmax = np.minimum(self.qmin, q), np.maximum(self.qmax, q)
        self.out_soft += (q < self.slo) | (q > self.shi)
        at_stop = self.leg & ((q <= self.hlo + 0.005) | (q >= self.hhi - 0.005))
        new_hit = at_stop & ~self._at_stop
        self.stop_hits += new_hit
        self.stop_hit_speed = np.maximum(self.stop_hit_speed, np.where(new_hit, np.abs(dq), 0.0))   # approach speed
        self._at_stop = at_stop
        # speed
        sp = np.abs(dq)
        self.vpeak = np.maximum(self.vpeak, sp)
        self.v2 += sp * sp
        self.over_corner += sp > self.vcorner
        self.over_zero += sp > self.vzero
        # torque
        at = np.abs(tau)
        self.tpeak = np.maximum(self.tpeak, at)
        self.t2 += tau * tau
        self.tabs += at
        self.at_limit += at >= 0.99 * self.tlim
        motoring = tau * dq > 0
        self.motoring += motoring
        self.braking += (tau * dq < 0) & (at > 0.5)
        cap = np.where(motoring, measured_cap(sp, self.ratio), self.tlim)
        frac = np.where(self.leg, at / np.maximum(cap, 1e-6), 0.0)
        self.meas_peak = np.maximum(self.meas_peak, np.minimum(frac, 1e3))
        self.over_meas += self.leg & (at > cap * 1.01 + 0.05)
        sign = np.sign(np.where(at > 0.05 * self.tlim, tau, 0.0))
        self.sign_flips += (sign * self._last_sign) < 0
        self._last_sign = np.where(sign != 0, sign, self._last_sign)
        if self._last_tau is not None:
            self.dtau_peak = np.maximum(self.dtau_peak, np.abs(tau - self._last_tau) / self.dt)
        self._last_tau = tau.copy()
        a1, a10 = self.dt / 1.0, self.dt / 10.0
        self.ms1 += a1 * (tau * tau - self.ms1)
        self.ms10 += a10 * (tau * tau - self.ms10)
        self.rms1_peak = np.maximum(self.rms1_peak, np.sqrt(self.ms1))
        self.rms10_peak = np.maximum(self.rms10_peak, np.sqrt(self.ms10))
        # power
        p = tau * dq
        self.e_motor += np.maximum(p, 0.0) * self.dt
        self.e_brake += np.maximum(-p, 0.0) * self.dt
        self.p_total_peak = max(self.p_total_peak, float(np.maximum(p, 0.0).sum()))
        self.p_brake_peak = max(self.p_brake_peak, float(np.maximum(-p, 0.0).sum()))
        # torque-speed operating points: histogram (signed) + a light scatter sample
        for i, k in enumerate(self.kinds):
            wmax, tmax = HIST_RANGE[k]
            bi = int(np.clip((dq[i] + wmax) / (2 * wmax) * HIST_BINS, 0, HIST_BINS - 1))
            bj = int(np.clip((tau[i] + tmax) / (2 * tmax) * HIST_BINS, 0, HIST_BINS - 1))
            self.hist[k][bj, bi] += 1
            if self.n % 8 == 0 and len(self.scatter[k]) < 6000:
                self.scatter[k].append((round(float(dq[i]), 3), round(float(tau[i]), 2)))
        # wheel load: one-wheel support (PR #31 R1/R3)
        n = d.ncon
        loaded = 0
        hit = False
        if n:
            g1, g2 = d.contact.geom1[:n], d.contact.geom2[:n]
            for ci in range(n):
                a, b = g1[ci], g2[ci]
                ra, rb = self.is_robot[a], self.is_robot[b]
                if ra and rb:
                    if d.contact.dist[ci] > 0:
                        continue
                    hit = True
                    x, y = sorted((self.gname[a], self.gname[b]))
                    key = f"{x} | {y}".replace("_collision", "")
                    self.sc_pairs[key] = self.sc_pairs.get(key, 0) + 1
                    self.max_pen = max(self.max_pen, -float(d.contact.dist[ci]))
                    self.mj.mj_contactForce(self.m, d, int(ci), self.f6)
                    self.max_force = max(self.max_force, abs(float(self.f6[0])))
                    if self._ev is None:
                        self._ev = {"onset_s": round(t, 4), "pair": key, "last_s": t}
                        self.events.append(self._ev)
                    self._ev["last_s"] = t
                elif (ra and self.wheel_geom[a]) or (rb and self.wheel_geom[b]):
                    self.mj.mj_contactForce(self.m, d, int(ci), self.f6)
                    if abs(float(self.f6[0])) > 20.0:
                        loaded += 1
        if loaded <= 1:
            self.one_wheel += 1
        if hit:
            self.sc_sub += 1
        elif self._ev is not None and t - self._ev["last_s"] > 0.1:
            self._ev["end_s"] = round(self._ev.pop("last_s"), 4)
            self._ev = None

    def result(self):
        if self._ev is not None and "last_s" in self._ev:
            self._ev["end_s"] = round(self._ev.pop("last_s"), 4)
        n = max(self.n, 1)
        T = n * self.dt
        joints = {}
        for i, nm in enumerate(self.names):
            k = self.kinds[i]
            j = {
                "kind": k,
                "q_min": round(float(self.qmin[i]), 3), "q_max": round(float(self.qmax[i]), 3),
                "margin_hard_rad": round(float(min(self.qmin[i] - self.hlo[i], self.hhi[i] - self.qmax[i])), 3)
                if self.leg[i] else None,
                "stop_hits": int(self.stop_hits[i]), "stop_hit_speed": round(float(self.stop_hit_speed[i]), 2),
                "outside_soft_pct": round(100 * float(self.out_soft[i] / n), 3),
                "speed_peak": round(float(self.vpeak[i]), 2), "speed_rms": round(float(math.sqrt(self.v2[i] / n)), 2),
                "speed_peak_frac_zero": round(float(self.vpeak[i] / self.vzero[i]), 3),
                "speed_peak_frac_corner": round(float(self.vpeak[i] / self.vcorner[i]), 3),
                "over_corner_pct": round(100 * float(self.over_corner[i] / n), 2),
                "over_zero_pct": round(100 * float(self.over_zero[i] / n), 3),
                "tau_peak": round(float(self.tpeak[i]), 2), "tau_peak_frac": round(float(self.tpeak[i] / self.tlim[i]), 3),
                "tau_mean_abs": round(float(self.tabs[i] / n), 2), "tau_rms": round(float(math.sqrt(self.t2[i] / n)), 2),
                "tau_rms_frac": round(float(math.sqrt(self.t2[i] / n) / self.tlim[i]), 3),
                "tau_rms1s_peak": round(float(self.rms1_peak[i]), 2), "tau_rms10s_peak": round(float(self.rms10_peak[i]), 2),
                "at_limit_pct": round(100 * float(self.at_limit[i] / n), 2),
                "motoring_pct": round(100 * float(self.motoring[i] / n), 1),
                "braking_pct": round(100 * float(self.braking[i] / n), 1),
                "sign_flips_per_s": round(float(self.sign_flips[i] / T), 2),
                "dtau_peak": round(float(self.dtau_peak[i]), 0),
                "energy_motor_J": round(float(self.e_motor[i]), 1), "energy_brake_J": round(float(self.e_brake[i]), 1),
            }
            if self.leg[i]:
                j["over_measured_pct"] = round(100 * float(self.over_meas[i] / n), 3)
                j["peak_over_measured"] = round(float(self.meas_peak[i]), 3)
            joints[nm] = j
        return {
            "substeps": self.n, "duration_s": round(T, 3), "joints": joints,
            "power": {"peak_motoring_W": round(self.p_total_peak, 1), "peak_braking_W": round(self.p_brake_peak, 1),
                      "energy_motor_J": round(float(self.e_motor.sum()), 1),
                      "energy_brake_J": round(float(self.e_brake.sum()), 1)},
            "self_collision": {"contact_substeps": self.sc_sub, "contact_time_ms": round(1000 * self.sc_sub * self.dt, 2),
                               "events": self.events,
                               "pairs": dict(sorted(self.sc_pairs.items(), key=lambda kv: -kv[1])),
                               "max_penetration_mm": round(1000 * self.max_pen, 2),
                               "max_force_N": round(self.max_force, 1)},
        }

    def actuator(self):
        """Operating-point data for the actuator graphs (per joint kind, all four legs pooled)."""
        out = {}
        for k in KINDS:
            wmax, tmax = HIST_RANGE[k]
            out[k] = {"w_max": wmax, "tau_max": tmax, "bins": HIST_BINS, "hist": self.hist[k].tolist(),
                      "scatter": self.scatter[k], "tau_lim": TAU_LIM[k], "v_zero": V_ZERO[k],
                      "v_corner": V_CORNER[k], "ratio": RATIO[k]}
        return out
