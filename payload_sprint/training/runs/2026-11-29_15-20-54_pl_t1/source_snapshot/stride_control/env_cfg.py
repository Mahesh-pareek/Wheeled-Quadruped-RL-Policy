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
from mjlab.envs.mdp.terminations import nan_detection
from .events import actuator_law_reset, payload_reset, rigid_payload_reset
from .observations import delayed, heading_feat, imu_gravity, measured_gyro, motor_law, realism_params, reset_filters
from . import rewards
from .surfaces import randomize_surfaces, strict_self_contact, self_contact_penalty


def env_cfg(play=False):
    cfg = dhav1w_phase1_env_cfg(play=play)
    cap = float(os.environ.get("STRIDE_SPEED_CAP", "7.0"))
    profile = os.environ.get("STRIDE_PROFILE", "mixed")
    if profile not in ("mixed", "fast", "control", "recovery"):
        raise ValueError("Unsupported training profile")
    heading_tau = float(os.environ.get("STRIDE_HEADING_TAU", "4.0"))
    if heading_tau < 0.02:
        raise ValueError("Heading time constant must be at least one control period")
    if not 5.5 <= cap <= 9.5:
        raise ValueError("Training ceiling must be between 5.5 and 9.5 m/s")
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
        from .surfaces import surface_level
        level = surface_level()  # it29 phases: 1 = the full mix, lower = less and lower rough ground
        steps = float(os.environ.get("STRIDE_STEPS", "0"))  # riskfix: share of curb-like 2-10 cm box-grid tiles (R9/R10)
        cfg.scene.terrain.terrain_type = "generator"
        cfg.scene.terrain.terrain_generator = TerrainGeneratorCfg(
            seed=7610, size=(16.,16.), border_width=80., num_rows=4, num_cols=4,
            curriculum=False, difficulty_range=(0.,1.), sub_terrains={
                "flat":BoxFlatTerrainCfg(proportion=1 - .4*level - steps),
                "rough":HfRandomUniformTerrainCfg(proportion=.4*level, noise_range=(.005,.005 + .02*level),
                    noise_step=.005, downsampled_scale=.2, horizontal_scale=.2)})
        if steps:
            from mjlab.terrains import BoxRandomGridTerrainCfg
            cfg.scene.terrain.terrain_generator.sub_terrains["steps"] = BoxRandomGridTerrainCfg(
                proportion=steps, grid_width=1.0, grid_height_range=(.02, .10), platform_width=2.0)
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
    # it29 realism: IMU-filtered actor tilt (STRIDE_IMU_TAU=lo:hi s, STRIDE_IMU_EXACT share keeps the truth)
    # and a fixed per-episode gyro bias (STRIDE_GYRO_BIAS rad/s). Unset = PR #14 behaviour.
    imu_tau = os.environ.get("STRIDE_IMU_TAU")
    imu_tau = tuple(float(x) for x in imu_tau.split(":")) if imu_tau else None
    if imu_tau is not None and not (len(imu_tau) == 2 and 0.05 <= imu_tau[0] <= imu_tau[1]):
        raise ValueError("STRIDE_IMU_TAU must be lo:hi seconds with 0.05 <= lo <= hi")
    if imu_tau is not None:
        actor["projected_gravity"].func = imu_gravity
    # it29_n: sub-step sensor delay, up to STRIDE_OBS_DELAY of a policy step per episode (0.5 = 10 ms); unset = off
    obs_delay = float(os.environ.get("STRIDE_OBS_DELAY", "0"))
    if not 0.0 <= obs_delay <= 1.0:
        raise ValueError("STRIDE_OBS_DELAY must be a fraction of a policy step in [0, 1]")
    if obs_delay:
        for name in ("base_ang_vel", "projected_gravity", "joint_pos", "joint_vel"):
            term = actor[name]
            term.params = {"key": name, "inner": term.func, **term.params}
            term.func = delayed
    if os.environ.get("STRIDE_PRIV_CRITIC") == "1":  # it30: critic sees the randomised settings; unset = PR #14 critic
        cfg.observations["critic"].terms["realism"] = ObservationTermCfg(func=realism_params)
    if os.environ.get("STRIDE_LAW_CRITIC") == "1":  # hwfaith: critic sees the motor-law blend (last critic term)
        cfg.observations["critic"].terms["motor_law"] = ObservationTermCfg(func=motor_law)
    cfg.events["heading_reset"] = EventTermCfg(func=reset_filters, mode="reset", params={
        "imu_tau": imu_tau, "imu_exact": float(os.environ.get("STRIDE_IMU_EXACT", "0.3")),
        "gyro_bias": float(os.environ.get("STRIDE_GYRO_BIAS", "0")), "obs_delay": obs_delay})
    robot = cfg.scene.entities["robot"]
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
    # a diverged env (NaN physics) slips past bad_root_state (NaN compares False) and aborts PPO; reset it instead
    cfg.terminations["nan_detection"] = TerminationTermCfg(func=nan_detection)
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
    air = float(os.environ.get("STRIDE_AIR_DWELL", "0"))  # riskfix: keep the four-wheel support penalty, no turn relief
    for name in ("joint_pos_penalty",) if air else ("wheel_air_dwell", "joint_pos_penalty"):
        rw.pop(name, None)
    if air:
        rw["wheel_air_dwell"].weight = -air
        rw["wheel_air_dwell"].params["relax_max"] = 0.0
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
                "min_distance": float(os.environ.get("STRIDE_CLEARANCE_MIN", "0.22")),  # riskfix R11: same-side wheel strike
                "command_name": "twist"})
    rw["directional_progress"] = RewardTermCfg(func=rewards.progress, weight=1.2)
    if profile == "fast":
        rw["directional_progress"].weight = float(os.environ.get("STRIDE_PROGRESS", "2.4"))
    elif profile == "control":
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
    sat_pen = float(os.environ.get("STRIDE_SAT_PEN", "0"))  # hwfaith: requested torque past the motor curve
    if sat_pen:
        rw["torque_saturation"] = RewardTermCfg(func=rewards.torque_saturation, weight=-sat_pen)
    wheel_hip = float(os.environ.get("STRIDE_WHEEL_HIP", "0"))  # riskfix: wheel touches down under the hip
    if wheel_hip:
        rw["wheel_under_hip"] = RewardTermCfg(func=rewards.wheel_under_hip, weight=-wheel_hip)
    if not play:  # hwfaith: a teammate's thigh / trunk-corner clearance (XTC_W_ST) and 1.5 cm self-clearance (XTC_W), off unless set
        from iterations import self_clearance
        self_clearance.apply(cfg)
    for key, value in os.environ.items():  # hwfaith: STRIDE_W_<term>=<weight> overrides any reward weight
        if key.startswith("STRIDE_W_"):
            if key[9:] not in rw:
                raise ValueError(f"{key}: no reward term {key[9:]!r}")
            rw[key[9:]].weight = float(value)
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
                    "max_mass": float(os.environ.get("STRIDE_PAYLOAD_MAX", "5.0")), "offset_xy": 0.07, "height": 0.14, "corner_fraction": 0.5})
        hw_law = float(os.environ.get("STRIDE_HW_LAW", "0"))  # hwfaith: share of episodes on a measured-curve blend
        if not 0.0 <= hw_law <= 1.0:
            raise ValueError("STRIDE_HW_LAW must be a fraction in [0, 1]")
        if hw_law:
            cfg.events["actuator_law"] = EventTermCfg(func=actuator_law_reset, mode="reset", params={"hw_frac": hw_law, "hw_lo": float(os.environ.get("STRIDE_HW_LO", "0"))})
        grip_min = float(os.environ.get("STRIDE_GRIP_MIN", "0.55"))  # it29_f: realistic suite / marble reach 0.25
        if not 0.05 <= grip_min <= 1.05:
            raise ValueError("STRIDE_GRIP_MIN must be between 0.05 and 1.05")
        cfg.events["foot_friction"].params.update(ranges=(grip_min, 1.05), axes=[0])
        cfg.events["rolling_friction"] = EventTermCfg(func=geom_friction, mode="startup",
            params={"asset_cfg": SceneEntityCfg("robot", geom_names=tuple(
                f"{leg}_wheel_collision" for leg in ("FL", "FR", "RL", "RR"))),
                "ranges": (0.007, 0.012), "axes": [2], "operation": "abs"})
        cfg.events["push_robot"].interval_range_s = (8.0, 14.0)
        cfg.events["push_robot"].params["velocity_range"] = {
            "x": (-0.4, 0.4), "y": (-0.6, 0.6), "yaw": (-0.25, 0.25)}
        cfg.events["reset_base"].params["velocity_range"] = {}
        if os.environ.get("STRIDE_SURFACES") == "mixed":
            cfg.events.pop("foot_friction", None)
            cfg.events.pop("rolling_friction", None)
            cfg.events["surface_reset"] = EventTermCfg(func=randomize_surfaces, mode="reset",
                params={"asset_cfg":SceneEntityCfg("robot", geom_names=tuple(
                    f"{leg}_wheel_collision" for leg in ("FL","FR","RL","RR")))})
    return cfg
