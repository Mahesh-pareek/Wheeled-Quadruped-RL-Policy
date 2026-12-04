"""it20 terms, on top of it17's two-regime rewards. See DESIGN.md.

  gait_clock         observation: sin/cos of a fixed-frequency phase,
                     phi = frac(t * CLOCK_HZ). Policy-internal state at deploy
                     (a step counter, like the heading integrator).
  bound_reference    reward: fraction of wheels whose contact matches a bound
                     schedule on the clock (front pair at phi in [0, duty),
                     rear pair at phi in [0.5, 0.5 + duty)). It fades linearly
                     to 0 over REF_ITERS iterations, leaving the gait free.
  pair_contact       reward: exactly one front or rear pair down (it19).
  launch_speed       reward: forward speed in the first LAUNCH_S s (it18).
  capped_spin        penalty: airborne near-ground rim slower than
                     min(hub speed, RIM_CAP) (it18's capped pre-spin).
  fast_scaled_by     penalty wrapper scaled at full stick (it19).

All the bound/gait terms act only at full stick (it17 fast_mask), so the
tracking regime below FAST_CMD keeps its existing behaviour.
"""

import math
import os

import torch

from iterations.it3_symmetry_yaw import symmetry as it3_symmetry
from iterations.it17_fastcap.rewards import fast_mask

# The clock is the same in the left-right mirrored world. With mirror loss on,
# this ties the mirrored policy to the same phase, which favours symmetric
# gaits (bound, pronk); the it20 runs set XT_MIRROR_COEF=0.
it3_symmetry.FRAME_MAPS.setdefault("gait_clock", ([0, 1], [1.0, 1.0]))

CLOCK_HZ = float(os.environ.get("XT20_CLOCK_HZ", "3.5"))
REF_DUTY = float(os.environ.get("XT20_REF_DUTY", "0.3"))
REF_ITERS = float(os.environ.get("XT20_REF_ITERS", "1000"))
STEPS_PER_ITER = int(os.environ.get("XT20_STEPS_PER_ITER", "24"))  # agent num_steps_per_env
LAUNCH_S = float(os.environ.get("XT20_LAUNCH_S", "1.5"))
RIM_CAP = float(os.environ.get("XT20_RIM_CAP", "3.3"))
R_WHEEL = 0.086
WHEELS = ("FL", "FR", "RL", "RR")
# phase offset of each wheel's stance start on the clock: front pair, then rear pair
BOUND_OFFSETS = (0.0, 0.0, 0.5, 0.5)


def _phase(env):
    return torch.frac(env.episode_length_buf.float() * env.step_dt * CLOCK_HZ)


def _contacts(env, sensor_name="wheels_ground_contact"):
    return env.scene[sensor_name].data.found.bool().reshape(env.num_envs, 4)  # FL FR RL RR


def gait_clock(env):
    ang = 2.0 * math.pi * _phase(env)
    return torch.stack((torch.sin(ang), torch.cos(ang)), dim=1)


def bound_reference(env, command_name="twist"):
    it = env.common_step_counter / max(STEPS_PER_ITER, 1)
    fade = max(0.0, 1.0 - it / max(REF_ITERS, 1.0))
    if fade == 0.0:
        return torch.zeros(env.num_envs, device=env.device)
    phi = _phase(env).unsqueeze(1)
    off = torch.tensor(BOUND_OFFSETS, device=env.device).unsqueeze(0)
    want = torch.frac(phi - off + 1.0) < REF_DUTY
    match = (want == _contacts(env)).float().mean(dim=1)
    return fade * match * fast_mask(env, command_name).float()


def pair_contact(env, command_name="twist"):
    c = _contacts(env)
    front, rear = c[:, 0] & c[:, 1], c[:, 2] & c[:, 3]
    one_pair = (front & ~c[:, 2] & ~c[:, 3]) | (rear & ~c[:, 0] & ~c[:, 1])
    return one_pair.float() * fast_mask(env, command_name).float()


def launch_speed(env, command_name="twist", max_rate=7.0):
    vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0].clamp(0.0, max_rate)
    early = env.episode_length_buf.float() * env.step_dt < LAUNCH_S
    return vx * (early & fast_mask(env, command_name)).float()


def capped_spin(env, patch_name="foot_terrain_patch", h0=0.04, max_err=5.0):
    robot = env.scene["robot"]
    cache = getattr(env, "_xt20_wheel_ids", None)
    if cache is None:
        bodies, _ = robot.find_bodies([f"{w}_wheel" for w in WHEELS], preserve_order=True)
        joints, _ = robot.find_joints([f"{w}_wheel_joint" for w in WHEELS], preserve_order=True)
        cache = env._xt20_wheel_ids = (bodies, joints)
    bodies, joints = cache
    yaw = robot.data.heading_w
    fwd = torch.stack((torch.cos(yaw), torch.sin(yaw)), dim=1)
    v_hub = (robot.data.body_link_lin_vel_w[:, bodies, :2] * fwd.unsqueeze(1)).sum(-1)
    rim = robot.data.joint_vel[:, joints] * R_WHEEL
    err = (v_hub.clamp(max=RIM_CAP) - rim).clamp(0.0, max_err)
    heights = env.scene[patch_name].data.heights
    h = (heights[:, :, heights.shape[-1] // 2] - R_WHEEL).clamp(min=0.0)
    near = (1.0 - h / h0).clamp(0.0, 1.0)
    return (err.square() * near * ~_contacts(env)).sum(dim=1)


def fast_scaled_by(inner, scale, command_name="twist"):
    def term(env, **kw):
        out = inner(env, **kw)
        return out * torch.where(fast_mask(env, command_name), scale, 1.0)
    term.__name__ = f"fast_scaled_by_{inner.__name__}"
    term.inner = inner
    return term
