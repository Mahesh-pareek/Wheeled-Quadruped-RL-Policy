"""Review-meet gate terms (24 Nov): calm, smooth wheel-legged motion with a safe self-gap and sideways tracking.

The organisers' deployability gate rejects heavy leg use when it is not needed (their example: following 4 m/s),
jerky joints, self-collision risk (a distance margin may be added), and not tracking VY. Each knob is off unless set:

  GATE_W_ACC      weight of leg_joint_acc = sum over the 12 leg joints of joint_acc^2 [rad^2/s^4]   e.g. -2e-6
  GATE_W_AIR      weight of wheels_airborne = number of wheels off the ground, while |cmd vx| < GATE_AIR_VMAX
                  (legs may stride above it)                                                       e.g. -0.5
  GATE_AIR_VMAX   default 3.5 m/s (rolling alone reaches ~3.5 m/s: 45 rad/s no-load x 0.086 m wheel radius)
  GATE_W_GAP      weight of self_gap = sum over the backtester's self-clearance pairs of
                  clamp((GATE_GAP_D0 - gap) / 0.01, 0, 3)  (self_clearance.py geometry)            e.g. -1.0
  GATE_GAP_D0     gap the penalty starts at, default 0.04 m
  GATE_W_VY       weight given to the existing track_lin_vel_y (and track_lin_vel_y_lin) terms       e.g. 1.5
  GATE_W_HIP      weight given to the existing joint_deviation_hip term (hip side joint near 0)       e.g. -0.5
  GATE_W_HIPACC   weight of hip_joint_acc = sum over the 4 hip side joints of joint_acc^2 (erratic hips)  e.g. -1e-5
  GATE_W_HIPVEL   weight of hip_joint_vel = sum over the 4 hip side joints of joint_vel^2            e.g. -0.05
  GATE_W_HIPBAND  weight of hip_band = sum over the 4 hip side joints of clamp((|q - q_default| - band) / 10 deg, 0, 2)^2,
                  zero inside the band, so the normal swing is free and only the extremes cost (28 Nov: Stride's
                  sprint swings its front hips to +-41-47 deg at 8.5 m/s; joint_deviation_hip at -1.0 was <2 % of
                  its progress reward and changed nothing)                                            e.g. -15
  GATE_HIPBAND_DEG  half-width of the free band, default 25 deg
  GATE_HIP_CLIP_DEG  hard limit on the hip side-joint position TARGET, +-deg around the default (0), via the position
                  action terms' clip (training AND play). 28 Nov, user: "i want the hips fixed no matter what": every fast Stride
                  gait swings the front hips to 30-45 deg; a clamp only at deployment cost ~1.6 m/s and 4 cm of body height,
                  so the actors train under it. Export with the same limit (hip_clamp.py).            e.g. 20
  GATE_VY_SCALE   v0:v1:min, multiplies track_lin_vel_y (+ _lin) per env by a factor of the forward COMMAND |vx|: 1 up to
                  v0, linear down to min at v1 and above (28 Nov, user: "keep decreasing the sideways weight for higher
                  speeds"; every 1.5-weight run learned to roll or trot slowly to keep v_y ~ 0)   e.g. 1.0:7.0:0.1
  GATE_STOCK_STRAIGHT=1  (28 Nov) GATE_W_VY applies only in envs whose sideways command |vy| >= 0.1; envs without one keep
                  the stock weight. In the gallop chain every raised-weight run learned to roll on its wheels at 2-3 m/s.
  GATE_W_KNEE     29 Nov: weight of knee_floor = sum over legs clamp((GATE_KNEE_MIN - c) / 0.03 m, 0, 3)^2, c = knee height
                  over the ground under that leg's wheel (calf_link z - wheel z + 0.086 m wheel radius). The gallop's
                  2.5-4 m/s crouch puts the knees 7.5-12 cm off the ground on a standing start (standing: 24 cm).   e.g. -1.0
  GATE_KNEE_MIN   default 0.15 m
  GATE_W_ROLL     2 Dec: weight of body_roll = clamp((|roll| - GATE_ROLL_DEAD_DEG) / 5 deg, 0, 3)^2, roll from projected gravity
                  (atan2(g_y, -g_z)); pitch untouched. The 8-9 m/s sprint rolls 14-17 deg even with clean sensors
                  (reviewer limit 17 deg on the realistic suite).                                     e.g. -2.0
  GATE_ROLL_DEAD_DEG  default 5 deg
  GATE_W_HFLOOR   weight of height_floor = clamp((target - GATE_HFLOOR_DROP - h) / 0.05 m, 0, 2)^2, target = the commanded
                  base height (base_pose nominal + command, same sensor as base_height): free down to DROP below the
                  command, quadratic below (28 Nov: Stride sprint under the hip clip squatted to 0.42 m)     e.g. -2.0
  GATE_HFLOOR_DROP  default 0.03 m
  GATE_W_HEADING  weight given to the existing heading_error term (Stride: squared leaky integral of yaw error;
                  pair with STRIDE_HEADING_TAU=20 so slow drift is not forgotten)                     e.g. -4.0
  GATE_W_HEADING_HI  (29 Nov) weight of heading_error once the robot's forward speed v_x (body frame, measured) is at or above
                  GATE_HEADING_VMIN; below it the term keeps its weight (stock, or GATE_W_HEADING). Linear 0.5 m/s ramp from VMIN.
                  The top-speed heading creep (9-30 deg over 15 s, 2-3 m/s of world sideways speed at 7 m/s) costs ~500x
                  less than the progress reward at stock weight.                                     e.g. -40
  GATE_HEADING_VMIN  default 6.0 m/s
  GATE_W_FREACH   4 Dec: weight of front_reach = sum over the two front wheels of clamp((GATE_FREACH_MIN - d) / 0.03 m, 0, 3)^2,
                  d = wheel centre ahead of the whole-body COM along the heading, world horizontal (pitch counts). The free-wheel
                  trot (bigger net, 900) swings its front wheels back to 0.7 cm ahead of the COM at 6 m/s (standing: 27 cm), so a
                  stop or a bump tips it over the front.                                              e.g. -2.0
  GATE_FREACH_MIN  default 0.10 m
  GATE_W_FEETAIR  weight given to the existing feet_air_time reward (the gallop chain pays +0.5 for air time)  e.g. 0

Used by the gallop chain (iterations/hard_conditions.apply) and the Stride stack (stride_control/env_cfg.py).
"""
import os

import torch

E = os.environ.get
W_ACC = float(E("GATE_W_ACC", "0"))
W_AIR = float(E("GATE_W_AIR", "0"))
AIR_VMAX = float(E("GATE_AIR_VMAX", "3.5"))
W_GAP = float(E("GATE_W_GAP", "0"))
GAP_D0 = float(E("GATE_GAP_D0", "0.04"))
W_VY = E("GATE_W_VY")
W_HIP = E("GATE_W_HIP")
W_FEETAIR = E("GATE_W_FEETAIR")
W_HIPACC = float(E("GATE_W_HIPACC", "0"))
W_HIPVEL = float(E("GATE_W_HIPVEL", "0"))
W_HIPBAND = float(E("GATE_W_HIPBAND", "0"))
HIPBAND_DEG = float(E("GATE_HIPBAND_DEG", "25"))
VY_SCALE = E("GATE_VY_SCALE")
HIP_CLIP = E("GATE_HIP_CLIP_DEG")
W_HEADING = E("GATE_W_HEADING")
W_HEADING_HI = E("GATE_W_HEADING_HI")
HEADING_VMIN = float(E("GATE_HEADING_VMIN", "6.0"))
STOCK_STRAIGHT = E("GATE_STOCK_STRAIGHT", "0") == "1"
W_HFLOOR = float(E("GATE_W_HFLOOR", "0"))
W_KNEE = float(E("GATE_W_KNEE", "0"))
KNEE_MIN = float(E("GATE_KNEE_MIN", "0.15"))
W_ROLL = float(E("GATE_W_ROLL", "0"))
ROLL_DEAD = float(E("GATE_ROLL_DEAD_DEG", "5"))
HFLOOR_DROP = float(E("GATE_HFLOOR_DROP", "0.03"))
W_FREACH = float(E("GATE_W_FREACH", "0"))
FREACH_MIN = float(E("GATE_FREACH_MIN", "0.10"))


def leg_joint_acc(env):
    st = getattr(env, "_gate_legs", None)
    robot = env.scene["robot"]
    if st is None:
        ids, _ = robot.find_joints((".*_hip_joint", ".*_thigh_joint", ".*_calf_joint"))
        st = env._gate_legs = torch.as_tensor(ids, device=env.device)
    return torch.sum(torch.square(robot.data.joint_acc[:, st]), dim=1)


def _hips(env):
    st = getattr(env, "_gate_hips", None)
    if st is None:
        ids, _ = env.scene["robot"].find_joints((".*_hip_joint",))
        st = env._gate_hips = torch.as_tensor(ids, device=env.device)
    return st


def hip_joint_acc(env):
    return torch.sum(torch.square(env.scene["robot"].data.joint_acc[:, _hips(env)]), dim=1)


def hip_joint_vel(env):
    return torch.sum(torch.square(env.scene["robot"].data.joint_vel[:, _hips(env)]), dim=1)


def hip_band(env, band_deg: float = HIPBAND_DEG):
    d = env.scene["robot"].data
    h = _hips(env)
    dev = torch.rad2deg((d.joint_pos[:, h] - d.default_joint_pos[:, h]).abs())
    return torch.square(((dev - band_deg) / 10.0).clamp(min=0.0, max=2.0)).sum(dim=1)


def vy_scale(cmd_vx, v0: float, v1: float, smin: float):
    f = ((cmd_vx.abs() - v0) / max(v1 - v0, 1e-6)).clamp(0.0, 1.0)
    return 1.0 - f * (1.0 - smin)


def _vy_scaled(func, v0, v1, smin):
    def scaled(env, **params):
        return func(env, **params) * vy_scale(env.command_manager.get_command("twist")[:, 0], v0, v1, smin)
    scaled.__name__ = getattr(func, "__name__", "vy_term") + "_vscaled"
    return scaled


def _straight_stock(func, ratio):
    def f(env, **params):
        vy = env.command_manager.get_command("twist")[:, 1].abs()
        return func(env, **params) * torch.where(vy >= 0.1, torch.ones_like(vy), torch.full_like(vy, ratio))
    f.__name__ = getattr(func, "__name__", "vy_term") + "_straightstock"
    return f


def height_floor(env, command_name: str = "base_pose", height_sensor_name=None, drop: float = HFLOOR_DROP):
    robot = env.scene["robot"]
    target = env.command_manager.get_term(command_name).cfg.default_height + env.command_manager.get_command(command_name)[:, 0]
    if height_sensor_name is not None:
        h = env.scene[height_sensor_name].data.heights.mean(dim=1)
    else:
        h = robot.data.root_link_pos_w[:, 2]
    return torch.square(((target - drop - h) / 0.05).clamp(min=0.0, max=2.0))


def knee_floor(env, kmin: float = KNEE_MIN):
    robot = env.scene["robot"]
    st = getattr(env, "_gate_knee", None)
    if st is None:
        legs = ("FL", "FR", "RL", "RR")
        kid, _ = robot.find_bodies([f"{l}_calf_link" for l in legs], preserve_order=True)
        wid, _ = robot.find_bodies([f"{l}_wheel" for l in legs], preserve_order=True)
        st = env._gate_knee = (list(kid), list(wid))
    p = robot.data.body_link_pos_w
    clear = p[:, st[0], 2] - p[:, st[1], 2] + 0.086
    return torch.square(((kmin - clear) / 0.03).clamp(min=0.0, max=3.0)).sum(-1)


def front_reach(env, xmin: float = FREACH_MIN):
    """Sum over the two front wheels of clamp((xmin - d) / 0.03 m, 0, 3)^2, d = wheel centre ahead of the whole-body COM
    along the heading, in the world horizontal plane (gravity-aligned, so body pitch counts)."""
    robot = env.scene["robot"]
    st = getattr(env, "_gate_freach", None)
    if st is None:
        wid, _ = robot.find_bodies(["FL_wheel", "FR_wheel"], preserve_order=True)
        st = env._gate_freach = list(wid)
    com = robot.data.data.subtree_com[:, robot.indexing.root_body_id]
    q = robot.data.root_link_quat_w
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    h = torch.stack([1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + w * z)], -1)
    h = h / h.norm(dim=-1, keepdim=True).clamp(min=1e-6)
    d = ((robot.data.body_link_pos_w[:, st, :2] - com[:, None, :2]) * h[:, None, :]).sum(-1)
    return torch.square(((xmin - d) / 0.03).clamp(min=0.0, max=3.0)).sum(-1)


def body_roll(env, dead_deg: float = ROLL_DEAD):
    g = env.scene["robot"].data.projected_gravity_b
    roll = torch.rad2deg(torch.atan2(g[:, 1], -g[:, 2])).abs()
    return torch.square(((roll - dead_deg) / 5.0).clamp(min=0.0, max=3.0))


def wheels_airborne(env, vmax: float = AIR_VMAX, sensor_name: str = "wheels_ground_contact"):
    air = (env.scene[sensor_name].data.current_air_time > 0.0).float().sum(-1)
    cmd = env.command_manager.get_command("twist")
    return air * (cmd[:, 0].abs() < vmax).float()


def self_gap(env, d0: float = GAP_D0):
    from iterations.self_clearance import _gaps
    g = _gaps(env, "_gate_gap")
    return ((d0 - g) / 0.01).clamp(min=0.0, max=3.0).sum(-1)


def _heading_fast(func, low_ratio, vmin):
    """heading_error scaled so that weight x value = low weight below vmin, high weight from vmin + 0.5 (measured v_x)."""
    def fn(env, **kw):
        vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0]
        f = ((vx - vmin) / 0.5).clamp(0.0, 1.0)
        return func(env, **kw) * (low_ratio + (1.0 - low_ratio) * f)
    return fn


def active() -> bool:
    return any((W_ACC, W_AIR, W_GAP, W_VY is not None, W_HIP is not None, W_FEETAIR is not None, W_HIPACC, W_HIPVEL, W_HIPBAND, VY_SCALE, W_HEADING is not None, W_HFLOOR, W_KNEE, W_ROLL, W_FREACH,
                W_HEADING_HI is not None))


def hip_clip(cfg):
    import math
    r = math.radians(float(HIP_CLIP))
    n = 0
    for name, a in cfg.actions.items():
        if name.startswith("Pos_"):
            clip = dict(a.clip or {})
            clip[".*_hip_joint"] = (-r, r)
            a.clip = clip
            n += 1
    if n == 0:
        raise KeyError("GATE_HIP_CLIP_DEG: no Pos_* action terms")
    print(f"[gate] hip side-joint target clipped to +-{HIP_CLIP} deg on {n} position action terms", flush=True)


def apply(cfg, play: bool = False):
    if HIP_CLIP:
        hip_clip(cfg)
    if play or not active():
        return cfg
    from mjlab.managers import RewardTermCfg
    rw = cfg.rewards
    if W_ACC:
        rw["gate_leg_joint_acc"] = RewardTermCfg(func=leg_joint_acc, weight=W_ACC, params={})
    if W_AIR:
        rw["gate_wheels_airborne"] = RewardTermCfg(func=wheels_airborne, weight=W_AIR, params={})
    if W_GAP:
        rw["gate_self_gap"] = RewardTermCfg(func=self_gap, weight=W_GAP, params={})
    if W_VY is not None:
        for name in ("track_lin_vel_y", "track_lin_vel_y_lin"):
            if name in rw:
                stock = float(rw[name].weight)
                rw[name].weight = float(W_VY)
                if STOCK_STRAIGHT and float(W_VY) != 0.0:
                    if isinstance(rw[name].func, type):
                        raise TypeError(f"GATE_STOCK_STRAIGHT: {name} is a class term, not supported")
                    rw[name].func = _straight_stock(rw[name].func, stock / float(W_VY))
                    print(f"[gate] {name}: weight {W_VY} with a sideways command, stock {stock} without", flush=True)
    if VY_SCALE:
        v0, v1, smin = (float(x) for x in VY_SCALE.split(":"))
        for name in ("track_lin_vel_y", "track_lin_vel_y_lin"):
            if name in rw:
                if isinstance(rw[name].func, type):
                    raise TypeError(f"GATE_VY_SCALE: {name} is a class term, not supported")
                rw[name].func = _vy_scaled(rw[name].func, v0, v1, smin)
        print(f"[gate] sideways weight x1 up to |vx| {v0}, down to x{smin} at {v1}", flush=True)
    if W_HIP is not None and "joint_deviation_hip" in rw:
        rw["joint_deviation_hip"].weight = float(W_HIP)
    if W_HIPACC:
        rw["gate_hip_joint_acc"] = RewardTermCfg(func=hip_joint_acc, weight=W_HIPACC, params={})
    if W_HIPVEL:
        rw["gate_hip_joint_vel"] = RewardTermCfg(func=hip_joint_vel, weight=W_HIPVEL, params={})
    if W_HIPBAND:
        rw["gate_hip_band"] = RewardTermCfg(func=hip_band, weight=W_HIPBAND, params={"band_deg": HIPBAND_DEG})
    if W_HFLOOR:
        bp = dict(rw["base_height"].params) if "base_height" in rw else {}
        prm = {"command_name": bp.get("command_name", "base_pose"), "height_sensor_name": bp.get("height_sensor_name"),
               "drop": HFLOOR_DROP}
        rw["gate_height_floor"] = RewardTermCfg(func=height_floor, weight=W_HFLOOR, params=prm)
        print(f"[gate] height_floor weight {W_HFLOOR}, free down to {HFLOOR_DROP} m below the commanded height "
              f"(sensor {prm['height_sensor_name']})", flush=True)
    if W_KNEE:
        rw["gate_knee_floor"] = RewardTermCfg(func=knee_floor, weight=W_KNEE, params={"kmin": KNEE_MIN})
        print(f"[gate] knee_floor weight {W_KNEE}, knees kept above {KNEE_MIN} m", flush=True)
    if W_FREACH:
        rw["gate_front_reach"] = RewardTermCfg(func=front_reach, weight=W_FREACH, params={"xmin": FREACH_MIN})
        print(f"[gate] front_reach weight {W_FREACH}, front wheels kept >= {FREACH_MIN} m ahead of the COM", flush=True)
    if W_ROLL:
        rw["gate_body_roll"] = RewardTermCfg(func=body_roll, weight=W_ROLL, params={"dead_deg": ROLL_DEAD})
        print(f"[gate] body_roll weight {W_ROLL}, free within {ROLL_DEAD} deg", flush=True)
    if W_HEADING is not None and "heading_error" in rw:
        rw["heading_error"].weight = float(W_HEADING)
    if W_HEADING_HI is not None and "heading_error" in rw:
        if isinstance(rw["heading_error"].func, type):
            raise TypeError("GATE_W_HEADING_HI: heading_error is a class term, not supported")
        low = float(rw["heading_error"].weight)
        high = float(W_HEADING_HI)
        if high == 0.0:
            raise ValueError("GATE_W_HEADING_HI must be non-zero")
        rw["heading_error"].func = _heading_fast(rw["heading_error"].func, low / high, HEADING_VMIN)
        rw["heading_error"].weight = high
        print(f"[gate] heading_error weight {low} below v_x {HEADING_VMIN} m/s, {high} from {HEADING_VMIN + 0.5} m/s "
              f"(linear in between)", flush=True)
    if W_FEETAIR is not None and "feet_air_time" in rw:
        rw["feet_air_time"].weight = float(W_FEETAIR)
    return cfg
