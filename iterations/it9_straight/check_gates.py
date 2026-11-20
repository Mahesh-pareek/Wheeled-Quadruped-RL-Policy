"""it9 gates, CPU, before any GPU time.

Gate C (no env shift): the donor in the it9 training env, full command mix,
terrain, pushes and curriculum, against the same donor in its own env (it9
with the anti-circling changes off). Terminations must match, and the new
terms must be a modest share of the positive reward, not the largest penalty.
it7 failed here: a different env made the donor fall (first smoke run).

Gate S (the terms see the drift): straight commands pinned on flat ground.
Per env, the stride-averaged yaw bias and the two new terms are recorded; the
penalty must grow with |bias|, so PPO is pulled toward going straight and not
toward something else. Also reports the donor's mirror error
||pi(Mx) - M pi(x)|| / ||pi(x)||, which the mirror loss will reduce.

    python iterations/it9_straight/check_gates.py --policy <donor.pt>
"""

import argparse
import json
import os
import sys
from dataclasses import asdict

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from iterations.it3_symmetry_yaw.symmetry import mirror  # noqa: E402
from iterations.it6_trot.check_teacher import pin  # noqa: E402
from iterations.it9_straight.env_cfg import straight_env_cfg  # noqa: E402
from iterations.it9_straight.rl import GuardedRunner, straight_runner_cfg  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402

T_SETTLE = 3.0
NEW_TERMS = ("heading_hold", "yaw_rate_error", "wheel_clearance")


def make(cfg, device):
    agent = straight_runner_cfg()
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=device, render_mode=None),
                             clip_actions=agent.clip_actions)
    return env, agent


def load_policy(env, agent, path, device):
    runner = GuardedRunner(env, asdict(agent), device=device)
    runner.load(path, load_cfg={"actor": True}, strict=True, map_location=device)
    return runner.get_inference_policy(device=device)


def training_mix(path, num_envs, seconds, device, anti_circling):
    cfg = straight_env_cfg(anti_circling=anti_circling)
    cfg.scene.num_envs = num_envs
    env, agent = make(cfg, device)
    policy = load_policy(env, agent, path, device)
    uw = env.unwrapped
    rm, tm = uw.reward_manager, uw.termination_manager
    names = list(rm.active_terms)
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
    out = {
        "reward_per_step": round(sum(per_term.values()), 4),
        "positive_sum": round(positive, 4),
        "worst_penalty": [worst, round(per_term[worst], 4)],
        "new_terms_share_of_positive": round(-sum(per_term.get(t, 0.0) for t in NEW_TERMS) / max(positive, 1e-6), 3),
        "self_collision_per_step": round(sum(v for k, v in per_term.items() if k.startswith("self_collision_")), 4),
        "terminations_per_env_min": {t: round(c / env_min, 3) for t, c in ends.items()},
        "terms": {k: round(v, 4) for k, v in sorted(per_term.items(), key=lambda kv: kv[1])},
    }
    env.close()
    return out


def straight(path, num_envs, seconds, device, vx):
    cfg = straight_env_cfg()
    cfg.scene.num_envs = num_envs
    cfg.scene.terrain.terrain_type = "plane"
    cfg.scene.terrain.terrain_generator = None
    cfg.events.pop("push_robot", None)
    cfg.curriculum = {}
    env, agent = make(cfg, device)
    policy = load_policy(env, agent, path, device)
    uw = env.unwrapped
    robot = uw.scene["robot"]
    cmd = uw.command_manager.get_term("twist")
    rm = uw.reward_manager
    terms = [t for t in NEW_TERMS if t in rm.active_terms]
    idx = {t: list(rm.active_terms).index(t) for t in terms}
    uw.reset()
    pin(cmd, vx)
    obs = env.get_observations()
    alive = torch.ones(num_envs, dtype=torch.bool, device=device)
    wz, vxs, pen = [], [], {t: [] for t in terms}
    mirror_err = []
    for k in range(int(round(seconds / uw.step_dt))):
        pin(cmd, vx)
        with torch.no_grad():
            a = policy(obs)
            if k % 10 == 0:
                both, _ = mirror(uw, obs=obs)
                a_both = policy(both)
                a0, a_m = a_both[:num_envs], a_both[num_envs:]
                _, mirrored = mirror(uw, actions=a0)
                mirror_err.append(float((a_m - mirrored[num_envs:]).norm(dim=1).mean() / a0.norm(dim=1).mean()))
        obs, _, dones, _ = env.step(a)
        alive &= ~dones.bool()
        if k * uw.step_dt >= T_SETTLE:
            wz.append(torch.where(alive, robot.data.root_link_ang_vel_b[:, 2], torch.nan))
            vxs.append(torch.where(alive, robot.data.root_link_lin_vel_b[:, 0], torch.nan))
            for t in terms:
                pen[t].append(torch.where(alive, rm._step_reward[:, idx[t]], torch.nan))
    bias = torch.stack(wz).nanmean(0)
    per_env_pen = {t: torch.stack(v).nanmean(0) for t, v in pen.items()}
    ok = alive & torch.isfinite(bias)
    corr = {}
    for t, p in per_env_pen.items():
        x, y = bias[ok].abs(), -p[ok]
        corr[t] = round(float(torch.corrcoef(torch.stack([x, y]))[0, 1]), 3) if ok.sum() > 2 else None
    out = {
        "cmd_vx": vx,
        "survived": f"{int(alive.sum())}/{num_envs}",
        "vx": round(float(torch.stack(vxs).nanmean()), 3),
        "yaw_bias_mean": round(float(bias[ok].mean()), 3),
        "yaw_bias_abs_mean": round(float(bias[ok].abs().mean()), 3),
        "new_term_per_step": {t: round(float(p[ok].mean()), 4) for t, p in per_env_pen.items()},
        "corr_abs_bias_vs_penalty": corr,
        "mirror_err_rel": round(sum(mirror_err) / len(mirror_err), 3),
    }
    env.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--num-envs", type=int, default=32)
    ap.add_argument("--seconds", type=float, default=12.0)
    ap.add_argument("--vx", default="2.0,4.5")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--only", choices=("C", "S"), default=None)
    ap.add_argument("--out", default=os.path.join(ROOT, "results/feasibility/it9_gates.json"))
    a = ap.parse_args()
    report = {}
    if a.only in (None, "S"):
        report["S"] = [straight(a.policy, a.num_envs, a.seconds, a.device, float(v)) for v in a.vx.split(",")]
        for r in report["S"]:
            print("GATE_S", json.dumps(r), flush=True)
    if a.only in (None, "C"):
        report["C"] = {}
        for label, on in (("donor_env", False), ("it9_env", True)):
            report["C"][label] = training_mix(a.policy, a.num_envs, a.seconds, a.device, on)
            print("GATE_C", label, json.dumps({k: v for k, v in report["C"][label].items() if k != "terms"}), flush=True)
        names = list(report["C"])
        print(f"\n{'term':<30}" + "".join(f"{n:>14}" for n in names))
        keys = sorted(set().union(*(report["C"][n]["terms"] for n in names)),
                      key=lambda k: report["C"]["it9_env"]["terms"].get(k, 0.0))
        for k in keys:
            vals = [report["C"][n]["terms"].get(k, 0.0) for n in names]
            if max(abs(x) for x in vals) > 1e-3:
                print(f"{k:<30}" + "".join(f"{x:14.4f}" for x in vals))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
