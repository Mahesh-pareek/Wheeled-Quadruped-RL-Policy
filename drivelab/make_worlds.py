#!/usr/bin/env python3
"""DriveLab world library generator (w05..w18). Everything is seeded and reproducible.

    python drivelab/make_worlds.py --check            # build all, compile-check with mujoco
    python drivelab/make_worlds.py --only w16 w18     # just some (prefix match)
    python drivelab/make_worlds.py --list

Writes into drivelab/worlds/ by default (DriveLab and backtest.py read that folder).
Robot spawns at the origin facing +x in every world.

  w05_beach            dry / wet / soft sand with dunes                      [media: sand]
  w06_puddles          10 puddles 5-24 cm deep on a mud track                [media: water]
  w07_banked_uturn     12 % garage ramp up, 15 deg banked 180 deg U-turn, ramp down, walls
  w08_cobblestone      rounded stones 3-6 cm proud, mortar gaps, missing / sunken stones
  w09_forest_trail     dirt trail, 5 deg side slope, roots, half-buried rocks, a loose fallen branch, trees
  w10_gravel_road      loose gravel over a hard base, crowned road, two packed wheel ruts 5 cm deep
                                                                             [media: gravel soil]
  w11_grass_holes      soft springy grass field with gentle bumps and 14 HIDDEN holes 10-15 cm deep
  w12_mud_farm_track   tractor ruts, centre ridge, alternating firm / deep sticky mud, water in the ruts
                                                                             [media: mud + water]
  w13_warehouse        slick epoxy slabs with expansion joints, racks + narrow aisles, loose pallets,
                       dock-leveller ramp with a lip
  w14_black_ice        asphalt road with 12 hidden ice patches (mu 0.08), incl. split-mu patches
  w15_snow             10 cm fresh snow on frozen ground, packed old tracks, two drifts to break through
                                                                             [media: snow]
  w16_stream_crossing  8 m wide stream, 10-20 cm deep, slippery cobble bed, CURRENT ~1 m/s pushing
                       sideways (Manning depth scaling, 1/7 power-law profile, unsteady)
                                                                             [media: water + flow]
  w17_surface_gauntlet asphalt -> wet tile -> sand -> grass -> ice -> ... every 5 m, two laps
                                                                             [media: sand]
  w18_knockables       ~70 loose objects, all <= 10 cm tall, real masses: cones, boxes, crates, bricks,
                       planks, bottles, balls, paint cans, foam, sandbags; slalom + two 1 m gates
  w19_football_field   125 m grass field for the 100 m dash: gentle undulation, sparse gradual bumps and
                       potholes up to 10 cm near the line, 10 m marks (added for backtest.py)

[media: ...] worlds need DriveLab: in the organisers' / Stride driver the soft ground is only a
picture (the robot drops to the hard layer under it) and water does nothing.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from xml.sax.saxutils import quoteattr

import numpy as np

RES = 0.05     # default heightfield grid [m]


def contact(mu: float, roll: float = 0.01, solref: str = "0.02 1", solimp: str = "0.95 0.99 0.001",
            priority: int = 2, tors: float = 0.02) -> str:
    """Ground contact convention of course.py / the team backtester (priority 2, condim 6)."""
    return (f'priority="{priority}" condim="6" friction="{mu:g} {tors:g} {roll:g}" solref="{solref}" '
            f'solimp="{solimp}" contype="1" conaffinity="1"')


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def hfield_xml(name, x0, x1, y0, y1, Z, rgba, collide, mu=0.8, base=0.3, group=None, contact_attr=None):
    """Z[ny, nx] absolute heights on the grid -> (asset xml, geom xml). Row 0 = y0 (MuJoCo order)."""
    zmin, zmax = float(Z.min()), float(Z.max())
    top = max(zmax - zmin, 1e-4)
    data = (Z - zmin) / top
    ny, nx = Z.shape
    elev = " ".join(f"{v:.4f}" for v in data.ravel())
    asset = (f'    <hfield name="{name}" nrow="{ny}" ncol="{nx}" '
             f'size="{(x1 - x0) / 2:.4f} {(y1 - y0) / 2:.4f} {top:.5f} {base}" elevation="{elev}"/>\n')
    coll = (contact_attr or contact(mu)) if collide else 'contype="0" conaffinity="0"'
    grp = f' group="{group}"' if group is not None else ""
    geom = (f'    <geom name="{name}" type="hfield" hfield="{name}" pos="{(x0 + x1) / 2:.4f} {(y0 + y1) / 2:.4f} '
            f'{zmin:.5f}" rgba="{rgba}"{grp} {coll}/>\n')
    return asset, geom


def grid(x0, x1, y0, y1, res=RES):
    xs = np.arange(x0, x1 + 1e-9, res)
    ys = np.arange(y0, y1 + 1e-9, res)
    return xs, ys, np.meshgrid(xs, ys)


def header(name, robot, meshes, center, extent, assets, media=None):
    custom = ""
    if media:
        custom = (f"  <custom>\n    <text name=\"drivelab_media\" "
                  f"data={quoteattr(json.dumps(media, separators=(',', ':')))}/>\n  </custom>\n")
    return f"""<mujoco model="{name}">
  <!-- generated by drivelab/make_worlds.py{'; needs DriveLab (media.py) for the soft-ground / water physics' if media else ''} -->
  <include file="{robot}"/>
  <compiler angle="radian" meshdir="{meshes}" autolimits="true"/>
  <size memory="256M"/>
  <statistic center="{center} 0 0.3" extent="{extent}"/>
  <visual>
    <headlight diffuse="0.6 0.6 0.6" ambient="0.35 0.35 0.35" specular="0 0 0"/>
    <global azimuth="120" elevation="-20" offwidth="1280" offheight="960"/>
  </visual>
{custom}  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.45 0.65 0.85" rgb2="0.05 0.05 0.1" width="512" height="3072"/>
    <texture type="2d" name="pad_tex" builtin="checker" mark="edge" rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
             markrgb="0.8 0.8 0.8" width="300" height="300"/>
    <material name="pad_mat" texture="pad_tex" texuniform="true" texrepeat="5 5" reflectance="0.1"/>
{assets}  </asset>
"""


def posts(xs, y, zfun, every_other=True):
    out = []
    for i, x in enumerate(xs):
        for side in (-1, 1):
            z = zfun(x, side * y)
            c = "0.95 0.95 0.95 1" if (i % 2 == 0 or not every_other) else "0.9 0.25 0.2 1"
            out.append(f'    <geom name="post_{i}_{"L" if side > 0 else "R"}" type="box" pos="{x:.2f} {side * y:.2f} '
                       f'{z + 0.15:.4f}" size="0.015 0.015 0.15" rgba="{c}" contype="0" conaffinity="0"/>\n')
    return "".join(out)


def footer(world, extra=""):
    return f"  <worldbody>\n{world}{extra}  </worldbody>\n</mujoco>\n"


def quat_z(a):
    return f"{math.cos(a / 2):.6f} 0 0 {math.sin(a / 2):.6f}"


def quat_zy(yaw, pitch):
    """rotation Rz(yaw) * Ry(pitch) as wxyz."""
    cy, sy, cp, sp = math.cos(yaw / 2), math.sin(yaw / 2), math.cos(pitch / 2), math.sin(pitch / 2)
    return f"{cy * cp:.6f} {-sy * sp:.6f} {cy * sp:.6f} {sy * cp:.6f}"


def merged_tiles(mat, x0, y0, cell, materials, z_top=0.0, thick=0.1, prefix="tile"):
    """mat[ny, nx] material keys on a grid of `cell` m -> flush box geoms (runs merged along x).
    materials: key -> (rgba, contact attr string)."""
    out, n = [], 0
    ny, nx = mat.shape
    for j in range(ny):
        i = 0
        while i < nx:
            k = mat[j, i]
            e = i
            while e + 1 < nx and mat[j, e + 1] == k:
                e += 1
            cx = x0 + (i + e + 1) / 2 * cell
            cy = y0 + (j + 0.5) * cell
            rgba, catt = materials[k]
            out.append(f'    <geom name="{prefix}_{k}_{n}" type="box" pos="{cx:.4f} {cy:.4f} {z_top - thick / 2:.4f}" '
                       f'size="{(e - i + 1) * cell / 2:.4f} {cell / 2:.4f} {thick / 2:.4f}" rgba="{rgba}" {catt}/>\n')
            n += 1
            i = e + 1
    return "".join(out), n


# ============================================================================ beach
def beach(seed, robot, meshes):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, 6)
    X0, X1, HY = 2.0, 62.0, 4.0
    zones = [(2.0, 22.0, "dry_sand", "dry loose sand", "0.86 0.76 0.55 1"),
             (22.0, 37.0, "wet_sand", "wet packed sand", "0.58 0.50 0.37 1"),
             (37.0, 62.0, "soft_sand", "soft deep sand", "0.93 0.84 0.64 1")]

    def h(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        dune = (0.13 * np.sin(2 * np.pi * x / 9.0 + ph[0]) * (0.65 + 0.35 * np.cos(2 * np.pi * y / 14 + ph[1]))
                + 0.07 * np.sin(2 * np.pi * (x * 0.87 + y * 0.5) / 5.3 + ph[2])
                + 0.03 * np.sin(2 * np.pi * (x * 0.5 - y * 0.87) / 2.7 + ph[3]))
        ripple = 0.010 * np.sin(2 * np.pi * (0.95 * x + 0.3 * y) / 0.32 + 0.6 * np.sin(2 * np.pi * y / 2.1 + ph[4]))
        wet = smoothstep(19.0, 23.0, x) * (1 - smoothstep(36.0, 40.0, x))            # flat shoreline
        dune_w = 1.0 - 0.85 * wet
        rip_w = 1.0 - 0.7 * wet
        soft = smoothstep(37.0, 41.0, x)
        start = smoothstep(X0, X0 + 3.0, x)                                          # meets the pad at 0
        return start * (dune_w * dune * (1 + 0.4 * soft) + rip_w * ripple)

    assets, geoms, spec = "", "", {"name": "beach", "sand": []}
    ys = np.arange(-HY, HY + 1e-9, RES)
    zmin_all = 0.0
    for (a, b, soil, label, rgba) in zones:
        xs = np.arange(a, b + 1e-9, RES)
        Z = h(xs[None, :], ys[:, None])
        zmin_all = min(zmin_all, float(Z.min()))
        name = f"sand_{soil}"
        aa, gg = hfield_xml(name, a, b, -HY, HY, Z, rgba, collide=False, base=0.05)
        assets += aa
        geoms += gg
        spec["sand"].append({"geom": name, "soil": soil, "label": label})
    bedrock = zmin_all - 0.20
    body = header("w05_beach", robot, meshes, 30, 32, assets, spec) + f"""  <worldbody>
    <light pos="0 0 6" dir="0.3 0.2 -1" directional="true" diffuse="0.9 0.85 0.75"/>
    <geom name="bedrock" type="plane" pos="0 0 {bedrock:.4f}" size="0 0 0.05" rgba="0.35 0.32 0.28 1" {contact(0.8)}/>
    <geom name="start_pad" type="box" pos="-0.5 0 -0.25" size="2.5 {HY} 0.25" material="pad_mat" {contact(0.8)}/>
{geoms}{posts(np.arange(2.0, 62.1, 2.0), HY - 0.2, lambda x, y: float(h(x, y)))}  </worldbody>
</mujoco>
"""
    notes = (f"dunes {float(h(np.arange(2, 62, .05)[None], ys[:, None]).max()):+.2f}..{zmin_all:+.2f} m, "
             f"bedrock at {bedrock:.2f} m")
    return body, notes


# ============================================================================ puddles
PUDDLES = [  # cx, cy, rx, ry, depth [m]
    (6.0, 0.0, 1.2, 0.9, 0.05), (10.0, 0.6, 1.6, 1.1, 0.10), (14.5, -0.3, 2.2, 1.4, 0.16),
    (19.0, 0.2, 1.0, 1.0, 0.08), (23.0, 0.0, 2.8, 1.8, 0.24), (28.0, -0.8, 1.5, 1.2, 0.12),
    (28.8, 1.1, 1.0, 0.8, 0.06), (33.5, 0.0, 3.5, 1.9, 0.20), (38.5, 0.4, 1.2, 1.2, 0.22),
    (43.0, -0.2, 2.0, 1.6, 0.14),
]


def puddles(seed, robot, meshes):
    rng = np.random.default_rng(seed)
    X0, X1, HY, LEVEL = -3.0, 50.0, 3.0, -0.004
    xs = np.arange(X0, X1 + 1e-9, RES)
    ys = np.arange(-HY, HY + 1e-9, RES)
    XX, YY = np.meshgrid(xs, ys)
    Z = 0.004 * np.sin(XX * 3.1) * np.sin(YY * 2.3)                    # slightly uneven mud track
    rough = rng.normal(0, 1, Z.shape)
    k = np.ones(5) / 5                                                   # smooth the floor noise
    rough = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, rough)
    rough = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, rough)
    water, boxes = [], []
    for i, (cx, cy, rx, ry, dep) in enumerate(PUDDLES):
        rho2 = ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2
        inside = np.clip(1 - rho2, 0.0, None)
        bowl = np.where(rho2 < 1, -dep * inside ** 0.8 + 0.012 * rough * inside, 0.0)
        Z = np.minimum(Z, bowl)
        x0, x1, y0, y1 = cx - rx, cx + rx, cy - ry, cy + ry
        water.append({"level": LEVEL, "rect": [round(x0, 3), round(x1, 3), round(y0, 3), round(y1, 3)],
                      "label": f"water (puddle {i + 1}, {int(dep * 100)} cm)"})
        # water surface: a thin translucent sheet at the water level (the rim hides its edge)
        boxes.append(f'    <geom name="water_{i + 1}" type="ellipsoid" pos="{cx} {cy} {LEVEL:.4f}" '
                     f'size="{rx * 0.995:.3f} {ry * 0.995:.3f} 0.0015" '
                     f'rgba="0.22 0.45 0.72 0.6" contype="0" conaffinity="0"/>\n')
    aa, gg = hfield_xml("mud_track", X0, X1, -HY, HY, Z, "0.40 0.34 0.27 1", collide=True, mu=0.6, base=0.3)
    spec = {"name": "puddles", "water": water}
    body = header("w06_puddles", robot, meshes, 23, 28, aa, spec) + f"""  <worldbody>
    <light pos="0 0 6" dir="0.3 0.2 -1" directional="true"/>
    <geom name="side_ground" type="plane" pos="0 0 -0.35" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>
{gg}{''.join(boxes)}{posts(np.arange(0.0, 50.1, 2.0), HY - 0.15, lambda x, y: 0.0)}  </worldbody>
</mujoco>
"""
    return body, f"{len(PUDDLES)} puddles, depths " + ", ".join(f"{int(p[4] * 100)}" for p in PUDDLES) + " cm"



# ============================================================================ w07 banked U-turn
def banked_uturn(seed, robot, meshes):
    """Parking-garage style: straight A along y=0 climbing 12 %, a 180 deg turn (R 6 m) banked 15 deg
    toward the inside at the top, straight B along y=12 coming back down. 0.45 m walls both sides."""
    L, R, W, WALL, WALL_H, SLOPE, BANK = 24.0, 6.0, 3.2, 0.30, 0.45, 0.12, math.radians(15)
    TOP = (L - 2.0 - 2.0) * SLOPE                      # climb from x=2 to x=L-2
    res = 0.08
    xs, ys, (X, Y) = grid(-5.0, L + R + W / 2 + WALL + 0.6, -W / 2 - WALL - 0.6, 2 * R + W / 2 + WALL + 0.6, res)
    H = np.clip((X - 2.0) * SLOPE, 0.0, TOP)
    bankw = smoothstep(L - 6.0, L, X)
    # signed distance toward the inside of the loop
    inA, inB = (X <= L) & (Y < R), (X <= L) & (Y >= R)
    d = np.where(inA, Y, np.where(inB, 2 * R - Y, R - np.hypot(X - L, Y - R)))
    H = np.where(X > L, TOP, H)
    bankw = np.where(X > L, 1.0, bankw)
    track = H - math.tan(BANK) * bankw * d
    edge_out = H - math.tan(BANK) * bankw * (-W / 2)
    edge_in = H - math.tan(BANK) * bankw * (W / 2)
    Z = np.where(np.abs(d) <= W / 2, track, 0.0)
    wall_o = (d < -W / 2) & (d >= -W / 2 - WALL)
    wall_i = (d > W / 2) & (d <= W / 2 + WALL)
    Z = np.where(wall_o, edge_out + WALL_H, Z)
    Z = np.where(wall_i, edge_in + WALL_H, Z)
    Z = np.where(X < -4.0, np.where(np.abs(d) <= W / 2 + WALL, Z, 0.0), Z)
    aa, gg = hfield_xml("garage", xs[0], xs[-1], ys[0], ys[-1], Z, "0.55 0.55 0.57 1", True, mu=0.8, base=0.5)
    pitch = lambda x: math.atan(SLOPE) if 2.0 < x < L - 2.0 else 0.0  # noqa: E731  (both straights rise with x)
    lines = "".join(  # painted centre-line dashes on straights A and B
        f'    <geom name="dash_{side}_{i}" type="box" pos="{x:.2f} {yc:.2f} {float(np.clip((x - 2) * SLOPE, 0, TOP)) + 0.004:.4f}" '
        f'quat="{math.cos(-pitch(x) / 2):.6f} 0 {math.sin(-pitch(x) / 2):.6f} 0" '
        f'size="0.4 0.04 0.002" rgba="0.95 0.85 0.2 1" contype="0" conaffinity="0"/>\n'
        for side, yc in ((0, 0.0), (1, 2 * R)) for i, x in enumerate(np.arange(-2.0, L - 6.5, 2.0)))
    xml = header("w07_banked_uturn", robot, meshes, L / 2, 18, aa) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.6" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + gg + lines)
    return xml, f"climb {TOP:.2f} m at {SLOPE * 100:.0f} %, turn radius {R} m banked {math.degrees(BANK):.0f} deg, track {W} m"


# ============================================================================ w08 cobblestone
def cobblestone(seed, robot, meshes):
    rng = np.random.default_rng(seed + 8)
    X0, X1, HY, START, res = -3.0, 32.0, 2.0, 2.0, 0.02
    xs, ys, (X, Y) = grid(X0, X1, -HY, HY, res)
    MORTAR = -0.045
    Z = np.full(X.shape, MORTAR)
    # rows across y, each with its own stone width; stones of random length, staggered
    yb, y = [], -HY
    while y < HY:
        w = rng.uniform(0.11, 0.14)
        yb.append((y, min(y + w, HY)))
        y += w + rng.uniform(0.015, 0.025)
    missing = sunk = 0
    for (ya, yb_) in yb:
        rows = (Y[:, 0] >= ya) & (Y[:, 0] < yb_)
        if not rows.any():
            continue
        xb, x = [], START + rng.uniform(0, 0.1)
        while x < X1:
            ln = rng.uniform(0.14, 0.20)
            xb.append((x, min(x + ln, X1)))
            x += ln + rng.uniform(0.015, 0.025)
        for (xa, xe) in xb:
            cols = (X[0] >= xa) & (X[0] < xe)
            if not cols.any():
                continue
            sub = np.ix_(rows, cols)
            u = (X[sub] - (xa + xe) / 2) / ((xe - xa) / 2)
            v = (Y[sub] - (ya + yb_) / 2) / ((yb_ - ya) / 2)
            r = rng.random()
            if r < 0.05:                                # missing stone: a pit
                Z[sub] = MORTAR - 0.02
                missing += 1
                continue
            h = rng.uniform(0.03, 0.06) + (rng.uniform(-0.015, 0.0) if r < 0.15 else 0.0)
            sunk += r < 0.15
            dome = np.clip(1 - (np.abs(u) ** 4 + np.abs(v) ** 4), 0, 1) ** 0.35
            Z[sub] = np.maximum(Z[sub], MORTAR + h * dome)
    Z = np.where(X < START, 0.0, Z)                     # smooth start pad at the stones' mean top
    aa, gg = hfield_xml("cobbles", X0, X1, -HY, HY, Z, "0.50 0.48 0.45 1", True, mu=0.7, base=0.2)
    xml = header("w08_cobblestone", robot, meshes, 15, 18, aa) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.15" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + gg + posts(np.arange(0.0, 32.1, 2.0), HY - 0.1, lambda x, y: 0.0))
    return xml, f"{len(yb)} stone rows, {missing} missing (pits), {sunk} sunken stones; 2 cm grid"


# ============================================================================ w09 forest trail
def forest_trail(seed, robot, meshes):
    rng = np.random.default_rng(seed + 9)
    ph = rng.uniform(0, 2 * math.pi, 6)
    X0, X1, HY = -3.0, 50.0, 3.0
    SIDE = math.tan(math.radians(5))

    def surf(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        s = smoothstep(1.0, 4.0, x)
        und = 0.05 * np.sin(2 * np.pi * x / 7.0 + ph[0]) + 0.02 * np.sin(2 * np.pi * (x + 0.6 * y) / 1.7 + ph[1])
        berm = 0.18 * smoothstep(1.5, 2.3, np.abs(y))
        return s * (und + SIDE * y) + berm

    xs, ys, (X, Y) = grid(X0, X1, -HY, HY)
    Z = surf(X, Y) + 0.006 * rng.normal(size=X.shape)
    aa, gg = hfield_xml("dirt", X0, X1, -HY, HY, Z, "0.40 0.31 0.21 1", True, mu=0.7, base=0.3,
                        contact_attr=contact(0.7, solref="0.025 1"))
    parts = []
    for i in range(16):                                  # roots: 3-8 cm thick, crossing at an angle
        x = rng.uniform(4, 48)
        r = rng.uniform(0.015, 0.04)
        half = rng.uniform(0.4, 1.1)
        yaw = math.radians(90 + rng.uniform(-60, 60))
        y = rng.uniform(-0.8, 0.8)
        z = float(surf(x, y)) + 0.4 * r
        parts.append(f'    <geom name="root_{i}" type="capsule" size="{r:.3f} {half:.3f}" pos="{x:.2f} {y:.2f} {z:.4f}" '
                     f'quat="{quat_zy(yaw, math.pi / 2)}" rgba="0.33 0.24 0.16 1" {contact(0.5)}/>\n')
    for i in range(22):                                  # half-buried rocks
        x, y = rng.uniform(4, 48), rng.uniform(-1.4, 1.4)
        sx, sy, sz = rng.uniform(0.06, 0.15), rng.uniform(0.05, 0.12), rng.uniform(0.04, 0.09)
        z = float(surf(x, y)) - 0.35 * sz
        parts.append(f'    <geom name="rock_{i}" type="ellipsoid" size="{sx:.3f} {sy:.3f} {sz:.3f}" pos="{x:.2f} {y:.2f} {z:.4f}" '
                     f'quat="{quat_z(rng.uniform(0, math.pi))}" rgba="0.48 0.47 0.44 1" {contact(0.6)}/>\n')
    for i, x in enumerate(np.arange(1.0, 50.0, 2.6)):    # trees beside the trail
        for side in (-1, 1):
            y = side * rng.uniform(2.1, 2.8)
            r = rng.uniform(0.12, 0.28)
            x = float(x + rng.uniform(-0.8, 0.8))
            z = float(surf(x, y))
            parts.append(f'    <geom name="tree_{i}_{side}" type="cylinder" size="{r:.3f} 2.0" pos="{x:.2f} '
                         f'{y:.2f} {z + 1.9:.3f}" rgba="0.30 0.22 0.15 1" {contact(0.6)}/>\n'
                         f'    <geom name="crown_{i}_{side}" type="ellipsoid" size="1.1 1.1 1.4" pos="{x:.2f} {y:.2f} {z + 4.6:.3f}" '
                         f'rgba="0.20 0.42 0.20 1" contype="0" conaffinity="0"/>\n')
    bx, by = 31.0, 0.2                                   # fallen branch: loose, 8 kg
    bz = float(surf(bx, by)) + 0.06
    branch = (f'    <body name="fallen_branch" pos="{bx} {by} {bz:.3f}" quat="{quat_zy(math.radians(70), math.pi / 2)}">\n'
              f'      <freejoint/>\n      <geom name="branch" type="capsule" size="0.05 1.2" mass="8" rgba="0.36 0.26 0.17 1" '
              f'priority="3" condim="4" friction="0.6 0.02 0.005" contype="1" conaffinity="1"/>\n'
              f'      <geom name="branch_twig" type="capsule" size="0.02 0.35" pos="0.25 0 0.4" quat="0.92 0.38 0 0" mass="0.6" '
              f'rgba="0.36 0.26 0.17 1" priority="3" condim="4" friction="0.6 0.02 0.005" contype="1" conaffinity="1"/>\n'
              f'    </body>\n')
    xml = header("w09_forest_trail", robot, meshes, 24, 26, aa) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.6" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + gg + "".join(parts) + branch)
    return xml, "5 deg side slope, 16 roots, 22 rocks, loose 8 kg branch at x=31"


# ============================================================================ w10 gravel road
def gravel_road(seed, robot, meshes):
    rng = np.random.default_rng(seed + 10)
    X0, X1, HY = -3.0, 60.0, 2.5
    RUT_Y, RUT_W, RUT_D, CROWN = 0.8, 0.4, 0.05, 0.06

    def surf(X, Y, noise):
        crown = CROWN * (1 - (Y / HY) ** 2) - CROWN
        rut = sum(-RUT_D * np.cos(np.clip((Y - s * RUT_Y) / (RUT_W / 2), -1, 1) * np.pi / 2) ** 2
                  * (np.abs(Y - s * RUT_Y) < RUT_W / 2) for s in (-1, 1))
        return smoothstep(1.0, 4.0, X) * (crown + rut) + noise

    bands = [(-HY, -1.0, "gravel_loose", "loose gravel", "0.55 0.52 0.47 1"),
             (-1.0, -0.6, "gravel_packed", "packed wheel rut", "0.46 0.43 0.39 1"),
             (-0.6, 0.6, "gravel_loose", "loose gravel (crown)", "0.57 0.54 0.49 1"),
             (0.6, 1.0, "gravel_packed", "packed wheel rut", "0.46 0.43 0.39 1"),
             (1.0, HY, "gravel_loose", "loose gravel", "0.55 0.52 0.47 1")]
    xs = np.arange(X0, X1 + 1e-9, RES)
    yall = np.arange(-HY, HY + 1e-9, RES)
    noise_all = 0.004 * rng.normal(size=(len(yall), len(xs)))
    assets = geoms = ""
    spec = {"name": "gravel", "sand": []}
    for i, (ya, yb, soil, label, rgba) in enumerate(bands):
        sel = (yall >= ya - 1e-9) & (yall <= yb + 1e-9)
        Xg, Yg = np.meshgrid(xs, yall[sel])
        Z = surf(Xg, Yg, noise_all[sel] * (soil == "gravel_loose"))
        a, g = hfield_xml(f"gravel_{i}", X0, X1, ya, yb, Z, rgba, collide=False, base=0.05)
        assets += a
        geoms += g
        spec["sand"].append({"geom": f"gravel_{i}", "soil": soil, "label": label})
    xml = header("w10_gravel_road", robot, meshes, 28, 30, assets, spec) + footer(
        f'    <geom name="hard_base" type="plane" pos="0 0 -0.16" size="0 0 0.05" rgba="0.35 0.33 0.30 1" {contact(0.8)}/>\n'
        + geoms + posts(np.arange(0.0, 60.1, 2.0), HY + 0.1, lambda x, y: -CROWN))
    return xml, "crowned road, ruts at y=+-0.8 m (5 cm deep, packed), loose gravel elsewhere, hard base 16 cm down"


# ============================================================================ w11 grass with hidden holes
def grass_holes(seed, robot, meshes):
    rng = np.random.default_rng(seed + 11)
    ph = rng.uniform(0, 2 * math.pi, 6)
    X0, X1, HY = -3.0, 45.0, 4.0
    xs, ys, (X, Y) = grid(X0, X1, -HY, HY)
    s = smoothstep(1.0, 4.0, X)
    base = s * (0.05 * np.sin(2 * np.pi * X / 6.5 + ph[0]) * np.cos(2 * np.pi * Y / 9 + ph[1])
                + 0.025 * np.sin(2 * np.pi * (X * 0.8 + Y * 0.6) / 2.3 + ph[2])
                + 0.012 * np.sin(2 * np.pi * (X * 0.3 - Y) / 0.7 + ph[3]))
    holes, Zc = [], base.copy()
    for i in range(14):
        on_line = i % 3 == 0
        cx = rng.uniform(4, 43)
        cy = rng.uniform(-0.25, 0.25) if on_line else rng.uniform(-3.2, 3.2)
        r = rng.uniform(0.10, 0.25)
        dep = rng.uniform(0.10, 0.15)
        rr = np.hypot(X - cx, Y - cy)
        Zc = np.where(rr < r, np.minimum(Zc, base - dep * smoothstep(r, r - 0.04, rr)), Zc)
        holes.append((round(cx, 2), round(cy, 2), round(r, 2), round(dep, 2)))
    grass = contact(0.55, roll=0.015, solref="0.035 1.1", solimp="0.85 0.95 0.01")
    a1, g1 = hfield_xml("grass_ground", X0, X1, -HY, HY, Zc, "0.30 0.45 0.20 1", True, base=0.3, group=3,
                        contact_attr=grass)
    a2, g2 = hfield_xml("grass_cover", X0, X1, -HY, HY, base + 0.008, "0.33 0.55 0.22 1", False, base=0.05)
    xml = header("w11_grass_holes", robot, meshes, 21, 24, a1 + a2) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.4" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + g1 + g2 + posts(np.arange(0.0, 45.1, 3.0), HY - 0.1, lambda x, y: 0.05))
    on = [h for h in holes if abs(h[1]) < 0.3]
    return xml, (f"14 hidden holes (the visible grass hides them); {len(on)} on the centre line at x = "
                 + ", ".join(str(h[0]) for h in sorted(on)))


# ============================================================================ w12 muddy farm track
def mud_farm_track(seed, robot, meshes):
    rng = np.random.default_rng(seed + 12)
    X0, X1, HY = -3.0, 55.0, 2.5
    RUT_Y, RUT_W, RUT_D, RIDGE = 0.9, 0.5, 0.10, 0.05
    chunks = [(X0, 10.0, "mud_firm"), (10.0, 18.0, "mud"), (18.0, 24.0, "mud_firm"),
              (24.0, 36.0, "mud"), (36.0, 42.0, "mud_firm"), (42.0, X1, "mud")]
    colors = {"mud": "0.29 0.21 0.14 1", "mud_firm": "0.42 0.33 0.23 1"}

    def surf(X, Y):
        s = smoothstep(1.0, 4.0, X)
        rut = sum(-RUT_D * np.cos(np.clip((Y - k * RUT_Y) / (RUT_W / 2), -1, 1) * np.pi / 2) ** 2
                  * (np.abs(Y - k * RUT_Y) < RUT_W / 2) for k in (-1, 1))
        ridge = RIDGE * np.cos(np.clip(Y / 0.45, -1, 1) * np.pi / 2) ** 2
        wav = 0.02 * np.sin(2 * np.pi * X / 3.3) * np.sin(2 * np.pi * Y / 2.9 + 1)
        return s * (rut + ridge + wav)

    assets = geoms = water_vis = ""
    spec = {"name": "mud", "sand": [], "water": []}
    for i, (xa, xb, soil) in enumerate(chunks):
        xs = np.arange(xa, xb + 1e-9, RES)
        ys = np.arange(-HY, HY + 1e-9, RES)
        Xg, Yg = np.meshgrid(xs, ys)
        Z = surf(Xg, Yg) + 0.006 * rng.normal(size=Xg.shape)
        a, g = hfield_xml(f"mud_{i}", xa, xb, -HY, HY, Z, colors[soil], collide=False, base=0.05)
        assets += a
        geoms += g
        spec["sand"].append({"geom": f"mud_{i}", "soil": soil,
                             "label": "deep sticky mud" if soil == "mud" else "firm mud"})
        if soil == "mud":                                    # water standing in both ruts
            for k in (-1, 1):
                lvl = -RUT_D + 0.06
                x0w, x1w = xa + 0.6, xb - 0.6
                spec["water"].append({"level": lvl, "rect": [x0w, x1w, k * RUT_Y - RUT_W / 2, k * RUT_Y + RUT_W / 2],
                                      "label": "muddy water in the rut"})
                water_vis += (f'    <geom name="rutwater_{i}_{k}" type="box" pos="{(x0w + x1w) / 2:.2f} {k * RUT_Y:.2f} {lvl:.3f}" '
                              f'size="{(x1w - x0w) / 2:.2f} {RUT_W / 2 - 0.03:.2f} 0.0015" rgba="0.36 0.30 0.20 0.75" '
                              f'contype="0" conaffinity="0"/>\n')
    xml = header("w12_mud_farm_track", robot, meshes, 26, 28, assets, spec) + footer(
        f'    <geom name="hardpan" type="plane" pos="0 0 -0.20" size="0 0 0.05" rgba="0.30 0.25 0.20 1" {contact(0.7)}/>\n'
        + geoms + water_vis + posts(np.arange(0.0, 55.1, 2.0), HY + 0.1, lambda x, y: 0.0))
    return xml, "tractor ruts 10 cm at y=+-0.9 (water in them in the deep sections), centre ridge, deep mud at 10-18, 24-36, 42-55 m"


# ============================================================================ w13 warehouse
def warehouse(seed, robot, meshes):
    rng = np.random.default_rng(seed + 13)
    epoxy = contact(0.40, roll=0.004, tors=0.01)
    parts = []
    k = 0
    for i, x in enumerate(np.arange(-4.0, 40.0, 4.0)):        # floor slabs with 1.5 cm expansion joints
        for j, y in enumerate((-6.0, -2.0, 2.0)):
            parts.append(f'    <geom name="slab_{i}_{j}" type="box" pos="{x + 2:.3f} {y + 2:.3f} -0.075" '
                         f'size="{2 - 0.0075:.4f} {2 - 0.0075:.4f} 0.075" rgba="0.58 0.60 0.62 1" {epoxy}/>\n')
    for x0, x1 in ((3.0, 14.0), (17.0, 30.0)):              # racks; main aisle 1.8 m, cross aisle at 14-17
        for side in (-1, 1):
            yc = side * (0.9 + 0.5)
            parts.append(f'    <geom name="rack_{x0:.0f}_{side}" type="box" pos="{(x0 + x1) / 2} {yc} 1.2" '
                         f'size="{(x1 - x0) / 2} 0.5 1.2" rgba="0.20 0.35 0.65 1" {contact(0.5)}/>\n')
            for xb in np.arange(x0, x1 + 0.1, 2.7):        # orange uprights (visual)
                parts.append(f'    <geom name="upr_{k}" type="box" pos="{xb:.2f} {side * 0.92:.2f} 1.21" size="0.04 0.03 1.21" '
                             f'rgba="0.95 0.45 0.10 1" contype="0" conaffinity="0"/>\n')
                k += 1
    for x in np.arange(-3.5, 31.0, 1.0):                    # yellow aisle lines (paint)
        for side in (-1, 1):
            parts.append(f'    <geom name="line_{k}" type="box" pos="{x:.2f} {side * 0.85:.2f} 0.0006" size="0.45 0.03 0.0006" '
                         f'rgba="0.95 0.80 0.10 1" contype="0" conaffinity="0"/>\n')
            k += 1
    # dock leveller: 2 m steel plate rising 0.15 m, then a 2 cm lip onto the dock platform
    ang = math.atan2(0.15, 2.0)
    parts.append(f'    <geom name="leveller" type="box" pos="33.0 0 {0.075 - 0.01:.3f}" quat="{math.cos(-ang / 2):.6f} 0 '
                 f'{math.sin(-ang / 2):.6f} 0" size="{1.0 / math.cos(ang) + 0.02:.3f} 1.0 0.012" rgba="0.35 0.37 0.40 1" '
                 f'{contact(0.6)}/>\n')
    parts.append(f'    <geom name="dock" type="box" pos="37.0 0 0.085" size="3.0 2.0 0.085" rgba="0.50 0.50 0.48 1" {contact(0.7)}/>\n')
    bodies = []
    pallets = [(6.5, 0.45, 0.25), (11.0, -0.5, -0.4), (15.5, 2.5, 1.57), (16.0, -3.0, 0.1), (21.0, 0.0, 1.45),
               (26.5, -0.35, 0.6), (31.5, 1.0, 0.0)]
    for i, (x, y, yaw) in enumerate(pallets):               # EUR pallets, 25 kg, loose
        bodies.append(f'    <body name="pallet_{i}" pos="{x} {y} 0.074" quat="{quat_z(yaw)}">\n      <freejoint/>\n'
                      f'      <geom name="pallet_{i}" type="box" size="0.6 0.4 0.072" mass="25" rgba="0.72 0.58 0.38 1" '
                      f'priority="3" condim="3" friction="0.45 0.01 0.001" contype="1" conaffinity="1"/>\n    </body>\n')
    for i in range(6):                                      # loose cartons (clear of the pallets)
        while True:
            x, y = rng.uniform(4, 30), rng.choice([-1, 1]) * rng.uniform(0.2, 0.6)
            if all(math.hypot(x - px, y - py) > 1.1 for px, py, _ in pallets):
                break
        bodies.append(f'    <body name="carton_{i}" pos="{x:.2f} {y:.2f} 0.151" quat="{quat_z(rng.uniform(0, 3))}">\n      <freejoint/>\n'
                      f'      <geom name="carton_{i}" type="box" size="0.2 0.15 0.15" mass="3" rgba="0.70 0.55 0.35 1" '
                      f'priority="3" condim="3" friction="0.5 0.01 0.001" contype="1" conaffinity="1"/>\n    </body>\n')
    xml = header("w13_warehouse", robot, meshes, 18, 22, "") + footer(
        f'    <geom name="subfloor" type="plane" pos="0 0 -0.2" size="0 0 0.05" rgba="0.3 0.3 0.3 1" {contact(0.8)}/>\n'
        + "".join(parts) + "".join(bodies))
    return xml, "epoxy floor mu 0.40, 1.8 m aisle (racks 3-14, 17-30 m), 7 loose 25 kg pallets, dock ramp at 32-34 m with 2 cm lip"


# ============================================================================ w14 black ice
def black_ice(seed, robot, meshes):
    rng = np.random.default_rng(seed + 14)
    X0, X1, HY, CELL = -4.0, 64.0, 3.0, 0.25
    nx, ny = int(round((X1 - X0) / CELL)), int(round(2 * HY / CELL))
    cx = X0 + (np.arange(nx) + 0.5) * CELL
    cy = -HY + (np.arange(ny) + 0.5) * CELL
    XX, YY = np.meshgrid(cx, cy)
    mat = np.zeros((ny, nx), int)
    patches = []
    for i in range(12):
        px = 6 + i * 4.8 + rng.uniform(-1.0, 1.0)
        kind = ["centre", "split_left", "split_right", "wide"][i % 4]
        rx, ry = rng.uniform(0.8, 2.6), rng.uniform(0.5, 1.4)
        py = {"centre": rng.uniform(-0.3, 0.3), "split_left": 0.9, "split_right": -0.9, "wide": 0.0}[kind]
        if kind == "wide":
            ry = 2.6
        wob = 1 + 0.25 * np.sin(np.arctan2(YY - py, XX - px) * 3 + rng.uniform(0, 6))
        inside = ((XX - px) / rx) ** 2 + ((YY - py) / ry) ** 2 < wob
        if kind.startswith("split"):                         # one wheel side only: split-mu
            inside &= (YY > 0.02) if kind == "split_left" else (YY < -0.02)
        mat[inside] = 1
        patches.append((round(px, 1), kind))
    mats = {0: ("0.22 0.22 0.23 1", contact(0.9)),
            1: ("0.27 0.30 0.35 1", contact(0.08, roll=0.002, tors=0.005))}
    tiles, n = merged_tiles(mat, X0, -HY, CELL, mats, prefix="road")
    dashes = "".join(f'    <geom name="dash_{i}" type="box" pos="{x:.1f} 0 0.0005" size="0.75 0.05 0.0005" rgba="0.95 0.95 0.9 1" '
                     f'contype="0" conaffinity="0"/>\n' for i, x in enumerate(np.arange(0.0, 64.0, 4.0)))
    edges = "".join(f'    <geom name="edge_{s}" type="box" pos="30 {s * (HY - 0.1):.2f} 0.0005" size="34 0.05 0.0005" '
                    f'rgba="0.95 0.95 0.9 1" contype="0" conaffinity="0"/>\n' for s in (-1, 1))
    xml = header("w14_black_ice", robot, meshes, 30, 32, "") + footer(
        f'    <geom name="verge" type="plane" pos="0 0 -0.02" size="0 0 0.05" rgba="0.30 0.40 0.22 1" {contact(0.6)}/>\n'
        + tiles + dashes + edges)
    return xml, (f"{n} road tiles; ice mu 0.08 vs asphalt 0.9; patches at x = "
                 + ", ".join(f"{p[0]}({p[1]})" for p in patches))


# ============================================================================ w15 snow
def snow(seed, robot, meshes):
    rng = np.random.default_rng(seed + 15)
    X0, X1, HY = 2.0, 50.0, 3.0
    TRACK_Y, TRACK_W = 0.75, 0.35

    def depth(X, Y):
        s = smoothstep(2.0, 3.0, X)
        fresh = 0.10 + 0.015 * np.sin(2 * np.pi * X / 4.1) * np.sin(2 * np.pi * Y / 3.3)
        drift1 = 0.18 * np.exp(-((X - 18.0) / 0.8) ** 2)                               # across the track
        drift2 = 0.12 * np.exp(-((X - 0.6 * Y - 36.0) / 0.7) ** 2)                     # diagonal
        intrack = sum((np.abs(Y - k * TRACK_Y) < TRACK_W / 2) for k in (-1, 1)).astype(bool)
        d = np.where(intrack, 0.03 + 0.4 * (drift1 + drift2), fresh + drift1 + drift2)
        return s * d

    bands = [(-HY, -TRACK_Y - TRACK_W / 2, "snow_fresh", "fresh snow"),
             (-TRACK_Y - TRACK_W / 2, -TRACK_Y + TRACK_W / 2, "snow_packed", "packed snow (old track)"),
             (-TRACK_Y + TRACK_W / 2, TRACK_Y - TRACK_W / 2, "snow_fresh", "fresh snow"),
             (TRACK_Y - TRACK_W / 2, TRACK_Y + TRACK_W / 2, "snow_packed", "packed snow (old track)"),
             (TRACK_Y + TRACK_W / 2, HY, "snow_fresh", "fresh snow")]
    xs = np.arange(X0, X1 + 1e-9, RES)
    yall = np.round(np.arange(-HY, HY + 1e-9, RES), 4)
    assets = geoms = ""
    spec = {"name": "snow", "sand": []}
    for i, (ya, yb, soil, label) in enumerate(bands):
        ya, yb = round(ya / RES) * RES, round(yb / RES) * RES
        sel = (yall >= ya - 1e-9) & (yall <= yb + 1e-9)
        Xg, Yg = np.meshgrid(xs, yall[sel])
        Z = depth(Xg, Yg) + 0.003 * rng.normal(size=Xg.shape) * (soil == "snow_fresh")
        rgba = "0.95 0.96 0.99 1" if soil == "snow_fresh" else "0.80 0.83 0.88 1"
        a, g = hfield_xml(f"snow_{i}", X0, X1, ya, yb, Z, rgba, collide=False, base=0.05)
        assets += a
        geoms += g
        spec["sand"].append({"geom": f"snow_{i}", "soil": soil, "label": label})
    xml = header("w15_snow", robot, meshes, 25, 28, assets, spec) + footer(
        f'    <geom name="frozen_ground" type="plane" pos="0 0 0" size="0 0 0.05" rgba="0.45 0.42 0.38 1" {contact(0.5)}/>\n'
        + geoms + posts(np.arange(2.0, 50.1, 2.0), HY + 0.1, lambda x, y: 0.0))
    return xml, "10 cm fresh snow on frozen ground (mu 0.5), packed old tracks at y=+-0.75, drifts at x=18 (across) and x~36 (diagonal)"


# ============================================================================ w16 stream crossing
def stream_crossing(seed, robot, meshes):
    rng = np.random.default_rng(seed + 16)
    X0, X1, HY, res = -3.0, 24.0, 6.0, 0.04
    CX0, CX1, BANK, LEVEL = 6.0, 14.0, 1.5, -0.05
    xs, ys, (X, Y) = grid(X0, X1, -HY, HY, res)
    u = (X - (CX0 + CX1) / 2) / ((CX1 - CX0) / 2 - BANK)
    bed = -0.15 - 0.10 * np.clip(1 - u ** 2, 0, 1)                                   # 10..20 cm deep
    into = np.minimum(smoothstep(CX0, CX0 + BANK, X), 1 - smoothstep(CX1 - BANK, CX1, X))
    Z = (1 - into) * 0.0 + into * bed
    Z += 0.02 * np.sin(2 * np.pi * Y / 5.3) * into                                     # bed meanders a little
    n_cob = 0
    for _ in range(int((CX1 - CX0) * 2 * HY * 6)):                                    # river cobbles
        cx, cy = rng.uniform(CX0 + 0.5, CX1 - 0.5), rng.uniform(-HY + 0.3, HY - 0.3)
        r, h = rng.uniform(0.06, 0.15), rng.uniform(0.03, 0.07)
        sl = (slice(max(0, int((cy - r + HY) / res)), int((cy + r + HY) / res) + 2),
              slice(max(0, int((cx - r - X0) / res)), int((cx + r - X0) / res) + 2))
        rr = np.hypot(X[sl] - cx, Y[sl] - cy) / r
        Z[sl] = np.maximum(Z[sl], np.where(rr < 1, Z[sl] + h * np.sqrt(np.clip(1 - rr ** 2, 0, 1)), Z[sl]))
        n_cob += 1
    wet_rock = contact(0.40, roll=0.006, solref="0.015 1")
    aa, gg = hfield_xml("riverbed", X0, X1, -HY, HY, Z, "0.38 0.36 0.32 1", True, base=0.3, contact_attr=wet_rock)
    spec = {"name": "stream", "water": [{
        "level": LEVEL, "rect": [CX0, CX1, -HY, HY], "label": "stream (current)",
        "flow": {"bed_geom": "riverbed", "dir": [0.0, -1.0], "U": 1.0, "h_ref": 0.20, "power": 7,
                 "unsteady": [[0.12, 7.3, 0.0], [0.06, 2.1, 1.0]]}}]}
    sheet = (f'    <geom name="water_surface" type="box" pos="{(CX0 + CX1) / 2} 0 {LEVEL:.3f}" size="{(CX1 - CX0) / 2:.2f} {HY:.2f} 0.0015" '
             f'rgba="0.25 0.48 0.70 0.55" contype="0" conaffinity="0"/>\n')
    arrows = "".join(f'    <geom name="flow_arrow_{i}" type="box" pos="{x:.1f} {y:.1f} {LEVEL + 0.004:.3f}" size="0.03 0.35 0.001" '
                     f'rgba="0.85 0.93 1 0.8" contype="0" conaffinity="0"/>\n'
                     f'    <geom name="flow_head_{i}" type="box" pos="{x:.1f} {y - 0.35:.1f} {LEVEL + 0.004:.3f}" quat="{quat_z(math.pi / 4)}" '
                     f'size="0.10 0.10 0.001" rgba="0.85 0.93 1 0.8" contype="0" conaffinity="0"/>\n'
                     for i, (x, y) in enumerate((x, y) for x in (8.0, 10.0, 12.0) for y in (-4.0, 3.5)))
    xml = header("w16_stream_crossing", robot, meshes, 10, 14, aa, spec) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.4" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + gg + sheet + arrows + posts(np.arange(0.0, 24.1, 2.0), 1.6, lambda x, y: float(
            np.interp(x, xs, Z[int((y + HY) / res)]))))
    return xml, (f"stream x={CX0}-{CX1} m, water 10-20 cm, {n_cob} cobbles, bed mu 0.40, current ~1.0 m/s toward -y "
                 "(+-12 %/7.3 s, +-6 %/2.1 s)")


# ============================================================================ w17 surface gauntlet
def surface_gauntlet(seed, robot, meshes):
    rng = np.random.default_rng(seed + 17)
    HY, SEG = 2.0, 5.0
    lap1 = ["asphalt", "wet_tile", "sand", "grass", "ice", "asphalt"]
    lap2 = list(rng.permutation(["wet_tile", "sand", "grass", "ice", "asphalt", "sand"]))
    seq = lap1 + lap2
    look = {"asphalt": ("0.22 0.22 0.23 1", contact(0.9)),
            "wet_tile": ("0.70 0.78 0.84 1", contact(0.35, roll=0.004, tors=0.01)),
            "grass": ("0.32 0.52 0.22 1", contact(0.55, roll=0.015, solref="0.035 1.1", solimp="0.85 0.95 0.01")),
            "ice": ("0.78 0.88 0.95 1", contact(0.08, roll=0.002, tors=0.005))}
    parts = [f'    <geom name="pad" type="box" pos="-0.5 0 -0.05" size="2.5 {HY} 0.05" rgba="{look["asphalt"][0]}" {look["asphalt"][1]}/>\n']
    assets = ""
    spec = {"name": "gauntlet", "sand": []}
    x = 2.0
    for i, kind in enumerate(seq):
        if kind == "sand":
            xs = np.arange(x, x + SEG + 1e-9, RES)
            ys = np.arange(-HY, HY + 1e-9, RES)
            Xg, Yg = np.meshgrid(xs, ys)
            Z = 0.004 * np.sin(2 * np.pi * (Xg + 0.3 * Yg) / 0.3)
            a, g = hfield_xml(f"sand_{i}", x, x + SEG, -HY, HY, Z, "0.86 0.76 0.55 1", False, base=0.05)
            assets += a
            parts.append(g)
            parts.append(f'    <geom name="sand_base_{i}" type="box" pos="{x + SEG / 2} 0 -0.20" size="{SEG / 2} {HY} 0.05" '
                         f'rgba="0.5 0.45 0.35 1" {contact(0.8)}/>\n')
            spec["sand"].append({"geom": f"sand_{i}", "soil": "dry_sand", "label": "sand"})
        else:
            rgba, catt = look[kind]
            parts.append(f'    <geom name="seg_{i}_{kind}" type="box" pos="{x + SEG / 2} 0 -0.05" size="{SEG / 2} {HY} 0.05" '
                         f'rgba="{rgba}" {catt}/>\n')
        x += SEG
    parts.append(f'    <geom name="runout" type="box" pos="{x + 5} 0 -0.05" size="5 {HY} 0.05" rgba="{look["asphalt"][0]}" '
                 f'{look["asphalt"][1]}/>\n')
    for s in (-1, 1):
        parts.append(f'    <geom name="shoulder_{s}" type="box" pos="{(x + 7) / 2} {s * (HY + 1.0)} -0.06" size="{(x + 13) / 2} 1.0 0.05" '
                     f'rgba="0.35 0.42 0.28 1" {contact(0.6)}/>\n')
    xml = header("w17_surface_gauntlet", robot, meshes, 32, 36, assets, spec) + footer(
        f'    <geom name="under" type="plane" pos="0 0 -0.5" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + "".join(parts) + posts(np.arange(2.0, x + 0.1, SEG), HY + 0.1, lambda a, b: 0.0, every_other=False))
    return xml, "5 m segments from x=2: " + " > ".join(seq) + " > asphalt run-out"


# ============================================================================ w18 knockables
KNOCK = {  # kind: (geom xml template with {p} = common contact attrs, half-height, mass note)
    "cone":      ("cone",),
    "carton":    ('<geom type="box" size="0.125 0.09 0.05" mass="0.35" rgba="0.72 0.57 0.38 1" friction="0.5 0.01 0.001" {p}/>', 0.05),
    "crate":     ('<geom type="box" size="0.20 0.15 0.05" mass="0.9" rgba="0.15 0.45 0.75 1" friction="0.4 0.01 0.001" {p}/>', 0.05),
    "brick":     ('<geom type="box" size="0.1075 0.05 0.0325" mass="2.4" rgba="0.65 0.25 0.18 1" friction="0.7 0.01 0.001" {p}/>', 0.0325),
    "plank":     ('<geom type="box" size="0.60 0.05 0.0125" mass="2.0" rgba="0.78 0.62 0.40 1" friction="0.5 0.01 0.001" {p}/>', 0.0125),
    "bottle":    ('<geom type="capsule" size="0.035 0.08" quat="0.707107 0 0.707107 0" mass="0.55" rgba="0.55 0.80 0.95 0.9" '
                  'friction="0.5 0.005 0.0005" {p}/>', 0.035),
    "ball":      ('<geom type="sphere" size="0.033" mass="0.058" rgba="0.85 0.95 0.20 1" friction="0.6 0.005 0.0008" '
                  'solref="0.006 0.25" {p}/>', 0.033),
    "paintcan":  ('<geom type="cylinder" size="0.06 0.045" mass="0.40" rgba="0.80 0.80 0.82 1" friction="0.45 0.01 0.001" {p}/>', 0.045),
    "foam":      ('<geom type="box" size="0.15 0.10 0.04" mass="0.15" rgba="0.95 0.55 0.20 1" friction="0.8 0.02 0.002" {p}/>', 0.04),
    "sandbag":   ('<geom type="ellipsoid" size="0.20 0.125 0.05" mass="12" rgba="0.62 0.56 0.40 1" friction="0.9 0.02 0.005" {p}/>', 0.05),
}


def knockables(seed, robot, meshes):
    rng = np.random.default_rng(seed + 18)
    P = 'priority="3" condim="6" contype="1" conaffinity="1"'
    # traffic cone 10 cm: square rubber base + cone (inline convex mesh)
    nseg = 16
    cone_v = ["0 0 0.092"] + [f"{0.042 * math.cos(2 * math.pi * k / nseg):.4f} {0.042 * math.sin(2 * math.pi * k / nseg):.4f} 0.008"
                              for k in range(nseg)] + [f"{0.012 * math.cos(2 * math.pi * k / nseg):.4f} "
                                                       f"{0.012 * math.sin(2 * math.pi * k / nseg):.4f} 0.092" for k in range(nseg)]
    asset = f'    <mesh name="cone_mesh" vertex="{" ".join(cone_v)}"/>\n'

    def body(i, kind, x, y, yaw):
        if kind == "cone":
            g = (f'<geom type="box" size="0.05 0.05 0.004" pos="0 0 -0.046" mass="0.08" rgba="0.15 0.15 0.15 1" '
                 f'friction="0.8 0.01 0.001" {P}/>\n      <geom type="mesh" mesh="cone_mesh" pos="0 0 -0.05" mass="0.06" '
                 f'rgba="1 0.45 0.05 1" friction="0.6 0.01 0.001" {P}/>')
            hh = 0.05
        else:
            tpl, hh = KNOCK[kind]
            g = tpl.format(p=P)
        return (f'    <body name="{kind}_{i}" pos="{x:.3f} {y:.3f} {hh + 0.002:.4f}" quat="{quat_z(yaw)}">\n      <freejoint/>\n'
                f'      {g}\n    </body>\n')

    bodies, counts, i = [], {}, 0

    def add(kind, x, y, yaw=0.0):
        nonlocal i
        bodies.append(body(i, kind, x, y, yaw))
        counts[kind] = counts.get(kind, 0) + 1
        i += 1

    for k, x in enumerate(np.arange(3.0, 10.1, 1.5)):          # slalom cones
        add("cone", x, 0.4 if k % 2 else -0.4)
    for side in (-1, 1):                                        # gate 1: brick walls, exactly 1.0 m gap at x=13
        for k in range(9):
            add("brick", 13.0, side * (0.5 + 0.1075 + 0.002 + k * 0.22), math.pi / 2)
    kinds = ["carton", "crate", "brick", "bottle", "ball", "paintcan", "foam", "cone", "carton", "bottle", "foam", "plank"]
    placed = []
    while len(placed) < 44:                                     # random field 17-40 m, no initial overlaps
        kind = kinds[len(placed) % len(kinds)]
        rad = 0.62 if kind == "plank" else 0.26
        x, y = rng.uniform(17, 40), rng.uniform(-2.5, 2.5)
        if any(math.hypot(x - a, y - b) < rad + r2 for a, b, r2 in placed):
            continue
        placed.append((x, y, rad))
        add(kind, x, y, rng.uniform(0, math.pi))
    for side in (-1, 1):                                        # gate 2: sandbags + planks, 1.0 m gap at x=44
        for k in range(2):
            add("sandbag", 44.0, side * (0.5 + 0.2 + 0.005 + k * 0.45), math.pi / 2)
        add("plank", 43.35, side * (0.5 + 0.6 + 0.005), math.pi / 2)
    xml = header("w18_knockables", robot, meshes, 24, 28, asset) + footer(
        f'    <geom name="asphalt" type="plane" pos="0 0 0" size="0 0 0.05" material="pad_mat" {contact(0.9)}/>\n'
        + posts(np.arange(0.0, 52.1, 4.0), 3.2, lambda x, y: 0.0) + "".join(bodies))
    return xml, f"{i} loose objects (all <= 10 cm tall): " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))



# ============================================================================ w19 football field
# The final real-robot test is a 100 m dash "in an open ground (like a football field)" from a
# standing pose (problem statement), with "up to ~10 cm obstacles" that the organisers describe as
# gradual (bumpy road / pothole) and rare. Every number below that is NOT from those two sources is
# a DriveLab choice, listed in drivelab/document.md ("Assumptions"); change them here or by flag.
FIELD = {
    "mu": 0.55,               # grass friction: same grass contact as w11 (DriveLab author's value)
    "undulation_m": 0.02,     # long-wave unevenness amplitude (assumed)
    "n_bumps": 10, "bump_h": (0.05, 0.10), "bump_r": (0.5, 1.0),        # gradual humps (<= 10 cm)
    "n_holes": 10, "hole_d": (0.05, 0.10), "hole_r": (0.3, 0.6),        # gradual potholes (<= 10 cm)
    "lane_hw": 1.5,           # features are placed within +-1.5 m of the sprint line (assumed)
}


def football_field(seed, robot, meshes):
    rng = np.random.default_rng(seed + 19)
    ph = rng.uniform(0, 2 * math.pi, 4)
    X0, X1, HY = -5.0, 125.0, 4.0
    F = FIELD
    xs, ys, (X, Y) = grid(X0, X1, -HY, HY)
    start = smoothstep(2.0, 6.0, X)                            # flat standing start around the origin
    Z = start * F["undulation_m"] * (np.sin(2 * np.pi * X / 11.0 + ph[0]) * np.cos(2 * np.pi * Y / 7.0 + ph[1])
                                     + 0.5 * np.sin(2 * np.pi * (X + 0.7 * Y) / 4.3 + ph[2]))
    feats = []

    def place(n, hr, rr, sign, kind):
        for _ in range(n):
            h, r = rng.uniform(*hr), rng.uniform(*rr)
            while True:                                        # no overlaps: each feature stays <= 10 cm
                cx, cy = rng.uniform(10.0, 100.0), rng.uniform(-F["lane_hw"], F["lane_hw"])
                if all(math.hypot(cx - fx, cy - fy) > r + fr + 0.5 for _, fx, fy, _, fr in feats):
                    break
            rho = np.hypot(X - cx, Y - cy) / r
            bell = np.where(rho < 1, 0.5 * (1 + np.cos(np.pi * np.clip(rho, 0, 1))), 0.0)  # smooth, no edge
            feats.append((kind, round(cx, 1), round(cy, 2), round(h * 100), round(r, 2)))
            yield sign * h * bell

    for b in place(F["n_bumps"], F["bump_h"], F["bump_r"], +1, "bump"):
        Z = Z + b
    for b in place(F["n_holes"], F["hole_d"], F["hole_r"], -1, "hole"):
        Z = Z + b
    grass = contact(F["mu"], roll=0.015, solref="0.035 1.1", solimp="0.85 0.95 0.01")
    aa, gg = hfield_xml("pitch", X0, X1, -HY, HY, Z, "0.28 0.50 0.22 1", True, base=0.3, contact_attr=grass)
    lines = "".join(f'    <geom name="line_{int(x)}" type="box" pos="{x:.1f} 0 {float(Z[int(HY / RES), int((x - X0) / RES)]) + 0.012:.4f}" '
                    f'size="0.04 {HY - 0.3:.1f} 0.001" rgba="0.95 0.95 0.95 1" contype="0" conaffinity="0"/>\n'
                    for x in np.arange(0.0, 101.0, 10.0))                       # 10 m marks, 0 and 100 = start / finish
    xml = header("w19_football_field", robot, meshes, 50, 60, aa) + footer(
        f'    <geom name="side_ground" type="plane" pos="0 0 -0.3" size="0 0 0.05" material="pad_mat" {contact(0.8)}/>\n'
        + gg + lines)
    nb = sum(f[0] == "bump" for f in feats)
    return xml, (f"grass mu {F['mu']}, {nb} bumps + {len(feats) - nb} potholes (5-10 cm, cosine profile) within "
                 f"+-{F['lane_hw']} m of the line between x=10 and 100 m; 10 m marks; field to x={X1:.0f} m: "
                 + ", ".join(f"{k}@{x}" for k, x, *_ in sorted(feats, key=lambda f: f[1])))


WORLDS = [("w05_beach", beach), ("w06_puddles", puddles), ("w07_banked_uturn", banked_uturn),
          ("w08_cobblestone", cobblestone), ("w09_forest_trail", forest_trail), ("w10_gravel_road", gravel_road),
          ("w11_grass_holes", grass_holes), ("w12_mud_farm_track", mud_farm_track), ("w13_warehouse", warehouse),
          ("w14_black_ice", black_ice), ("w15_snow", snow), ("w16_stream_crossing", stream_crossing),
          ("w17_surface_gauntlet", surface_gauntlet), ("w18_knockables", knockables),
          ("w19_football_field", football_field)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "worlds"))
    ap.add_argument("--robot-xml", default=str(Path(__file__).resolve().parent.parent
                                                / "xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml"))
    ap.add_argument("--only", nargs="*", help="world name prefixes, e.g. w16 w18")
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--field-mu", type=float, default=None, help="w19 grass friction (default FIELD['mu'])")
    ap.add_argument("--check", action="store_true", help="also compile each world with mujoco and settle 0.5 s")
    a = ap.parse_args()
    if a.field_mu is not None:
        FIELD["mu"] = a.field_mu
    if a.list:
        for name, _ in WORLDS:
            print(name)
        return
    out = Path(a.out).expanduser()
    robot_xml = Path(a.robot_xml).expanduser()
    if not robot_xml.is_file():
        raise SystemExit(f"robot model not found: {robot_xml}  (pass --robot-xml)")
    out.mkdir(parents=True, exist_ok=True)
    robot = os.path.relpath(robot_xml, out)
    meshes = os.path.relpath(robot_xml.parent.parent / "meshes", out) + "/"
    bad = 0
    for name, fn in WORLDS:
        if a.only and not any(name.startswith(p) for p in a.only):
            continue
        xml, notes = fn(a.seed, robot, meshes)
        p = out / f"{name}.xml"
        p.write_text(xml)
        print(f"wrote {p.name:<26} {len(xml) / 1e6:4.1f} MB  {notes}")
        if a.check:
            try:
                import time
                import mujoco
                m = mujoco.MjModel.from_xml_path(str(p))
                d = mujoco.MjData(m)
                t0 = time.time()
                for _ in range(1000):                      # 0.5 s, robot unpowered: loads + settles?
                    mujoco.mj_step(m, d)
                media = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_TEXT, "drivelab_media") >= 0
                print(f"   ok: {m.ngeom} geoms, {m.nbody} bodies, {m.nhfield} heightfields, media {'yes' if media else 'no'}, "
                      f"0.5 s physics in {time.time() - t0:.2f} s, finite={bool(np.all(np.isfinite(d.qpos)))}")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print(f"   FAILED: {type(e).__name__}: {e}")
    print("restart DriveLab and pick the worlds from the dropdown" + (f"  ({bad} FAILED, paste the output)" if bad else ""))


if __name__ == "__main__":
    main()
