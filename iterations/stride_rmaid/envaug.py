"""Add the new observation groups to any PR #14 stage env (any source snapshot).

Nothing about the robot, rewards, randomisation, terrain or the actor/critic
groups changes, so the K variant's env is byte-for-byte PR #14's.

    rma_env    (20)        env facts e for the encoder mu          [RMA]
    rma_hist   (T x 60)    last T policy frames for phi            [RMA]
    id_target  (16)        slot for the measured torques           [IDH]

``rma_hist`` copies the actor group's own terms (same functions, scales, noise
and clips) minus the stateful heading feature, with a longer history.
"""
import copy

from mjlab.managers.observation_manager import ObservationGroupCfg, ObservationTermCfg

from . import facts, variant


def _add_terrain_sensor(cfg):
    """Ground height under each axle, only where the ground is not flat."""
    terrain = cfg.scene.terrain
    if terrain is None or terrain.terrain_type != "generator":
        return
    from mjlab.sensor import ObjRef, RingPatternCfg, TerrainHeightSensorCfg
    sensor = TerrainHeightSensorCfg(
        name=facts.TERRAIN_SENSOR,
        frame=tuple(ObjRef(type="site", name=f"{w}_axle", entity="robot") for w in facts.WHEELS),
        pattern=RingPatternCfg.single_ring(radius=0.04, num_samples=4),
        ray_alignment="yaw", max_distance=1.0, exclude_parent_body=True,
        include_geom_groups=(0,), debug_vis=False)
    cfg.scene.sensors = tuple(cfg.scene.sensors or ()) + (sensor,)


def augment(cfg):
    if not variant.AUGMENTED:
        return cfg
    groups = cfg.observations
    if variant.RMA:
        actor = groups["actor"]
        terms = {name: copy.deepcopy(term) for name, term in actor.terms.items() if name != "heading_feat"}
        widths = ("command", "base_ang_vel", "projected_gravity", "joint_pos", "joint_vel",
                  "actions", "pose_commands")
        if tuple(terms) != widths:
            raise ValueError(f"Unexpected actor terms {tuple(actor.terms)}; rma_hist expects {widths}")
        hist = copy.deepcopy(actor)
        hist.terms = terms
        hist.history_length = variant.HIST
        groups["rma_hist"] = hist
        groups["rma_env"] = ObservationGroupCfg(
            terms={"facts": ObservationTermCfg(func=facts.env_facts)},
            concatenate_terms=True, enable_corruption=False)
        _add_terrain_sensor(cfg)
    if variant.IDH:
        groups["id_target"] = ObservationGroupCfg(
            terms={"tau": ObservationTermCfg(func=facts.id_target_placeholder)},
            concatenate_terms=True, enable_corruption=False)
    return cfg
