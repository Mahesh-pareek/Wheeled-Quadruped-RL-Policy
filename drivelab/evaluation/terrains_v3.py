"""Test worlds of protocols v3 and v4, generated from code (deterministic seeds).

v3: potholes and bumps, terrain changes within one world, concave and convex runways, continuous step up / step down
(square wave), and features on 15 and 25 degree ramps. Strip worlds: the robot starts at the origin heading +x on a flat
pad (x from -5 to 3 m); the features run along +x over 120 m on a 16 m wide strip (8 m each side; 6 m before 3 Dec).
v4: "big" worlds of holes, bumps and step waves, 110 m x 80 m around the start (x from -40 to 70, y from -40 to 40), for the
full command grid with turns and sideways commands; the start pad is a 3.5 m circle at the origin.

Terrain geoms are in geom group 4 (the robot uses 0, 2, 3 and 5), so the test casts a ray down onto them and measures the
body height above the local ground (a 10 cm hole is not a fall). Large height maps are written as 8-bit PNG images next to
the scene (resolution 5 cm, height steps under 1.3 mm); the smooth 10 degree climb stays inline (finer steps).

SPECS[name] = dict(kind, slope, heading, params..., segments=[(x_start, surface name), ...] for transitions)."""
import io
import math

import numpy as np

RES = 0.05                      # height-map cell (m)
STRIP = (-5.0, 115.0, 8.0)      # x from, x to, half width
BIG = (-40.0, 70.0, 40.0)
FAST = (-20.0, 140.0, 25.0)     # v5: long worlds for 12 s runs at 4-7 m/s (with turns)
PAD = 3.0                       # flat start pad (strips: x below PAD; big worlds: radius PAD + 0.5)
WHEEL_R = 0.086
INLINE_MAX = 300_000            # height maps up to this many cells are written inline, larger ones as PNG
X0, X1, YW = STRIP              # current extent (set per world by _use)

SURF = {   # contact settings, the same as the flat and grass scenes of v1; "ice" is a low-friction surface added in v3
    "flat": dict(friction="0.8 0.02 0.01", solref="0.02 1", solimp="0.95 0.99 0.001", rgba="0.35 0.42 0.50 1"),
    "grass": dict(friction="0.55 0.02 0.015", solref="0.035 1.1", solimp="0.85 0.95 0.01", rgba="0.30 0.48 0.20 1"),
    "ice": dict(friction="0.25 0.01 0.005", solref="0.02 1", solimp="0.95 0.99 0.001", rgba="0.75 0.85 0.95 1"),
}


def _use(spec):
    global X0, X1, YW
    X0, X1, YW = FAST if spec.get("fast") else (BIG if spec.get("big") else STRIP)


def _grid():
    xs = np.arange(X0, X1 + 1e-9, RES)
    ys = np.arange(-YW, YW + 1e-9, RES)
    return xs, ys, *np.meshgrid(xs, ys)            # X, Y have shape (len(ys), len(xs)): rows = y


def holes(X, Y, h, density, sign, seed, x_from=None, x_to=None, vary=True, big=False):
    """round holes (sign -1) or bumps (sign +1), cosine profile, radius 0.15-0.40 m, depth/height up to h (50-100 % of h
    when vary), centres at `density` per square metre; strips: between x_from and x_to; big worlds: everywhere but the pad"""
    x_from = (X0 if big else PAD) if x_from is None else x_from
    x_to = X1 if x_to is None else x_to
    rng = np.random.default_rng(seed)
    n = int(density * (x_to - x_from) * 2 * YW)
    Z = np.zeros_like(X)
    for _ in range(n):
        cx, cy, r = rng.uniform(x_from + 0.4, x_to - 0.4), rng.uniform(-YW + 0.4, YW - 0.4), rng.uniform(0.15, 0.40)
        d = h * (rng.uniform(0.5, 1.0) if vary else 1.0)
        if big and math.hypot(cx, cy) < PAD + 0.5 + r:
            continue
        i0, i1 = int((cx - r - X0) / RES), int((cx + r - X0) / RES) + 2
        j0, j1 = int((cy - r + YW) / RES), int((cy + r + YW) / RES) + 2
        sub = (slice(max(j0, 0), j1), slice(max(i0, 0), i1))
        rr = np.hypot(X[sub] - cx, Y[sub] - cy)
        prof = np.where(rr < r, 0.5 * (1 + np.cos(math.pi * rr / r)), 0.0) * d
        Z[sub] = np.maximum(Z[sub], prof) if sign > 0 else np.minimum(Z[sub], -prof)
    return Z


def squarewave(X, h, period, duty, seed=None, x_from=None, x_to=None, big=False, Y=None):
    """raised strips across the path: height h for duty * period, then ground for the rest; with a seed the height
    varies 60-140 % and the period 70-130 % strip by strip; big worlds: over the whole world, outside the start pad"""
    x_from = (X0 if big else PAD) if x_from is None else x_from
    x_to = X1 if x_to is None else x_to
    Z = np.zeros_like(X)
    rng = np.random.default_rng(seed) if seed is not None else None
    x = x_from
    while x < x_to:
        p = period * (rng.uniform(0.7, 1.3) if rng else 1.0)
        hh = h * (rng.uniform(0.6, 1.4) if rng else 1.0)
        Z[(X >= x) & (X < min(x + duty * p, x_to))] = min(hh, 0.10)
        x += p
    if big:
        Z[np.hypot(X, Y) < PAD + 0.5] = 0.0
    return Z


def rough(X, Y, amp, seed, x_from, x_to):
    """random rough ground, about +-amp, smoothed over ~0.25 m"""
    rng = np.random.default_rng(seed)
    Z = rng.normal(0, 1, X.shape)
    k = 5
    for ax in (0, 1):
        Z = sum(np.roll(Z, s, axis=ax) for s in range(-k, k + 1)) / (2 * k + 1)
    Z *= amp / (Z.std() + 1e-9)
    Z[(X < x_from) | (X >= x_to)] = 0.0
    return Z


def build_specs():
    S = {}
    for sign, sname in ((-1, "down"), (1, "up")):
        for h in (0.03, 0.06, 0.10):
            for dens, dname in ((0.15, "sparse"), (0.5, "dense")):
                S[f"pot_{sname}{round(h * 100)}_{dname}"] = dict(kind="potholes", slope=0, heading=0, sign=sign, h=h, density=dens,
                                                                   desc=f"{'holes' if sign < 0 else 'bumps'} up to {h * 100:.0f} cm, {dens}/m², sizes and depths varied")
    for name, segs, desc in (("tr_flat_grass", [(-5, "flat"), (20, "grass"), (60, "flat")], "flat, grass from 20 m, flat again from 60 m"),
                             ("tr_flat_ice", [(-5, "flat"), (20, "ice"), (60, "flat")], "flat, low friction (0.25) from 20 m, flat from 60 m"),
                             ("tr_flat_rough", [(-5, "flat"), (20, "rough"), (60, "flat")], "flat, rough ground (about 3 cm) from 20 m, flat from 60 m"),
                             ("tr_flat_holes", [(-5, "flat"), (20, "holes"), (60, "flat")], "flat, holes up to 6 cm (0.3/m²) from 20 m, flat from 60 m"),
                             ("tr_grass_ice", [(-5, "grass"), (20, "ice"), (60, "grass")], "grass, low friction from 20 m, grass from 60 m"),
                             ("tr_flat_climb", [(-5, "flat"), (20, "up10"), (40, "top")], "flat, 10° climb from 20 to 40 m, level top after")):
        S[name] = dict(kind="transition", slope=0, heading=0, segments=segs, desc=desc)
    for kind, sgn in (("concave", 1), ("convex", -1)):
        for deg in (5, 10, 15):
            S[f"rw_{kind}{deg}"] = dict(kind="runway", slope=0, heading=0, sign=sgn, deg=deg, half=1.2,
                                        desc=f"{kind} runway: cross slope {deg}°, 2.4 m wide, {'sides rise' if sgn > 0 else 'sides fall'} away from the centre line")
    for h in (0.03, 0.06, 0.10):
        for p in (0.6, 1.5):
            for d in (0.25, 0.5, 0.75):
                S[f"sq_h{round(h * 100)}_p{round(p * 10):02d}_d{round(d * 100)}"] = dict(kind="steps", slope=0, heading=0, h=h, period=p, duty=d, var=False,
                                                                                         desc=f"steps {h * 100:.0f} cm high, every {p} m, {d * 100:.0f} % raised")
    for h in (0.06, 0.10):
        S[f"sq_h{round(h * 100)}_var"] = dict(kind="steps", slope=0, heading=0, h=h, period=1.0, duty=0.5, var=True,
                                             desc=f"steps about {h * 100:.0f} cm (60-140 %), period about 1 m (70-130 %), half raised")
    for slope in (15, 25):
        for feat in (("holes", "potholes"), ("bumps", "bumps"), ("steps", "steps")) if slope == 15 else (("holes", "potholes"),):
            for hd in ((0, 90, 180) if slope == 15 else (0, 180)):
                S[f"rp{slope}_{feat[0]}_h{hd:03d}"] = dict(kind="ramp_" + feat[0], slope=slope, heading=hd,
                                                           desc=f"{slope}° ramp with {feat[1]} (6 cm), robot heading {hd}° from uphill")
    # ---- v4: big worlds for the full command grid (block O) and turns on rough ground (block P)
    for n, s in list(S.items()):
        if s["kind"] in ("potholes", "steps"):
            S["big_" + n] = dict(s, big=True, desc=s["desc"] + "; 110 x 80 m world around the start")
    # ---- v5: long worlds for the 4-7 m/s regime (block R), and loose objects on the floor
    for n in ("pot_down6_dense", "pot_up6_dense", "pot_down10_sparse", "sq_h6_p15_d50", "sq_h10_p06_d50", "sq_h6_var"):
        S["fast_" + n] = dict(S[n], big=True, fast=True, desc=S[n]["desc"] + "; 160 x 50 m world for runs at 4-7 m/s")
    for dens, dn in ((0.05, "sparse"), (0.15, "dense")):
        S[f"obj_{dn}"] = dict(kind="objects", slope=0, heading=0, density=dens, fast=True,
                              desc=f"loose balls, blocks and logs up to 10 cm high ({dens}/m² in a 12 m corridor), free to roll and slide when hit")
    return S


SPECS = build_specs()


def heights(name):
    """height map (rows = y, cols = x) for a world"""
    s = SPECS[name]
    _use(s)
    xs, ys, X, Y = _grid()
    seed = sum(map(ord, name.replace("big_", "", 1)))
    k, big = s["kind"], bool(s.get("big"))
    if k == "potholes":
        return holes(X, Y, s["h"], s["density"], s["sign"], seed, big=big)
    if k == "steps":
        return squarewave(X, s["h"], s["period"], s["duty"], seed if s["var"] else None, big=big, Y=Y)
    if k == "runway":
        t = math.tan(math.radians(s["deg"]))
        Z = s["sign"] * np.minimum(np.abs(Y), s["half"]) * t
        return Z - (Z[np.abs(Y) < RES / 2].mean() if s["sign"] > 0 else Z.max())
    if k.startswith("ramp_"):        # the features on the ramp surface; the ramp itself is the tilted body
        f = k[5:]
        if f == "holes":
            return holes(X, Y, 0.06, 0.3, -1, seed)
        if f == "bumps":
            return holes(X, Y, 0.06, 0.3, 1, seed)
        return squarewave(X, 0.06, 1.5, 0.5)
    raise ValueError(k)


def _hfield(tag, file_stem, Z, x_from, x_to, rgba, contact, files):
    """one height field covering x_from..x_to of the current extent, surface at z = Z; adds a PNG to `files` when large"""
    i0, i1 = int(round((x_from - X0) / RES)), int(round((x_to - X0) / RES)) + 1
    Z = Z[:, i0:i1]
    lo, hi = float(Z.min()), float(Z.max())
    span = max(hi - lo, 1e-4)
    E = (Z - lo) / span
    rx, ry = (x_to - x_from) / 2, YW
    if E.size <= INLINE_MAX:
        src = f'nrow="{E.shape[0]}" ncol="{E.shape[1]}" elevation="{" ".join(f"{v:.4g}" for v in E.ravel())}"'
    else:
        from PIL import Image
        fn = f"{file_stem}_{tag}.png"
        buf = io.BytesIO()
        Image.fromarray(np.round(255 * E[::-1]).astype(np.uint8), "L").save(buf, "PNG", optimize=True)   # image rows run from +y to -y
        files[fn] = buf.getvalue()
        src = f'file="../xmls/{fn}"'               # MuJoCo resolves height-map files from the robot's meshdir (../meshes/)
    asset = f'<hfield name="{tag}" {src} size="{rx} {ry} {span:.5f} 0.2"/>'
    geom = (f'<geom name="{tag}" type="hfield" hfield="{tag}" pos="{(x_from + x_to) / 2} 0 {lo:.5f}" rgba="{rgba}" group="4" '
            f'priority="2" condim="6" {contact} contype="1" conaffinity="1"/>')
    return asset, geom


def _box_xml(tag, x_from, x_to, surf, top=0.0):
    s = SURF[surf]
    c = f'friction="{s["friction"]}" solref="{s["solref"]}" solimp="{s["solimp"]}"'
    return (f'<geom name="{tag}" type="box" pos="{(x_from + x_to) / 2} 0 {top - 0.05:.4f}" size="{(x_to - x_from) / 2} {YW} 0.05" rgba="{s["rgba"]}" '
            f'group="4" priority="2" condim="6" {c} contype="1" conaffinity="1"/>')


def scene_files(name, header):
    """{file name: content} for a world: the scene XML (scene_v3_<name>.xml) and any PNG height maps.
    header = the v1 flat scene up to (not including) </asset> (robot include, lights, sky)"""
    s = SPECS[name]
    _use(s)
    stem = f"scene_v3_{name}"
    files = {}
    flat = SURF["flat"]
    fc = f'friction="{flat["friction"]}" solref="{flat["solref"]}" solimp="{flat["solimp"]}"'
    assets, geoms = [], []
    if s["kind"] == "transition":
        segs = s["segments"] + [(X1, None)]
        xs, ys, X, Y = _grid()
        for (a, surf), (b, _) in zip(segs[:-1], segs[1:]):
            tag = f"seg_{surf}_{int(a)}"
            if surf in SURF:
                geoms.append(_box_xml(tag, a, b, surf))
                if a > X0:                       # rounded leading edge: a wheel sunk into the soft strip before rolls up, not trips
                    st = SURF[surf]
                    geoms.append(f'<geom name="{tag}_edge" type="capsule" fromto="{a} {-YW} -0.03 {a} {YW} -0.03" size="0.03" rgba="{st["rgba"]}" group="4" '
                                 f'priority="2" condim="6" friction="{st["friction"]}" solref="{st["solref"]}" solimp="{st["solimp"]}" contype="1" conaffinity="1"/>')
            elif surf in ("rough", "holes"):
                Z = rough(X, Y, 0.03, 7, a, b) if surf == "rough" else holes(X, Y, 0.06, 0.3, -1, 11, a, b)
                at, g = _hfield(tag, stem, Z, a, b, "0.45 0.40 0.35 1", fc, files)
                assets.append(at); geoms.append(g)
            elif surf == "up10":
                t = math.tan(math.radians(10))
                Z = np.clip(X - a, 0, b - a) * t
                at, g = _hfield(tag, stem, Z, a, b, "0.45 0.45 0.5 1", fc, files)
                assets.append(at); geoms.append(g)
            elif surf == "top":
                geoms.append(_box_xml(tag, a, b, "flat", top=20.0 * math.tan(math.radians(10))))
        floor = -2.0
    elif s["kind"] == "objects":
        rng = np.random.default_rng(sum(map(ord, name)))
        geoms.append(f'<geom name="ground" type="box" pos="{(X0 + X1) / 2} 0 -0.05" size="{(X1 - X0) / 2} {YW} 0.05" rgba="0.42 0.44 0.48 1" group="4" '
                     f'priority="2" condim="6" {fc} contype="1" conaffinity="1"/>')
        n = int(s["density"] * (X1 - PAD - 2) * 12)
        for k in range(n):        # objects in group 0: the body-height ray sees only the ground (group 4)
            x, y = rng.uniform(PAD + 2, X1 - 2), rng.uniform(-6, 6)
            kind = rng.choice(["ball", "block", "log"], p=[0.4, 0.35, 0.25])
            if kind == "ball":
                r = rng.uniform(0.03, 0.05); g = f'type="sphere" size="{r:.3f}"'; z = r; mass = rng.uniform(0.2, 1.0)
            elif kind == "block":
                hx, hy, hz = rng.uniform(0.02, 0.08), rng.uniform(0.02, 0.08), rng.uniform(0.015, 0.05)
                g = f'type="box" size="{hx:.3f} {hy:.3f} {hz:.3f}"'; z = hz; mass = rng.uniform(0.3, 2.0)
            else:
                r, hl = rng.uniform(0.02, 0.05), rng.uniform(0.15, 0.4)
                g = f'type="capsule" size="{r:.3f} {hl:.3f}" quat="0.7071 0.7071 0 0"'; z = r; mass = rng.uniform(0.3, 2.0)
            yaw = rng.uniform(0, math.pi)
            geoms.append(f'<body name="obj{k}" pos="{x:.2f} {y:.2f} {z + 0.002:.3f}" quat="{math.cos(yaw / 2):.4f} 0 0 {math.sin(yaw / 2):.4f}"><freejoint/>'
                         f'<geom {g} mass="{mass:.2f}" rgba="0.80 0.55 0.25 1" friction="0.7 0.02 0.01" condim="4" contype="1" conaffinity="1"/></body>')
        floor = -0.5
    else:
        Z = heights(name)
        if s["kind"] != "runway" and not s.get("big"):
            Z[:, : int(round((PAD - X0) / RES))] = 0.0
        at, g = _hfield("terrain", stem, Z, X0, X1, "0.42 0.44 0.48 1", fc, files)
        assets.append(at); geoms.append(g)
        floor = float(Z.min()) - 0.5
    floor_xml = (f'<geom name="floor" type="plane" pos="0 0 {floor:.3f}" size="0 0 0.05" rgba="0.2 0.2 0.22 1" {fc} '
                 f'contype="1" conaffinity="1" group="4"/>')
    body = "\n    ".join(geoms)
    if s["slope"]:                  # tilt like the v1 ramps (+x uphill), then turn the strip to the robot's heading in the ramp plane
        a, hd = math.radians(-s["slope"]) / 2, math.radians(s["heading"]) / 2
        body = (f'<body name="ramp_frame" quat="{math.cos(a):.10f} 0 {math.sin(a):.10f} 0">\n    <body name="heading_frame" quat="{math.cos(hd):.10f} 0 0 {math.sin(hd):.10f}">'
                f'\n    {body}\n    </body>\n    {floor_xml}\n    </body>')
        floor_xml = ""
    files[stem + ".xml"] = (header + "\n    " + "\n    ".join(assets) + "\n  </asset>\n  <worldbody>\n    <light pos=\"0 0 3.5\" dir=\"0 0 -1\" directional=\"true\"/>\n"
                            f"    {floor_xml}\n    {body}\n  </worldbody>\n</mujoco>\n")
    return files


def scene_xml(name, header):
    return scene_files(name, header)[f"scene_v3_{name}.xml"]


def transitions_of(name):
    """x positions (m, along the path) where the surface changes, with the surfaces on both sides"""
    s = SPECS.get(name)
    if not s or s["kind"] != "transition":
        return []
    segs = s["segments"]
    return [(b, sa, sb) for (a, sa), (b, sb) in zip(segs[:-1], segs[1:])]
