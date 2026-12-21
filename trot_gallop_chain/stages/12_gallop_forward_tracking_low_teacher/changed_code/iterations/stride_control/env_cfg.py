import dataclasses
import math
import os

from mjlab.envs.mdp.dr import geom_friction
from mjlab.managers import EventTermCfg, RewardTermCfg, SceneEntityCfg, TerminationTermCfg
from mjlab.managers.observation_manager import ObservationTermCfg
from mjlab.sensor import ContactMatch, ContactSensorCfg
from mjlab.tasks.velocity import mdp

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.phase1_env_cfg import dhav1w_phase1_env_cfg
from xterra_loco.mjlab.tasks.velocity.mdp.go2_parity_rewards import joint_pos_limits
from .commands import StrideCommandCfg
from .events import payload_reset, rigid_payload_reset
from .observations import heading_feat, imu_gravity, measured_gyro, reset_filters
from . import rewards
from .surfaces import randomize_surfaces, strict_self_contact, self_contact_penalty


def nonfinite_state(env):
    """True where a robot's simulated state has gone non-finite (a physics blow-up). Terminating resets it before the
    observations are computed, instead of the trainer stopping on NaN observations (24 Nov runs: ~5 crashes per run)."""
    import torch
    d = env.scene["robot"].data
    ok = (torch.isfinite(d.root_link_pos_w).all(-1) & torch.isfinite(d.root_link_quat_w).all(-1)
          & torch.isfinite(d.root_link_lin_vel_b).all(-1) & torch.isfinite(d.root_link_ang_vel_b).all(-1)
          & torch.isfinite(d.joint_pos).all(-1) & torch.isfinite(d.joint_vel).all(-1))
    return ~ok


def _finite_term(func, name):
    """Observation term with non-finite entries replaced by 0; the envs they came from are flagged for reset."""
    import torch

    def fn(env, **kw):
        out = func(env, **kw)
        bad = ~torch.isfinite(out.reshape(out.shape[0], -1)).all(-1)
        if bool(bad.any()):
            flag = getattr(env, "_stride_obs_bad", None)
            env._stride_obs_bad = bad if flag is None else (flag | bad)
            n = getattr(env, "_stride_obs_bad_count", {})
            n[name] = n.get(name, 0) + int(bad.sum())
            env._stride_obs_bad_count = n
            out = torch.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)
        return out
    return fn


def nonfinite_observation(env):
    """29 Nov: True for envs whose observations had a non-finite entry last step (e.g. a critic contact or height-scan
    term after a blow-up that left the root and joint states finite); they are reset instead of stopping the trainer
    (the control recipe from the gallop stopped on 'critic contains NaN' after 140 iterations)."""
    import torch
    flag = getattr(env, "_stride_obs_bad", None)
    if flag is None:
        return torch.zeros(env.num_envs, dtype=torch.bool, device=env.device)
    env._stride_obs_bad = None
    return flag


def finite_observations(cfg):
    """STRIDE_OBS_FINITE=1 (default): every actor and critic observation term goes through _finite_term."""
    for group in ("actor", "critic"):
        if group not in cfg.observations:
            continue
        for name, term in cfg.observations[group].terms.items():
            if isinstance(term.func, type):
                raise TypeError(f"STRIDE_OBS_FINITE: observation {group}/{name} is a class term, not supported")
            term.func = _finite_term(term.func, f"{group}/{name}")
    cfg.terminations["nonfinite_observation"] = TerminationTermCfg(func=nonfinite_observation)


def env_cfg(play=False):
    cfg = dhav1w_phase1_env_cfg(play=play)
    cap = float(os.environ.get("STRIDE_SPEED_CAP", "7.0"))
    profile = os.environ.get("STRIDE_PROFILE", "mixed")
    if profile not in ("mixed", "fast", "control", "recovery"):
        raise ValueError("Unsupported training profile")
    heading_tau = float(os.environ.get("STRIDE_HEADING_TAU", "4.0"))
    if heading_tau < 0.02:
        raise ValueError("Heading time constant must be at least one control period")
    if not 3.0 <= cap <= 9.5:   # 24 Nov: 3.0 floor (was 5.5) for the calm 4-5 m/s gait trained from scratch
        raise ValueError("Training ceiling must be between 3.0 and 9.5 m/s")
    cfg.episode_length_s = 22.0
    cfg.sim.mujoco.timestep = 0.005
    cfg.sim.mujoco.impratio = float(os.environ.get("STRIDE_IMPRATIO", "100"))
    cfg.decimation = 4
    cfg.sim.njmax = 600
    cfg.sim.contact_sensor_maxmatch = 150
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None
    if os.environ.get("STRIDE_SURFACES") == "mixed":
        from mjlab.terrains import TerrainGeneratorCfg, BoxFlatTerrainCfg, HfRandomUniformTerrainCfg
        cfg.scene.terrain.terrain_type = "generator"
        cfg.scene.terrain.terrain_generator = TerrainGeneratorCfg(
            seed=7610, size=(16.,16.), border_width=80., num_rows=4, num_cols=4,
            curriculum=False, difficulty_range=(0.,1.), sub_terrains={
                "flat":BoxFlatTerrainCfg(proportion=.6),
                "rough":HfRandomUniformTerrainCfg(proportion=.4, noise_range=(.005,.025),
                    noise_step=.005, downsampled_scale=.2, horizontal_scale=.2)})
    if profile == "recovery":
        from mjlab.terrains import TerrainGeneratorCfg, BoxFlatTerrainCfg, HfRandomUniformTerrainCfg
        from .recovery_terrain import SphereBumpTerrainCfg, outside_recovery_tile
        cfg.scene.terrain.terrain_type = "generator"
        cfg.scene.terrain.terrain_generator = TerrainGeneratorCfg(
            seed=42901, size=(16.,16.), border_width=3., num_rows=4, num_cols=4,
            curriculum=False, difficulty_range=(0.,1.), sub_terrains={
                "flat":BoxFlatTerrainCfg(proportion=.15),
                "bumps":SphereBumpTerrainCfg(proportion=.60),
                "rough":HfRandomUniformTerrainCfg(proportion=.25, noise_range=(.01,.12),
                    noise_step=.005, downsampled_scale=.2, horizontal_scale=.2)})
        cfg.terminations["recovery_tile_boundary"] = TerminationTermCfg(
            func=outside_recovery_tile, time_out=True)
    cfg.curriculum = {}
    old = cfg.commands["twist"]
    twist = StrideCommandCfg(**{f.name: getattr(old, f.name) for f in dataclasses.fields(old)})
    twist.profile = profile
    twist.fast_speed_band = float(os.environ.get("STRIDE_FAST_BAND", "2.0"))
    if not 0.0 < twist.fast_speed_band <= 4.0:
        raise ValueError("Fast command band must be in (0, 4] m/s")
    twist.fast_straight_lanes = int(os.environ.get("STRIDE_STRAIGHT_LANES", "12"))
    if not 1 <= twist.fast_straight_lanes <= 18:
        raise ValueError("Straight-lane count must be between 1 and 18")
    twist.acs = os.environ.get("STRIDE_ACS", "0") == "1"     # adaptive command scheduling, commands.py _acs
    twist.acs_dv = float(os.environ.get("STRIDE_ACS_DV", "1.0"))
    twist.acs_frac = float(os.environ.get("STRIDE_ACS_FRAC", "0.75"))
    twist.ranges.lin_vel_x = (-0.5, cap)
    if profile == "control":
        twist.ranges.lin_vel_x = (-1.0, cap)
    twist.ranges.lin_vel_y = (-0.5, 0.5)
    twist.ranges.ang_vel_z = (-1.0, 1.0)
    twist.ranges.heading = None
    twist.heading_command = False
    twist.rel_heading_envs = 0.0
    twist.rel_forward_envs = 0.0
    twist.rel_standing_envs = 0.0
    twist.rel_atcap_envs = 0.0
    twist.rel_lowspeed_envs = 0.0
    twist.rel_probe_envs = 0.0
    twist.init_velocity_prob = 0.0
    twist.resampling_time_range = (3.0, 5.0)
    cfg.commands["twist"] = twist
    pose = cfg.commands["base_pose"]
    pose.rel_default_envs = float(os.environ.get("STRIDE_DEFAULT_POSE", "0.85"))
    if not 0.0 <= pose.rel_default_envs <= 1.0:
        raise ValueError("Default pose fraction must be between 0 and 1")
    pose.ranges.height = (-0.12, 0.03)
    pose.ranges.pitch = (-0.15, 0.15)
    pose.ranges.roll = (-0.12, 0.12)
    for name in ("FL", "FR", "RL", "RR"):
        cfg.actions[f"Vel_{name}"].scale = {".*_wheel_joint": 10.0}
    actor = cfg.observations["actor"].terms
    actor["base_ang_vel"].func = measured_gyro
    actor["base_ang_vel"].noise = None
    for group in ("actor", "critic"):
        cfg.observations[group].terms["heading_feat"] = ObservationTermCfg(
            func=heading_feat, params={"tau_i": heading_tau, "yaw_rate_blend": float(os.environ.get("STRIDE_YAW_RATE", "0.0"))}, clip=(-100.0, 100.0))
    # 29 Nov (ported from the hardware-faithful Stride iteration, it29): IMU-filtered actor tilt (STRIDE_IMU_TAU=lo:hi s; STRIDE_IMU_EXACT share of episodes
    # keeps the truth, default 0.3) and a fixed per-episode gyro bias (STRIDE_GYRO_BIAS rad/s). Unset = unchanged.
    imu_tau = os.environ.get("STRIDE_IMU_TAU")
    imu_tau = tuple(float(x) for x in imu_tau.split(":")) if imu_tau else None
    if imu_tau is not None and not (len(imu_tau) == 2 and 0.05 <= imu_tau[0] <= imu_tau[1]):
        raise ValueError("STRIDE_IMU_TAU must be lo:hi seconds with 0.05 <= lo <= hi")
    if imu_tau is not None:
        actor["projected_gravity"].func = imu_gravity
        print(f"[stride] IMU-filtered tilt: tau {imu_tau} s, exact share {os.environ.get('STRIDE_IMU_EXACT', '0.3')}", flush=True)
    cfg.events["heading_reset"] = EventTermCfg(func=reset_filters, mode="reset", params={
        "imu_tau": imu_tau, "imu_exact": float(os.environ.get("STRIDE_IMU_EXACT", "0.3")),
        "gyro_bias": float(os.environ.get("STRIDE_GYRO_BIAS", "0"))})
    robot = cfg.scene.entities["robot"]
    from .bench_motor import bench_frac
    if bench_frac() > 0.0:        # 26 Nov: measured leg-actuator curve, mirrored for braking; 28 Nov: mix:<p> share of worlds
        from .bench_motor import to_bench
        robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
            to_bench(a, bench_frac()) for a in robot.articulation.actuators))
        print(f"[stride] measured leg-motor curve on {bench_frac():.2f} of the worlds", flush=True)
    wheel_arm = os.environ.get("STRIDE_WHEEL_ARMATURE")   # 25 Nov: locked-wheel training stage (e.g. 20; real 0.01)
    if wheel_arm and not play:
        robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
            dataclasses.replace(a, armature=float(wheel_arm)) if any("wheel" in e for e in a.target_names_expr) else a
            for a in robot.articulation.actuators))
    locked_stage = bool(wheel_arm) and not play
    if locked_stage:   # 26 Nov: legs-only stage-1 rule: wheel velocity target held at 0 (action kept, scale 0)
        for name in ("FL", "FR", "RL", "RR"):
            cfg.actions[f"Vel_{name}"].scale = {".*_wheel_joint": 0.0}
    delay = int(os.environ.get("STRIDE_TRAIN_DELAY", "0"))
    if delay:
        robot.articulation = dataclasses.replace(robot.articulation, actuators=tuple(
            dataclasses.replace(a, delay_min_lag=0, delay_max_lag=delay, delay_update_period=0)
            for a in robot.articulation.actuators))
    collisions = []
    for collision in robot.collisions:
        dimensions = dict(collision.condim or {})
        friction = dict(collision.friction or {})
        for key in dimensions:
            if "wheel" in key:
                dimensions[key] = 6
                friction[key] = (0.8, 0.02, 0.01)
        collisions.append(dataclasses.replace(collision, condim=dimensions, friction=friction,
                                                contype=1, conaffinity=1))
    robot.collisions = tuple(collisions)
    sensors = list(cfg.scene.sensors or ())
    for index, leg in enumerate(("FL", "FR", "RL", "RR")):
        sensor_name = f"stride_self_{index}"
        sensors.append(ContactSensorCfg(name=sensor_name,
            primary=ContactMatch(mode="geom", entity="robot", pattern=(f"{leg}_.*_collision.*",)),
            secondary=ContactMatch(mode="subtree", entity="robot", pattern="base"),
            fields=("found", "force"), reduce="maxforce", secondary_policy="error", num_slots=1,
            history_length=max(4, int(os.environ.get("STRIDE_DECIMATION", "4")))))
        cfg.terminations[sensor_name] = TerminationTermCfg(func=strict_self_contact,
            params={"sensor_name": sensor_name})
    cfg.scene.sensors = tuple(sensors)
    cfg.terminations["unsafe_tilt"] = TerminationTermCfg(func=rewards.excessive_tilt)
    cfg.terminations["nonfinite_state"] = TerminationTermCfg(func=nonfinite_state)   # 26 Nov: reset, don't crash, on NaN
    cfg.terminations["bad_root_state"].params["max_lin_vel"] = 12.0
    rw = cfg.rewards
    weights = {"track_lin_vel_x": 1.2, "track_lin_vel_y": 0.8, "track_ang_vel_z": 1.2,
        "ang_vel_xy": -0.02, "flat_orientation": -3.0, "base_height": -6.0,
        "action_rate": -0.01, "smoothness": -0.005, "wheel_action_rate": -0.01,
        "wheel_action_smoothness": -0.005, "soft_landing": -0.002,
        "joint_deviation_hip": -0.1, "stand_still": -0.5, "no_command_motion": -0.005}
    for name, weight in weights.items():
        if name in rw:
            rw[name].weight = weight
    for name in ("wheel_air_dwell", "joint_pos_penalty"):
        rw.pop(name, None)
    for name, std in (("track_lin_vel_x", 0.4 * cap), ("track_avg_lin_vel_xy", 0.27 * cap)):
        rw[name].params.update(std_min=0.25, std_max=std)
    rw["self_contact_penalty"] = RewardTermCfg(func=self_contact_penalty,
        weight=-float(os.environ.get("STRIDE_CONTACT_WEIGHT", "250")))
    clearance_weight = float(os.environ.get("STRIDE_CLEARANCE_WEIGHT", "0"))
    if clearance_weight:
        from xterra_loco.mjlab.tasks.velocity.mdp.go2_parity_rewards import ipsilateral_foot_distance
        rw["same_side_wheel_clearance"] = RewardTermCfg(
            func=ipsilateral_foot_distance, weight=-clearance_weight,
            params={"asset_cfg": SceneEntityCfg("robot", site_names=tuple(
                f"{leg}_axle" for leg in ("FL", "FR", "RL", "RR"))),
                "min_distance": 0.22, "command_name": "twist"})
    rw["directional_progress"] = RewardTermCfg(func=rewards.progress, weight=1.2)
    if profile == "fast":
        rw["directional_progress"].weight = float(os.environ.get("STRIDE_PROGRESS", "2.4"))
    elif profile == "control":
        if "STRIDE_CTRL_PROGRESS" in os.environ:   # 4 Dec trot speed-up run; default stays 1.2 (the recipe's STRIDE_PROGRESS is for fast/recovery)
            rw["directional_progress"].weight = float(os.environ["STRIDE_CTRL_PROGRESS"])
        rw["track_lin_vel_x"].weight = 2.0
        rw["track_lin_vel_y"].weight = 3.0
        rw["track_ang_vel_z"].weight = 2.0
    elif profile == "recovery":
        rw["directional_progress"].weight = float(os.environ.get("STRIDE_PROGRESS", ".75"))
        rw["track_lin_vel_x"].weight = 2.0
        rw["track_lin_vel_y"].weight = 1.5
        rw["track_ang_vel_z"].weight = 2.0
        rw["flat_orientation"].weight = -6.0
        rw["joint_deviation_hip"].weight = -.3
    rw["joint_position_limits"] = RewardTermCfg(func=joint_pos_limits, weight=-5.0,
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=(".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"))})
    for name, function, weight in [("heading_error", rewards.heading_error, -1.5),
                                  ("yaw_error", rewards.yaw_error, -0.5),
                                  ("launch_progress", rewards.launch_progress, 0.4),
                                  ("zero_stance", rewards.zero_stance, -2.0),
                                  ("joint_speed_margin", rewards.joint_speed_margin, -0.1)]:
        rw[name] = RewardTermCfg(func=function, weight=weight)
    if os.environ.get("STRIDE_GALLOP", "0") == "1":             # gallop fine-tune: pair match + 40 ms pair gap
        from .gallop import gallop_gap, pair_similarity
        if os.environ.get("STRIDE_GALLOP_KEEP_TILT", "0") != "1":     # 27 Nov: =1 keeps them (gl nose-dived / reared up)
            for name in ("flat_orientation", "ang_vel_xy", "lin_vel_z"):   # no tilt / wobble terms (as bound-sym v1)
                rw.pop(name, None)
        rw["pair_similarity"] = RewardTermCfg(func=pair_similarity, params={"command_name": "twist"},
            weight=float(os.environ.get("STRIDE_W_PAIR", "1.0")))
        rw["gallop_gap"] = RewardTermCfg(func=gallop_gap, params={"command_name": "twist"},
            weight=float(os.environ.get("STRIDE_W_GALLOP", "2.0")))
    if os.environ.get("STRIDE_W_TRACKX"):                         # 27 Nov: forward speed-tracking weight (control profile 2.0)
        rw["track_lin_vel_x"].weight = float(os.environ["STRIDE_W_TRACKX"])
    if os.environ.get("STRIDE_TRACKX_K"):                         # 6 Dec: forward-tracking kernel width std = clip(k|cmd_x|,
        rw["track_lin_vel_x"].params["k"] = float(os.environ["STRIDE_TRACKX_K"])   # 0.25, 0.4 cap); default k 0.4 (std 2.6 m/s at 6.5)
    for name, knob in (("flat_orientation", "STRIDE_W_FLAT"), ("ang_vel_xy", "STRIDE_W_ANGXY"), ("lin_vel_z", "STRIDE_W_LINZ")):
        if os.environ.get(knob) and name in rw:                   # 27 Nov: tilt / pitch-rate / bounce weights
            rw[name].weight = float(os.environ[knob])
    if not play:
        inertia = cfg.events["base_inertia"]
        cfg.events["base_inertia"] = dataclasses.replace(inertia, func=payload_reset, mode="reset", interval_range_s=None,
            is_global_time=False, params={"asset_cfg": inertia.params["asset_cfg"],
                "alpha_range": (0.0, 0.5 * math.log1p(5.0 / 8.07906075)),
                "t1_range": (-0.04, 0.04), "t2_range": (-0.04, 0.04),
                "t3_range": (0.0, 0.08), "zero_frac": float(os.environ.get("STRIDE_NOMINAL_FRACTION", "0.35"))})
        if os.environ.get("STRIDE_PAYLOAD") == "rigid":
            cfg.events["base_inertia"] = dataclasses.replace(cfg.events["base_inertia"],
                func=rigid_payload_reset, params={"asset_cfg": inertia.params["asset_cfg"],
                    "zero_frac": float(os.environ.get("STRIDE_NOMINAL_FRACTION", "0.65")),
                    "max_mass": 5.0, "offset_xy": 0.07, "height": 0.14, "corner_fraction": 0.5})
            if os.environ.get("STRIDE_PAY_MAX"):     # 5 Dec team limits: <= 12 kg, CoM +-8.4 cm x/y, 0.10-0.268 m up
                pp = cfg.events["base_inertia"].params
                pp["max_mass"] = float(os.environ["STRIDE_PAY_MAX"])
                pp["offset_xy"] = float(os.environ.get("STRIDE_PAY_XY", "0.07"))
                pp["corner_fraction"] = float(os.environ.get("STRIDE_PAY_CORNER", "0.5"))
                if os.environ.get("STRIDE_PAY_Z"):
                    pp["height_range"] = tuple(float(x) for x in os.environ["STRIDE_PAY_Z"].split(":"))
                if os.environ.get("STRIDE_PAY_RAMP"):   # start_mass:iterations
                    a, b = os.environ["STRIDE_PAY_RAMP"].split(":")
                    pp["start_mass"], pp["ramp_iters"] = float(a), float(b)
                print(f"[stride] rigid payload {pp}", flush=True)
        cfg.events["foot_friction"].params.update(ranges=(0.55, 1.05), axes=[0])
        cfg.events["rolling_friction"] = EventTermCfg(func=geom_friction, mode="startup",
            params={"asset_cfg": SceneEntityCfg("robot", geom_names=tuple(
                f"{leg}_wheel_collision" for leg in ("FL", "FR", "RL", "RR"))),
                "ranges": (0.007, 0.012), "axes": [2], "operation": "abs"})
        cfg.events["push_robot"].interval_range_s = (8.0, 14.0)
        cfg.events["push_robot"].params["velocity_range"] = {
            "x": (-0.4, 0.4), "y": (-0.6, 0.6), "yaw": (-0.25, 0.25)}
        cfg.events["reset_base"].params["velocity_range"] = {}
        from .shove import apply as shove_apply             # 27 Nov: STRIDE_PUSH_MAX shove curriculum (no-op unset)
        shove_apply(cfg)
        from .rolling_start import apply as roll_apply      # 4 Dec: STRIDE_ROLL_FRAC rolling starts (no-op unset)
        roll_apply(cfg)
        if os.environ.get("STRIDE_SURFACES") == "mixed":
            cfg.events.pop("foot_friction", None)
            cfg.events.pop("rolling_friction", None)
            cfg.events["surface_reset"] = EventTermCfg(func=randomize_surfaces, mode="reset",
                params={"asset_cfg":SceneEntityCfg("robot", geom_names=tuple(
                    f"{leg}_wheel_collision" for leg in ("FL","FR","RL","RR")))})
    if locked_stage:   # legs-only stage-1 recipe: no penalty on wheel touchdowns, pay +0.5 for steps (air time > 0.1 s)
        rw.pop("wheel_contact_cycles", None)
        rw.pop("wheel_air_dwell", None)
        from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr
        rw["feet_air_time"] = RewardTermCfg(func=gpr.feet_air_time, weight=0.5, params={
            "sensor_name": "wheels_ground_contact", "command_name": "twist", "threshold": 0.1, "command_threshold": 0.1})
    if os.environ.get("STRIDE_FREE_CALF", "0") == "1":          # 28 Nov: no calf terms in joint_torques / joint_position_limits
        for name in ("joint_torques", "joint_position_limits"):     # (joint_speed_margin drops the calf in rewards.py)
            if name in rw:
                rw[name].params["asset_cfg"] = SceneEntityCfg("robot", joint_names=(".*_hip_joint", ".*_thigh_joint"))
        print("[stride] STRIDE_FREE_CALF=1: calf out of joint_torques, joint_position_limits, joint_speed_margin", flush=True)
    if os.environ.get("STRIDE_FREE_THIGH", "0") == "1":         # 5 Dec user: "try removing constraints from thigh motors"
        for name in ("joint_torques", "joint_position_limits"):     # thigh out of the torque-L2 and joint-range penalties
            if name in rw:                                          # (joint_speed_margin and torque_over_90 drop it in
                rw[name].params["asset_cfg"] = SceneEntityCfg("robot", joint_names=(".*_hip_joint", ".*_calf_joint"))   # rewards.py / bench_motor.py)
        print("[stride] STRIDE_FREE_THIGH=1: thigh out of joint_torques, joint_position_limits, joint_speed_margin, torque_over_90", flush=True)
    step_w = float(os.environ.get("STRIDE_STEP_W", "0"))   # 5 Dec: pay for steps (air time > STRIDE_STEP_AIR s) above STRIDE_STEP_VMIN m/s
    if step_w and not play:                                # command, so the free-wheel trot steps instead of locking into rolling
        from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr
        rw["feet_air_time"] = RewardTermCfg(func=gpr.feet_air_time, weight=step_w, params={
            "sensor_name": "wheels_ground_contact", "command_name": "twist",
            "threshold": float(os.environ.get("STRIDE_STEP_AIR", "0.1")),
            "command_threshold": float(os.environ.get("STRIDE_STEP_VMIN", "2.8"))})
        print(f"[stride] step reward {step_w} for air time > {rw['feet_air_time'].params['threshold']} s above "
              f"{rw['feet_air_time'].params['command_threshold']} m/s command", flush=True)
    if not play:                                           # 5 Dec: trot -> bound -> gallop schedule (STRIDE_GAIT_W, off unset)
        from .gait_sched import apply as gait_apply
        gait_apply(cfg.rewards, RewardTermCfg)
    w_trq90 = float(os.environ.get("STRIDE_W_TRQ90", "0"))
    if w_trq90 and not play:                               # torque above 90 % of the measured curve
        from .bench_motor import torque_over_90
        cfg.rewards["torque_over_90"] = RewardTermCfg(func=torque_over_90, weight=w_trq90)
    from iterations import gate   # review-meet gate terms, GATE_* knobs (off unless set)
    cfg = gate.apply(cfg, play)
    from iterations import wheel_cap   # 4 Dec: wheel-speed cap (XTWC_* knobs, off unless set; the wheel-cap module)
    cfg = wheel_cap.apply(cfg, play)
    if not play:                  # 29 Nov: STRIDE_HANDOVER=1 slow-net -> gallop handover recipe (no-op unset)
        from .handover import apply as handover_apply
        cfg = handover_apply(cfg)
        from .low_pose import apply as low_pose_apply     # 29 Nov: STRIDE_LOWPOSE_W gallop pose below 4 m/s (no-op unset)
        cfg = low_pose_apply(cfg)
    if not play and os.environ.get("STRIDE_OBS_FINITE", "1") == "1":
        finite_observations(cfg)
    return cfg
