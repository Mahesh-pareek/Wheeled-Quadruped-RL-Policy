"""Seeded sensor noise applied at the policy observation boundary."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


CHANNEL_DIMS = {
    "base_ang_vel": 3,
    "projected_gravity": 3,
    "joint_pos_rel": 16,
    "joint_vel_rel": 16,
}


class ObservationNoiseModel:
    """Apply per-policy-tick Gaussian noise plus fixed calibration bias.

    The config is deliberately expressed in physical sensor units, before the
    deployment descriptor's observation scaling and clipping are applied.
    """

    def __init__(self, config: dict | None = None):
        self.config = config or {"seed": 0, "channels": {}}
        self.seed = int(self.config.get("seed", 0))
        self.rng = np.random.default_rng(self.seed)
        self.channels = self.config.get("channels", {})
        if not isinstance(self.channels, dict):
            raise ValueError("sensor-noise config 'channels' must be an object")
        unknown = set(self.channels) - set(CHANNEL_DIMS)
        if unknown:
            raise ValueError(f"unknown sensor-noise channels: {sorted(unknown)}")
        self._vectors: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for name, values in self.channels.items():
            if not isinstance(values, dict):
                raise ValueError(f"sensor channel {name!r} must be an object")
            dim = CHANNEL_DIMS[name]
            std = self._vector(values.get("std", 0.0), dim, f"{name}.std")
            bias = self._vector(values.get("bias", 0.0), dim, f"{name}.bias")
            if np.any(std < 0):
                raise ValueError(f"sensor channel {name!r} std must be non-negative")
            self._vectors[name] = (std, bias)

    @staticmethod
    def _vector(value, dim: int, label: str) -> np.ndarray:
        arr = np.asarray(value, dtype=np.float64)
        if arr.ndim == 0:
            arr = np.full(dim, float(arr), dtype=np.float64)
        if arr.shape != (dim,) or not np.all(np.isfinite(arr)):
            raise ValueError(f"{label} must be a finite scalar or {dim}-vector")
        return arr

    @classmethod
    def from_file(cls, path: str | None) -> "ObservationNoiseModel":
        if not path:
            return cls()
        config = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(config, dict):
            raise ValueError("sensor-noise JSON must contain an object")
        return cls(config)

    def apply(self, channel: str, value: np.ndarray) -> np.ndarray:
        pair = self._vectors.get(channel)
        if pair is None:
            return value
        std, bias = pair
        sample = self.rng.normal(0.0, std, size=np.asarray(value).shape)
        return (np.asarray(value, dtype=np.float64) + bias + sample).astype(
            np.asarray(value).dtype, copy=False)

    def metadata(self) -> dict:
        return self.config
