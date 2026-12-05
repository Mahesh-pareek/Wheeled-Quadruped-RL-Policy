"""Scene generation for DHAV-1W MuJoCo sim2sim / evaluation.

The robot model (``xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml``) is a
*robot-only* MJCF — no ground plane, skybox or scene lighting. Terrain lives in
wrapper **scene** files that ``<include>`` the robot and add the ground
(``scene_*.xml`` next to the robot, the MuJoCo Menagerie convention).

Kinds built here:

* **flat**   — a single infinite ground plane (the velocity-tracking battery).
* **drop**   — a flat deck ending in a vertical cliff of configurable height,
  landing floor at z=0: the landing probe
  (``eval_policy_dhav1w.py --terrain drop``).
* **stairs** — a flat start platform then an ascending staircase of configurable
  step **height** (the knob the eval harness sweeps), run, width and count. Each
  step is a solid box from the ground up to its tread, so the wheels get a real
  riser to climb.
* **uneven** — a flat plane studded with half-buried spheres (see below).
* **potholes** — a finite course with two smoothly concave, tiled depressions.

Scenes MUST sit next to the robot XML: MuJoCo resolves ``meshdir`` /
``texturedir`` relative to the *main* model file (the scene), not the included
one. The robot declares ``meshdir="../meshes/"``, so only a scene in the same
``xmls/`` directory resolves meshes. Hence every generated scene is written
into ``xmls/``.

CLI::

    # (re)generate the two static scenes
    python scripts/_scene_builder.py flat
    python scripts/_scene_builder.py stairs --step-height 0.08

    # mint a stair scene at a specific height (height in metres)
    python scripts/_scene_builder.py stairs --step-height 0.12 --n-steps 10

    # ... or at a specific height AND pitch (tread follows from the two)
    python scripts/_scene_builder.py stairs --step-height 0.35 --stair-angle 30

    # mint a 1.5 m drop scene
    python scripts/_scene_builder.py drop --drop-height 1.5
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

# Robots the scenes can wrap. Scenes are emitted alongside the robot XML so its
# ``meshdir="../meshes/"`` keeps resolving (see module docstring). ``dhav1w`` is
# the wheeled robot (default), ``dhav1`` the legged one.
_ASSETS_ROOT = Path(__file__).resolve().parents[3] / "xterra_loco" / "mjlab" / "assets"  # the repository's robot assets
ROBOTS = {
    "dhav1w": (_ASSETS_ROOT / "dhav1w" / "xmls", "dhav1w.xml"),
    "dhav1": (_ASSETS_ROOT / "dhav1" / "xmls", "dhav1.xml"),
}
ROBOT_XML_DIR, ROBOT_XML_NAME = ROBOTS["dhav1w"]


def register_robot(key: str, xml_path) -> str:
    """Register an out-of-tree robot MJCF under ``key`` and return the key.

    Lets a caller wrap a robot file outside this repo's assets with the same
    generated scenes. Scenes are still emitted NEXT TO the robot file (meshdir
    resolves against the main/scene file), so that directory must be writable.
    """
    p = Path(xml_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"robot xml not found: {p}")
    ROBOTS[key] = (p.parent, p.name)
    return key


# Shared scene preamble: skybox, checker groundplane material, stair material.
_SCENE_ASSETS = """\
  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0" width="512" height="3072"/>
    <texture type="2d" name="groundplane" builtin="checker" mark="edge" rgb1="0.2 0.3 0.4" rgb2="0.1 0.2 0.3"
             markrgb="0.8 0.8 0.8" width="300" height="300"/>
    <material name="groundplane" texture="groundplane" texuniform="true" texrepeat="5 5" reflectance="0.2"/>
    <material name="stair" rgba="0.45 0.45 0.5 1"/>
  </asset>
"""

_SCENE_VISUAL = """\
  <statistic center="0 0 0.2" extent="1.2"/>
  <visual>
    <headlight diffuse="0.6 0.6 0.6" ambient="0.3 0.3 0.3" specular="0 0 0"/>
    <rgba haze="0.15 0.25 0.35 1"/>
    <global azimuth="120" elevation="-20"/>
  </visual>
"""

_SCENE_LIGHT = '    <light pos="0 0 3.5" dir="0 0 -1" directional="true"/>\n'

# Terrain geoms use priority 2 because the robot's wheel collision geoms use
# priority 1. MuJoCo otherwise selects the wheel's friction/contact parameters
# and silently ignores the selected terrain profile. Keep condim=6 so the
# wheel's rolling/torsional contact terms remain active.
_TERRAIN_CONTACT = (
    'priority="2" condim="6"'
)
_TERRAIN_DEFAULT = (
    f'{_TERRAIN_CONTACT} friction="0.8 0.02 0.01" '
    'solref="0.02 1" solimp="0.95 0.99 0.001"'
)

# An infinite checker ground plane. ``contype``/``conaffinity`` 1 so the wheel
# collision geoms (also 1) hit it.
_FLOOR_GEOM = (
    '    <geom name="floor" type="plane" size="0 0 0.05" material="groundplane"'
    f' {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>\n'
)


def _scene_header(model_name: str, robot: str = "dhav1w") -> str:
    return (
        f'<mujoco model="{model_name}">\n'
        f'  <include file="{ROBOTS[robot][1]}"/>\n'
        f'{_SCENE_VISUAL}'
        f'{_SCENE_ASSETS}'
    )


def build_flat_scene(robot: str = "dhav1w") -> str:
    """MJCF string for a flat infinite-ground scene."""
    return (
        _scene_header(f"{robot}_flat", robot)
        + "  <worldbody>\n"
        + _SCENE_LIGHT
        + _FLOOR_GEOM
        + "  </worldbody>\n"
        + "</mujoco>\n"
    )


def _surface_geom(name: str, profile: dict, *, half_length: float = 12.0,
                  half_width: float = 4.0, x: float = 0.0) -> str:
    friction = " ".join(f"{value:g}" for value in profile["friction"])
    solref = " ".join(f"{value:g}" for value in profile["solref"])
    solimp = " ".join(f"{value:g}" for value in profile["solimp"])
    return (
        f'    <geom name="{name}" type="box" size="{half_length:.4f} {half_width:.4f} 0.05" '
        f'pos="{x:.4f} 0 -0.05" rgba="0.38 0.42 0.35 1" '
        f'friction="{friction}" solref="{solref}" solimp="{solimp}" '
        f'{_TERRAIN_CONTACT} '
        'contype="1" conaffinity="1"/>\n'
    )


def _surface_bumps(profile: dict, *, half_length: float, half_width: float,
                   seed: int, prefix: str = "grain", x_offset: float = 0.0) -> str:
    height = float(profile["roughness_m"])
    if height <= 0:
        return ""
    rng = np.random.default_rng(seed)
    friction = " ".join(f"{value:g}" for value in profile["friction"])
    solref = " ".join(f"{value:g}" for value in profile["solref"])
    solimp = " ".join(f"{value:g}" for value in profile["solimp"])
    spacing = 0.48 if height > 0.04 else 0.62
    count_x = int(half_length / spacing)
    count_y = int(half_width / spacing)
    bumps = []
    index = 0
    for i in range(-count_x, count_x + 1):
        for j in range(-count_y, count_y + 1):
            x = i * spacing + float(rng.uniform(-0.25, 0.25)) * spacing
            y = j * spacing + float(rng.uniform(-0.25, 0.25)) * spacing
            radius = float(rng.uniform(0.16, 0.24))
            rise = float(rng.uniform(0.25, 1.0)) * height
            bumps.append(
                f'    <geom name="{prefix}_{index}" type="sphere" size="{radius:.3f}" '
                f'pos="{x + x_offset:.3f} {y:.3f} {rise-radius:.4f}" rgba="0.35 0.38 0.29 1" '
                f'friction="{friction}" solref="{solref}" solimp="{solimp}" '
                f'{_TERRAIN_CONTACT} '
                'contype="1" conaffinity="1"/>\n'
            )
            index += 1
    return "".join(bumps)


def build_surface_scene(surface: str, *, seed: int = 0,
                        robot: str = "dhav1w") -> str:
    """Build a named surface proxy using MuJoCo friction/contact/geometry."""
    from backtester.terrain_catalog import surface_profile

    profile = surface_profile(surface)
    half_length, half_width = 12.0, 4.0
    content = (
        _scene_header(f"{robot}_{surface}", robot)
        + "  <worldbody>\n" + _SCENE_LIGHT
        + _surface_geom(f"surface_{surface}", profile,
                        half_length=half_length, half_width=half_width)
    )
    if profile["geometry"] == "board_seams":
        # Short transverse joints create repeatable wheel-scale seam contacts.
        friction = " ".join(f"{value:g}" for value in profile["friction"])
        solref = " ".join(f"{value:g}" for value in profile["solref"])
        solimp = " ".join(f"{value:g}" for value in profile["solimp"])
        for index, x in enumerate(np.arange(-11.5, 12.0, 0.5)):
            content += (
                f'    <geom name="board_seam_{index}" type="box" '
                f'size="0.008 3.95 0.003" pos="{x:.3f} 0 0.002" '
                f'rgba="0.28 0.19 0.1 1" friction="{friction}" '
                f'solref="{solref}" solimp="{solimp}" '
                f'{_TERRAIN_CONTACT} '
                'contype="1" conaffinity="1"/>\n'
            )
    else:
        content += _surface_bumps(profile, half_length=half_length,
                                  half_width=half_width, seed=seed)
    return content + "  </worldbody>\n</mujoco>\n"


def build_transition_scene(surface_a: str, surface_b: str, *, seed: int = 0,
                           robot: str = "dhav1w") -> str:
    """Build a finite two-surface course with a seam at x=0."""
    from backtester.terrain_catalog import surface_profile

    left = surface_profile(surface_a)
    right = surface_profile(surface_b)
    half_length, half_width = 10.0, 3.0
    content = (
        _scene_header(f"{robot}_{surface_a}_to_{surface_b}", robot)
        + "  <worldbody>\n" + _SCENE_LIGHT
        + _surface_geom(f"surface_{surface_a}", left, half_length=half_length,
                        half_width=half_width, x=-half_length)
        + _surface_geom(f"surface_{surface_b}", right, half_length=half_length,
                        half_width=half_width, x=half_length)
    )
    content += _surface_bumps(left, half_length=half_length, half_width=half_width,
                              seed=seed, prefix=f"{surface_a}_grain", x_offset=-half_length)
    content += _surface_bumps(right, half_length=half_length, half_width=half_width,
                              seed=seed + 1, prefix=f"{surface_b}_grain", x_offset=half_length)
    return content + "  </worldbody>\n</mujoco>\n"


def build_sloped_surface_scene(surface: str, angle_deg: float, *,
                               robot: str = "dhav1w") -> str:
    """Build a smooth infinite grade with one catalog surface's contact model."""
    from backtester.terrain_catalog import surface_profile

    profile = surface_profile(surface)
    half_angle = math.radians(float(angle_deg)) / 2.0
    quat = f"{math.cos(half_angle):.8f} 0 {-math.sin(half_angle):.8f} 0"
    friction = " ".join(f"{value:g}" for value in profile["friction"])
    solref = " ".join(f"{value:g}" for value in profile["solref"])
    solimp = " ".join(f"{value:g}" for value in profile["solimp"])
    return (
        _scene_header(f"{robot}_{surface}_slope_{angle_deg:g}", robot)
        + "  <worldbody>\n" + _SCENE_LIGHT
        + f'    <geom name="surface_{surface}_slope" type="plane" size="0 0 0.05" '
        + f'quat="{quat}" rgba="0.38 0.42 0.35 1" friction="{friction}" '
        + f'solref="{solref}" solimp="{solimp}" {_TERRAIN_CONTACT} '
        + 'contype="1" conaffinity="1"/>\n'
        + "  </worldbody>\n</mujoco>\n"
    )


STAIR_RUN = 0.20     # default tread depth [m]; a 35 cm rise over it is 60.3 deg


def stair_run_for_angle(step_height: float, angle_deg: float) -> float:
    """Tread depth that puts a staircase of this riser at this pitch.

    Riser, tread and pitch are over-determined: fix any two and the third
    follows. Lets a caller specify a staircase by angle rather than by tread.
    """
    if not 0.0 < angle_deg < 90.0:
        raise ValueError(f"stair pitch must be in (0, 90) deg, got {angle_deg}")
    return step_height / math.tan(math.radians(angle_deg))


def build_stairs_scene(
    step_height: float = 0.08,
    step_run: float = STAIR_RUN,
    width: float = 2.0,
    n_steps: int = 64,
    start_x: float = 1.0,
    landing_depth: float = 1.0,
    robot: str = "dhav1w",
) -> str:
    """MJCF string for a forward-ascending staircase scene.

    The robot spawns at the origin on flat ground facing a staircase rising in
    +x. Each step ``k`` (1-indexed) is a solid box spanning the full width whose
    **top surface** sits at ``k * step_height``, so a wheel meets a genuine
    vertical face of height ``step_height`` at each step edge.

    Parameters
    ----------
    step_height : per-step rise [m] — the difficulty knob the harness sweeps.
    step_run    : tread depth in the travel (+x) direction [m].
    width       : stair width in y [m] (centred on y=0).
    n_steps     : number of steps.
    start_x     : x of the first riser [m] (length of the flat run-up).
    landing_depth : depth of the flat landing on top of the staircase [m].
    """
    if step_height <= 0:
        raise ValueError(f"step_height must be > 0, got {step_height}")

    hw = width / 2.0
    boxes = []
    for k in range(1, n_steps + 1):
        top = k * step_height          # tread height of this step
        half_z = top / 2.0             # box from z=0 up to z=top
        cx = start_x + (k - 0.5) * step_run
        half_x = step_run / 2.0
        boxes.append(
            f'    <geom name="stair_{k}" type="box" material="stair" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"\n'
            f'          size="{half_x:.4f} {hw:.4f} {half_z:.4f}" pos="{cx:.4f} 0 {half_z:.4f}"/>'
        )
    # Flat landing on top so the robot has somewhere to finish.
    top_z = n_steps * step_height
    landing_cx = start_x + n_steps * step_run + landing_depth / 2.0
    boxes.append(
        f'    <geom name="stair_landing" type="box" material="stair" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"\n'
        f'          size="{landing_depth/2.0:.4f} {hw:.4f} {top_z/2.0:.4f}"'
        f' pos="{landing_cx:.4f} 0 {top_z/2.0:.4f}"/>'
    )
    stairs_block = "\n".join(boxes)

    return (
        _scene_header(f"{robot}_stairs_{int(round(step_height*100))}cm", robot)
        + "  <worldbody>\n"
        + _SCENE_LIGHT
        + _FLOOR_GEOM
        + stairs_block
        + "\n  </worldbody>\n"
        + "</mujoco>\n"
    )


def stairs_scene_name(step_height: float, step_run: float = STAIR_RUN) -> str:
    """Canonical filename for a stair scene (e.g. h08 = 8 cm at the default run).

    A non-default tread appends the pitch it produces: ``h35a30`` is a 35 cm
    riser at 30 deg. Without it, two staircases sharing a riser but not a grade
    would overwrite each other's scene file.
    """
    stem = f"scene_stairs_h{int(round(step_height*100)):02d}"
    if abs(step_run - STAIR_RUN) > 1e-9:
        deg = math.degrees(math.atan2(step_height, step_run))
        stem += f"a{deg:g}".replace(".", "p")
    return f"{stem}.xml"


# --------------------------------------------------------------------------- #
# Uneven (random rough) terrain — a flat plane studded with half-buried spheres.
# --------------------------------------------------------------------------- #
def build_uneven_scene(
    noise_height: float = 0.06,
    half_extent: float = 8.0,
    spacing: float = 0.55,
    sphere_radius: float = 0.28,
    flat_radius: float = 0.8,
    seed: int = 0,
    robot: str = "dhav1w",
    **_ignored,
) -> str:
    """MJCF string for a wheel-friendly random-rough terrain (the 'uneven' terrain).

    A flat ground plane studded with **half-buried smooth spheres**. Each sphere
    of radius ``sphere_radius`` sits on a jittered grid (``spacing``) over a
    ``2*half_extent`` square, buried so only a random fraction of
    ``noise_height`` pokes above z=0 (mirroring the training ``random_rough``
    sub-terrain). A central disk (``flat_radius``) is left clear for the spawn.

    Spheres, not a heightfield: wheel(cylinder)-vs-heightfield contact jitters
    across the triangulation even on flat patches, injecting proprioceptive
    noise that destabilises the HIM estimator. Sphere-vs-cylinder contact has no
    facet edges, so the bumps test the policy instead of a contact artefact.

    Parameters
    ----------
    noise_height : peak bump height above the ground [m] (training used 0.01–0.07).
    half_extent  : half side-length of the bump field [m].
    spacing      : nominal grid spacing between bumps [m] (they are jittered).
    sphere_radius: base sphere radius [m] (jittered ±; larger = gentler caps).
    flat_radius  : radius of the clear spawn patch [m].
    seed         : RNG seed (deterministic terrain).
    """
    rng = np.random.default_rng(seed)
    n = int(half_extent / spacing)
    bumps = []
    k = 0
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x = i * spacing + float(rng.uniform(-0.35, 0.35)) * spacing
            y = j * spacing + float(rng.uniform(-0.35, 0.35)) * spacing
            if x * x + y * y < flat_radius * flat_radius:
                continue
            h = float(rng.uniform(0.35, 1.0)) * noise_height   # this bump's rise
            r = sphere_radius * float(rng.uniform(0.8, 1.4))
            bumps.append(
                f'    <geom name="bump_{k}" type="sphere" size="{r:.3f}"'
                f' pos="{x:.3f} {y:.3f} {h - r:.4f}" material="stair"'
                f' {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>'
            )
            k += 1
    return (
        _scene_header(f"{robot}_uneven_{int(round(noise_height*100))}cm", robot)
        + "  <worldbody>\n"
        + _SCENE_LIGHT
        + _FLOOR_GEOM
        + "\n".join(bumps) + "\n"
        + "  </worldbody>\n"
        + "</mujoco>\n"
    )


def uneven_scene_name(noise_height: float) -> str:
    return f"scene_uneven_h{int(round(noise_height*100)):02d}.xml"


# --------------------------------------------------------------------------- #
# Concave potholes — a shallow tiled height profile with smooth bowl contours.
# --------------------------------------------------------------------------- #
def build_concave_potholes_scene(
    depth_m: float = 0.14,
    half_width: float = 1.2,
    tile_m: float = 0.25,
    robot: str = "dhav1w",
) -> str:
    """Build two finite, concave bowl-shaped potholes on a 12 m course.

    The bowl profile is sampled onto touching box tiles. This keeps the
    concavity as a real collision surface without convexifying a mesh; the
    25 cm default tiles create small, explicit height transitions.
    """
    if not math.isfinite(depth_m) or not 0.04 <= depth_m <= 0.24:
        raise ValueError("pothole depth must be between 0.04 m and 0.24 m")
    if not math.isfinite(half_width) or half_width < 0.8:
        raise ValueError("pothole course half-width must be at least 0.8 m")
    if not math.isfinite(tile_m) or not 0.12 <= tile_m <= 0.4:
        raise ValueError("pothole tile size must be between 0.12 m and 0.4 m")

    x_min, x_max = -2.0, 10.0
    y_min, y_max = -half_width, half_width
    n_x = math.ceil((x_max - x_min) / tile_m)
    n_y = math.ceil((y_max - y_min) / tile_m)
    dx, dy = (x_max - x_min) / n_x, (y_max - y_min) / n_y
    bowls = ((2.5, -0.05, 0.78, 0.55, depth_m),
             (5.7, 0.18, 0.72, 0.50, depth_m * 0.78))
    tiles = []
    geom_id = 0
    for ix in range(n_x):
        x = x_min + (ix + 0.5) * dx
        for iy in range(n_y):
            y = y_min + (iy + 0.5) * dy
            surface_z = 0.0
            for cx, cy, rx, ry, depth in bowls:
                radius_sq = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if radius_sq < 1.0:
                    surface_z = min(surface_z, -depth * (1.0 - radius_sq) ** 2)
            tiles.append(
                f'    <geom name="pothole_tile_{geom_id}" type="box" '
                f'size="{dx * 0.5:.4f} {dy * 0.5:.4f} 0.025" '
                f'pos="{x:.4f} {y:.4f} {surface_z - 0.025:.4f}" '
                f'material="stair" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>'
            )
            geom_id += 1
    foundation = (
        '    <geom name="pothole_foundation" type="plane" size="0 0 0.05" '
        f'pos="0 0 -0.22" rgba="0.18 0.21 0.25 1" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>\n'
    )
    return (
        _scene_header(f"{robot}_concave_potholes_{int(round(depth_m * 100)):02d}cm", robot)
        + "  <worldbody>\n" + _SCENE_LIGHT + foundation
        + "\n".join(tiles) + "\n  </worldbody>\n</mujoco>\n"
    )


def concave_potholes_scene_name(depth_m: float = 0.14) -> str:
    return f"scene_concave_potholes_h{int(round(depth_m * 100)):02d}.xml"


# --------------------------------------------------------------------------- #
# Drop — a flat deck ending in a vertical cliff (the landing probe).
# --------------------------------------------------------------------------- #
DROP_HEIGHT = 2.0    # default cliff height [m] — the landing probe's drop
DROP_RUN_UP = 3.0    # default x of the lip [m] — flat run-up ahead of the spawn


def build_drop_scene(
    drop_height: float = DROP_HEIGHT,
    run_up: float = DROP_RUN_UP,
    deck_back: float = 6.0,
    width: float = 8.0,
    robot: str = "dhav1w",
    **_ignored,
) -> str:
    """MJCF string for a sudden-drop scene (the landing probe).

    The robot spawns on a flat upper deck whose TOP surface sits ``drop_height``
    above the landing floor, drives forward, and falls off a vertical lip at
    ``x = run_up`` onto the world ground plane at z = 0, so the rollout grades
    the landing, not the approach. The deck is a solid box from the floor up to
    its top surface, so the lip is a genuine vertical face of ``drop_height``.

    SPAWN NOTE: the deck top is at ``z = drop_height``, so the caller must spawn
    the robot at ``drop_height + nominal stance``; the stance height alone
    buries it in the deck. ``eval_policy_dhav1w.py`` adds that offset.

    Parameters
    ----------
    drop_height : cliff height [m] — the difficulty knob the harness sweeps.
    run_up      : x of the lip [m], i.e. how far the robot drives before it falls.
    deck_back   : how far the deck extends behind the spawn (-x) [m].
    width       : deck width in y [m] (centred on y=0).
    """
    if drop_height <= 0:
        raise ValueError(f"drop_height must be > 0, got {drop_height}")
    if run_up <= 0:
        raise ValueError(f"run_up must be > 0, got {run_up}")

    hw = width / 2.0
    x0, x1 = -abs(deck_back), run_up
    cx = (x0 + x1) / 2.0
    half_x = (x1 - x0) / 2.0
    half_z = drop_height / 2.0
    deck = (
        f'    <geom name="drop_deck" type="box" material="stair" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"\n'
        f'          size="{half_x:.4f} {hw:.4f} {half_z:.4f}" pos="{cx:.4f} 0 {half_z:.4f}"/>\n'
    )
    return (
        _scene_header(f"{robot}_drop_{int(round(drop_height*100))}cm", robot)
        + "  <worldbody>\n"
        + _SCENE_LIGHT
        + _FLOOR_GEOM
        + deck
        + "  </worldbody>\n"
        + "</mujoco>\n"
    )


def drop_scene_name(drop_height: float) -> str:
    """Canonical filename for a drop scene (h200 = a 2.00 m cliff)."""
    return f"scene_drop_h{int(round(drop_height*100)):03d}.xml"


SOFT_SOILS = ("dry_sand", "soft_sand", "wet_sand", "gravel_loose", "gravel_packed",
              "mud", "mud_firm", "snow_fresh", "snow_packed")


def build_soft_scene(soil: str, *, seed: int = 0, length: float = 40.0,
                     half_width: float = 4.0, ripple_m: float = 0.015,
                     robot: str = "dhav1w") -> str:
    """Hard start pad, then a soft-ground strip with terramechanics (scripts/_media.py).

    The strip is a VISUAL heightfield with no MuJoCo contact; scripts/_media.py
    computes Bekker-Wong sinkage, compaction resistance and slip-dependent
    traction for every wheel (and ploughing forces for any other part) against
    it. A contact plane 0.20 m below is only a backstop. Soil values are
    textbook (Wong) sets, not measurements of any real field.
    """
    import json
    from xml.sax.saxutils import quoteattr

    if soil not in SOFT_SOILS:
        raise ValueError(f"unknown soil {soil!r}; choose from {', '.join(SOFT_SOILS)}")
    rng = np.random.default_rng(seed)
    res = 0.08
    x0, x1 = 2.0, 2.0 + float(length)
    xs = np.arange(x0, x1 + 1e-9, res)
    ys = np.arange(-half_width, half_width + 1e-9, res)
    X, Y = np.meshgrid(xs, ys)
    ph = rng.uniform(0, 2 * math.pi, 4)
    Z = ripple_m * (0.6 * np.sin(2 * math.pi * X / 0.9 + ph[0] + 0.4 * np.sin(2 * math.pi * Y / 3.1 + ph[1]))
                    + 0.4 * np.sin(2 * math.pi * (0.6 * X + 0.8 * Y) / 2.3 + ph[2]))
    ramp = np.clip((X - x0) / 1.5, 0.0, 1.0)          # meets the pad level at x0
    Z = Z * ramp
    zmin, zmax = float(Z.min()), float(Z.max())
    top = max(zmax - zmin, 1e-4)
    elev = " ".join(f"{v:.4f}" for v in ((Z - zmin) / top).ravel())
    spec = {"name": f"soft_{soil}", "sand": [{"geom": "soil", "soil": soil, "label": soil}]}
    media = quoteattr(json.dumps(spec, separators=(",", ":")))
    bedrock = zmin - 0.20
    assets = (f'  <asset>\n    <hfield name="soil" nrow="{Z.shape[0]}" ncol="{Z.shape[1]}" '
              f'size="{(x1 - x0) / 2:.4f} {half_width:.4f} {top:.5f} 0.05" elevation="{elev}"/>\n'
              f'  </asset>\n')
    return (
        _scene_header(f"{robot}_soft_{soil}", robot)
        + f'  <custom>\n    <text name="drivelab_media" data={media}/>\n  </custom>\n'
        + assets
        + "  <worldbody>\n" + _SCENE_LIGHT
        + f'    <geom name="bedrock" type="plane" pos="0 0 {bedrock:.4f}" size="0 0 0.05" '
          f'rgba="0.35 0.32 0.28 1" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>\n'
        + f'    <geom name="start_pad" type="box" pos="-1.0 0 -0.25" size="3.0 {half_width:.4f} 0.25" '
          f'material="groundplane" {_TERRAIN_DEFAULT} contype="1" conaffinity="1"/>\n'
        + f'    <geom name="soil" type="hfield" hfield="soil" pos="{(x0 + x1) / 2:.4f} 0 {zmin:.5f}" '
          f'rgba="0.86 0.76 0.55 1" contype="0" conaffinity="0"/>\n'
        + "  </worldbody>\n</mujoco>\n"
    )


def write_scene(content: str, name: str, out_dir: Path | None = None,
                robot: str = "dhav1w") -> Path:
    """Write a scene MJCF into the robot's ``xmls/`` (default) and return its path.

    An existing file is never overwritten: ``xmls/`` also holds the organisers' scenes and the test scenes kept in the
    repository (restore the stored copies first with ``bash scripts/restore_copies.sh``). Delete a scene to rebuild it."""
    out_dir = Path(out_dir) if out_dir is not None else ROBOTS[robot][0]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    if path.exists():
        if path.read_text() != content:
            print(f"[scene] keeping existing {path.name} (differs from a fresh build; delete it to rebuild)")
        return path
    path.write_text(content)
    return path


def resolve_scene(token: str, robot: str = "dhav1w") -> Path:
    """Resolve a ``--scenes`` token to a scene MJCF path, generating if needed.

    Accepted tokens:
      * ``flat``                  -> scene_flat_backtester.xml (the organisers' scene_flat.xml is a different file)
      * ``stairs``                -> scene_stairs.xml, default 8 cm
      * ``stairs:0.10`` / ``stairs:10`` -> scene_stairs_h10.xml at that height
        (cm if the value is >= 1, else metres)
      * ``stairs:0.35:30``        -> scene_stairs_h35a30.xml: that riser at a
        30 deg pitch, i.e. the tread the angle implies instead of the default
      * ``drop``                  -> scene_drop.xml, the default 2 m cliff
      * ``drop:1.5``              -> scene_drop_h150.xml — the value is ALWAYS
        metres here, never cm (see the branch below)
      * ``potholes`` / ``potholes:0.18`` -> two concave bowls at the given depth
      * ``surface:gravel``        -> named outdoor material proxy
      * ``transition:pavement:gravel`` -> finite two-surface transition course
      * any path ending in ``.xml`` -> used verbatim
    """
    if token.endswith(".xml"):
        p = Path(token)
        if not p.exists():
            raise FileNotFoundError(f"scene xml not found: {token}")
        return p

    if token == "flat":
        return write_scene(build_flat_scene(robot=robot), "scene_flat_backtester.xml", robot=robot)

    if token.startswith("surface:"):
        from backtester.terrain_catalog import surface_profile

        parts = token.split(":")
        if len(parts) not in (2, 3):
            raise ValueError("surface token must be surface:<name>[:seed]")
        surface = parts[1]
        surface_profile(surface)  # Validate before materializing a file.
        seed = int(parts[2]) if len(parts) == 3 else 0
        name = f"scene_surface_{surface}_s{seed}.xml"
        return write_scene(build_surface_scene(surface, seed=seed, robot=robot),
                           name, robot=robot)

    if token.startswith("soft:"):
        parts = token.split(":")
        if len(parts) not in (2, 3):
            raise ValueError("soft token must be soft:<soil>[:seed]")
        seed = int(parts[2]) if len(parts) == 3 else 0
        return write_scene(build_soft_scene(parts[1], seed=seed, robot=robot),
                           f"scene_soft_{parts[1]}_s{seed}.xml", robot=robot)

    if token.startswith("transition:"):
        from backtester.terrain_catalog import surface_profile

        parts = token.split(":")
        if len(parts) not in (3, 4):
            raise ValueError("transition token must be transition:<surface_a>:<surface_b>[:seed]")
        _, surface_a, surface_b, *seed_text = parts
        surface_profile(surface_a)
        surface_profile(surface_b)
        seed = int(seed_text[0]) if seed_text else 0
        name = f"scene_transition_{surface_a}_{surface_b}_s{seed}.xml"
        return write_scene(build_transition_scene(surface_a, surface_b, seed=seed, robot=robot),
                           name, robot=robot)

    if token.startswith("slope:"):
        from backtester.terrain_catalog import surface_profile

        parts = token.split(":")
        if len(parts) != 3:
            raise ValueError("slope token must be slope:<surface>:<angle_degrees>")
        _, surface, angle_text = parts
        surface_profile(surface)
        angle = float(angle_text)
        if not math.isfinite(angle) or abs(angle) >= 45:
            raise ValueError("slope angle must be finite and between -45 and 45 degrees")
        angle_slug = str(abs(angle)).replace(".", "p")
        name = f"scene_slope_{surface}_{'up' if angle >= 0 else 'down'}_{angle_slug}.xml"
        return write_scene(build_sloped_surface_scene(surface, angle, robot=robot),
                           name, robot=robot)

    if token == "stairs" or token.startswith("stairs:"):
        step_run = STAIR_RUN
        if ":" in token:
            parts = token.split(":")[1:]
            val = float(parts[0])
            step_h = val / 100.0 if val >= 1.0 else val
            if len(parts) > 1:
                step_run = stair_run_for_angle(step_h, float(parts[1]))
            if len(parts) > 2:
                raise ValueError(
                    f"scene token {token!r}: expected stairs:<height>[:<angle>]")
        else:
            step_h = 0.08
        # The bare default keeps its plain filename; everything else is named
        # for its geometry so two grades cannot share one file.
        name = ("scene_stairs.xml"
                if abs(step_h - 0.08) < 1e-9 and abs(step_run - STAIR_RUN) < 1e-9
                else stairs_scene_name(step_h, step_run))
        return write_scene(
            build_stairs_scene(step_height=step_h, step_run=step_run,
                               robot=robot),
            name, robot=robot)

    if token == "uneven" or token.startswith("uneven:"):
        if ":" in token:
            val = float(token.split(":", 1)[1])
            h = val / 100.0 if val >= 1.0 else val
        else:
            h = 0.06
        name = uneven_scene_name(h)  # scene_uneven.xml is the organisers' file
        return write_scene(build_uneven_scene(noise_height=h, robot=robot),
                           name, robot=robot)

    if token == "potholes" or token.startswith("potholes:"):
        depth = float(token.split(":", 1)[1]) if ":" in token else 0.14
        name = concave_potholes_scene_name(depth)
        return write_scene(build_concave_potholes_scene(depth_m=depth, robot=robot),
                           name, robot=robot)

    if token == "drop" or token.startswith("drop:"):
        # Height is ALWAYS metres here, unlike stairs/uneven: the ">= 1 means
        # cm" heuristic those use would read 'drop:2' as a 2 cm kerb.
        h = float(token.split(":", 1)[1]) if ":" in token else DROP_HEIGHT
        name = "scene_drop.xml" if abs(h - DROP_HEIGHT) < 1e-9 else drop_scene_name(h)
        return write_scene(build_drop_scene(drop_height=h, robot=robot),
                           name, robot=robot)

    raise ValueError(
        f"unrecognised scene token {token!r}; expected 'flat', 'uneven', 'stairs', "
        "'drop', 'surface:<name>[:seed]', 'transition:<surface_a>:<surface_b>[:seed]', "
        "'slope:<surface>:<angle_degrees>', "
        "'stairs:<height>[:<angle>]', 'uneven:<height>', 'potholes[:<depth_m>]', "
        "'drop:<height_m>', or a "
        "path to a .xml"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate DHAV-1 / DHAV-1W MuJoCo scene files.")
    ap.add_argument("--robot", choices=sorted(ROBOTS), default="dhav1w",
                    help="Robot XML the scene wraps (scenes are written next to it).")
    sub = ap.add_subparsers(dest="kind", required=True)

    p_flat = sub.add_parser("flat", help="flat ground scene")
    p_flat.add_argument("--name", default="scene_flat_backtester.xml")

    p_stairs = sub.add_parser("stairs", help="ascending staircase scene")
    p_stairs.add_argument("--step-height", type=float, default=0.08, help="per-step rise [m]")
    # STAIR_RUN, not 0.30: must match the default resolve_scene uses, or the two
    # entry points write different geometry under one scene_stairs_h<cm>.xml.
    p_stairs.add_argument("--step-run", type=float, default=STAIR_RUN,
                          help="tread depth [m]")
    p_stairs.add_argument("--stair-angle", type=float, default=None,
                          help="pitch [deg]; sets the tread from the riser and "
                               "overrides --step-run")
    p_stairs.add_argument("--width", type=float, default=2.0, help="stair width [m]")
    p_stairs.add_argument("--n-steps", type=int, default=64)
    p_stairs.add_argument("--start-x", type=float, default=1.0, help="run-up length [m]")
    p_stairs.add_argument(
        "--name", default=None,
        help="output filename (default scene_stairs.xml for 8 cm, else scene_stairs_h<cm>.xml)",
    )

    p_uneven = sub.add_parser("uneven", help="random rough scene (half-buried spheres)")
    p_uneven.add_argument("--noise-height", type=float, default=0.06, help="peak bump height [m]")
    p_uneven.add_argument("--half-extent", type=float, default=8.0, help="half field side [m]")
    p_uneven.add_argument("--seed", type=int, default=0)
    p_uneven.add_argument("--name", default=None)

    p_potholes = sub.add_parser("potholes", help="concave tiled bowl potholes")
    p_potholes.add_argument("--depth", type=float, default=0.14, help="maximum bowl depth [m]")
    p_potholes.add_argument("--half-width", type=float, default=1.2, help="half course width [m]")
    p_potholes.add_argument("--tile", type=float, default=0.25, help="terrain tile width [m]")
    p_potholes.add_argument("--name", default=None)

    p_drop = sub.add_parser("drop", help="sudden-drop scene (deck ending in a cliff)")
    p_drop.add_argument("--drop-height", type=float, default=DROP_HEIGHT, help="cliff height [m]")
    p_drop.add_argument("--run-up", type=float, default=DROP_RUN_UP, help="x of the lip [m]")
    p_drop.add_argument("--width", type=float, default=8.0, help="deck width [m]")
    p_drop.add_argument(
        "--name", default=None,
        help="output filename (default scene_drop.xml for 2 m, else scene_drop_h<cm>.xml)",
    )
    args = ap.parse_args()

    if args.kind == "flat":
        path = write_scene(build_flat_scene(robot=args.robot), args.name, robot=args.robot)
    elif args.kind == "stairs":
        step_run = (args.step_run if args.stair_angle is None
                    else stair_run_for_angle(args.step_height,
                                             args.stair_angle))
        content = build_stairs_scene(
            step_height=args.step_height, step_run=step_run,
            width=args.width, n_steps=args.n_steps, start_x=args.start_x,
            robot=args.robot,
        )
        name = args.name or (
            "scene_stairs.xml"
            if abs(args.step_height - 0.08) < 1e-9
            and abs(step_run - STAIR_RUN) < 1e-9
            else stairs_scene_name(args.step_height, step_run)
        )
        path = write_scene(content, name, robot=args.robot)
    elif args.kind == "drop":
        content = build_drop_scene(
            drop_height=args.drop_height, run_up=args.run_up, width=args.width,
            robot=args.robot,
        )
        name = args.name or (
            "scene_drop.xml" if abs(args.drop_height - DROP_HEIGHT) < 1e-9
            else drop_scene_name(args.drop_height)
        )
        path = write_scene(content, name, robot=args.robot)
    elif args.kind == "potholes":
        content = build_concave_potholes_scene(
            depth_m=args.depth, half_width=args.half_width, tile_m=args.tile,
            robot=args.robot,
        )
        path = write_scene(content, args.name or concave_potholes_scene_name(args.depth), robot=args.robot)
    else:  # uneven
        content = build_uneven_scene(
            noise_height=args.noise_height, half_extent=args.half_extent, seed=args.seed,
            robot=args.robot,
        )
        name = args.name or uneven_scene_name(args.noise_height)
        path = write_scene(content, name, robot=args.robot)
    print(f"[scene] wrote {path}")


if __name__ == "__main__":
    main()
