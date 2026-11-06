"""it14 gate, CPU, small env count. Run with the job's env knobs, e.g.

    XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 LEGS_WHEEL_ARMATURE=0.01 \
    XT14_W_CALF_VEL=1 XT14_W_CALF_STOP=1 XT14_W_WHEEL_CMD=1 XT14_W_WHEEL_VEL=1 XT14_W_STANCE=1 \
    python iterations/it14_hwlimits/check_it14.py --src logs/runs/it11_b_600/model_600.pt

Commands are pinned per env: the first half at --vx, the rest at zero, flat
ground, nominal base pose, no pushes. Prints, per group, the mean per-second
value of each it14 term (divided by its weight, so set weights to 1 to read
raw values) and the audit's own quantities: calf peak speed and share of steps
past no-load, calf margin to the extension stop, wheel action share past the
40 rad/s ceiling and at the 45 clip, and the standing base height.
"""

import argparse
import json
import os
import sys
from dataclasses import asdict

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from iterations.it10_heading.rl import GuardedRunner, heading_runner_cfg  # noqa: E402
from iterations.it14_hwlimits import env_cfg as E  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402
from xterra_loco.mjlab.assets.dhav1w.dhav1w_constants import KNEE_NO_LOAD_SPEED  # noqa: E402

IT14_TERMS = ("calf_speed", "calf_stop", "wheel_demand", "wheel_speed", "zero_cmd_stance")


def pin(cmd, vx):
    """Commands vx on envs [0, n/2) and zero on the rest; nothing resamples."""
    for name in ("rel_standing_envs", "rel_heading_envs", "rel_forward_envs", "rel_world_envs",
                 "rel_atcap_envs", "rel_lowspeed_envs", "rel_probe_envs"):
        if hasattr(cmd.cfg, name):
            setattr(cmd.cfg, name, 0.0)
    cmd.cfg.heading_command = False
    cmd.cfg.resampling_time_range = (1.0e6, 1.0e6)
    half = cmd.vel_command_b.shape[0] // 2
    cmd.vel_command_b[:] = 0.0
    cmd.vel_command_b[:half, 0] = vx
    cmd.is_standing_env[:] = False
    cmd.is_standing_env[half:] = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--num_envs", type=int, default=8)
    ap.add_argument("--seconds", type=float, default=8.0)
    ap.add_argument("--vx", type=float, default=5.5)
    a = ap.parse_args()
    dev = "cpu"

    cfg = E.hwlimits_env_cfg()
    cfg.scene.num_envs = a.num_envs
    cfg.observations["actor"].enable_corruption = False
    cfg.events.pop("push_robot", None)
    cfg.scene.terrain.max_init_terrain_level = 0
    cfg.commands["base_pose"].rel_default_envs = 1.0
    cfg.commands["base_pose"].resampling_time_range = (1.0e6, 1.0e6)
    cfg.episode_length_s = a.seconds + 2.0
    agent = heading_runner_cfg()
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=dev, render_mode=None),
                             clip_actions=agent.clip_actions)
    uw = env.unwrapped
    runner = GuardedRunner(env, asdict(agent), device=dev)
    runner.load(a.src, load_cfg={"actor": True}, strict=True, map_location=dev)
    policy = runner.get_inference_policy(device=dev)

    robot = uw.scene["robot"]
    calf = robot.find_joints(".*_calf_joint")[0]
    wheel_cols = [j for j in range(16) if j % 4 == 3]
    q_max = robot.data.joint_pos_limits[0, calf, 1]
    cmd = uw.command_manager.get_term("twist")
    uw.reset()
    pin(cmd, a.vx)
    obs = env.get_observations()
    rm = uw.reward_manager
    terms = [n for n in rm.active_terms if n in IT14_TERMS]
    weights = {n: rm.get_term_cfg(n).weight for n in terms}
    sums = {n: torch.zeros(a.num_envs) for n in terms}
    half = a.num_envs // 2
    log = {"calf_w": [], "calf_q": [], "wheel_a": [], "z": []}
    steps = int(round(a.seconds / uw.step_dt))
    settle = int(round(2.0 / uw.step_dt))
    for k in range(steps):
        pin(cmd, a.vx)
        with torch.no_grad():
            act = policy(obs)
        obs, _, dones, _ = env.step(act)
        assert not bool(dones.any()), f"an env reset at step {k}"
        if k < settle:
            continue
        for n in terms:
            sums[n] += rm._step_reward[:, rm.active_terms.index(n)] / weights[n]
        # decimation 4: joint_vel is the last physics substep, as the reward sees it
        log["calf_w"].append(robot.data.joint_vel[:, calf].abs().clone())
        log["calf_q"].append(robot.data.joint_pos[:, calf].clone())
        log["wheel_a"].append(act[:, wheel_cols].abs().clone())
        log["z"].append(robot.data.root_link_pos_w[:, 2].clone())
    n = steps - settle
    L = {k: torch.stack(v) for k, v in log.items()}
    scale = float(E.WHEEL_SCALE or 0.0)
    out = {}
    for g, sl in (("moving", slice(0, half)), ("standing", slice(half, None))):
        w = L["calf_w"][:, sl]
        # _step_reward is value * weight before the dt scaling, i.e. per second
        r = {"term_per_s": {t: round(float(sums[t][sl].mean()) / n, 4) for t in terms},
             "calf_w_peak": round(float(w.max()), 2),
             "calf_frac_over_noload": round(float((w > KNEE_NO_LOAD_SPEED).float().mean()), 4),
             "calf_min_margin_to_stop": round(float((q_max - L["calf_q"][:, sl]).min()), 3),
             "base_z_mean": round(float(L["z"][:, sl].mean()), 4)}
        if scale:
            demand = L["wheel_a"][:, sl] * scale
            r["wheel_demand_peak"] = round(float(demand.max()), 1)
            r["wheel_frac_over_ceil"] = round(float((demand > E.WHEEL_CEIL).float().mean()), 4)
            r["wheel_frac_at_clip"] = round(float((demand >= 45.0).float().mean()), 4)
        out[g] = r
    out["weights"] = weights
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
