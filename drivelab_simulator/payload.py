"""Payload models for DriveLab: rigid, loose, sloshing water, spring-mounted, shifting sandbag.

Every payload is mounted on the robot's `base` as CHILD bodies (the organisers' convention in
scripts/_scene_load.py), so it rides with the trunk, never collides (contype 0), and does not
disturb the policy's joint indexing (DriveLab, like the organisers' driver, indexes by name).
Moving parts get their own joints AFTER the 16 robot joints.

Position: the payload's COM sits at the organisers' nominal mount (0, 0, +0.10 m above the base
origin, the top of the training payload band) plus your offset:
    x  -5 .. +5 cm   (fore/aft)
    y  -7 .. +7 cm   (left/right, + = left)
    z   0 .. +14 cm  (up)
so absolute COM height above the base origin = 0.10 + z.  Training only saw COM up to 0.10 m.

Types
  rigid       bolted crate (20 x 16 x 10 cm): fixed mass, fixed COM.
  loose_box   unsecured box on a tray: slides fore/aft and sideways on Coulomb friction
              (mu 0.35) and slams into tray stops 4 cm away (stiff joint limits).
  water       half-filled jerry can(s) with sloshing water, equivalent-mechanical model of the
              first sloshing mode of a rectangular tank (Abramson, NASA SP-106; Ibrahim 2005):
                  w1^2 = (pi g / L) tanh(pi h / L)
                  m1   = m_water * 8 L / (pi^3 h) * tanh(pi h / L)       (sloshing part)
              L = tank length along the axis, h = water depth. m1 rides on two spring-damper
              slides (x and y, own frequency each, damping ratio 3 %), the rest of the water and
              the cans are rigid. Wave run-up is capped at 25 % of the tank length: hitting the
              cap is a slam (stiff limit) = the jerks you feel. Irregular sloshing (free-surface
              break-up) is added as a random force on the sloshing mass (Ornstein-Uhlenbeck,
              tau 0.15 s, size set by `chaos`, larger while the water is moving).
  spring      load on a flexible strap/mast: two spring hinges at the mount, mass 12 cm above,
              natural frequency 3 Hz, damping ratio 10 %, +-15 deg.
  sandbag     shifting granular load: slides with heavy damping and high friction, nudged by a
              slow random force (tau 1.5 s), so its COM creeps and settles unpredictably.
"""

from __future__ import annotations

import math

import numpy as np

G = 9.81
RHO = 1000.0
NOMINAL = np.array([0.0, 0.0, 0.10])        # organisers' payload mount, base frame [m]
TYPES = {
    "none": "no payload",
    "rigid": "rigid crate (bolted)",
    "loose_box": "loose box on a tray (slides against end stops)",
    "water": "water cans, partly filled (sloshing)",
    "spring": "spring-mounted load (sways)",
    "sandbag": "shifting sandbag (COM creeps)",
}
DEFAULT = {"type": "none", "mass": 8.0, "x": 0.0, "y": 0.0, "z": 0.0, "fill": 0.5, "cans": 1, "chaos": 0.3}
CAN_SHELL = 0.6                              # kg per 10 L jerry can
CAN_SHAPE = np.array([0.28, 0.16, 0.30])     # inner L_x, L_y, H of one can at scale 1 [m]


def clean(cfg: dict | None) -> dict:
    c = dict(DEFAULT)
    c.update({k: v for k, v in (cfg or {}).items() if k in DEFAULT})
    c["type"] = c["type"] if c["type"] in TYPES else "none"
    c["mass"] = float(np.clip(float(c["mass"]), 0.0, 30.0))
    c["x"] = float(np.clip(float(c["x"]), -0.05, 0.05))
    c["y"] = float(np.clip(float(c["y"]), -0.07, 0.07))
    c["z"] = float(np.clip(float(c["z"]), 0.0, 0.14))
    c["fill"] = float(np.clip(float(c["fill"]), 0.1, 0.9))
    c["cans"] = int(np.clip(int(c["cans"]), 1, 3))
    c["chaos"] = float(np.clip(float(c["chaos"]), 0.0, 1.0))
    if c["mass"] <= 0:
        c["type"] = "none"
    return c


def water_params(c: dict) -> dict:
    """Tank size and first-mode slosh parameters for the requested total mass."""
    n, f = c["cans"], c["fill"]
    m_water = max(0.2, c["mass"] - n * CAN_SHELL) / n            # water per can
    s = (m_water / (RHO * np.prod(CAN_SHAPE) * f)) ** (1 / 3)      # scale the can to hold it
    Lx, Ly, H = CAN_SHAPE * s
    h = f * H

    def mode(L):
        th = math.tanh(math.pi * h / L)
        w = math.sqrt(math.pi * G / L * th)
        frac = min(0.95, 8 * L / (math.pi ** 3 * h) * th)
        return w, frac

    wx, fx = mode(Lx)
    wy, fy = mode(Ly)
    m1 = n * m_water * 0.5 * (fx + fy)                             # one sloshing mass for both axes
    return {"Lx": Lx, "Ly": Ly, "H": H, "h": h, "m_water": n * m_water, "m1": m1,
            "m_rigid": c["mass"] - m1, "wx": wx, "wy": wy, "fx_hz": wx / (2 * math.pi), "fy_hz": wy / (2 * math.pi),
            "zeta": 0.03, "amp_x": 0.25 * Lx, "amp_y": 0.25 * Ly}


def _joint(body, name, kind, axis, rng, **kw):
    import mujoco

    j = body.add_joint(name=name, type=kind, axis=list(axis))
    j.range = list(rng)
    try:
        j.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    except Exception:  # noqa: BLE001
        j.limited = 1
    for k, v in kw.items():
        if k == "solreflimit":
            for attr in ("solref_limit", "solreflimit"):
                if hasattr(j, attr):
                    setattr(j, attr, list(v))
                    break
        else:
            setattr(j, k, v)
    return j


def add_to_spec(spec, cfg: dict) -> dict:
    """Mount the payload described by cfg on body 'base' of an MjSpec. Returns a description."""
    import mujoco

    c = clean(cfg)
    if c["type"] == "none":
        return {"type": "none"}
    base = spec.body("base")
    if base is None:
        raise RuntimeError("no body named 'base' to mount a payload on")
    p = NOMINAL + np.array([c["x"], c["y"], c["z"]])
    box = mujoco.mjtGeom.mjGEOM_BOX
    sph = mujoco.mjtGeom.mjGEOM_SPHERE
    m, t = c["mass"], c["type"]
    desc = {"type": t, "mass": m, "com_offset": [c["x"], c["y"], c["z"]], "com_base": [float(v) for v in p]}

    def geom(body, name, gtype, size, mass, rgba, pos=(0, 0, 0)):
        g = body.add_geom(name=name, type=gtype, size=list(size) + [0] * (3 - len(size)), pos=list(pos),
                          contype=0, conaffinity=0, rgba=list(rgba))
        g.mass = float(mass)
        return g

    if t == "rigid":
        b = base.add_body(name="dl_payload", pos=list(p))
        geom(b, "dl_payload_box", box, (0.10, 0.08, 0.05), m, (0.9, 0.45, 0.1, 1))
    elif t == "loose_box":
        tray = base.add_body(name="dl_payload", pos=list(p))
        geom(tray, "dl_tray", box, (0.15, 0.12, 0.004), 0.05, (0.35, 0.35, 0.38, 1), pos=(0, 0, -0.054))
        cargo = tray.add_body(name="dl_cargo")
        mu = 0.35
        for ax, name in (((1, 0, 0), "dl_cargo_x"), ((0, 1, 0), "dl_cargo_y")):
            _joint(cargo, name, mujoco.mjtJoint.mjJNT_SLIDE, ax, (-0.04, 0.04), frictionloss=mu * m * G,
                   damping=2.0, armature=0.0, solreflimit=(0.004, 0.6))
        geom(cargo, "dl_cargo_box", box, (0.10, 0.08, 0.05), m - 0.05, (0.72, 0.57, 0.38, 1))
        desc.update(mu=mu, travel_m=0.04)
    elif t == "water":
        w = water_params(c)
        n = c["cans"]
        frame = base.add_body(name="dl_payload", pos=list(p))
        width = w["Ly"] * n + 0.01 * (n - 1)
        for k in range(n):                                            # can shells + rigid water
            yk = -width / 2 + w["Ly"] / 2 + k * (w["Ly"] + 0.01)
            geom(frame, f"dl_can_{k}", box, (w["Lx"] / 2 + 0.004, w["Ly"] / 2 + 0.004, w["H"] / 2),
                 w["m_rigid"] / n, (0.85, 0.15, 0.12, 0.55), pos=(0, yk, 0))
        slosh = frame.add_body(name="dl_slosh", pos=[0, 0, 0])   # at the payload COM, so the set offset holds
        for ax, name, om, amp in (((1, 0, 0), "dl_slosh_x", w["wx"], w["amp_x"]),
                                  ((0, 1, 0), "dl_slosh_y", w["wy"], w["amp_y"])):
            _joint(slosh, name, mujoco.mjtJoint.mjJNT_SLIDE, ax, (-amp, amp), stiffness=w["m1"] * om ** 2,
                   damping=2 * w["zeta"] * w["m1"] * om, armature=0.0, solreflimit=(0.003, 0.4))
        geom(slosh, "dl_water", sph, (min(w["Lx"], w["Ly"]) * 0.3,), w["m1"], (0.2, 0.5, 0.95, 0.7))
        desc.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in w.items()})
    elif t == "spring":
        L, f, zeta = 0.12, 3.0, 0.10
        om = 2 * math.pi * f
        k = m * L * L * om * om + m * G * L                          # stable upright spring mount
        mount = base.add_body(name="dl_payload", pos=list(p - np.array([0, 0, L])))
        mast = mount.add_body(name="dl_mast")
        for ax, name in (((1, 0, 0), "dl_sway_roll"), ((0, 1, 0), "dl_sway_pitch")):
            _joint(mast, name, mujoco.mjtJoint.mjJNT_HINGE, ax, (-0.26, 0.26), stiffness=k,
                   damping=2 * zeta * math.sqrt(k * m * L * L), armature=0.0, solreflimit=(0.004, 0.6))
        geom(mast, "dl_mast_rod", mujoco.mjtGeom.mjGEOM_CAPSULE, (0.008, L / 2), 0.05, (0.6, 0.6, 0.6, 1),
             pos=(0, 0, L / 2))
        geom(mast, "dl_mast_load", box, (0.09, 0.07, 0.05), m - 0.05, (0.3, 0.75, 0.4, 1), pos=(0, 0, L))
        desc.update(freq_hz=f, zeta=zeta, arm_m=L)
    elif t == "sandbag":
        bag = base.add_body(name="dl_payload", pos=list(p))
        sand = bag.add_body(name="dl_sand")
        for ax, name in (((1, 0, 0), "dl_sand_x"), ((0, 1, 0), "dl_sand_y")):
            _joint(sand, name, mujoco.mjtJoint.mjJNT_SLIDE, ax, (-0.05, 0.05), frictionloss=0.6 * m * G,
                   damping=25.0 * m, armature=0.0, solreflimit=(0.02, 1.0))
        geom(sand, "dl_sandbag", mujoco.mjtGeom.mjGEOM_ELLIPSOID, (0.16, 0.11, 0.06), m, (0.62, 0.55, 0.38, 1))
    return desc


class PayloadRuntime:
    """Random forcing (water / sandbag) each substep, and telemetry of the moving parts."""

    NOISE = {"water": (0.15, 0.15), "sandbag": (1.5, 0.5)}    # tau [s], force scale [x m g]

    def __init__(self, sim, cfg: dict, desc: dict, seed: int = 0):
        import mujoco

        self.sim, self.cfg, self.desc = sim, clean(cfg), desc
        m = sim.model
        self.rng = np.random.default_rng(seed)
        self.joints = []
        for j in range(m.njnt):
            nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) or ""
            if nm.startswith("dl_"):
                self.joints.append((nm, int(m.jnt_dofadr[j]), int(m.jnt_qposadr[j]), tuple(m.jnt_range[j])))
        bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "dl_payload")
        self.body = bid if bid >= 0 else None
        self.ou = np.zeros(len(self.joints))
        self.slams = 0
        self._at_limit = np.zeros(len(self.joints), bool)
        self.peak_acc = 0.0
        self._v_prev = None

    def apply(self):
        """Per substep: Ornstein-Uhlenbeck force on the sloshing / shifting dofs."""
        t = self.cfg["type"]
        d = self.sim.data
        if t in self.NOISE and self.joints and self.cfg["chaos"] > 0:
            tau, scale = self.NOISE[t]
            dt = self.sim.model.opt.timestep
            self.ou += -self.ou * dt / tau + math.sqrt(2 * dt / tau) * self.rng.normal(size=self.ou.shape)
            m_move = self.desc.get("m1", self.cfg["mass"]) if t == "water" else self.cfg["mass"]
            for k, (_, dof, qadr, _) in enumerate(self.joints):
                activity = 0.3 + 0.7 * min(1.0, abs(float(d.qvel[dof])) / 0.3) if t == "water" else 1.0
                d.qfrc_applied[dof] = self.cfg["chaos"] * scale * m_move * G * activity * self.ou[k]
        # count slams: a moving part arriving at a stop
        for k, (_, dof, qadr, rng) in enumerate(self.joints):
            q = float(d.qpos[qadr])
            hit = q <= rng[0] + 1e-3 or q >= rng[1] - 1e-3
            if hit and not self._at_limit[k] and abs(float(d.qvel[dof])) > 0.05:
                self.slams += 1
            self._at_limit[k] = hit

    def state(self) -> dict:
        d = self.sim.data
        out = {"type": self.cfg["type"], "label": TYPES[self.cfg["type"]], "mass": self.cfg["mass"],
               "offset_cm": [round(100 * self.cfg[k], 1) for k in ("x", "y", "z")], "slams": self.slams,
               "moving": {}}
        for nm, dof, qadr, _ in self.joints:
            unit = 1.0 if nm.startswith("dl_sway") else 1000.0       # deg for hinges below, mm for slides
            v = float(d.qpos[qadr])
            out["moving"][nm[3:]] = round(math.degrees(v), 2) if nm.startswith("dl_sway") else round(unit * v, 1)
        if self.body is not None:                                     # live payload COM in the base frame
            sb = self.sim.base_id
            R = d.xmat[sb].reshape(3, 3)
            com = R.T @ (d.subtree_com[self.body] - d.xpos[sb])
            out["com_cm"] = [round(100 * float(x), 1) for x in com]
        if self.cfg["type"] == "water":
            out["slosh_hz"] = [round(self.desc.get("fx_hz", 0), 2), round(self.desc.get("fy_hz", 0), 2)]
            out["slosh_kg"] = round(self.desc.get("m1", 0), 2)
        return out
