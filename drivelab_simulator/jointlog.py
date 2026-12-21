#!/usr/bin/env python3
"""DriveLab joint-limit log: every time a joint hits one of its limits, one record.

Written automatically by DriveLab into each session folder (logs/<session>/):
  joint_events.jsonl    one JSON object per episode (appended when it ends)
  joint_summary.json    per joint and limit kind: count, total time, % of driving time, worst value
Read it later (or any time while DriveLab runs):
  python drivelab_simulator/jointlog.py drivelab_simulator/logs/<session>   # one session
  python drivelab_simulator/jointlog.py drivelab_simulator/logs             # every session, combined
  python drivelab_simulator/jointlog.py drivelab_simulator/logs/<session> --joint calf --kind torque_saturated --top 30

Limit kinds (same thresholds as the joint monitor's red / orange borders):
  torque_saturated    the PD controller asked for more torque than the motor can give at its current
                      speed (the motor window), so the applied torque was clipped by > 1 % of peak torque
  drive_lost          |speed| >= motor no-load speed: no driving torque left in the direction of motion
  past_corner         |speed| >= corner speed. Bench curve (legs, default): where driving torque starts to
                      fall, 9.94 rad/s (calf 4.97). Simulator law: 2 x no-load, the motor can only brake
  near_hard_stop      leg joint within 0.02 rad of its physical (MJCF) range end
  outside_soft_limit  leg joint outside the training soft limit (hard range x soft factor)
  wheel_over_max      wheel faster than its real top speed (40 rad/s)
An episode starts when the condition becomes true and ends after it has been false for 0.1 s,
so flicker at a threshold is one episode (with `hits` = policy steps it was true).
"""

from __future__ import annotations

import argparse
import json
import math
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

KINDS = ("torque_saturated", "drive_lost", "past_corner", "near_hard_stop", "outside_soft_limit", "wheel_over_max")
GAP_S = 0.10          # an episode ends after this long without the condition
SAT_FRAC = 0.01       # clipped by more than this fraction of peak torque = saturated
STOP_MARGIN = 0.02    # rad, same as the joint monitor


class TorqueHold:
    """Share of the current run for which each actuator holds the most torque it can give, counted on
    every physics substep (torque flips too fast for the 50 Hz policy steps to catch it):
      peak   applied torque at the peak (effort) limit, within 1 % of peak
      curve  below peak, but the request was clipped by the motor's speed-dependent window
    The two never overlap. A new run (reset, world or payload change) starts a new counter."""

    def __init__(self, effort, sub_dt: float):
        self.effort = np.asarray(effort, float)
        self.sub_dt = float(sub_dt)
        self.n = 0
        self.peak = np.zeros(len(self.effort), np.int64)
        self.curve = np.zeros(len(self.effort), np.int64)

    def add(self, tau, tau_wanted):
        peak = np.abs(tau) >= (1.0 - SAT_FRAC) * self.effort
        self.curve += ~peak & (np.abs(tau_wanted - tau) > SAT_FRAC * self.effort)
        self.peak += peak
        self.n += 1

    def state(self) -> dict:
        pct = lambda c: [round(float(x), 2) for x in 100.0 * c / max(self.n, 1)]  # noqa: E731
        return {"s": round(self.n * self.sub_dt, 2), "peak": pct(self.peak), "curve": pct(self.curve)}


class JointLimitLog:
    def __init__(self, sim, session: Path, meta: dict, limits: list[dict]):
        self.sim, self.session, self.meta = sim, Path(session), dict(meta)
        self.L = limits
        self.n = len(limits)
        self.path = self.session / "joint_events.jsonl"
        self.sum_path = self.session / "joint_summary.json"
        self.open: dict[tuple[int, str], dict] = {}
        self.stats = defaultdict(lambda: {"count": 0, "total_s": 0.0, "longest_s": 0.0, "worst": None,
                                          "first_t": None, "hits": 0, "_bad": -math.inf})
        self.k = 0
        self.t_drive = 0.0          # sim time with the robot alive (for the % column)
        self.t_start = None
        self.closed = False
        self._last_sum = time.time()
        self.session.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------------- per policy step
    def check(self, cmd, base_v, concurrent: list[str]):
        if self.closed:
            return
        sim, d = self.sim, self.sim.data
        t = float(d.time)
        dt = sim.decimation * sim.model.opt.timestep
        if self.t_start is None:
            self.t_start = t
        self.t_drive += dt
        q = np.asarray(d.qpos[sim.qpos_idx], float)
        dq = np.asarray(d.qvel[sim.dof_idx], float)
        tau = np.asarray(sim.tau_app, float)
        tdes = np.asarray(getattr(sim, "tau_des", tau), float)
        wc = np.asarray(getattr(sim, "dq_clip", dq), float)     # speed at the substep the torque was clipped
        tlo, thi = (sim.win_lo, sim.win_hi) if hasattr(sim, "win_lo") else sim.c.actuator.limits(dq)
        ctx = {"cmd": [round(float(x), 3) for x in cmd], "v_body": [round(float(x), 3) for x in base_v[:2]],
               "events_open": concurrent}
        for i, J in enumerate(self.L):
            eff = float(J["effort"])
            vnl, vc, vr = J.get("v_nl"), J.get("v_corner"), J.get("v_rated")
            w = float(dq[i])
            # torque saturation: the request was clipped
            short = float(tdes[i] - tau[i])
            sat = math.isfinite(short) and abs(short) > SAT_FRAC * eff
            self._upd(i, "torque_saturated", sat, t, dt, ctx,
                      {"tau_wanted": round(float(tdes[i]), 2), "tau_applied": round(float(tau[i]), 2),
                       "window": [round(float(tlo[i]), 2), round(float(thi[i]), 2)], "omega": round(float(wc[i]), 2),
                       "side": "drive" if tdes[i] * wc[i] >= 0 else "brake"},
                      worst=abs(short), worst_name="shortfall_Nm")
            if vnl:
                self._upd(i, "drive_lost", abs(w) >= vnl, t, dt, ctx, {"omega": round(w, 2), "no_load": round(vnl, 2)},
                          worst=abs(w) / vnl, worst_name="omega_over_no_load")
            if vc:
                self._upd(i, "past_corner", abs(w) >= vc, t, dt, ctx, {"omega": round(w, 2), "corner": round(vc, 2)},
                          worst=abs(w) / vc, worst_name="omega_over_corner")
            if J.get("q_phys"):
                lo, hi = J["q_phys"]
                m_lo, m_hi = q[i] - lo, hi - q[i]
                margin = min(m_lo, m_hi)
                self._upd(i, "near_hard_stop", margin < STOP_MARGIN, t, dt, ctx,
                          {"q": round(float(q[i]), 4), "stop": "low" if m_lo < m_hi else "high",
                           "range": [round(lo, 4), round(hi, 4)]},
                          worst=-margin, worst_name="closest_margin_rad")
            if J.get("q_soft"):
                slo, shi = J["q_soft"]
                ex = max(slo - q[i], q[i] - shi)
                self._upd(i, "outside_soft_limit", ex > 0, t, dt, ctx,
                          {"q": round(float(q[i]), 4), "soft": [round(slo, 4), round(shi, 4)]},
                          worst=ex, worst_name="excess_rad")
            if vr:
                self._upd(i, "wheel_over_max", abs(w) > vr, t, dt, ctx, {"omega": round(w, 2), "max": vr},
                          worst=abs(w), worst_name="omega_max")
        if time.time() - self._last_sum > 5.0:
            self.write_summary()

    def _upd(self, i, kind, on, t, dt, ctx, detail, worst, worst_name):
        key = (i, kind)
        ep = self.open.get(key)
        if on:
            if ep is None:
                self.k += 1
                ep = self.open[key] = {"id": self.k, "joint": self.L[i]["name"], "type": self.L[i]["type"],
                                       "kind": kind, "t_start": round(t, 3), "t_last": t, "hits": 0,
                                       "worst_name": worst_name, "worst": -math.inf, "at_start": {**ctx, **detail},
                                       "at_worst": None}
            ep["t_last"] = t
            ep["hits"] += 1
            if worst > ep["worst"]:
                ep["worst"] = worst
                ep["at_worst"] = {"t": round(t, 3), **ctx, **detail}
        elif ep is not None and t - ep["t_last"] > GAP_S:
            self._close(key, ep)

    def _close(self, key, ep):
        self.open.pop(key, None)
        rec = {k: v for k, v in ep.items() if k != "t_last"}
        rec["t_end"] = round(ep["t_last"], 3)
        dt = self.sim.decimation * self.sim.model.opt.timestep
        rec["duration_s"] = round(ep["t_last"] - ep["t_start"] + dt, 3)
        rec["badness"] = round(float(ep["worst"]), 4)       # larger = worse, for sorting
        rec["worst"] = -rec["badness"] if ep["worst_name"] == "closest_margin_rad" else rec["badness"]
        rec.update({"world": self.meta.get("world"), "payload": self.meta.get("payload"),
                    "policy": self.meta.get("policy"), "motor": self.meta.get("motor")})
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
        s = self.stats[(rec["joint"], rec["kind"])]
        s["count"] += 1
        s["total_s"] += rec["duration_s"]
        s["longest_s"] = max(s["longest_s"], rec["duration_s"])
        s["hits"] += rec["hits"]
        if s["worst"] is None or rec["badness"] > s["_bad"]:
            s["_bad"] = rec["badness"]
            s["worst"] = rec["worst"]
            s["worst_name"] = rec["worst_name"]
        if s["first_t"] is None:
            s["first_t"] = rec["t_start"]

    # --------------------------------------------------------------- output
    def write_summary(self):
        self._last_sum = time.time()
        rows = []
        for (joint, kind), s in sorted(self.stats.items(), key=lambda kv: -kv[1]["total_s"]):
            rows.append({"joint": joint, "kind": kind, **{k: (round(v, 3) if isinstance(v, float) else v)
                                                          for k, v in s.items() if k != "_bad"},
                         "pct_of_time": round(100 * s["total_s"] / max(self.t_drive, 1e-9), 2)})
        out = {"world": self.meta.get("world"), "payload": self.meta.get("payload"), "policy": self.meta.get("policy"),
               "motor": self.meta.get("motor"),
               "sim_time_s": round(self.t_drive, 2), "episodes_logged": sum(r["count"] for r in rows),
               "still_open": [f"{self.L[i]['name']}:{k}" for (i, k) in self.open],
               "thresholds": {"gap_s": GAP_S, "saturation_frac_of_peak": SAT_FRAC, "hard_stop_margin_rad": STOP_MARGIN},
               "by_joint_and_kind": rows}
        tmp = self.sum_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, indent=1))
        tmp.replace(self.sum_path)

    def close(self):
        if self.closed:
            return
        for key, ep in list(self.open.items()):
            self._close(key, ep)
        self.write_summary()
        self.closed = True
        top = sorted(self.stats.items(), key=lambda kv: -kv[1]["total_s"])[:5]
        if top:
            print(f"[joints] {self.session.name}: " + "; ".join(
                f"{j} {k} {100 * s['total_s'] / max(self.t_drive, 1e-9):.0f}% of {self.t_drive:.0f}s"
                for (j, k), s in top))


# ============================================================================ report CLI
def load(paths):
    recs = []
    for p in paths:
        p = Path(p).expanduser()
        files = [p] if p.is_file() else sorted(p.rglob("joint_events.jsonl"))
        for f in files:
            for line in f.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    r["_session"] = f.parent.name
                    recs.append(r)
    return recs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="session folder(s), a logs folder, or joint_events.jsonl files")
    ap.add_argument("--joint", default="", help="filter: substring of the joint name, e.g. calf, RR, FL_thigh")
    ap.add_argument("--kind", default="", help=f"filter: one of {', '.join(KINDS)}")
    ap.add_argument("--top", type=int, default=15, help="how many longest episodes to list")
    a = ap.parse_args()
    recs = [r for r in load(a.paths) if a.joint.lower() in r["joint"].lower() and a.kind in r["kind"]]
    if not recs:
        print("no joint-limit episodes found (check the path / filters)")
        return
    agg = defaultdict(lambda: [0, 0.0, 0.0, -math.inf, None])
    for r in recs:
        g = agg[(r["joint"], r["kind"])]
        g[0] += 1
        g[1] += r["duration_s"]
        g[2] = max(g[2], r["duration_s"])
        if r.get("badness", r["worst"]) > g[3]:
            g[3], g[4] = r.get("badness", r["worst"]), r["worst"]
    print(f"{len(recs)} episodes from {len({r['_session'] for r in recs})} session(s)\n")
    print(f"{'joint':10s} {'kind':20s} {'count':>6s} {'total s':>8s} {'longest s':>9s} {'worst':>9s}")
    for (j, k), (n, tot, lng, _, w) in sorted(agg.items(), key=lambda kv: -kv[1][1]):
        print(f"{j:10s} {k:20s} {n:6d} {tot:8.2f} {lng:9.2f} {w:9.3f}")
    print(f"\nlongest {a.top} episodes:")
    for r in sorted(recs, key=lambda r: -r["duration_s"])[:a.top]:
        s = r["at_start"]
        print(f"  {r['_session']}  t {r['t_start']:7.2f}-{r['t_end']:7.2f}s  {r['joint']:9s} {r['kind']:18s} "
              f"{r['duration_s']:5.2f}s  worst {r['worst_name']}={r['worst']:.3f}  cmd {s['cmd']}  v {s['v_body']}"
              + (f"  with {s['events_open']}" if s.get("events_open") else ""))


if __name__ == "__main__":
    main()
