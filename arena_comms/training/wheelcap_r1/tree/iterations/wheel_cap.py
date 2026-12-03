"""Wheel speed cap (organiser operating limit: the wheels must never exceed 33-35 rad/s). Off unless set.
Plan agreed on PR #51 (3 Dec): same motor model (wheel no-load 45 rad/s, bench leg curve, deployed torque backstop);
the cap is an operating limit the policy must learn to respect.

  XTWC_VMAX      clip the wheel velocity TARGET to +-VMAX rad/s in the action terms (deploy: Clamp(wheel_vmax=34)).
  XTWC_SCHED     optional cap schedule "vmax@iteration,...", e.g. "45@0,40@100,36@200,34@300": the clip in force from each
                 iteration on (lowered gradually; the last value must equal XTWC_VMAX). XTWC_IT0 = iteration this job
                 starts from (resumed runs), so the schedule follows the run's iteration count, not the job's.
  XTWC_W         weight (negative) of the overspeed shoulder on the measured wheel speed: sum over wheels of
                 clamp((|dq| - XTWC_W0) / (XTWC_W1 - XTWC_W0), 0, 4)^2; 0 below W0 (33), 1 at W1 (35).
  XTWC_W_SLIP    weight (negative) of the wheel-slip penalty: for every wheel touching the ground, the squared velocity of
                 its contact point relative to the ground, (v_hub_fwd - omega r)^2 + v_hub_lat^2 (m/s, each part clamped
                 to +-5). It teaches the legs to sweep back in stance so a capped wheel rolls instead of skidding.
Round 2 (3 Dec, PR #51: pc-d / pc-a), all off unless set:
  XTWC_SLIP_SIGMA   > 0: saturating slip, per wheel 1 - exp(-slip^2 / sigma^2) (m/s), so a skidding wheel costs at most
                    |XTWC_W_SLIP| and the slip term cannot outbid speed tracking.
  XTWC_SLIP_IT      slip term off before this run iteration, then ramped in linearly over XTWC_SLIP_RAMP iterations (100).
  XTWC_TRACK_STDMAX override std_max of track_lin_vel_x (stage 18: 2.8, about 2.4 m/s wide at 6 m/s): tighter speed tracking.
  XTWC_LOG_HIP      every N iterations print per-leg hip q min / max and the worst tuck over all envs (training log).
"""
import os

import torch

LEGS = ("FL", "FR", "RL", "RR")
R_WHEEL = 0.086
STEPS_PER_IT = 24          # rsl_rl num_steps_per_env of this recipe
VMAX = float(os.environ.get("XTWC_VMAX", "0"))
SCHED = [(float(a), int(b)) for a, b in (p.split("@") for p in os.environ.get("XTWC_SCHED", "").replace("+", ",").split(",") if p)]
IT0 = int(os.environ.get("XTWC_IT0", "0"))
W = float(os.environ.get("XTWC_W", "0"))
W0 = float(os.environ.get("XTWC_W0", "33.0"))
W1 = float(os.environ.get("XTWC_W1", "35.0"))
W_SLIP = float(os.environ.get("XTWC_W_SLIP", "0"))
SLIP_SIGMA = float(os.environ.get("XTWC_SLIP_SIGMA", "0"))
SLIP_IT = int(os.environ.get("XTWC_SLIP_IT", "0"))
SLIP_RAMP = int(os.environ.get("XTWC_SLIP_RAMP", "100"))
TRACK_STDMAX = float(os.environ.get("XTWC_TRACK_STDMAX", "0"))
LOG_HIP = int(os.environ.get("XTWC_LOG_HIP", "0"))


def _iteration(env):
    return IT0 + env.common_step_counter // STEPS_PER_IT


def wheel_overspeed(env, asset_cfg, w0: float, w1: float, max_excess: float = 4.0):
    w = env.scene[asset_cfg.name].data.joint_vel[:, asset_cfg.joint_ids].abs()
    return ((w - w0) / (w1 - w0)).clamp(min=0.0, max=max_excess).square().sum(dim=1)


def wheel_slip(env, sensor_name: str = "wheels_ground_contact", max_err: float = 5.0):
    robot = env.scene["robot"]
    cache = getattr(env, "_wc_wheel_ids", None)
    if cache is None:
        bodies, _ = robot.find_bodies([f"{w}_wheel" for w in LEGS], preserve_order=True)
        joints, _ = robot.find_joints([f"{w}_wheel_joint" for w in LEGS], preserve_order=True)
        cache = env._wc_wheel_ids = (bodies, joints)
    bodies, joints = cache
    yaw = robot.data.heading_w
    fwd = torch.stack((torch.cos(yaw), torch.sin(yaw)), dim=1).unsqueeze(1)        # [B, 1, 2]
    lat = torch.stack((-torch.sin(yaw), torch.cos(yaw)), dim=1).unsqueeze(1)
    v = robot.data.body_link_lin_vel_w[:, bodies, :2]                                # [B, 4, 2]
    s_fwd = ((v * fwd).sum(-1) - robot.data.joint_vel[:, joints] * R_WHEEL).clamp(-max_err, max_err)
    s_lat = (v * lat).sum(-1).clamp(-max_err, max_err)
    on = env.scene[sensor_name].data.found.bool().reshape(s_fwd.shape)
    e2 = s_fwd.square() + s_lat.square()
    if SLIP_SIGMA > 0:
        e2 = 1.0 - torch.exp(-e2 / SLIP_SIGMA ** 2)
    gate = 1.0
    if SLIP_IT > 0:
        gate = min(max((_iteration(env) - SLIP_IT) / max(SLIP_RAMP, 1), 0.0), 1.0)
    return (e2 * on).sum(dim=1) * gate


def hip_log(env, env_ids, **kw):
    it = _iteration(env)
    if it % LOG_HIP or getattr(env, "_wc_hip_it", -1) == it:
        return
    env._wc_hip_it = it
    robot = env.scene["robot"]
    ids = getattr(env, "_wc_hip_ids", None)
    if ids is None:
        ids = env._wc_hip_ids = robot.find_joints([f"{w}_hip_joint" for w in LEGS], preserve_order=True)[0]
    q = robot.data.joint_pos[:, ids] - robot.data.default_joint_pos[:, ids]
    tuck = torch.stack((-q[:, 0], q[:, 1], -q[:, 2], q[:, 3]), 1).amax(1)      # left legs tuck at -q, right at +q
    print(f"[wheel_cap] it {it} hip q min " + " ".join(f"{L} {v:+.2f}" for L, v in zip(LEGS, q.amin(0).tolist()))
          + " | max " + " ".join(f"{L} {v:+.2f}" for L, v in zip(LEGS, q.amax(0).tolist()))
          + f" | tuck p50 {tuck.median().item():.3f} p95 {torch.quantile(tuck, 0.95).item():.3f}", flush=True)


def _set_clip(env, vmax: float):
    for leg in LEGS:
        c = env.action_manager.get_term(f"Vel_{leg}")._clip
        c[..., 0] = -vmax
        c[..., 1] = vmax


def wheel_cap_schedule(env, env_ids, **kw):
    it = IT0 + env.common_step_counter // STEPS_PER_IT
    v = SCHED[0][0]
    for vm, start in SCHED:
        if it >= start:
            v = vm
    if getattr(env, "_wc_vmax", None) != v:
        _set_clip(env, v)
        env._wc_vmax = v
        print(f"[wheel_cap] iteration {it}: wheel velocity target clip +-{v:g} rad/s", flush=True)


def apply(cfg, play: bool = False):
    if VMAX > 0:
        for leg in LEGS:
            cfg.actions[f"Vel_{leg}"].clip = {".*_wheel_joint": (-VMAX, VMAX)}
        if SCHED and not play:
            assert SCHED[-1][0] == VMAX, "XTWC_SCHED must end at XTWC_VMAX"
            from mjlab.managers import EventTermCfg
            cfg.events["wheel_cap_schedule"] = EventTermCfg(func=wheel_cap_schedule, mode="step", params={})
    if not play:
        from mjlab.managers import RewardTermCfg
        from mjlab.managers.scene_entity_config import SceneEntityCfg
        if W:
            cfg.rewards["wheel_overspeed"] = RewardTermCfg(
                func=wheel_overspeed, weight=W,
                params={"asset_cfg": SceneEntityCfg("robot", joint_names=(".*_wheel_joint",)), "w0": W0, "w1": W1})
        if W_SLIP:
            cfg.rewards["wheel_slip"] = RewardTermCfg(func=wheel_slip, weight=W_SLIP, params={})
        if TRACK_STDMAX > 0:
            t = cfg.rewards["track_lin_vel_x"]
            t.params = {**t.params, "std_max": TRACK_STDMAX}
        if LOG_HIP:
            from mjlab.managers import EventTermCfg
            cfg.events["wheel_cap_hip_log"] = EventTermCfg(func=hip_log, mode="step", params={})
    if VMAX > 0 or W or W_SLIP or TRACK_STDMAX or LOG_HIP:
        print(f"[wheel_cap] clip {VMAX:g} sched {SCHED} it0 {IT0} overspeed {W:g} ({W0:g}-{W1:g}) slip {W_SLIP:g} sigma {SLIP_SIGMA:g} "
              f"from it {SLIP_IT} (+{SLIP_RAMP}) track std_max {TRACK_STDMAX or 'unchanged'} hip log {LOG_HIP}", flush=True)
    return cfg
