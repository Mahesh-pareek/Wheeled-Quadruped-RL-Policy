"""Model loading for the sim2sim eval drivers.

Shared by scripts/sim2sim_mujoco.py (legged dhav1) and
scripts/sim2sim_mujoco_dhav1w.py (wheeled dhav1w) so the two stay in step.
"""

from __future__ import annotations

import math

import mujoco
import numpy as np

PAYLOAD_BODY = "eval_payload"
SPRING_MASS_BODY = "eval_spring_mass"
MOVING_PAYLOAD_BODY = "eval_dynamic_payload"
# Roughly a 20 x 16 x 10 cm crate. Only the mass and its height matter to the
# dynamics: the geom never collides with anything.
PAYLOAD_HALF_SIZE = (0.10, 0.08, 0.05)


def load_model(path: str, payload_kg: float = 0.0,
               payload_com_z: float = 0.10, payload_com_x: float = 0.0,
               payload_com_y: float = 0.0,
               spring_mass: dict | None = None,
               dynamic_payload: dict | None = None) -> mujoco.MjModel:
    """Compile ``path``, optionally carrying a payload rigidly on the base.

    The payload is a rigid CHILD BODY of ``base``, not a free body held by a
    weld constraint -- which is what the legacy scene_*_payload.xml files do.
    A free body adds 7 qpos / 6 qvel to the model and shifts the joint indices
    the policy's observation contract is built on; a child body leaves nq, nv
    and nu untouched and puts the mass exactly where it was asked for.

    ``payload_com_z`` is measured in the base body frame, so +0.10 m is 10 cm
    above the base origin -- matching the training-time payload band, whose
    COM offset t3 runs to +0.10 m (PAYLOAD_T3_RANGE in dhav1w/env_cfgs.py).
    """
    if not payload_kg and spring_mass is None and dynamic_payload is None:
        return mujoco.MjModel.from_xml_path(path)
    spec = mujoco.MjSpec.from_file(path)
    base = spec.body("base")
    if base is None:
        raise RuntimeError(f"{path}: no body named 'base' to mount a payload on")
    if payload_kg:
        body = base.add_body(name=PAYLOAD_BODY,
                             pos=[float(payload_com_x), float(payload_com_y), float(payload_com_z)])
        geom = body.add_geom(name=f"{PAYLOAD_BODY}_geom",
                             type=mujoco.mjtGeom.mjGEOM_BOX,
                             size=list(PAYLOAD_HALF_SIZE),
                             contype=0, conaffinity=0,
                             rgba=[0.9, 0.4, 0.1, 1.0])
        geom.mass = float(payload_kg)

    spring_qpos0 = None
    if spring_mass is not None:
        mass = float(spring_mass["mass_kg"])
        stiffness = float(spring_mass["stiffness_n_m"])
        damping = float(spring_mass["damping_n_s_m"])
        initial = float(spring_mass.get("initial_displacement_m", 0.05))
        travel = float(spring_mass.get("travel_m", 0.15))
        if mass <= 0 or stiffness <= 0 or damping < 0 or travel <= 0 or abs(initial) >= travel:
            raise ValueError("spring_mass needs mass/stiffness/travel > 0, damping >= 0, and |initial_displacement| < travel")
        spring_ref = mass * 9.81 / stiffness
        spring_body = base.add_body(name=SPRING_MASS_BODY, pos=[0.0, 0.0, 0.105])
        spring_body.add_joint(
            name="eval_spring_mass_slide", type=mujoco.mjtJoint.mjJNT_SLIDE,
            axis=[0.0, 0.0, 1.0], stiffness=stiffness, damping=damping,
            springref=spring_ref, limited=True,
            range=[spring_ref - travel, spring_ref + travel],
        )
        mass_geom = spring_body.add_geom(
            name=f"{SPRING_MASS_BODY}_geom", type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.08, 0.08, 0.035], contype=0, conaffinity=0,
            rgba=[0.18, 0.75, 0.88, 1.0],
        )
        mass_geom.mass = mass
        spring_qpos0 = spring_ref + initial

    dynamic_qpos0 = []
    if dynamic_payload is not None:
        mass = float(dynamic_payload["mass_kg"])

        def _xyz(value, name):
            if isinstance(value, (int, float)):
                values = [float(value)] * 3
            else:
                values = [float(component) for component in value]
            if len(values) != 3 or not all(math.isfinite(v) for v in values):
                raise ValueError(f"dynamic_payload {name} must be a finite scalar or 3-vector")
            return values

        stiffness = _xyz(dynamic_payload["stiffness_n_m"], "stiffness_n_m")
        damping = _xyz(dynamic_payload["damping_n_s_m"], "damping_n_s_m")
        travel = _xyz(dynamic_payload.get("travel_m", 0.10), "travel_m")
        initial = _xyz(dynamic_payload.get("initial_displacement_m", [0.02, -0.03, 0.05]),
                        "initial_displacement_m")
        if (mass <= 0 or any(k <= 0 for k in stiffness) or
                any(c < 0 for c in damping) or
                any(t <= 0 for t in travel) or
                any(abs(offset) >= limit for offset, limit in zip(initial, travel))):
            raise ValueError(
                "dynamic_payload needs positive mass/stiffness/travel, non-negative "
                "damping, and initial displacements strictly inside travel"
            )
        body = base.add_body(
            name=MOVING_PAYLOAD_BODY,
            pos=[float(payload_com_x), float(payload_com_y), float(payload_com_z)],
        )
        mass_geom = body.add_geom(
            name=f"{MOVING_PAYLOAD_BODY}_geom",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.08, 0.08, 0.035],
            contype=0, conaffinity=0,
            rgba=[0.18, 0.75, 0.88, 1.0],
        )
        mass_geom.mass = mass
        for axis, name in enumerate("xyz"):
            spring_ref = mass * 9.81 / stiffness[axis] if axis == 2 else 0.0
            body.add_joint(
                name=f"eval_dynamic_payload_{name}_slide",
                type=mujoco.mjtJoint.mjJNT_SLIDE,
                axis=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]][axis],
                stiffness=stiffness[axis], damping=damping[axis],
                springref=spring_ref, limited=True,
                range=[spring_ref - travel[axis], spring_ref + travel[axis]],
            )
            dynamic_qpos0.append((f"eval_dynamic_payload_{name}_slide",
                                  spring_ref + initial[axis]))

    model = spec.compile()
    if spring_qpos0 is not None:
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "eval_spring_mass_slide")
        model.qpos0[model.jnt_qposadr[joint_id]] = spring_qpos0
    for joint_name, value in dynamic_qpos0:
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name)
        model.qpos0[model.jnt_qposadr[joint_id]] = value
    return model


def set_spawn_yaw(model: mujoco.MjModel, data: mujoco.MjData,
                  yaw_rad: float, joint_name: str = "floating_base") -> None:
    """Rotate the base about world z by ``yaw_rad`` at spawn.

    Needed by the descent rows: a scenario that walks DOWN a staircase spawns
    on the top landing facing -x, which is a spawn attribute, not a command.
    """
    if not yaw_rad:
        return
    jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name)
    if jid < 0:
        raise RuntimeError(f"no free joint named {joint_name!r}")
    adr = model.jnt_qposadr[jid]
    half = 0.5 * float(yaw_rad)
    data.qpos[adr + 3] = math.cos(half)
    data.qpos[adr + 4] = 0.0
    data.qpos[adr + 5] = 0.0
    data.qpos[adr + 6] = math.sin(half)


def prioritize_terrain_contacts(model: mujoco.MjModel,
                                wheel_geom_names: tuple[str, ...]) -> int:
    """Make colliding world geoms supply contact properties to wheel contacts.

    Legacy scene wrappers omit geom priority and condim, so the robot wheel's
    higher-priority material would otherwise override terrain friction. This
    narrowly adjusts colliding world-body geoms to one priority above the
    wheel geoms and preserves at least the wheel contact dimension.
    """
    wheel_ids = [
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        for name in wheel_geom_names
    ]
    wheel_ids = [int(geom_id) for geom_id in wheel_ids if geom_id >= 0]
    if not wheel_ids:
        raise ValueError("no configured wheel collision geoms exist in this model")
    world_contact = ((model.geom_bodyid == 0) &
                     (model.geom_contype != 0) &
                     (model.geom_conaffinity != 0))
    wheel_priority = int(np.max(model.geom_priority[wheel_ids]))
    wheel_condim = int(np.max(model.geom_condim[wheel_ids]))
    model.geom_priority[world_contact] = np.maximum(
        model.geom_priority[world_contact], wheel_priority + 1)
    model.geom_condim[world_contact] = np.maximum(
        model.geom_condim[world_contact], wheel_condim)
    return int(np.count_nonzero(world_contact))


def add_scene_args(parser) -> None:
    """Register the payload / spawn-yaw flags on a driver's ArgumentParser."""
    parser.add_argument("--payload-com-x", type=float, default=0.0)
    parser.add_argument("--payload-com-y", type=float, default=0.0)
    parser.add_argument("--payload-kg", type=float, default=0.0,
                        help="Rigidly mount this much extra mass (kg) on the "
                             "base before compiling. 0 disables.")
    parser.add_argument("--payload-com-z", type=float, default=0.10,
                        help="Payload centre-of-mass height above the base "
                             "origin (m), in the base frame. Default 0.10 m, "
                             "the top of the training payload band.")
    parser.add_argument("--sim-timestep", type=float, default=None,
                        help="Override the scene's solver timestep (s). The "
                             "wheeled MJCF runs at 5e-4 (2 kHz); the control "
                             "decimation is re-derived from this, so the "
                             "policy still runs at its own rate. Changes "
                             "contact-solver fidelity - measure before using.")
    parser.add_argument("--impratio", type=float, default=10.0,
                        help="MuJoCo friction cone impedance ratio (default 10, "
                             "matching the training configuration). Override "
                             "only for a documented solver-sensitivity run.")
    parser.add_argument("--scenario-json", type=str, default=None,
                        help="JSON blob of this rollout's terrain context "
                             "(family, riser_m, height_m, "
                             "attitude_ref_pitch_abs_rad, zero_cmd, ...). "
                             "Recorded into metrics.json under meta.scenario "
                             "and used by the per-scenario metrics in "
                             "the per-scenario metrics to know what terrain they "
                             "are grading.")
    parser.add_argument("--spawn-surface-z", type=float, default=0.0,
                        help="Height of the terrain SURFACE at the spawn point "
                             "(m). The base spawns this far above the policy's "
                             "own training stance height (deploy.yaml's "
                             "init_pos_z), so a row can be placed on a stair "
                             "tread or mid-ramp without hard-coding a base "
                             "height per policy. Ignored if --spawn-z is given, "
                             "which is absolute.")
    parser.add_argument("--spawn-yaw", type=float, default=0.0,
                        help="Base spawn yaw (rad) about world z. Use pi to "
                             "spawn facing -x, e.g. at the top of a staircase "
                             "for a descent row.")
