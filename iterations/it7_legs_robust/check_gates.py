"""it7 gates A and B, run in the real it7 training env before any GPU time.

Gate A (behaviour): the converted donor must keep running in our env --
survive, hold speed, and its yaw drift is measured, at pinned straight
commands on flat ground with pushes off.

Gate B (objective): under it7's reward, per term, the donor's leg gait must
out-score baseline_v2's rolling at a high command, so PPO is pulled toward
the behaviour we want. Also reported at a low command, where the energy terms
should favour rolling (the Froude/CoT gait-selection argument).

    python iterations/it7_legs_robust/check_gates.py --policy donor=<ckpt> --policy baseline=<ckpt>
"""

import argparse
import json
import os
import sys
from dataclasses import asdict

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import iterations.it7_legs_robust.register as it7  # noqa: E402
from iterations.it6_trot.check_teacher import pin  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402
from mjlab.tasks.registry import load_env_cfg, load_rl_cfg, load_runner_cls  # noqa: E402

T_SETTLE = 4.0


def make_env(num_envs, device):
    cfg = load_env_cfg(it7.TASK_ID)
    cfg.scene.num_envs = num_envs
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None
    cfg.events.pop("push_robot", None)
    cfg.curriculum = {}
    agent = load_rl_cfg(it7.TASK_ID)
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=device, render_mode=None),
                             clip_actions=agent.clip_actions)
    return env, agent


def rollout(env, policy, vx, seconds):
    uw = env.unwrapped
    robot = uw.scene["robot"]
    cmd = uw.command_manager.get_term("twist")
    rm = uw.reward_manager
    names = list(rm.active_terms)
    uw.reset()
    pin(cmd, vx)
    obs = env.get_observations()
    n = uw.num_envs
    alive = torch.ones(n, dtype=torch.bool, device=uw.device)
    terms = torch.zeros(len(names), device=uw.device)
    steps = 0
    wz, v = [], []
    for k in range(int(round(seconds / uw.step_dt))):
        pin(cmd, vx)
        with torch.no_grad():
            a = policy(obs)
        obs, rew, dones, _ = env.step(a)
        alive &= ~dones.bool()
        if k * uw.step_dt >= T_SETTLE:
            # _step_reward is already func * weight (the manager divides out only dt);
            # sum it over envs still on their first episode
            terms += (rm._step_reward * alive.unsqueeze(1)).sum(0)
            steps += int(alive.sum())
            wz.append(torch.where(alive, robot.data.root_link_ang_vel_b[:, 2], torch.nan))
            v.append(torch.where(alive, robot.data.root_link_lin_vel_b[:, 0], torch.nan))
    per_env_yaw = torch.stack(wz).nanmean(0)
    per_term = {nm: float(t) / max(steps, 1) for nm, t in zip(names, terms)}
    return {
        "cmd_vx": vx,
        "survived": f"{int(alive.sum())}/{n}",
        "vx": round(float(torch.stack(v).nanmean()), 3) if steps else None,
        "yaw_rate_abs_mean": round(float(per_env_yaw[alive].abs().mean()), 3) if alive.any() else None,
        "reward_per_step": round(sum(per_term.values()), 4),
        "terms": {k: round(x, 4) for k, x in sorted(per_term.items(), key=lambda kv: kv[1])},
    }


def training_mix(num_envs, device, policies, seconds):
    """Gate C: each policy in the unmodified it7 training env.

    Training command mix, terrain, pushes and curriculum all on. Reports the
    weighted per-step reward of every term and terminations per env-minute by
    term, so a penalty that dominates outside the two pinned commands of gate B
    (as smoothness and action rate did at low speed in the first smoke run) shows up
    before GPU time.
    """
    cfg = load_env_cfg(it7.TASK_ID)
    cfg.scene.num_envs = num_envs
    agent = load_rl_cfg(it7.TASK_ID)
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=device, render_mode=None),
                             clip_actions=agent.clip_actions)
    uw = env.unwrapped
    rm, tm = uw.reward_manager, uw.termination_manager
    names = list(rm.active_terms)
    report = {}
    for name, path in policies:
        runner = load_runner_cls(it7.TASK_ID)(env, asdict(agent), device=device)
        runner.load(path, load_cfg={"actor": True}, strict=True, map_location=device)
        policy = runner.get_inference_policy(device=device)
        uw.reset()
        obs = env.get_observations()
        terms = torch.zeros(len(names), device=device)
        ends = {t: 0 for t in tm.active_terms}
        steps = int(round(seconds / uw.step_dt))
        for _ in range(steps):
            with torch.no_grad():
                a = policy(obs)
            obs, _, dones, _ = env.step(a)
            terms += rm._step_reward.sum(0)
            done = dones.bool()
            for t in tm.active_terms:
                ends[t] += int((tm.get_term(t) & done).sum())
        n = steps * num_envs
        env_min = n * uw.step_dt / 60.0
        per_term = {nm: float(x) / n for nm, x in zip(names, terms)}
        positive = sum(v for v in per_term.values() if v > 0)
        worst = min(per_term, key=per_term.get)
        report[name] = {
            "reward_per_step": round(sum(per_term.values()), 4),
            "positive_sum": round(positive, 4),
            "worst_penalty": [worst, round(per_term[worst], 4), round(per_term[worst] / max(positive, 1e-6), 3)],
            "terminations_per_env_min": {t: round(c / env_min, 3) for t, c in ends.items()},
            "terms": {k: round(v, 4) for k, v in sorted(per_term.items(), key=lambda kv: kv[1])},
        }
        print("GATEC", name, json.dumps({k: v for k, v in report[name].items() if k != "terms"}), flush=True)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", action="append", required=True, help="name=checkpoint")
    ap.add_argument("--vx", default="2.0,4.5")
    ap.add_argument("--num-envs", type=int, default=24)
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--training-mix", action="store_true", help="run gate C instead of gates A/B")
    ap.add_argument("--out", default=os.path.join(ROOT, "results/feasibility/it7_gates.json"))
    a = ap.parse_args()
    if a.training_mix:
        report = training_mix(a.num_envs, a.device, [s.split("=", 1) for s in a.policy], a.seconds)
        out = a.out.replace(".json", "_c.json")
        with open(out, "w") as f:
            json.dump(report, f, indent=2)
        names = list(report)
        print(f"\nTERMS, training mix (weighted reward per step)")
        print(f"{'term':<30}" + "".join(f"{n:>14}" for n in names))
        for k in report[names[0]]["terms"]:
            vals = [report[n]["terms"].get(k, 0.0) for n in names]
            if max(abs(x) for x in vals) > 1e-3:
                print(f"{k:<30}" + "".join(f"{x:14.4f}" for x in vals))
        return
    env, agent = make_env(a.num_envs, a.device)
    report = {}
    for spec in a.policy:
        name, path = spec.split("=", 1)
        runner = load_runner_cls(it7.TASK_ID)(env, asdict(agent), device=a.device)
        runner.load(path, load_cfg={"actor": True}, strict=True, map_location=a.device)
        policy = runner.get_inference_policy(device=a.device)
        report[name] = [rollout(env, policy, float(vx), a.seconds) for vx in a.vx.split(",")]
        for r in report[name]:
            print("GATE", name, json.dumps({k: r[k] for k in r if k != "terms"}), flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(report, f, indent=2)
    names = list(report)
    for i, vx in enumerate(a.vx.split(",")):
        print(f"\nTERMS at cmd {vx} (weighted reward per step; positive helps)")
        keys = sorted(report[names[0]][i]["terms"], key=lambda k: report[names[0]][i]["terms"][k])
        print(f"{'term':<30}" + "".join(f"{n:>14}" for n in names))
        for k in keys:
            vals = [report[n][i]["terms"].get(k, 0.0) for n in names]
            if max(abs(x) for x in vals) > 1e-3:
                print(f"{k:<30}" + "".join(f"{x:14.4f}" for x in vals))
        print(f"{'TOTAL':<30}" + "".join(f"{report[n][i]['reward_per_step']:14.4f}" for n in names))


if __name__ == "__main__":
    main()
