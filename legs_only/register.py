"""Registers the legs-only stage-1 task:  xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0

Idea: first learn the fastest pure LEG gait with the wheels held at zero velocity
(like the point feet of the paper's robot), using the paper's Stage-I recipe;
later stages (not in this file) hand the wheels back and fine-tune.

Everything is built by calling the shared recipe and then MODIFYING THE RETURNED
CONFIG OBJECT in memory.  No shared file is edited.
"""

import copy                                              # deep-copy shared configs before changing them
import dataclasses                                       # replace() on frozen dataclasses
import os                                                # read optional env-var switches

from mjlab.managers import CurriculumTermCfg            # wraps a curriculum function + its params
from mjlab.managers.reward_manager import RewardTermCfg  # wraps a reward function + weight + params
from mjlab.managers.scene_entity_config import SceneEntityCfg  # "which joints/bodies" selector for rewards
from mjlab.tasks.registry import register_mjlab_task     # puts the task in mjlab's global registry
from mjlab.terrains import BoxFlatTerrainCfg, HfRandomUniformTerrainCfg  # terrain tiles
from mjlab.sensor import ContactMatch, ContactSensorCfg  # self-collision contact sensor
from mjlab.tasks.velocity import mdp as mjlab_mdp     # shared terrain_levels curriculum

# Shared builders we reuse (read-only):
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.phase1_highspeed_env_cfg import (
    dhav1w_phase1_highspeed_env_cfg,                     # full high-speed env recipe (obs, rewards, DR, terrain...)
)
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import (
    Dhav1wVelocityRunner,                                # runner that asserts the deploy contract + writes deploy.yaml
    dhav1w_phase1_ppo_runner_cfg,                        # PPO settings (8192 envs x 24 steps tuning)
)
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.env_cfgs import (
    LEG_JOINT_NAMES,                                     # regexes for the 12 leg joints
    LEG_ORDER,                                           # ("FL","FR","RL","RR")
)
from xterra_loco.mjlab.tasks.velocity.mdp import rewards as xr  # shared reward functions
from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr  # shared feet_air_time reward

# Our additions (this folder):
from acs_command import upgrade_twist_to_acs             # Eq. 8 command sampler
from speed_curriculum import speed_from_tracking         # tracking-based speed cap
import yaw_rewards                                       # yaw-hold and hip-mirror reward terms
import stage2_rewards                                    # v10 wheel-spin penalty, v8 teacher guidance

TASK_ID = "xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase0"
# v9: stage 2 = the SAME task with the wheels handed back (no armature lock, stock wheel
# action scale).  A separate id so train.py logs it under phase2/ and so stage-1 runs stay
# reproducible: nothing about TASK_ID changes.
TASK_ID_S2 = "xTerra-Mjlab-Velocity-LegsOnly-Dhav1w-Phase2"
# The id shape matters: train.py puts any "...-PhaseN" task in logs/.../phaseN/
# and takes the robot name ("dhav1w") from the experiment name.

# Highest forward speed the cap may ever command.  The paper's Stage I goes to
# 6 m/s; the real legs-only limit of this robot is unknown (~3 m/s is my
# estimate), and the cap only rises while tracking is good, so 6 is safe.
X_CEIL = float(os.environ.get("LEGS_X_CEIL", "6.0"))

# "flat" (default) or "mixed" = flat + uneven to 10 cm with a difficulty ladder.
TERRAIN = os.environ.get("LEGS_TERRAIN", "flat")

# Rewards that only make sense for ROLLING wheels.  They would fight stepping:
# wheel_air_dwell / wheel_contact_cycles penalise a wheel being lifted (a swing
# phase does exactly that), so they are removed.
#
# v2 CHANGE: wheel_action_rate / wheel_action_smoothness are now KEPT.  With the
# wheel scale at 0 the wheel actions have no physical effect, so nothing stops the
# entropy bonus from inflating their noise (the rl_cfg.py comment describes this
# "free entropy channel").  The policy's last-action observation includes those 4
# wheel actions, so the inflated noise is fed back as input.  These two small
# penalties are what kept that channel quiet in the original recipe.
_WHEEL_REWARDS = (
    "wheel_air_dwell",
    "wheel_contact_cycles",
)


def legs_only_cfg(play: bool = False, stage2: bool = False):
    cfg = dhav1w_phase1_highspeed_env_cfg(play=play)     # start from the shared high-speed recipe

    # ---- 1. hold the wheels at zero velocity ---------------------------------
    # Each wheel action term computes target = scale * action (+ default offset 0).
    # Scale 0 => target is always 0 rad/s whatever the policy outputs.  We KEEP the
    # term (rather than deleting it) so the action stays 16-D and the observation
    # stays 60-D x 6, which is what lets stage 2 warm-start these weights.
    # The scale is a dict {joint-regex: value}, so the dict form is required.
    # v9: stage 2 leaves the stock wheel scale alone, so the policy drives the wheels again.
    for leg in ([] if stage2 else LEG_ORDER):            # FL, FR, RL, RR
        cfg.actions[f"Vel_{leg}"].scale = {".*_wheel_joint": 0.0}

    # v2, AND THE MAIN FIX: lock the wheel instead of damping it.
    #
    # The stock wheel actuator has damping kd = 0.5, so a zero velocity target gives
    # torque = -0.5*w: a VISCOUS BRAKE whose drag grows with speed.  Measured on this
    # model (scratchpad check_drag.py), total drag from four grounded wheels vs the
    # ~135 N of thrust ground friction can supply (mu 0.6 x 225 N):
    #       0.25 m/s ->  24 N (0.18x)      1.0 m/s -> 110 N (0.81x)
    #       0.50 m/s ->  55 N (0.41x)      2.0 m/s -> 248 N (1.84x)
    # So at 1 m/s nearly the whole friction budget goes into fighting the wheels, and
    # 2 m/s is physically impossible.  Run 1 stood still because moving was close to
    # impossible, not (only) because the reward table was wrong.
    #
    # Raising the DAMPING instead does not work: measured over 150 steps of zero
    # action, kd 10 and kd 100 left the wheels turning FASTER than stock (2.3 rad/s
    # vs 0.17) and trebled base drift, because the brake saturates at 14 N.m and the
    # saturated torque chatters against the leg as a disturbance.
    #
    # Raising the wheel's ARMATURE (rotor inertia) works instead.  Ground friction
    # can apply only ~2.9 N.m to a wheel (34 N at a 0.086 m radius), so with armature
    # 20 the wheel's spin-up is 0.15 rad/s^2 and it simply never turns: measured
    # |omega| 0.007 rad/s (0.001 m/s of roll) with base drift 0.027 m, as quiet as
    # the stock actuator.  The wheel becomes a RIGID ROUND FOOT -- the paper's
    # point-foot analogue -- and a planted foot has no rolling drag.  Armature only
    # enters the wheel DOF's own inertia, so leg dynamics are untouched.
    #
    # THIS IS A PHYSICS DEVIATION (README section 5: actuator parameters are
    # characterisations, not hyperparameters).  It is confined to this stage-1
    # scaffold, whose policy is only ever a warm-start donor; stage 2 restores the
    # real wheel.  Stage-1 speeds are NOT transferable.  Ask the organisers before
    # relying on it.  LEGS_WHEEL_ARMATURE=0.01 restores the stock actuator.
    # v9: stage 2 skips this block entirely, so the wheel keeps its stock actuator (the real robot).
    if not stage2:
        arm = float(os.environ.get("LEGS_WHEEL_ARMATURE", "20.0"))
        art = cfg.scene.entities["robot"].articulation   # the robot's actuator list
        new_acts = tuple(
            dataclasses.replace(a, armature=arm)         # same actuator, new rotor inertia
            if tuple(a.target_names_expr) == (".*_wheel_joint",) else a
            for a in art.actuators
        )
        cfg.scene.entities["robot"].articulation = dataclasses.replace(art, actuators=new_acts)

    # ---- 1b. turn SELF-COLLISION back on --------------------------------------
    # The shared FULL_COLLISION sets contype=1, conaffinity=0, which switches off
    # every robot-robot contact: measured on the compiled training model, 0 of the
    # 78 possible robot geom pairs can touch, while the raw MJCF (contype=1,
    # conaffinity=1) -- and therefore the evaluator -- allows all 78.
    #
    # A rolling policy rarely crosses its own limbs, so this costs the stock task
    # little.  A fast LEG gait does: measured on the v3 run's model_1000 at 4 m/s
    # with contacts enabled, the policy self-collided on 9.6% of steps, up to 6
    # contacts at once, 283 N peak (above the robot's 225 N weight) and 1.5 cm of
    # interpenetration -- mostly FL_wheel into RL_wheel and FR into RR, i.e. the
    # front and rear legs on one side overlapping.  Problem statement criterion 5
    # is "No self collisions", so that policy is not submittable.
    #
    # Unlike the wheel armature this is NOT a deviation: it moves the simulation
    # TOWARDS the real robot (and towards the evaluator's own MJCF).  It costs
    # throughput -- more candidate contact pairs per step.
    self_coll = os.environ.get("LEGS_SELF_COLLISION", "1") == "1"
    if self_coll:
        ent = cfg.scene.entities["robot"]
        ent.collisions = tuple(
            dataclasses.replace(c, conaffinity=1)        # 1 => robot geoms see each other
            for c in ent.collisions
        )
        # A sensor so the reward can SEE those contacts. The shared env_cfgs.py
        # dropped its self_collision sensor because "nothing consumes them"; here
        # the collision penalty below consumes it.  primary = the limb geoms that
        # actually overlap (measured: wheel-wheel and wheel-calf), secondary = any
        # robot collision geom.  `reduce="none"` keeps one slot per primary geom,
        # which is the [B, N, H, 3] force history `undesired_contacts` expects.
        # mjlab's ContactSensor needs the secondary to resolve to ONE name (or no
        # filter at all, which then also matches the floor -- measured: a standing
        # robot scored 3.6 "self collisions" that were really its four wheels on
        # the ground).  So the penalty is written as explicit geom PAIRS, one
        # sensor each, which is exactly what the measurement said is happening:
        # FL_wheel into RL_wheel (857 contact steps) and FR into RR (651), i.e.
        # the front and rear legs on one side overlapping, plus the same-side
        # wheel-into-calf pair (430).  Those three patterns were ~100% of the
        # contacts seen on the v3 policy.
        #
        # Anything NOT in this list is still penalised, just implicitly: with
        # conaffinity=1 the contact is physically simulated, so limbs that hit
        # each other disturb the base and cost tracking and stability reward.
        _PAIRS = (
            ("FL_wheel_collision", "RL_wheel_collision"),
            ("FR_wheel_collision", "RR_wheel_collision"),
            ("FL_wheel_collision", "RL_calf_collision3"),
            ("FR_wheel_collision", "RR_calf_collision3"),
        )
        _sensors = tuple(
            ContactSensorCfg(
                name=f"selfcoll_{i}",
                primary=ContactMatch(mode="geom", entity="robot", pattern=(a,)),
                secondary=ContactMatch(mode="geom", entity="robot", pattern=b),
                fields=("found", "force"),
                reduce="none",
                num_slots=1,
                history_length=4,                        # = decimation, per env_cfgs.py
            )
            for i, (a, b) in enumerate(_PAIRS)
        )
        cfg.scene.sensors = (cfg.scene.sensors or ()) + _sensors

    # ---- 2. rewards -----------------------------------------------------------
    # v9: in stage 2 these two are kept only if LEGS_S2_WHEEL_REWARDS=1.  Off by default: they
    # penalise lifting a wheel, which is what a leg-sweep gait does on every swing phase.
    if not (stage2 and os.environ.get("LEGS_S2_WHEEL_REWARDS", "0") == "1"):
        for k in _WHEEL_REWARDS:                         # drop wheel-only terms (see above)
            cfg.rewards.pop(k, None)                     # None default: ignore if already absent

    # joint_pos_penalty pulls every leg joint back towards the default stance with
    # weight -0.5.  A trot/gallop needs the legs to leave that pose, so remove it.
    cfg.rewards.pop("joint_pos_penalty", None)

    # Paper Table I, Stage-1 weights, applied by name where the term exists here:
    cfg.rewards["ang_vel_xy"].weight = -0.02             # roll/pitch rate penalty (repo had -0.05)
    cfg.rewards["flat_orientation"].weight = -5.0        # keep the trunk level   (repo had -2.5)
    cfg.rewards["base_height"].weight = -10.0            # keep trunk height      (repo had -5.0)

    # v2: paper Table I smoothness weights.  The shared recipe uses -0.08 / -0.04,
    # i.e. 8x the paper's -0.01 / -0.005.  In run 1 these two terms were the biggest
    # penalties early on (about -1.2 and -1.7 per step) and the policy settled into
    # standing still, which makes both nearly zero.
    cfg.rewards["action_rate"].weight = -0.01            # (a_t - a_{t-1})^2   (repo had -0.08)
    cfg.rewards["smoothness"].weight = -0.005            # second difference   (repo had -0.04)

    # v2: cut the standing-still payout.  Measured on a motionless robot under a
    # 1 m/s forward command, 92% of the total reward came from track_lin_vel_y and
    # track_ang_vel_z, which both score PERFECTLY when the robot does nothing (their
    # commands are ~0 and so is the robot).  The repo's own _percmd_err2 docstring
    # warns that exactly this inflates an "alive bonus" and stalls traversal.
    # -0.5 is the paper's Table I weight for angular tracking; the paper has no
    # separate lateral term at all, so 0.3 is a judgement call for stage 1.
    cfg.rewards["track_ang_vel_z"].weight = 0.5          # paper Table I (repo had 1.0)
    cfg.rewards["track_lin_vel_y"].weight = 0.3          # stage 1 is about FORWARD speed

    # v2: a gait-bootstrapping reward.  Run 1 never left the standing pose, so
    # nothing taught it to lift a foot.  feet_air_time pays (last_air_time -
    # threshold) at each touchdown while a nonzero command is active (shared
    # function, gated at |cmd| > 0.1), using the wheel contact sensor that tracks
    # air time.  Threshold 0.1 s is below a fast gait's swing time, so any
    # deliberate step is paid.  The paper has no such term; this is my addition.
    # v3: the paper's Table I `collision` term (n_col, weight -1.0, Stage 1 only),
    # which the first two runs were missing.  Counts bodies in undesired contact,
    # so with self-collision enabled above it prices limb-on-limb contact directly
    # rather than leaving it free.  The legs are the parts that overlap: the trunk
    # already has its own `base_contact` termination.
    if self_coll:
        for _i in range(4):                              # one term per measured pair
            cfg.rewards[f"self_collision_{_i}"] = RewardTermCfg(
                func=gpr.undesired_contacts,
                # Paper Table I uses -1.0.  LEGS_SELFCOLL_W raises it for an A/B
                # run: at -1.0 a contact step costs 0.02 reward, so v3's measured
                # 9.6% contact rate over a 700-step episode would have cost ~1.3,
                # against ~1.6 for directional_progress -- comparable, i.e. the
                # policy can still BUY speed with limb overlap.  A large weight
                # makes any contact dominate and should drive the rate to zero.
                weight=float(os.environ.get("LEGS_SELFCOLL_W", "-1.0")),
                params={"sensor_name": f"selfcoll_{_i}", "threshold": 1.0},
            )

    # v6: YAW fixes (off unless LEGS_YAW_FIX=1, so earlier runs stay reproducible).
    # Measured on v4 / v4hi / v5lim at 2-6 m/s with commanded yaw 0: v5lim drifts one way
    # at every speed (+0.04..+0.13 rad/s, +14..+42 deg in 5.5 s) and v4 / v4hi weave
    # (yaw RMS error 1.4-1.6 rad/s).  My own stage-1 change contributed: to cut the
    # standing payout I had halved track_ang_vel_z (1.0 -> 0.5) and never added the
    # paper's Stage-2 yaw-rate and abduction-mirror terms.  This restores the first and
    # adds the other two, plus a gated |w_z| term that prices uncommanded yaw directly.
    if os.environ.get("LEGS_YAW_FIX", "0") == "1":
        cfg.rewards["track_ang_vel_z"].weight = 1.0                       # was 0.5 in v2-v5
        # LEGS_YAW_REL=1 (v7) measures both yaw terms from the COMMAND instead of from
        # zero, so a commanded turn is never charged.  Default 0 keeps v6's terms.
        # The runs v6w4 / v6w5 were started WITHOUT LEGS_YAW_REL and their environment
        # could not be changed afterwards.  They do carry their RUN_NAME, so the
        # corrected terms are selected by name.  v6scratch is deliberately NOT listed:
        # it is already training with the original terms, and a crash-restart re-imports
        # this file, which must not change its reward mid-run.
        _YAW_REL_RUNS = ("legs_v6w4", "legs_v6w5")
        _rel = (os.environ.get("LEGS_YAW_REL", "0") == "1"
                or os.environ.get("RUN_NAME", "") in _YAW_REL_RUNS)
        cfg.rewards["yaw_rate"] = RewardTermCfg(
            func=yaw_rewards.yaw_rate_rel_l2 if _rel else yaw_rewards.yaw_rate_l2,
            weight=float(os.environ.get("LEGS_W_YAWRATE", "-0.5")),       # paper Table I
            params={"command_name": "twist"} if _rel else {},
        )
        cfg.rewards["yaw_hold"] = RewardTermCfg(
            func=yaw_rewards.yaw_hold_rel if _rel else yaw_rewards.yaw_hold,
            weight=float(os.environ.get("LEGS_W_YAWHOLD", "-1.0")),
            params={"command_name": "twist"},
        )
        cfg.rewards["abad_mirror"] = RewardTermCfg(
            func=yaw_rewards.abad_mirror,
            weight=float(os.environ.get("LEGS_W_ABAD", "-0.5")),          # paper Table I
            params={},
        )

    # v5: ACTUATOR-LIMIT penalties (off unless LEGS_LIMIT_PEN=1, so every earlier run
    # is still reproducible).  The --analyze pass on the finished v4 / v4hi policies
    # at 4 m/s showed that, while self-collision was fixed, all of these still fail:
    #   * calf joints sit ON the torque-speed bound 61-79% of the run,
    #   * calf peak speed is 112-117% of the motor's no-load speed (0 torque there),
    #   * three or four calves go 45-90 mrad PAST their hard joint stop.
    # None of those was priced by any term in the reward set, so the policy used all
    # of them for free.  The repo already ships the right shapers, so these reuse
    # them, restricted to the 12 LEG joints (the locked wheels never approach a limit,
    # and an unlimited wheel joint has no position limit to measure against):
    #   joint_pos_limits         -> the hard-stop overshoot
    #   joint_velocity_reserve   -> speed past the motor's no-load speed
    #   torque_reserve           -> time pinned on the torque-speed bound
    if os.environ.get("LEGS_LIMIT_PEN", "0") == "1":
        _legs = SceneEntityCfg("robot", joint_names=LEG_JOINT_NAMES)
        cfg.rewards["limit_joint_pos"] = RewardTermCfg(
            func=gpr.joint_pos_limits,
            weight=float(os.environ.get("LEGS_W_POS", "-1.0")),
            params={"asset_cfg": _legs},
        )
        cfg.rewards["limit_joint_vel"] = RewardTermCfg(
            func=xr.joint_velocity_reserve,
            weight=float(os.environ.get("LEGS_W_VEL", "-1.0")),
            # max_excess bounds the square: |w| is not capped by w_nl (a back-driven
            # joint can be thrown past it), so the raw shoulder is unbounded.
            params={"asset_cfg": _legs, "u0": 0.85, "max_excess": 3.0},
        )
        cfg.rewards["limit_torque"] = RewardTermCfg(
            func=xr.torque_reserve,
            weight=float(os.environ.get("LEGS_W_TRQ", "-1.0")),
            params={"asset_cfg": _legs, "u0": 0.90},
        )

    # v10 (stage 2 only): negative reward on wheel rotation.  LEGS_W_WHEELSPIN=-0.5 e.g.
    # (0 or unset = off).  The wheels can only lower it by driving velocity targets that
    # oppose the ground's push on them, i.e. a braking torque.
    if stage2 and float(os.environ.get("LEGS_W_WHEELSPIN", "0")) != 0.0:
        cfg.rewards["wheel_spin"] = RewardTermCfg(
            func=stage2_rewards.wheel_spin_l2,
            weight=float(os.environ["LEGS_W_WHEELSPIN"]),
            params={"asset_cfg": SceneEntityCfg("robot", joint_names=(".*_wheel_joint",))},
        )

    # v8 (stage 2 only): student-teacher guidance.  LEGS_TEACHER=<teacher checkpoint>,
    # LEGS_W_TEACH=<negative weight>, LEGS_TEACH_DECAY_ITERS=<iterations until it reaches 0>.
    if stage2 and os.environ.get("LEGS_TEACHER"):
        cfg.rewards["teacher_leg_match"] = RewardTermCfg(
            func=stage2_rewards.teacher_leg_match,
            weight=float(os.environ.get("LEGS_W_TEACH", "-1.0")),
            params={"ckpt": os.environ["LEGS_TEACHER"],
                    "decay_iters": float(os.environ.get("LEGS_TEACH_DECAY_ITERS", "3000"))},
        )

    cfg.rewards["feet_air_time"] = RewardTermCfg(
        func=gpr.feet_air_time,
        weight=0.5,
        params={
            "sensor_name": "wheels_ground_contact",
            "command_name": "twist",
            "threshold": 0.1,
            "command_threshold": 0.1,
        },
    )

    # Paper's joint-power penalty  -1e-6 * sum|tau * joint_vel|  over the LEG joints.
    # (Wheels are held, so they contribute nothing worth penalising.)
    cfg.rewards["joint_power"] = RewardTermCfg(
        func=xr.energy_consumption,                      # shared function: sum(|torque * joint velocity|)
        weight=-1.0e-6,                                  # paper value
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=LEG_JOINT_NAMES)},
    )

    # Keep the tracking kernels wide enough for the new ceiling.  std = clip(k*|cmd|,
    # std_min, std_max); with k=0.4 an uncapped std at the ceiling is 0.4*X_CEIL.
    # If std_max stayed at the old 0.25 the reward would be ~0 at high commands
    # and standing still would win (the README's most common failure).
    # v2: ALSO raise std_min to 0.5.  In run 1 std_min was 0.1, so at a 0.5 m/s command
    # std = 0.2 and a standing robot (error 0.5) scored exp(-6.25) = 0.002: no
    # gradient towards moving until the robot was already within ~0.2 m/s.  With
    # std_min 0.5 the same case scores exp(-1) = 0.37 and the gradient is usable.
    # (The paper's kernel is exp(-e^2), i.e. std = 1.)  Slow-speed precision is
    # traded away for stage 1 on purpose.
    for name, k in (("track_lin_vel_x", 0.4), ("track_avg_lin_vel_xy", 0.27)):
        r = cfg.rewards.get(name)
        if r is not None:
            r.params = {**r.params, "std_min": 0.5, "std_max": max(0.5, k * X_CEIL)}
    prog = cfg.rewards.get("directional_progress")       # pays min(progress, max_progress_rate)
    if prog is not None:
        prog.params = {**prog.params, "max_progress_rate": X_CEIL}  # do not leave the top of the box unpaid

    # ---- 3. terrain: flat only ------------------------------------------------
    # The paper measures top speed on flat ground; slopes and 2 m drops would end
    # episodes of a stepping gait long before it is fast.
    gen = copy.deepcopy(cfg.scene.terrain.terrain_generator)
    if TERRAIN == "mixed":
        # LEGS_TERRAIN=mixed: flat + uneven, which is exactly the envelope the
        # problem statement asks for ("flat + uneven terrain, upto ~10 cm
        # obstacles").  Deliberately NO stairs and NO drop column: the 100 m dash
        # is on open ground, the shared drop column is a 2 m cliff that its own
        # comment questions training on, and both would end a stepping gait's
        # episodes long before it is fast.
        #
        # Measured motivation: the flat-only v4 policy already crosses the 10 cm
        # bump field at 97% of its flat speed with no falls, so uneven costs it
        # almost nothing -- but it was never TRAINED on it, and the stairs result
        # (zero progress, 1 fall in 5) shows how little transfers to ground it has
        # not seen.  This run tests whether training on uneven is ~free.
        gen.sub_terrains = {
            "flat": BoxFlatTerrainCfg(proportion=0.35),
            "random_rough": HfRandomUniformTerrainCfg(
                proportion=0.65,
                noise_range=(0.005, 0.10),               # ramps to the PS's 10 cm
                noise_step=0.005,
                downsampled_scale=0.2,
                horizontal_scale=0.2,                    # measured MJ_MAXCONPAIR bound
            ),
        }
        # A difficulty ladder needs the terrain curriculum to climb it; under
        # `curriculum=True` mjlab sets one COLUMN per sub-terrain, so the grid is
        # num_rows x 2 and num_cols is inert.
        gen.curriculum = True
        gen.num_rows = 10
        cfg.scene.terrain.max_init_terrain_level = gen.num_rows - 1 if play else 0
    else:
        gen.sub_terrains = {"flat": BoxFlatTerrainCfg(proportion=1.0)}
        gen.curriculum = False                           # no ladder => no terrain curriculum
        gen.num_rows, gen.num_cols = (5, 5) if play else (4, 4)
    cfg.scene.terrain.terrain_generator = gen

    if play:                                             # viewer/eval build: no curriculum, no ACS
        return cfg

    # ---- 4. commands: ACS + shorter resampling --------------------------------
    upgrade_twist_to_acs(cfg)                            # swap in the Eq. 8 command class
    twist = cfg.commands["twist"]
    # Eq. 8 changes the command by at most dv=1 m/s per resample.  The stock 7-10 s
    # interval would make the ramp very slow; 2.5 s lets the command climb in steps.
    twist.resampling_time_range = (2.5, 2.5)
    twist.ranges.lin_vel_x = (-0.5, 1.0)                 # starting box; the curriculum owns it afterwards
    # v2: shrink the problem.  Run 1 drew reverse commands about as often as forward
    # ones (ACS around v=0 spans -1..+1) and asked for +-1 m/s sideways as well, so
    # most commands did not reward a forward gait.  Reverse is capped at 0.5 m/s
    # (via reverse_abs below) and lateral at +-0.5 m/s.  Yaw is unchanged.
    twist.ranges.lin_vel_y = (-0.5, 0.5)

    # ---- 5. curriculum: tracking-based speed cap (replaces terrain-keyed one) --
    cfg.curriculum = {}
    if TERRAIN == "mixed":
        # Promotes an env up the difficulty ladder once it travels far enough;
        # without it every env would sit on row 0 and the ladder would be inert.
        cfg.curriculum["terrain_levels"] = CurriculumTermCfg(
            func=mjlab_mdp.terrain_levels_vel, params={"command_name": "twist"},
        )
    cfg.curriculum.update({
        "speed_levels": CurriculumTermCfg(
            func=speed_from_tracking,
            # v3: up_thresh 0.20 -> 0.28.  Measured in the v2 debug run, the pooled
            # relative tracking error settled at 0.28-0.30 and fell only slowly
            # (0.297 -> 0.294 -> 0.280 over ~150 iterations) while the robot was
            # already walking.  At 0.20 the cap stayed pinned at its 1.0 m/s floor
            # for the whole run, so a long run would train at 1 m/s and never reach
            # the speeds this stage exists to find.  0.28 promotes as soon as
            # tracking is better than it is now; down_thresh 0.45 still demotes if a
            # promotion turns out to be premature, so a too-eager cap self-corrects.
            params={"command_name": "twist", "x_min": float(os.environ.get("LEGS_X_MIN", "1.0")), "x_max": X_CEIL,
                    "reverse_abs": 0.5, "up_thresh": 0.28, "down_thresh": 0.45},
        ),
    })
    return cfg


# register_mjlab_task stores the cfgs in a global table keyed by TASK_ID so that
# `train.py --task TASK_ID` can find them.
register_mjlab_task(
    task_id=TASK_ID_S2,
    env_cfg=legs_only_cfg(stage2=True),                  # stage 2: wheels unlocked and driven
    play_env_cfg=legs_only_cfg(play=True, stage2=True),
    rl_cfg=dhav1w_phase1_ppo_runner_cfg(),
    runner_cls=Dhav1wVelocityRunner,
)

register_mjlab_task(
    task_id=TASK_ID,
    env_cfg=legs_only_cfg(),                             # training env
    play_env_cfg=legs_only_cfg(play=True),               # viewer / evaluation env
    rl_cfg=dhav1w_phase1_ppo_runner_cfg(),               # PPO settings (unchanged)
    runner_cls=Dhav1wVelocityRunner,                     # runner with the deploy-contract check
)
