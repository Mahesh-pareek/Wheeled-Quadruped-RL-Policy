"""Training-only bump fields matching the scorecard's geometric family."""
from dataclasses import dataclass

import mujoco
import numpy as np
from mjlab.terrains.terrain_generator import SubTerrainCfg, TerrainGeometry, TerrainOutput


@dataclass(kw_only=True)
class SphereBumpTerrainCfg(SubTerrainCfg):
    height_range: tuple[float, float] = (.04, .14)
    spacing: float = .55
    radius: float = .28
    spawn_clearance: float = 1.25

    def function(self, difficulty: float, spec: mujoco.MjSpec,
                 rng: np.random.Generator) -> TerrainOutput:
        sx, sy = self.size
        body = spec.body("terrain")
        origin = np.array([sx / 2., sy / 2., 0.])
        base = body.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX,
                             size=(sx / 2., sy / 2., .5), pos=(sx / 2., sy / 2., -.5))
        geometries = [TerrainGeometry(geom=base, color=(.45, .42, .36, 1.))]
        height = self.height_range[0] + difficulty * (self.height_range[1] - self.height_range[0])
        for x in np.arange(.4, sx - .4, self.spacing):
            for y in np.arange(.4, sy - .4, self.spacing):
                px, py = np.array([x, y]) + rng.uniform(-.35, .35, 2) * self.spacing
                radius = self.radius * rng.uniform(.8, 1.4)
                h = height * rng.uniform(.35, 1.)
                if np.linalg.norm(np.array([px, py]) - origin[:2]) < self.spawn_clearance + radius:
                    continue
                geom = body.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE,
                                     size=(radius, 0., 0.), pos=(px, py, h - radius))
                geometries.append(TerrainGeometry(geom=geom, color=(.52, .48, .40, 1.)))
        return TerrainOutput(origin=origin, geometries=geometries)


def outside_recovery_tile(env, half_extent=6.5):
    """Truncate before entering adjacent tiles or a flat terrain border."""
    delta = env.scene["robot"].data.root_link_pos_w[:, :2] - env.scene.env_origins[:, :2]
    return delta.abs().amax(dim=1) > half_extent
