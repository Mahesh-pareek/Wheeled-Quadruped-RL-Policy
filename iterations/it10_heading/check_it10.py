"""it10 gates, CPU, 32 envs. Run with the env knobs of the run, e.g.

    XT10_FEAT=1 LEGS_WHEEL_ARMATURE=0.01 python iterations/it10_heading/check_it10.py \
        --src logs/runs/it9_e1499/model_1499.pt --vx 5.0

Gate P (padding is inert): the padded checkpoint's actions equal the source
network's on the first 360 columns.
Gate W (wrapper == env term): HeadingWrapper fed env 0's 360-d obs step by
step reproduces the env's own heading_feat history (feature noise off).
Gate M (mirror maps): it3's mirror handles the new term without error.
Speed: mean forward speed with commands pinned at --vx, flat ground.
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
from iterations.it10_heading import env_cfg as E  # noqa: E402
from iterations.it10_heading.features import HeadingWrapper  # noqa: E402
from iterations.it10_heading.rl import GuardedRunner, heading_runner_cfg  # noqa: E402
from mjlab.envs import ManagerBasedRlEnv  # noqa: E402
from mjlab.rl import RslRlVecEnvWrapper  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--padded", default="/tmp/it10_padded.pt")
    ap.add_argument("--num_envs", type=int, default=32)
    ap.add_argument("--seconds", type=float, default=8.0)
    ap.add_argument("--vx", type=float, default=5.0)
    ap.add_argument("--flat", action="store_true", default=True)
    a = ap.parse_args()
    dev = "cpu"

    cfg = E.heading_env_cfg()
    cfg.scene.num_envs = a.num_envs
    if E.FEAT:
        for g in ("actor", "critic"):
            cfg.observations[g].terms["heading_feat"].params["noise"] = 0.0
    cfg.observations["actor"].enable_corruption = False
    cfg.events.pop("push_robot", None)
    cfg.scene.terrain.max_init_terrain_level = 0
    agent = heading_runner_cfg()
    env = RslRlVecEnvWrapper(ManagerBasedRlEnv(cfg=cfg, device=dev, render_mode=None),
                             clip_actions=agent.clip_actions)
    uw = env.unwrapped
    om = uw.observation_manager
    print("actor terms", list(zip(om.active_terms["actor"], om.group_obs_term_dim["actor"])))
    print("critic dims", sum(int(torch.tensor(d).prod()) for d in om.group_obs_term_dim["critic"]))

    src = torch.load(a.src, map_location="cpu", weights_only=False)
    a_dim = sum(int(torch.tensor(d).prod()) for d in om.group_obs_term_dim["actor"])
    c_dim = sum(int(torch.tensor(d).prod()) for d in om.group_obs_term_dim["critic"])
    a_pad = a_dim - src["actor_state_dict"]["mlp.0.weight"].shape[1]
    c_pad = c_dim - src["critic_state_dict"]["mlp.0.weight"].shape[1]
    os.system(f"{sys.executable} {ROOT}/iterations/it10_heading/pad_ckpt.py {a.src} {a.padded} "
              f"--actor_pad {a_pad} --critic_pad {c_pad}")
    runner = GuardedRunner(env, asdict(agent), device=dev)
    runner.load(a.padded, load_cfg={"actor": True}, strict=True, map_location=dev)
    policy = runner.get_inference_policy(device=dev)

    from rsl_rl.modules import MLP
    src_in = src["actor_state_dict"]["mlp.0.weight"].shape[1]
    base = MLP(src_in, 16, (512, 256, 128), "elu")
    base.load_state_dict({k[4:]: v for k, v in src["actor_state_dict"].items() if k.startswith("mlp.")})
    base.eval()
    wrap_mlp = MLP(a_dim, 16, (512, 256, 128), "elu")
    pad = torch.load(a.padded, map_location="cpu", weights_only=False)["actor_state_dict"]
    wrap_mlp.load_state_dict({k[4:]: v for k, v in pad.items() if k.startswith("mlp.")})
    wrapper = HeadingWrapper(wrap_mlp.eval(), tau_i=E.TAU_I, tau_e=E.TAU_E) if E.FEAT else None

    cmd = uw.command_manager.get_term("twist")
    uw.reset()
    pin(cmd, a.vx)
    obs = env.get_observations()
    out = {"P_max_abs_diff": 0.0, "W_max_abs_diff": 0.0}
    robot = uw.scene["robot"]
    vx_log, wz_log, feat_log = [], [], []
    steps = int(round(a.seconds / uw.step_dt))
    for k in range(steps):
        pin(cmd, a.vx)
        with torch.no_grad():
            act = policy(obs)
            x = obs["actor"]
            ref = base(x[:, :src_in])
            out["P_max_abs_diff"] = max(out["P_max_abs_diff"], float((act - ref).abs().max()))
            if wrapper is not None:
                w_act = wrapper(x[:1, :360])
                out["W_act_diff"] = max(out.get("W_act_diff", 0.0), float((w_act - act[:1]).abs().max()))
                diff = float((wrapper.fh[0] - x[0, 360:]).abs().max())
                out["W_max_abs_diff"] = max(out["W_max_abs_diff"], diff)
                feat_log.append(x[:, 360 + 10:360 + 12].clone())
            if k == 5:
                mirror(uw, obs=obs)
        obs, _, dones, _ = env.step(act)
        if wrapper is not None and bool(dones[0]):
            wrapper.reset()
        vx_log.append(robot.data.root_link_lin_vel_b[:, 0].clone())
        wz_log.append(robot.data.root_link_ang_vel_b[:, 2].clone())
    vx = torch.stack(vx_log)[steps // 2:]
    wz = torch.stack(wz_log)[steps // 2:]
    out["vx_mean"] = round(float(vx.mean()), 3)
    out["wz_mean_per_env_abs"] = round(float(wz.mean(0).abs().mean()), 4)
    out["wz_mean"] = round(float(wz.mean()), 4)
    if feat_log:
        f = torch.stack(feat_log)[steps // 2:]
        out["I_mean_by_env_corr_wz"] = round(float(torch.corrcoef(torch.stack([f[:, :, 0].mean(0), wz.mean(0)]))[0, 1]), 3)
    rm = uw.reward_manager
    out["terms"] = {n: round(float(rm._episode_sums[n].mean()), 4) for n in rm.active_terms
                    if n.startswith(("lat_", "lateral_", "heading", "yaw_rate"))}
    out["M"] = "ok"
    out["wheel_armature_env"] = os.environ.get("LEGS_WHEEL_ARMATURE", "20 (default)")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
