"""Deformable media: soft sand / gravel / mud / snow (terramechanics) and water (buoyancy + drag).

Ported unchanged in its physics from DriveLab (PR #19, drivelab/media.py). Changes for the
sim-to-sim driver and backtester:
  * ``wrench()`` returns the (nbody, 6) force array instead of writing xfrc_applied, so the
    driver can add pushes on top of it (DriveLab's apply() is kept for compatibility);
  * ``soil_scale`` multiplies every soil's pressure-sinkage moduli (kc, kphi) and cohesion c:
    below 1 = softer, deeper-sinking soil; above 1 = firmer;
  * per-run telemetry (max sinkage, mean compaction resistance, ploughing body parts).
Forces are computed from the state at the start of each physics step (as in DriveLab), so at a
5 ms step they lag by one step; prefer the organisers' 0.5 ms solver for soft-ground runs.

Original DriveLab description:

MuJoCo has no granular or fluid simulation, so these two media are added as explicit forces
(MjData.xfrc_applied) computed before EVERY physics substep (0.5 ms). A world opts in with a
<custom><text name="drivelab_media" data="{json}"/></custom> block (written by
make_media_worlds.py); worlds without it are untouched.

SAND (classical Bekker-Wong terramechanics, per wheel, rigid wheel on deformable soil)
    The sand surface is a heightfield with NO MuJoCo contact (visual only); a firm "bedrock"
    plane sits well below it as a backstop. For each wheel:
      sinkage      z  = surface height under the wheel - lowest point of the wheel
      normal load  W(z) = (3-n)/3 * (kc + b*kphi) * sqrt(D) * z^((2n+1)/2)      (Bekker / Wong)
                   + damping on compression
      motion resistance (soil compaction)   Rc = (kc + b*kphi) * z^(n+1) / (n+1),  against the
                   wheel's rolling direction of travel
      traction / side grip (Mohr-Coulomb, regularised Janosi slip curve)
                   Fmax = c*A + W*tan(phi),  A = b * sqrt(2 r z) contact patch
                   F    = -Fmax * tanh(|slip| / v0) * slip/|slip|,   slip = velocity of the
                   contact point (wheel spin included) in the surface plane
    Non-wheel parts (calf, thigh, trunk...) that sink into the sand get the same pressure and a
    plough drag; these count as illegal (non-wheel) ground contact in the telemetry.
    Soil values: Wong, Theory of Ground Vehicles (dry sand, LLL) and a sandy-loam set for wet
    packed sand; "soft" = dry sand with kphi scaled down. b = wheel width, D = wheel diameter.

WATER (puddles; the puddle floor is a normal MuJoCo heightfield with real contact)
    For every robot collision geom below the water level (sphere approximation of the geom):
      buoyancy   rho * g * V_submerged, up
      drag       -0.5 * rho * Cd * A * |v| v  (v of the geom centre, A ~ V^(2/3))
      wheel spin drag  -k * |w| w  about the wheel axis (churning), scaled by immersion

Everything is vectorised numpy; cost is ~0.1 ms per substep when the robot is in a medium and
~nothing elsewhere.
"""

from __future__ import annotations

import json
import math

import numpy as np

G = 9.81
SOILS = {   # n, kc [N/m^(n+1)], kphi [N/m^(n+2)], c [Pa], phi [deg]
    "dry_sand":  dict(n=1.10, kc=990.0, kphi=1528.43e3, c=1040.0, phi=28.0),
    "soft_sand": dict(n=1.10, kc=990.0, kphi=0.45 * 1528.43e3, c=600.0, phi=26.0),
    "wet_sand":  dict(n=0.70, kc=5270.0, kphi=1515.04e3, c=1720.0, phi=29.0),
    # loose road gravel over a hard base: no cohesion, high friction angle, ~1.4 cm sinkage
    "gravel_loose":  dict(n=0.80, kc=3000.0, kphi=0.8e6, c=0.0, phi=33.0),
    "gravel_packed": dict(n=0.80, kc=3000.0, kphi=6.0e6, c=0.0, phi=35.0),
    # saturated clayey mud: deep sinkage, low friction angle, sticky (visc: suction/viscous drag,
    # N s/m per metre of sinkage, opposing wheel/part motion)
    "mud":        dict(n=0.80, kc=2000.0, kphi=150e3, c=3000.0, phi=12.0, visc=300.0),
    "mud_firm":   dict(n=0.70, kc=4000.0, kphi=900e3, c=6000.0, phi=18.0, visc=120.0),
    # snow (Wong, US snow) and wheel-packed snow in old tracks
    "snow_fresh":  dict(n=1.60, kc=4370.0, kphi=196.72e3, c=1030.0, phi=19.7),
    "snow_packed": dict(n=1.20, kc=4370.0, kphi=2.0e6, c=3000.0, phi=22.0),
}
TRACTION_V0 = 0.25      # m/s slip at which ~76% of the shear strength is mobilised (regularisation)
RC_V0 = 0.05            # m/s smoothing of the resistance direction
NORMAL_DAMP = 250.0     # N s/m per wheel, on compression only
BODY_V0 = 0.20          # m/s plough-drag regularisation for non-wheel parts
WATER_CD = 1.1          # bluff-body drag coefficient (projected-area based)
WHEEL_CHURN = 2e-4      # N m s^2 (k in -k|w|w at full immersion)


def _read_text(model, name):
    import mujoco

    tid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_TEXT, name)
    if tid < 0:
        return None
    try:
        return model.text(tid).data
    except Exception:  # noqa: BLE001  (older bindings)
        adr, size = int(model.text_adr[tid]), int(model.text_size[tid])
        raw = model.text_data[adr:adr + size]
        return bytes(raw).split(b"\0", 1)[0].decode() if not isinstance(raw, str) else raw


class HField:
    """Bilinear height lookup on a MuJoCo heightfield geom (axis-aligned)."""

    def __init__(self, model, geom_id):
        hid = int(model.geom_dataid[geom_id])
        self.nr, self.nc = int(model.hfield_nrow[hid]), int(model.hfield_ncol[hid])
        adr = int(model.hfield_adr[hid])
        self.z = np.asarray(model.hfield_data[adr:adr + self.nr * self.nc], float).reshape(self.nr, self.nc)
        self.sx, self.sy, self.top = (float(v) for v in model.hfield_size[hid][:3])
        self.pos = np.asarray(model.geom_pos[geom_id], float)
        self.x0, self.x1 = self.pos[0] - self.sx, self.pos[0] + self.sx
        self.y0, self.y1 = self.pos[1] - self.sy, self.pos[1] + self.sy

    def inside(self, x, y):
        return (x >= self.x0) & (x <= self.x1) & (y >= self.y0) & (y <= self.y1)

    def height(self, x, y):
        u = np.clip((x - self.x0) / (2 * self.sx) * (self.nc - 1), 0, self.nc - 1.000001)
        v = np.clip((y - self.y0) / (2 * self.sy) * (self.nr - 1), 0, self.nr - 1.000001)
        c, r = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - c, v - r
        z = (self.z[r, c] * (1 - fu) * (1 - fv) + self.z[r, c + 1] * fu * (1 - fv)
             + self.z[r + 1, c] * (1 - fu) * fv + self.z[r + 1, c + 1] * fu * fv)
        return self.pos[2] + z * self.top

    def normal(self, x, y, h=0.025):
        dx = (self.height(x + h, y) - self.height(x - h, y)) / (2 * h)
        dy = (self.height(x, y + h) - self.height(x, y - h)) / (2 * h)
        n = np.stack([-dx, -dy, np.ones_like(dx)], axis=-1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)


def geom_volume(t, s):
    if t == 2:
        return 4 / 3 * math.pi * s[0] ** 3
    if t == 3:
        return math.pi * s[0] ** 2 * (2 * s[1]) + 4 / 3 * math.pi * s[0] ** 3
    if t == 4:
        return 4 / 3 * math.pi * s[0] * s[1] * s[2]
    if t == 5:
        return math.pi * s[0] ** 2 * 2 * s[1]
    if t == 6:
        return 8 * s[0] * s[1] * s[2]
    return 0.0


class Media:
    """Built per world; apply() before each mj_step, state() for telemetry."""

    @staticmethod
    def from_model(sim, soil_scale: float = 1.0):
        txt = _read_text(sim.model, "drivelab_media")
        return Media(sim, json.loads(txt), soil_scale=soil_scale) if txt else None

    def __init__(self, sim, spec: dict, soil_scale: float = 1.0):
        import mujoco

        m = sim.model
        self.sim, self.m = sim, m
        self.name = spec.get("name", "media")
        nm = lambda g: mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or ""  # noqa: E731
        gid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)       # noqa: E731
        # sand patches: (HField, soil params, label)
        self.sand = []
        for z in spec.get("sand", []):
            g = gid(z["geom"])
            if g < 0:
                raise RuntimeError(f"media: sand geom {z['geom']!r} not in the model")
            soil = dict(SOILS[z.get("soil", "dry_sand")], **z.get("override", {}))
            for key in ("kc", "kphi", "c"):
                soil[key] = soil[key] * float(soil_scale)
            self.sand.append((HField(m, g), soil, z.get("label", z.get("soil", "sand"))))
        self.water = []
        for w in spec.get("water", []):
            z = dict(level=float(w["level"]), rect=[float(v) for v in w["rect"]],
                     rho=float(w.get("rho", 1000.0)), label=w.get("label", "water"), flow=None, bed=None)
            fl = w.get("flow")
            if fl:
                g = gid(fl["bed_geom"])
                if g < 0:
                    raise RuntimeError(f"media: river bed geom {fl['bed_geom']!r} not in the model")
                dvec = np.array(fl.get("dir", [0.0, -1.0, 0.0]), float)
                z["flow"] = dict(dir=np.r_[dvec[:2], 0.0] / np.linalg.norm(dvec[:2]), U=float(fl["U"]),
                                 h_ref=float(fl.get("h_ref", 0.2)), n=float(fl.get("power", 7.0)),
                                 unsteady=[tuple(map(float, u)) for u in fl.get("unsteady", [])])
                z["bed"] = HField(m, g)
            self.water.append(z)
        # robot geometry
        wheel_names = list(sim.smod.FOOT_GEOM_NAMES)
        self.wheel_g = np.array([gid(n) for n in wheel_names])
        self.wheel_b = m.geom_bodyid[self.wheel_g]
        self.wheel_r = m.geom_size[self.wheel_g, 0].astype(float)
        self.wheel_w = 2 * m.geom_size[self.wheel_g, 1].astype(float)
        robot = sim.robot_geom & (m.geom_contype > 0)          # collision geoms of the robot
        self.coll_g = np.where(robot)[0]
        self.body_g = np.array([g for g in self.coll_g if g not in set(self.wheel_g)], int)
        self.coll_b = m.geom_bodyid[self.coll_g]
        self.body_b = m.geom_bodyid[self.body_g]
        self.rbound = m.geom_rbound.astype(float)
        self.vol = np.array([geom_volume(int(m.geom_type[g]), m.geom_size[g]) for g in range(m.ngeom)])
        self.gtype = np.asarray(m.geom_type, int)
        self.gsize = np.asarray(m.geom_size, float)
        self.flow_now = 0.0
        self.current = 0.0
        self.root = int(m.body_rootid[sim.base_id])
        self.touched = np.zeros(m.nbody, bool)
        self.rows = np.unique(np.concatenate([self.coll_b, self.wheel_b]))
        # telemetry
        self.sink = np.zeros(4)
        self.wdepth = np.zeros(4)
        self.under = ""
        self.illegal = 0
        self.buoy = 0.0
        self.drag = 0.0
        self.rc = np.zeros(4)
        self.trac = np.zeros(4)
        self.load = np.zeros(4)
        self.trunk_sub = 0.0
        self.stats = {"sink_max_m": 0.0, "rc_sum_N": 0.0, "rc_n": 0, "plough_steps": 0,
                      "steps_on_media": 0}
        bb = [hf for hf, _, _ in self.sand]
        xs = [hf.x0 for hf in bb] + [w["rect"][0] for w in self.water]
        xe = [hf.x1 for hf in bb] + [w["rect"][1] for w in self.water]
        ys = [hf.y0 for hf in bb] + [w["rect"][2] for w in self.water]
        ye = [hf.y1 for hf in bb] + [w["rect"][3] for w in self.water]
        self.bbox = (min(xs) - 1, max(xe) + 1, min(ys) - 1, max(ye) + 1)

    # ------------------------------------------------------------------ kinematics helpers
    def _vel(self, bodies, pts):
        d = self.sim.data
        cv = d.cvel[bodies]
        c = d.subtree_com[self.root]
        return cv[:, 3:] + np.cross(cv[:, :3], pts - c)

    def _add(self, f_acc, bodies, pts, F):
        """accumulate force F applied at points pts on bodies into a (nbody,6) wrench array."""
        d = self.sim.data
        tq = np.cross(pts - d.xipos[bodies], F)
        np.add.at(f_acc, bodies, np.concatenate([F, tq], axis=1))
        self.touched[bodies] = True

    # ------------------------------------------------------------------ per substep
    def wrench(self) -> np.ndarray:
        """Media wrench on every body for this step, (nbody, 6) [force; torque]."""
        d = self.sim.data
        acc = np.zeros((self.m.nbody, 6))
        p = d.xpos[self.sim.base_id]
        x0, x1, y0, y1 = self.bbox
        if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
            self.sink[:] = 0
            self.wdepth[:] = 0
            self.under, self.illegal, self.buoy, self.drag, self.trunk_sub = "", 0, 0.0, 0.0, 0.0
            self.current = self.flow_now = 0.0
            return acc
        self.under = ""
        self.illegal = 0
        if self.sand:
            self._sand(acc)
        if self.water:
            self._water(acc)
        else:
            self.wdepth[:] = 0
        self.touched[:] = False
        if self.under:
            self.stats["steps_on_media"] += 1
            self.stats["sink_max_m"] = max(self.stats["sink_max_m"], float(self.sink.max()))
            loaded = self.rc > 0
            if loaded.any():
                self.stats["rc_sum_N"] += float(self.rc[loaded].mean())
                self.stats["rc_n"] += 1
            if self.illegal:
                self.stats["plough_steps"] += 1
        return acc

    def summary(self) -> dict:
        n = self.stats["rc_n"]
        return {"media": self.name,
                "media_wheel_sinkage_max_m": self.stats["sink_max_m"],
                "media_compaction_resistance_mean_N": (self.stats["rc_sum_N"] / n) if n else None,
                "media_plough_steps": self.stats["plough_steps"],
                "media_steps": self.stats["steps_on_media"]}

    def apply(self):
        d = self.sim.data
        if self.touched.any():
            d.xfrc_applied[self.touched] = 0.0
            self.touched[:] = False
        p = d.xpos[self.sim.base_id]
        x0, x1, y0, y1 = self.bbox
        if not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1):
            self.sink[:] = 0
            self.wdepth[:] = 0
            self.under, self.illegal, self.buoy, self.drag, self.trunk_sub = "", 0, 0.0, 0.0, 0.0
            self.current = self.flow_now = 0.0
            return
        acc = np.zeros((self.m.nbody, 6))
        self.under = ""
        self.illegal = 0
        if self.sand:
            self._sand(acc)
        if self.water:
            self._water(acc)
        else:
            self.wdepth[:] = 0
        rows = np.where(np.any(acc != 0, axis=1))[0]
        d.xfrc_applied[rows] = acc[rows]
        self.touched[rows] = True

    def _sand_lookup(self, x, y):
        """-> (height or -inf, patch index or -1) for arrays of points."""
        h = np.full(x.shape, -np.inf)
        k = np.full(x.shape, -1)
        for i, (hf, _, _) in enumerate(self.sand):
            ins = hf.inside(x, y) & (k < 0)
            if ins.any():
                h[ins] = hf.height(x[ins], y[ins])
                k[ins] = i
        return h, k

    def _sand(self, acc):
        d = self.sim.data
        # ---------------- wheels
        c = d.xpos[self.wheel_b]
        h, k = self._sand_lookup(c[:, 0], c[:, 1])
        z = h - (c[:, 2] - self.wheel_r)
        self.sink[:] = np.where(k >= 0, np.maximum(z, 0.0), 0.0)
        self.rc[:] = self.trac[:] = self.load[:] = 0.0
        on = np.where((k >= 0) & (z > 0))[0]
        if on.size:
            ax = d.xmat[self.wheel_b[on]].reshape(-1, 3, 3)[:, :, 1]          # wheel spin axis (body y)
            n = np.stack([self.sand[int(k[i])][0].normal(c[i:i + 1, 0], c[i:i + 1, 1])[0] for i in on])
            fwd = np.cross(ax, n)
            fwd /= np.maximum(np.linalg.norm(fwd, axis=1, keepdims=True), 1e-9)
            r, b, zz = self.wheel_r[on], self.wheel_w[on], z[on]
            pc = c[on] - r[:, None] * n                                          # contact point
            vc = self._vel(self.wheel_b[on], pc)                                 # includes wheel spin
            v0 = self._vel(self.wheel_b[on], c[on])                              # wheel centre
            soil = [self.sand[int(k[i])][1] for i in on]
            nn = np.array([s["n"] for s in soil])
            kk = np.array([s["kc"] for s in soil]) + b * np.array([s["kphi"] for s in soil])
            W = (3 - nn) / 3 * kk * np.sqrt(2 * r) * zz ** ((2 * nn + 1) / 2)
            vn = np.einsum("ij,ij->i", vc, n)
            W = np.maximum(W + NORMAL_DAMP * np.maximum(-vn, 0.0), 0.0)
            Rc = kk * zz ** (nn + 1) / (nn + 1)
            vf = np.einsum("ij,ij->i", v0, fwd)
            A = b * np.sqrt(2 * r * zz)
            fmax = np.array([s["c"] for s in soil]) * A + W * np.tan(np.radians([s["phi"] for s in soil]))
            slip = vc - vn[:, None] * n                                          # tangential slip
            sl = np.linalg.norm(slip, axis=1)
            Ft = -(fmax * np.tanh(sl / TRACTION_V0) / np.maximum(sl, 1e-9))[:, None] * slip
            F = W[:, None] * n + Ft - (Rc * np.tanh(vf / RC_V0))[:, None] * fwd
            visc = np.array([s.get("visc", 0.0) for s in soil])
            if visc.any():                                                       # mud suction / stickiness
                F -= (visc * zz)[:, None] * v0
            self._add(acc, self.wheel_b[on], pc, F)
            self.load[on], self.rc[on] = W, Rc
            self.trac[on] = np.einsum("ij,ij->i", Ft, fwd)
        if (k >= 0).any():
            self.under = self.sand[int(k[k >= 0][0])][2]
        # ---------------- other robot parts ploughing into the sand
        if self.body_g.size:
            gp = d.geom_xpos[self.body_g]
            hb, kb = self._sand_lookup(gp[:, 0], gp[:, 1])
            zb = hb - (gp[:, 2] - self.rbound[self.body_g])
            on = np.where((kb >= 0) & (zb > 0))[0]
            if on.size:
                self.illegal += int(on.size)
                g, zz = self.body_g[on], zb[on]
                soil = [self.sand[int(kb[i])][1] for i in on]
                nn = np.array([s["n"] for s in soil])
                bw = 2 * self.rbound[g]
                kk = np.array([s["kc"] for s in soil]) + bw * np.array([s["kphi"] for s in soil])
                pt = gp[on] - np.array([0, 0, 1.0]) * self.rbound[g][:, None]
                v = self._vel(self.body_b[on], pt)
                W = np.maximum((3 - nn) / 3 * kk * np.sqrt(2 * self.rbound[g]) * zz ** ((2 * nn + 1) / 2)
                               + NORMAL_DAMP * np.maximum(-v[:, 2], 0.0), 0.0)
                vt = v.copy()
                vt[:, 2] = 0
                s = np.linalg.norm(vt, axis=1)
                mu = np.tan(np.radians([x["phi"] for x in soil]))
                F = -(mu * W * np.tanh(s / BODY_V0) / np.maximum(s, 1e-9))[:, None] * vt
                F[:, 2] += W
                visc = np.array([x.get("visc", 0.0) for x in soil])
                if visc.any():
                    F -= (visc * zz)[:, None] * v
                self._add(acc, self.body_b[on], pt, F)

    def proj_area(self, g, u):
        """Area of geoms g projected on the plane normal to unit direction u (world), exact for
        boxes, cylinders, capsules, spheres and ellipsoids; V^(2/3) for meshes."""
        d = self.sim.data
        R = d.geom_xmat[g].reshape(-1, 3, 3)
        ul = np.abs(np.einsum("nji,nj->ni", R, u))                     # direction in geom frame
        s, t = self.gsize[g], self.gtype[g]
        sx, sy, sz = s[:, 0], s[:, 1], s[:, 2]
        side = np.sqrt(np.clip(1 - ul[:, 2] ** 2, 0, 1))
        a = np.where(t == 6, 4 * (sy * sz * ul[:, 0] + sx * sz * ul[:, 1] + sx * sy * ul[:, 2]),
            np.where(t == 5, 4 * sx * sy * side + math.pi * sx ** 2 * ul[:, 2],
            np.where(t == 3, 4 * sx * sy * side + math.pi * sx ** 2,
            np.where(t == 2, math.pi * sx ** 2,
            np.where(t == 4, math.pi * np.sqrt((sy * sz * ul[:, 0]) ** 2 + (sx * sz * ul[:, 1]) ** 2
                                               + (sx * sy * ul[:, 2]) ** 2),
                     np.maximum(self.vol[g], 1e-9) ** (2 / 3))))))
        return a

    def flow_at(self, w, x, y, z, t):
        """River current (world vector) at points: depth-averaged speed scaled with local depth
        (Manning: U ~ h^(2/3)), 1/n power-law vertical profile, slow unsteadiness."""
        f = w["flow"]
        bed = w["bed"].height(x, y)
        h = w["level"] - bed
        ok = h > 0.005
        U = np.where(ok, f["U"] * np.clip(np.maximum(h, 0) / f["h_ref"], 0, 3) ** (2 / 3), 0.0)
        U = U * (1.0 + sum(a * math.sin(2 * math.pi * t / T + ph) for a, T, ph in f["unsteady"]))
        zeta = np.clip((z - bed) / np.maximum(h, 1e-6), 0.02, 1.0)
        n = f["n"]
        u = U * (n + 1) / n * zeta ** (1 / n)
        return u[:, None] * f["dir"][None, :]

    def _water(self, acc):
        d = self.sim.data
        t = float(d.time)
        gp = d.geom_xpos[self.coll_g]
        rb = self.rbound[self.coll_g]
        level = np.full(len(self.coll_g), -np.inf)
        rho = np.zeros(len(self.coll_g))
        zone = np.full(len(self.coll_g), -1)
        lab = ""
        for zi, w in enumerate(self.water):
            x0, x1, y0, y1 = w["rect"]
            ins = (gp[:, 0] >= x0) & (gp[:, 0] <= x1) & (gp[:, 1] >= y0) & (gp[:, 1] <= y1)
            upd = ins & (w["level"] > level)
            level[upd], rho[upd], zone[upd] = w["level"], w["rho"], zi
            if ins.any() and not lab:
                lab = w["label"]
        # wheel immersion telemetry (depth of water above the lowest wheel point)
        wc = d.xpos[self.wheel_b]
        wl = np.full(4, -np.inf)
        for w in self.water:
            x0, x1, y0, y1 = w["rect"]
            ins = (wc[:, 0] >= x0) & (wc[:, 0] <= x1) & (wc[:, 1] >= y0) & (wc[:, 1] <= y1)
            wl[ins] = np.maximum(wl[ins], w["level"])
        self.wdepth[:] = np.where(np.isfinite(wl), np.maximum(wl - (wc[:, 2] - self.wheel_r), 0.0), 0.0)
        tb = d.xpos[self.sim.base_id][2] - 0.057
        tl = np.max(np.where(self.coll_b == self.sim.base_id, level, -np.inf))
        self.trunk_sub = float(max(0.0, tl - tb)) if np.isfinite(tl) else 0.0
        lin = np.clip((level - (gp[:, 2] - rb)) / np.maximum(2 * rb, 1e-6), 0.0, 1.0)   # immersed height share
        frac = lin * lin * (3 - 2 * lin)                                                 # immersed volume share
        on = np.where(frac > 0)[0]
        self.buoy = self.drag = self.current = self.flow_now = 0.0
        if not on.size:
            return
        if lab and not self.under:
            self.under = lab
        g = self.coll_g[on]
        V = self.vol[g] * frac[on]
        v = self._vel(self.coll_b[on], gp[on])
        # water velocity at the middle of each part's immersed height
        uw = np.zeros_like(v)
        zmid = (gp[on, 2] - rb[on] + np.minimum(gp[on, 2] + rb[on], level[on])) / 2
        for zi, w in enumerate(self.water):
            sel = np.where(zone[on] == zi)[0]
            if w["flow"] is not None and sel.size:
                uw[sel] = self.flow_at(w, gp[on][sel, 0], gp[on][sel, 1], zmid[sel], t)
        vr = v - uw                                                                      # relative to the water
        sp = np.linalg.norm(vr, axis=1)
        A = self.proj_area(g, vr / np.maximum(sp, 1e-9)[:, None]) * lin[on]
        Fd = -(0.5 * rho[on] * WATER_CD * A * sp)[:, None] * vr
        Fb = np.zeros_like(Fd)
        Fb[:, 2] = rho[on] * G * V
        self._add(acc, self.coll_b[on], gp[on], Fd + Fb)
        self.buoy, self.drag = float(Fb[:, 2].sum()), float(np.linalg.norm(Fd, axis=1).sum())
        if np.any(uw):
            fl = [w for w in self.water if w["flow"] is not None][0]
            self.current = float(np.dot(Fd.sum(axis=0), fl["flow"]["dir"]))             # push along the current
            bp = d.xpos[self.sim.base_id]
            self.flow_now = float(np.linalg.norm(self.flow_at(fl, bp[0:1], bp[1:2], np.array([fl["level"] - 0.01]), t)))
        # wheel churning: torque against spin, about the wheel axis
        wi = [i for i, gg in enumerate(self.wheel_g) if gg in set(g)]
        if wi:
            wi = np.array(wi)
            imm = np.clip(self.wdepth[wi] / (2 * self.wheel_r[wi]), 0, 1)
            ax = d.xmat[self.wheel_b[wi]].reshape(-1, 3, 3)[:, :, 1]
            om = np.einsum("ij,ij->i", d.cvel[self.wheel_b[wi], :3], ax)
            T = -(WHEEL_CHURN * imm * np.abs(om) * om)[:, None] * ax
            np.add.at(acc, self.wheel_b[wi], np.concatenate([np.zeros_like(T), T], axis=1))
            self.touched[self.wheel_b[wi]] = True

    # ------------------------------------------------------------------ telemetry
    def state(self) -> dict:
        return {"medium": self.under, "sink_mm": [round(1000 * float(x), 1) for x in self.sink],
                "water_mm": [round(1000 * float(x), 1) for x in self.wdepth],
                "trunk_sub_mm": round(1000 * self.trunk_sub, 1), "buoy_N": round(self.buoy, 1),
                "drag_N": round(self.drag, 1), "plough_parts": self.illegal,
                "flow_mps": round(self.flow_now, 2), "current_N": round(self.current, 1),
                "load_N": [round(float(x), 1) for x in self.load], "Rc_N": [round(float(x), 1) for x in self.rc],
                "trac_N": [round(float(x), 1) for x in self.trac]}
