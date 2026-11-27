"""Registers the legs-only stage-1 task: xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0

Idea: first learn the fastest pure LEG gait with the wheels held still (like the
point feet of the paper's robot). Later stages hand the wheels back and fine-tune.

Built by calling the starter recipe and changing the returned config object in
memory. No starter file is edited.
"""

import copy
import dataclasses
import os
from mjlab.tasks.registry import register_mjlab_task
from mjlab.terrains import BoxFlatTerrainCfg, HfRandomUniformTerrainCfg
from mjlab.tasks.velocity import mdp as mjlab_mdp
from mjlab.managers.reward_manager import RewardTermCfg
from mjlab.managers.scene_entity_config import SceneEntityCfg
from xterra_loco.mjlab.tasks.velocity.mdp import rewards as xr              # starter reward functions
from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.phase1_highspeed_env_cfg import (
    dhav1w_phase1_highspeed_env_cfg,
)
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import (
    Dhav1wVelocityRunner,
    dhav1w_phase1_ppo_runner_cfg,
)
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.env_cfgs import (
    LEG_JOINT_NAMES,     # regexes for the 12 leg joints (hip, thigh, calf)
    LEG_ORDER,           # ("FL", "FR", "RL", "RR")
)
import tilt_rewards      # our tilt barrier (tilt_rewards.py in this folder)
import yaw_rewards       # yaw-rate / yaw-hold / hip-mirror terms (yaw_rewards.py)
import pair_rewards      # front-pair / rear-pair similarity (pair_rewards.py)
from mjlab.managers import CurriculumTermCfg
from acs_command import upgrade_twist_to_acs
from speed_curriculum import speed_from_tracking
from mjlab.sensor import ContactMatch, ContactSensorCfg

TASK_ID = "xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0"

# Highest forward speed the curriculum may ever command (paper Stage I: 6 m/s).
X_CEIL = float(os.environ.get("LEGS_X_CEIL", "6.0"))

# "flat" (default) or "mixed" = flat + uneven up to 10 cm with a difficulty ladder.
TERRAIN = os.environ.get("LEGS_TERRAIN", "flat")

# Rolling-wheel rewards that penalise a lifted wheel; a stepping gait lifts one
# every swing. wheel_action_rate / wheel_action_smoothness are KEPT: they stop the
# entropy bonus inflating noise on the dead wheel actions, which feed back as input.
_WHEEL_REWARDS = ("wheel_air_dwell", "wheel_contact_cycles")

# Self-collision pairs measured on v3 (~100% of its contacts): front wheel into the
# same-side rear wheel / rear lower calf.
_PAIRS = (
    ("FL_wheel_collision", "RL_wheel_collision"),
    ("FR_wheel_collision", "RR_wheel_collision"),
    ("FL_wheel_collision", "RL_calf_collision3"),
    ("FR_wheel_collision", "RR_calf_collision3"),
)
# Trunk box + the 4 under-trunk spikes, vs every leg body below the hip.
_TRUNK = ("trunk_collision", "trunk_front_left_collision", "trunk_front_right_collision",
          "trunk_rear_left_collision", "trunk_rear_right_collision")
_LEG_BODIES = tuple(f"{leg}_{part}" for leg in LEG_ORDER
                    for part in ("thigh_link", "calf_link", "wheel"))


def _contact_sensor(name, primary, secondary):
    return ContactSensorCfg(
        name=name,
        primary=primary,
        secondary=secondary,
        fields=("found", "force"),
        reduce="none",          # one slot per primary geom
        num_slots=1,
        history_length=4,       # = physics steps per policy step
    )

def legs_only_cfg(play: bool = False):
    cfg = dhav1w_phase1_highspeed_env_cfg(play=play)    
    # ---- 1. wheel velocity target always 0 ----
    # Each wheel action computes target = scale * action. Scale 0 => target is 0 rad/s
    # whatever the network outputs. The action is KEPT (not deleted) so the network
    # stays 16 outputs / 60x6 inputs, which lets stage 2 warm-start these weights.
    free = os.environ.get("LEGS_FREE_WHEELS", "0") == "1"    # v10: starter wheels, driven by the policy
    if not free:
        for leg in LEG_ORDER:
            cfg.actions[f"Vel_{leg}"].scale = {".*_wheel_joint": 0.0}
    if free:                                                  # it10_sfw: 10 rad/s per action unit
        ws = float(os.environ.get("LEGS_WHEEL_SCALE", "10.0"))
        for leg in LEG_ORDER:
            cfg.actions[f"Vel_{leg}"].scale = {".*_wheel_joint": ws}

    # ---- 2. lock the wheel with armature, not damping ----
    # The stock wheel has damping 0.5, so a zero target is a viscous brake: at 1 m/s
    # its drag eats ~81% of the thrust friction can supply, and 2 m/s is impossible.
    # Armature (rotor inertia) 20: friction can only apply ~2.9 N.m to a wheel, so it
    # never spins up -- it becomes a rigid round foot with no rolling drag.
    # A PHYSICS DEVIATION, stage 1 only. LEGS_WHEEL_ARMATURE=0.01 restores the stock wheel.
    arm = float(os.environ.get("LEGS_WHEEL_ARMATURE", "0.01" if free else "20.0"))
    art = cfg.scene.entities["robot"].articulation
    new_acts = tuple(
        dataclasses.replace(a, armature=arm)
        if tuple(a.target_names_expr) == (".*_wheel_joint",) else a
        for a in art.actuators
    )
    cfg.scene.entities["robot"].articulation = dataclasses.replace(art, actuators=new_acts)

    # ---- 1b. self-collision on ----
    # Starter conaffinity=0 lets no robot geom touch another; the evaluator allows all.
    # Hip links are the trunk's children, which MuJoCo never collides with it.
    self_coll = os.environ.get("LEGS_SELF_COLLISION", "1") == "1"
    if self_coll:
        ent = cfg.scene.entities["robot"]
        ent.collisions = tuple(dataclasses.replace(c, conaffinity=1) for c in ent.collisions)
        cfg.scene.sensors = (cfg.scene.sensors or ()) + tuple(
            _contact_sensor(f"selfcoll_{i}",
                            ContactMatch(mode="geom", entity="robot", pattern=(a,)),
                            ContactMatch(mode="geom", entity="robot", pattern=b))
            for i, (a, b) in enumerate(_PAIRS)
        ) + tuple(
            _contact_sensor(f"trunkcoll_{body}",
                            ContactMatch(mode="geom", entity="robot", pattern=_TRUNK),
                            ContactMatch(mode="body", entity="robot", pattern=body))
            for body in _LEG_BODIES
        )

    # ---- 2b. rewards ----
    for k in _WHEEL_REWARDS:
        cfg.rewards.pop(k, None)                       # remove; no error if absent
    cfg.rewards.pop("joint_pos_penalty", None)         # pulled legs back to the stance

    # Body: wobble is cheap, tilt near the fall angle is expensive.
    cfg.rewards["ang_vel_xy"].weight = -0.01           # roll/pitch RATE (starter -0.05)
    cfg.rewards["flat_orientation"].weight = -1.0      # small tilt (starter -2.5)
    cfg.rewards["base_height"].weight = -10.0          # trunk height (paper; starter -5.0)
    cfg.rewards["tilt_barrier"] = RewardTermCfg(
        func=tilt_rewards.tilt_barrier,
        weight=float(os.environ.get("LEGS_W_TILT", "-5.0")),
        params={"soft_deg": float(os.environ.get("LEGS_TILT_SOFT", "12")),
                "fall_deg": float(os.environ.get("LEGS_TILT_FALL", "20"))},
    )
    # The pose command may ask for up to 17 deg pitch / 11 deg roll, which would
    # sit right on the barrier; keep commanded lean within +-5.7 deg.
    pose = cfg.commands["base_pose"]
    pose.ranges.pitch = (-0.1, 0.1)
    pose.ranges.roll = (-0.1, 0.1)

    # Paper smoothness weights; the starter's 8x larger ones made standing optimal.
    cfg.rewards["action_rate"].weight = -0.01          # (starter -0.08)
    cfg.rewards["smoothness"].weight = -0.005          # (starter -0.04)

    # Cut the standing payout: lateral/yaw tracking score perfectly while motionless.
    cfg.rewards["track_ang_vel_z"].weight = 0.5        # (starter 1.0)
    cfg.rewards["track_lin_vel_y"].weight = 0.3

    # Gait bootstrap: pays (air time - 0.1 s) at each touchdown while commanded.
    cfg.rewards["feet_air_time"] = RewardTermCfg(
        func=gpr.feet_air_time,
        weight=0.5,
        params={"sensor_name": "wheels_ground_contact", "command_name": "twist",
                "threshold": 0.1, "command_threshold": 0.1},
    )
    # Paper joint power: -1e-6 * sum|torque * joint velocity| over the legs.
    cfg.rewards["joint_power"] = RewardTermCfg(
        func=xr.energy_consumption,
        weight=-1.0e-6,
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=LEG_JOINT_NAMES)},
    )
    # Paper `collision` term (-1.0), one per sensor: counts slots in contact over 1 N.
    if self_coll:
        for i in range(len(_PAIRS)):
            cfg.rewards[f"self_collision_{i}"] = RewardTermCfg(
                func=gpr.undesired_contacts,
                weight=float(os.environ.get("LEGS_SELFCOLL_W", "-1.0")),
                params={"sensor_name": f"selfcoll_{i}", "threshold": 1.0},
            )
        for body in _LEG_BODIES:
            cfg.rewards[f"trunk_collision_{body}"] = RewardTermCfg(
                func=gpr.undesired_contacts,
                weight=float(os.environ.get("LEGS_TRUNKCOLL_W", "-1.0")),
                params={"sensor_name": f"trunkcoll_{body}", "threshold": 1.0},
            )
    # v5: price what v4 used for free at 4 m/s (calves on the torque-speed bound 61-79%
    # of the time, at 112-117% of no-load speed, 45-90 mrad past the stop).
    if os.environ.get("LEGS_LIMIT_PEN", "0") == "1":
        _legs = SceneEntityCfg("robot", joint_names=LEG_JOINT_NAMES)
        cfg.rewards["limit_joint_pos"] = RewardTermCfg(          # past the hard joint stop
            func=gpr.joint_pos_limits,
            weight=float(os.environ.get("LEGS_W_POS", "-1.0")),
            params={"asset_cfg": _legs},
        )
        cfg.rewards["limit_joint_vel"] = RewardTermCfg(          # speed past 85% of no-load
            func=xr.joint_velocity_reserve,
            weight=float(os.environ.get("LEGS_W_VEL", "-1.0")),
            params={"asset_cfg": _legs, "u0": 0.85, "max_excess": 3.0},
        )
        cfg.rewards["limit_torque"] = RewardTermCfg(             # torque past 90% of available
            func=xr.torque_reserve,
            weight=float(os.environ.get("LEGS_W_TRQ", "-1.0")),
            params={"asset_cfg": _legs, "u0": 0.90},
        )
    # v6: yaw terms. v5lim drifts one way at speed; the rewrite runs weave instead.
    if os.environ.get("LEGS_YAW_FIX", "0") == "1":
        cfg.rewards["abad_mirror"] = RewardTermCfg(
            func=yaw_rewards.abad_mirror,
            weight=float(os.environ.get("LEGS_W_ABAD", "-0.5")),
        )
        cfg.rewards["yaw_rate"] = RewardTermCfg(              # v12: v6w5's command-relative pair
            func=yaw_rewards.yaw_rate_rel_l2,
            weight=float(os.environ.get("LEGS_W_YAWRATE", "-0.5")),
            params={"command_name": "twist"})
        cfg.rewards["yaw_hold"] = RewardTermCfg(
            func=yaw_rewards.yaw_hold_rel,
            weight=float(os.environ.get("LEGS_W_YAWHOLD", "-1.5")),
            params={"command_name": "twist"})
    # v6: bound test. Reward matching front/rear pairs; drop every wobble/tilt term.
    if os.environ.get("LEGS_BOUND", "0") == "1":
        cfg.rewards["pair_similarity"] = RewardTermCfg(
            func=pair_rewards.pair_similarity,
            weight=float(os.environ.get("LEGS_W_PAIR", "1.0")),
            params={"command_name": "twist"})
        for k in ("tilt_barrier", "ang_vel_xy", "flat_orientation", "lin_vel_z"):
            cfg.rewards.pop(k, None)
    # v8: Raibert 1986 (tables 6.2/6.3): front and rear pairs out of step, roll levelled.
    if os.environ.get("LEGS_BOUND_V2", "0") == "1":                # used with LEGS_BOUND=1
        cfg.rewards["pair_antiphase"] = RewardTermCfg(
            func=pair_rewards.pair_antiphase,
            weight=float(os.environ.get("LEGS_W_ANTI", "1.0")),
            params={"command_name": "twist"})
        cfg.rewards["roll_level"] = RewardTermCfg(func=pair_rewards.roll_level, weight=-1.0)
    # v9: gallop. Pay each pair's trailing foot for landing ~40 ms after its mate.
    if os.environ.get("LEGS_GALLOP", "0") == "1":
        cfg.rewards["gallop_gap"] = RewardTermCfg(
            func=pair_rewards.gallop_gap,
            weight=float(os.environ.get("LEGS_W_GALLOP", "2.0")),
            params={"command_name": "twist",
                    "target": float(os.environ.get("LEGS_GALLOP_GAP", "0.04"))})
    # Widen tracking kernels so high commands still pay and standing still doesn't.
    for name, k in (("track_lin_vel_x", 0.4), ("track_avg_lin_vel_xy", 0.27)):
        r = cfg.rewards.get(name)
        if r is not None:
            r.params = {**r.params, "std_min": 0.5, "std_max": max(0.5, k * X_CEIL)}
    prog = cfg.rewards.get("directional_progress")
    if prog is not None:
        prog.params = {**prog.params, "max_progress_rate": X_CEIL}

    # ---- 3. terrain: flat, or flat + uneven to 10 cm (the problem's envelope) ----
    # No stairs or drop column: they end a stepping gait's episodes long before it is fast.
    gen = copy.deepcopy(cfg.scene.terrain.terrain_generator)
    if TERRAIN == "mixed":
        gen.sub_terrains = {
            "flat": BoxFlatTerrainCfg(proportion=0.35),
            "random_rough": HfRandomUniformTerrainCfg(
                proportion=0.65,
                noise_range=(0.005, 0.10),       # bump height 0.5 cm -> 10 cm over the rows
                noise_step=0.005,
                downsampled_scale=0.2,
                horizontal_scale=0.2,
            ),
        }
        gen.curriculum = True                    # rows = difficulty, one column per type
        gen.num_rows = 10
        cfg.scene.terrain.max_init_terrain_level = gen.num_rows - 1 if play else 0
    else:
        gen.sub_terrains = {"flat": BoxFlatTerrainCfg(proportion=1.0)}
        gen.curriculum = False
        gen.num_rows, gen.num_cols = (5, 5) if play else (4, 4)
    cfg.scene.terrain.terrain_generator = gen

    if play:                                     # viewer/eval: starter commands, no curriculum
        return cfg

    # ---- 4. commands: ACS, resample every 2.5 s ----
    upgrade_twist_to_acs(cfg)
    twist = cfg.commands["twist"]
    twist.resampling_time_range = (2.5, 2.5)
    twist.ranges.lin_vel_x = (-0.5, 1.0)         # starting box; the speed cap owns it afterwards
    twist.ranges.lin_vel_y = (-0.5, 0.5)

    # ---- 5. curriculum: tracking-based speed cap only ----
    cfg.curriculum = {
        "speed_levels": CurriculumTermCfg(
            func=speed_from_tracking,
            params={"command_name": "twist",
                    "x_min": float(os.environ.get("LEGS_X_MIN", "1.0")),
                    "x_max": X_CEIL,
                    "reverse_abs": 0.5,
                    "up_thresh": 0.28,           # 0.20 never promoted (v3)
                    "down_thresh": 0.45},
        ),
    }
    if TERRAIN == "mixed":                       # without it every env stays on row 0
        cfg.curriculum["terrain_levels"] = CurriculumTermCfg(
            func=mjlab_mdp.terrain_levels_vel, params={"command_name": "twist"},
        )

    # v6: fixed narrow speed band (Cooke & Fisher 2025: narrow bands gave symmetric gaits)
    band = os.environ.get("LEGS_BAND")                # e.g. "4.5,5.5"; unset = old behaviour
    if band:
        lo, hi = (float(x) for x in band.split(","))
        twist.ranges.lin_vel_x = (lo, hi)
        del cfg.curriculum["speed_levels"]            # it would overwrite the range every step

    return cfg

def _rl_cfg():                                                # it10: XT_ENTROPY / XT_STD_MAX
    rl = dhav1w_phase1_ppo_runner_cfg()
    rl.algorithm.entropy_coef = float(os.environ.get("LEGS_ENTROPY", "0.01"))
    std_max = os.environ.get("LEGS_STD_MAX")
    if std_max is not None:
        rl.actor.distribution_cfg["std_range"] = (1.0e-6, float(std_max))
    return rl

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=legs_only_cfg(),
    play_env_cfg=legs_only_cfg(play=True),
    rl_cfg=_rl_cfg(),
    runner_cls=Dhav1wVelocityRunner,
)