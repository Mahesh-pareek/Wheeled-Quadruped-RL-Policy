"""Motor / torque / angle limits and self-collisions, checked on EVERY 0.5 ms physics substep of a
DriveLab backtest run (the organisers' evaluator physics, unchanged).

  python scripts/stride_cpg/limits_eval.py --drivelab <drivelab dir> -- sprint --policy final.pt --world flat [...]

Everything after "--" goes to DriveLab's backtest.py unchanged. Next to its metrics.json this writes
limits.json:

  joints[name]
    q_min/q_max, margin_hard_rad (closest approach to the MJCF hard stop), outside_soft_frac
    speed_peak, speed_frac_of_limit (peak |dq| / limit), over_limit_frac (time above the limit)
        limits: measured o40 zero-torque speed 24.3 rad/s (hip, thigh), 12.15 (knee); wheel 40 rad/s
    tau_peak, tau_peak_frac (|tau| / 40, 80, 14 N m)
    over_measured_frac  time the joint delivers MORE motoring torque than the measured o40 curve
                        allows at its current speed (the evaluator's linear DC model is more generous
                        at low speed and less at high speed); peak_over_measured = max |tau| / curve
  self_collision
    contact_substeps, contact_time_s, events (onset / end, 0.1 s clear), pairs (name -> substeps),
    max_penetration_m, max_force_N, min_clearance (DriveLab eps_self, if sampled)
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--drivelab", required=True, help="folder holding DriveLab's backtest.py / metrics.py")
args, rest = ap.parse_known_args()
if rest and rest[0] == "--":
    rest = rest[1:]
DL = Path(args.drivelab).resolve()
sys.path.insert(0, str(DL))

import metrics  # noqa: E402  (DriveLab)

PLATEAU, C0, C1, C2 = 38.71, 53.34, 0.9759, 0.04997


def measured_cap(speed, ratio):
    """Motoring torque the o40 curve allows at joint speed |dq| (knee: ratio 2 -> x2 torque, /2 speed)."""
    w = speed * ratio
    return ratio * np.clip(np.minimum(PLATEAU, C0 - C1 * w - C2 * w * w), 0.0, None)


class Monitor:
    def __init__(self, rec):
        self.rec = rec
        m = rec.m
        self.names = [L["name"] for L in rec.limits]
        nj = len(self.names)
        kinds = [L["type"] for L in rec.limits]
        self.ratio = np.array([2.0 if k == "calf" else 1.0 for k in kinds])
        self.leg = np.array([k != "wheel" for k in kinds])
        self.v_lim = np.array([12.15 if k == "calf" else 40.0 if k == "wheel" else 24.3 for k in kinds])
        self.t_lim = np.array([80.0 if k == "calf" else 14.0 if k == "wheel" else 40.0 for k in kinds])
        hard = [L["q_phys"] or [-math.inf, math.inf] for L in rec.limits]
        soft = [L["q_soft"] or [-math.inf, math.inf] for L in rec.limits]
        self.hlo, self.hhi = np.array([h[0] for h in hard]), np.array([h[1] for h in hard])
        self.slo, self.shi = np.array([s[0] for s in soft]), np.array([s[1] for s in soft])
        z = np.zeros(nj)
        self.n = 0
        self.qmin, self.qmax = z + np.inf, z - np.inf
        self.out_soft, self.over_v, self.over_meas = z.copy(), z.copy(), z.copy()
        self.vpeak, self.tpeak, self.meas_peak = z.copy(), z.copy(), z.copy()
        self.sc_sub, self.sc_pairs, self.events = 0, {}, []
        self.max_pen, self.max_force, self._ev = 0.0, 0.0, None
        self.gname = rec.gname
        self.f6 = np.zeros(6)

    def substep(self):
        rec, sim, d = self.rec, self.rec.sim, self.rec.d
        q, dq = d.qpos[sim.qpos_idx], d.qvel[sim.dof_idx]
        tau = d.qfrc_actuator[sim.dof_idx]
        self.n += 1
        self.qmin, self.qmax = np.minimum(self.qmin, q), np.maximum(self.qmax, q)
        self.out_soft += (q < self.slo) | (q > self.shi)
        sp = np.abs(dq)
        self.vpeak = np.maximum(self.vpeak, sp)
        self.over_v += sp > self.v_lim
        at = np.abs(tau)
        self.tpeak = np.maximum(self.tpeak, at)
        motoring = tau * dq > 0
        cap = np.where(motoring, measured_cap(sp, self.ratio), 40.0 * self.ratio)
        frac = np.where(self.leg, at / np.maximum(cap, 1e-6), 0.0)
        self.meas_peak = np.maximum(self.meas_peak, np.minimum(frac, 1e3))
        self.over_meas += self.leg & (at > cap * 1.01 + 0.05)
        # self contacts, every substep
        t = float(d.time) - rec.t0
        n = d.ncon
        hit = False
        if n:
            g1, g2 = d.contact.geom1[:n], d.contact.geom2[:n]
            for ci in np.nonzero(rec.is_robot[g1] & rec.is_robot[g2])[0]:
                if d.contact.dist[ci] > 0:
                    continue
                hit = True
                a, b = sorted((self.gname[g1[ci]], self.gname[g2[ci]]))
                k = f"{a} | {b}".replace("_collision", "")
                self.sc_pairs[k] = self.sc_pairs.get(k, 0) + 1
                self.max_pen = max(self.max_pen, -float(d.contact.dist[ci]))
                rec.mj.mj_contactForce(rec.m, d, int(ci), self.f6)
                self.max_force = max(self.max_force, abs(float(self.f6[0])))
                if self._ev is None:
                    self._ev = {"onset_s": round(t, 4), "pair": k, "last_s": t}
                    self.events.append(self._ev)
                self._ev["last_s"] = t
        if hit:
            self.sc_sub += 1
        elif self._ev is not None and t - self._ev["last_s"] > 0.1:
            self._ev["end_s"] = round(self._ev.pop("last_s"), 4)
            self._ev = None

    def result(self):
        if self._ev is not None and "last_s" in self._ev:
            self._ev["end_s"] = round(self._ev.pop("last_s"), 4)
        n, dt = max(self.n, 1), self.rec.dt
        joints = {}
        for i, nm in enumerate(self.names):
            joints[nm] = {
                "q_min": round(float(self.qmin[i]), 3), "q_max": round(float(self.qmax[i]), 3),
                "margin_hard_rad": round(float(min(self.qmin[i] - self.hlo[i], self.hhi[i] - self.qmax[i])), 3),
                "outside_soft_frac": round(float(self.out_soft[i] / n), 4),
                "speed_peak": round(float(self.vpeak[i]), 2), "speed_limit": float(self.v_lim[i]),
                "speed_frac_of_limit": round(float(self.vpeak[i] / self.v_lim[i]), 2),
                "over_speed_limit_frac": round(float(self.over_v[i] / n), 4),
                "tau_peak": round(float(self.tpeak[i]), 1), "tau_peak_frac": round(float(self.tpeak[i] / self.t_lim[i]), 2)}
            if self.leg[i]:
                joints[nm].update(over_measured_frac=round(float(self.over_meas[i] / n), 4),
                                  peak_over_measured=round(float(self.meas_peak[i]), 2))
        return {"substeps": self.n, "joints": joints,
                "self_collision": {"contact_substeps": self.sc_sub, "contact_time_s": round(self.sc_sub * dt, 4),
                                   "events": self.events, "pairs": dict(sorted(self.sc_pairs.items(), key=lambda kv: -kv[1])),
                                   "max_penetration_m": round(self.max_pen, 4), "max_force_N": round(self.max_force, 1)}}


_orig_init, _orig_sub, _orig_reset = metrics.Recorder.__init__, metrics.Recorder.on_substep, metrics.Recorder.reset_origin
MONITORS = []


def _init(self, *a, **k):
    _orig_init(self, *a, **k)
    self._mon = Monitor(self)
    MONITORS.append(self)


def _reset(self):
    _orig_reset(self)
    if hasattr(self, "_mon"):
        self._mon = Monitor(self)        # measure from the command start (after the settle), like DriveLab


def _sub(self):
    _orig_sub(self)
    if hasattr(self, "_mon"):
        self._mon.substep()


metrics.Recorder.__init__, metrics.Recorder.on_substep, metrics.Recorder.reset_origin = _init, _sub, _reset

import backtest  # noqa: E402  (DriveLab)

_orig_write = backtest.write_csv


def _write(path, rows):
    _orig_write(path, rows)
    rec = MONITORS[-1]
    res = rec._mon.result()
    if rows and "eps_self_m" in rows[0]:
        es = [r["eps_self_m"] for r in rows]
        k = int(np.argmin(es))
        res["self_collision"]["min_clearance_m"] = round(float(es[k]), 4)
        res["self_collision"]["min_clearance_pair"] = rows[k]["eps_self_pair"]
        res["self_collision"]["min_clearance_at_s"] = round(float(rows[k]["t"]), 2)
    Path(path).with_name("limits.json").write_text(json.dumps(res, indent=1))
    print("[limits] wrote", Path(path).with_name("limits.json"))


backtest.write_csv = _write
sys.argv = ["backtest.py"] + rest
backtest.main()
