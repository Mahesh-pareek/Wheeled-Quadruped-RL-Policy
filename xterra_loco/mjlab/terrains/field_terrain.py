"""Bounded dip-and-bump heightfields for the sprint tasks.

One generator with exact amplitude control: every kind stays within +-A of the
tile's mean plane, and one raised-cosine taper brings the tile edge and the spawn
pad to that plane, so tile seams contain no hidden steps. Stock mjlab heightfields
overshoot in peak-to-peak terms and leave steps at the seams.

The organisers describe the 10 cm obstacles as gradual, like a bumpy road or a
pothole, and rare. So ``dip_bump`` is the main obstacle family, with few features
per tile.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import mujoco
import numpy as np
from mjlab.terrains.heightfield_terrains import _MIN_HFIELD_HEIGHT, color_by_height
from mjlab.terrains.terrain_generator import (
    SubTerrainCfg,
    TerrainGeometry,
    TerrainOutput,
)
from scipy import interpolate

KINDS = ("perlin", "wave", "noise", "dip_bump", "sharp_dip_bump")


@dataclass(kw_only=True)
class FieldTerrainCfg(SubTerrainCfg):
    """A heightfield bounded by +-``amplitude`` at difficulty 1."""

    kind: str = "dip_bump"
    amplitude: float = 0.05
    """Largest deviation from the mean plane at difficulty 1, in metres."""
    min_amplitude_frac: float = 0.1
    """Fraction of ``amplitude`` used at difficulty 0."""
    horizontal_scale: float = 0.2
    """Cell size in metres. 0.2 is the repo's measured contact-overflow bound."""
    lattice: float = 3.0
    """Lattice spacing for ``perlin`` and ``noise``, in metres."""
    octaves: int = 3
    wavelength: tuple[float, float] = (1.0, 1.5)
    """``wave`` wavelength range, in metres."""
    radius: tuple[float, float] = (0.4, 0.8)
    """Feature radius range for ``dip_bump`` and ``sharp_dip_bump``, in metres."""
    count: tuple[int, int] = (4, 16)
    """Features per tile at difficulty 0 and 1."""
    taper: float = 1.0
    """Width of the taper to the mean plane at the tile edge, in metres."""
    spawn_pad: float = 1.5
    """Side of the flat square at the tile centre, in metres."""
    base_thickness_ratio: float = 1.0

    def function(
        self, difficulty: float, spec: mujoco.MjSpec, rng: np.random.Generator
    ) -> TerrainOutput:
        z = field_heights(self, float(difficulty), rng)
        z_min, z_max = float(z.min()), float(z.max())
        height = max(z_max - z_min, _MIN_HFIELD_HEIGHT)
        normalized = ((z - z_min) / height).astype(np.float32)
        unique_id = uuid.uuid4().hex
        field = spec.add_hfield(
            name=f"hfield_{unique_id}",
            size=[
                self.size[0] / 2,
                self.size[1] / 2,
                height,
                max(height * self.base_thickness_ratio, _MIN_HFIELD_HEIGHT),
            ],
            nrow=normalized.shape[0],
            ncol=normalized.shape[1],
            userdata=normalized.flatten().tolist(),
        )
        material = color_by_height(spec, normalized, unique_id, normalized * height)
        geom = spec.body("terrain").add_geom(
            type=mujoco.mjtGeom.mjGEOM_HFIELD,
            hfieldname=field.name,
            pos=[self.size[0] / 2, self.size[1] / 2, z_min],
            material=material,
        )
        return TerrainOutput(
            origin=np.array([self.size[0] / 2, self.size[1] / 2, 0.0]),
            geometries=[TerrainGeometry(geom=geom, hfield=field)],
        )


def field_heights(
    cfg: FieldTerrainCfg, difficulty: float, rng: np.random.Generator
) -> np.ndarray:
    """Surface height in metres, as ``[nx, ny]``, for one tile."""
    if cfg.kind not in KINDS:
        raise ValueError(f"unknown field kind {cfg.kind!r}; expected one of {KINDS}")
    nx = int(round(cfg.size[0] / cfg.horizontal_scale)) + 1
    ny = int(round(cfg.size[1] / cfg.horizontal_scale)) + 1
    x = np.linspace(0.0, cfg.size[0], nx)
    y = np.linspace(0.0, cfg.size[1], ny)
    frac = cfg.min_amplitude_frac + (1.0 - cfg.min_amplitude_frac) * difficulty
    amp = cfg.amplitude * frac

    if cfg.kind == "perlin":
        z = _normalised(_fractal(x, y, cfg.lattice, cfg.octaves, rng)) * amp
    elif cfg.kind == "noise":
        z = _normalised(_fractal(x, y, cfg.lattice, 1, rng)) * amp
    elif cfg.kind == "wave":
        wavelength = rng.uniform(*cfg.wavelength)
        heading = rng.uniform(0.0, np.pi)
        phase = rng.uniform(0.0, 2.0 * np.pi)
        xx, yy = np.meshgrid(x, y, indexing="ij")
        along = xx * np.cos(heading) + yy * np.sin(heading)
        z = amp * np.sin(2.0 * np.pi * along / wavelength + phase)
    else:
        count = int(round(cfg.count[0] + (cfg.count[1] - cfg.count[0]) * difficulty))
        z = _features(cfg, x, y, count, amp, rng)

    return np.clip(z, -amp, amp) * _taper(cfg, x, y)


def _normalised(z: np.ndarray) -> np.ndarray:
    z = z - 0.5 * (z.max() + z.min())
    peak = np.abs(z).max()
    return z / peak if peak > 0 else z


def _fractal(x, y, lattice, octaves, rng) -> np.ndarray:
    """Sum of bicubic random lattices, halving the spacing at each octave."""
    z = np.zeros((x.size, y.size))
    gain = 1.0
    for octave in range(octaves):
        step = max(lattice / 2**octave, 2.0 * (x[1] - x[0]))
        kx = max(int(round((x[-1] - x[0]) / step)) + 1, 4)
        ky = max(int(round((y[-1] - y[0]) / step)) + 1, 4)
        spline = interpolate.RectBivariateSpline(
            np.linspace(x[0], x[-1], kx),
            np.linspace(y[0], y[-1], ky),
            rng.uniform(-1.0, 1.0, size=(kx, ky)),
        )
        z += gain * spline(x, y)
        gain *= 0.5
    return z


def _features(cfg, x, y, count, amp, rng) -> np.ndarray:
    """Signed caps and bowls, kept apart so they cannot stack past +-amp."""
    z = np.zeros((x.size, y.size))
    if amp <= 0.0 or count <= 0:
        return z
    xx, yy = np.meshgrid(x, y, indexing="ij")
    margin = cfg.taper + cfg.radius[1]
    placed: list[tuple[float, float, float]] = []
    for _ in range(count * 30):
        if len(placed) >= count:
            break
        radius = rng.uniform(*cfg.radius)
        cx = rng.uniform(margin, cfg.size[0] - margin)
        cy = rng.uniform(margin, cfg.size[1] - margin)
        if any(np.hypot(cx - a, cy - b) < radius + c + 0.2 for a, b, c in placed):
            continue
        placed.append((cx, cy, radius))
        r = np.hypot(xx - cx, yy - cy)
        sign = 1.0 if rng.random() < 0.5 else -1.0
        if cfg.kind == "dip_bump":
            shape = 0.5 * (1.0 + np.cos(np.pi * np.clip(r / radius, 0.0, 1.0)))
        else:
            shape = np.clip((radius - r) / cfg.horizontal_scale, 0.0, 1.0)
        z += sign * amp * shape
    return z


def _taper(cfg, x, y) -> np.ndarray:
    """1 away from the edge and the spawn pad, falling smoothly to 0 at both."""
    edge_x = np.minimum(x - x[0], x[-1] - x)
    edge_y = np.minimum(y - y[0], y[-1] - y)
    wx = _raised_cosine(edge_x / max(cfg.taper, 1e-6))
    wy = _raised_cosine(edge_y / max(cfg.taper, 1e-6))
    window = np.outer(wx, wy)
    half_pad = cfg.spawn_pad / 2.0
    dx = np.abs(x - 0.5 * (x[0] + x[-1])) - half_pad
    dy = np.abs(y - 0.5 * (y[0] + y[-1])) - half_pad
    distance = np.hypot(np.clip(dx[:, None], 0.0, None), np.clip(dy[None, :], 0.0, None))
    return window * _raised_cosine(distance / max(cfg.taper, 1e-6))


def _raised_cosine(u: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 - np.cos(np.pi * np.clip(u, 0.0, 1.0)))
