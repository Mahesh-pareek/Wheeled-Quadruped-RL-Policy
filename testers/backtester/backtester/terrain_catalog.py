"""Documented engineering proxies for common outdoor contact surfaces.

The values in this module are deliberately marked as assumptions. They are
MuJoCo parameters for comparative policy testing, not measured DHAV-1W material
properties or hardware qualification data.

Rolling resistance (third friction value, metres: resisting torque = value x
normal force, so rolling coefficient Crr = value / 0.086 m wheel radius) is
anchored on the organisers' own wheel value, 0.01 m (Crr ~0.12), used for hard
ground in dhav1w.xml and every plain floor. Soft ground is higher, never lower:
grass 0.015 (Crr ~0.17), gravel 0.018, sand 0.025 (~0.29), mud 0.03 (~0.35).
These are estimates in the published ranges for small wheels (sand 0.15-0.3),
not measurements. Before this, every named surface used 0.002 (Crr ~0.02),
so grass, sand and mud rolled 5x more easily than the plain floor.
"""

from __future__ import annotations

from copy import deepcopy


SURFACE_CATALOG = {
    "pavement": {
        "label": "Dry pavement",
        "friction": [0.9, 0.02, 0.01],
        "solref": [0.02, 1.0],
        "solimp": [0.95, 0.99, 0.001],
        "roughness_m": 0.0,
        "geometry": "smooth",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "wood": {
        "label": "Wood decking",
        "friction": [0.75, 0.02, 0.01],
        "solref": [0.025, 1.0],
        "solimp": [0.94, 0.99, 0.002],
        "roughness_m": 0.004,
        "geometry": "board_seams",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "grass": {
        "label": "Firm grass",
        "friction": [0.65, 0.02, 0.015],
        "solref": [0.035, 1.0],
        "solimp": [0.92, 0.99, 0.003],
        "roughness_m": 0.025,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "dirt": {
        "label": "Packed dirt",
        "friction": [0.72, 0.02, 0.013],
        "solref": [0.03, 1.0],
        "solimp": [0.93, 0.99, 0.002],
        "roughness_m": 0.035,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "gravel": {
        "label": "Loose gravel",
        "friction": [0.58, 0.02, 0.018],
        "solref": [0.03, 1.0],
        "solimp": [0.93, 0.99, 0.002],
        "roughness_m": 0.055,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "sand": {
        "label": "Firm sand proxy",
        "friction": [0.52, 0.02, 0.025],
        "solref": [0.055, 1.0],
        "solimp": [0.88, 0.98, 0.006],
        "roughness_m": 0.025,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated_no_granular_sinkage",
    },
    "mud": {
        "label": "Wet mud proxy",
        "friction": [0.34, 0.02, 0.03],
        "solref": [0.075, 1.0],
        "solimp": [0.86, 0.97, 0.008],
        "roughness_m": 0.02,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated_no_shear_failure",
    },
    "wet_grass": {
        "label": "Wet grass",
        "friction": [0.38, 0.02, 0.015],
        "solref": [0.04, 1.0],
        "solimp": [0.9, 0.98, 0.004],
        "roughness_m": 0.025,
        "geometry": "rounded_roughness",
        "evidence": "engineering_proxy_uncalibrated",
    },
    "wet_marble": {
        "label": "Wet marble-like indoor floor",
        # Deliberately a low-grip sensitivity proxy; the organizer did not
        # provide a measured surface coefficient.
        "friction": [0.25, 0.02, 0.01],
        "solref": [0.025, 1.0],
        "solimp": [0.95, 0.99, 0.001],
        "roughness_m": 0.0,
        "geometry": "smooth",
        "evidence": "engineering_proxy_uncalibrated",
    },
}


def surface_names() -> tuple[str, ...]:
    return tuple(SURFACE_CATALOG)


def surface_profile(name: str) -> dict:
    """Return an isolated copy of a catalog profile or raise a useful error."""
    try:
        return deepcopy(SURFACE_CATALOG[name])
    except KeyError as exc:
        raise ValueError(f"unknown terrain surface {name!r}; choose from {', '.join(surface_names())}") from exc
