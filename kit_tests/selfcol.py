"""Stand-in for DriveLab's older ``selfcol.SelfCollisionMonitor``.

drivelab.zip (13 Nov) no longer ships selfcol.py; its self-collision logic moved into
events.SelfCollisionDetector, which needs the live browser EventLog. scripts/drivelab_grass_dash.py
still imports the old class, so this file provides the same interface with the same rule as
events.SelfCollisionDetector: any contact between two robot geoms counts (MuJoCo already filters
neighbouring links), checked after every physics substep; an event ends after 0.1 s without contact.
Each event also records the peak contact force, so tiny touches can be told apart from real hits.
"""
import json
from pathlib import Path

import mujoco
import numpy as np

CLEAR_S = 0.1


class SelfCollisionMonitor:
    def __init__(self, sim, out_dir, meta):
        self.sim, self.out, self.meta = sim, Path(out_dir), dict(meta)
        self.events, self.cmd, self.pose, self.cur = [], None, None, None
        m = sim.model
        self.names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or f"geom{g}" for g in range(m.ngeom)]
        self.rg = np.asarray(sim.robot_geom, bool)
        self.f6 = np.zeros(6)

    def check(self):
        d = self.sim.data
        n = d.ncon
        idx = np.nonzero(self.rg[d.contact.geom1[:n]] & self.rg[d.contact.geom2[:n]])[0] if n else ()
        t = float(d.time)
        if len(idx):
            if self.cur is None:
                self.cur = {"t_onset_s": round(t, 4), "pairs": {},
                            "cmd": None if self.cmd is None else [float(x) for x in self.cmd],
                            "base_pos": [round(float(x), 3) for x in d.xpos[self.sim.base_id]]}
                self.events.append(self.cur)
            for ci in idx:
                c = d.contact[ci]
                key = " | ".join(sorted((self.names[c.geom1], self.names[c.geom2])))
                mujoco.mj_contactForce(self.sim.model, d, int(ci), self.f6)
                p = self.cur["pairs"].setdefault(key, {"first_t": round(t, 4), "substeps": 0,
                                                       "max_pen_mm": 0.0, "max_force_N": 0.0})
                p["substeps"] += 1
                p["max_pen_mm"] = round(max(p["max_pen_mm"], max(0.0, -float(c.dist)) * 1000.0), 2)
                p["max_force_N"] = round(max(p["max_force_N"], abs(float(self.f6[0]))), 1)
            self.cur["last_t"] = t
        elif self.cur is not None and t - self.cur["last_t"] > CLEAR_S:
            self.cur["t_end_s"] = round(self.cur.pop("last_t"), 4)
            self.cur = None

    def finish(self):
        if self.cur is not None and "last_t" in self.cur:
            self.cur["t_end_s"] = round(self.cur.pop("last_t"), 4)
            self.cur = None
        if self.events:
            self.out.mkdir(parents=True, exist_ok=True)
            (self.out / "events.json").write_text(json.dumps({"meta": self.meta, "events": self.events}, indent=1))
