"""it28: PR #14's Stride runner plus a learned dynamics head on the actor's middle layer.

PPO only tells the actor which actions paid off. This adds a supervised signal for how the robot moves: a small MLP
reads the actor's 256-d middle layer (after mlp[:4]) and the action taken, and predicts the true next state from the
simulator (body linear and angular velocity, projected gravity, 16 joint positions and velocities, all in body frame).
Its MSE gradient flows back into the actor's first two layers, so they must encode the physics, including the body
velocity a blind policy never observes (Ji et al. RA-L 2022, DreamWaQ, HIMLoco).

The head is training-only. actor_state_dict keeps PR #14's 372->512->256->128->16 layout, so export and deploy wrappers
are unchanged; the head rides in the checkpoint as "dyn_head" for resumes.

    XT28_DYN_COEF   loss weight next to PPO (default 0.1; 0 is the ablation arm, head still trains on detached features)
    XT28_HEAD_LR    head learning rate (default 1e-3; the trunk keeps the PPO rate)
    XT30_AUX        1 adds the episode's hidden realism settings and the tilt-estimate error (observations.realism_params)
                    as targets: the trunk must infer what the sensors and payload are doing from its history
"""

import os
from pathlib import Path

import torch
from torch import nn

from iterations.stride_control.observations import REALISM_WIDTH, realism_params
from iterations.stride_control.runner import StrideRunner

COEF = float(os.environ.get("XT28_DYN_COEF", "0.1"))
HEAD_LR = float(os.environ.get("XT28_HEAD_LR", "0.001"))
GROUPS = {"lin_vel": 3, "ang_vel": 3, "gravity": 3, "joint_pos": 16, "joint_vel": 16}
AUX = os.environ.get("XT30_AUX") == "1"
if AUX:
    GROUPS["realism"] = REALISM_WIDTH
MIDDLE = 4  # mlp[:4] = Linear 512, ELU, Linear 256, ELU


def robot_state(data):
    return torch.cat([data.root_link_lin_vel_b, data.root_link_ang_vel_b, data.projected_gravity_b,
                      data.joint_pos, data.joint_vel], dim=-1)


def dynamics_loss(head, actor, observations, actions, target, valid):
    """Normalised MSE of the predicted next state over valid samples, and per-group R^2 (1 = perfect, 0 = mean)."""
    features = observations
    for layer in list(actor.mlp)[:MIDDLE]:  # slicing rsl_rl's MLP re-calls its constructor
        features = layer(features)
    if COEF == 0.0:
        features = features.detach()
    error = (head(torch.cat([features, actions], dim=-1)) - target).square() * valid
    count = valid.sum().clamp(min=1.0)
    r2, offset = {}, 0
    for name, width in GROUPS.items():
        r2[f"dyn_r2_{name}"] = 1.0 - float(error[:, offset:offset + width].detach().sum()) / (float(count) * width)
        offset += width
    return error.sum() / (count * target.shape[1]), r2


class DynamicsRunner(StrideRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        width = sum(GROUPS.values())
        actor = self.alg.actor
        if actor.mlp[MIDDLE - 2].out_features != 256:
            raise ValueError("Expected the 512-256-128 Stride actor")
        self.dyn_head = nn.Sequential(nn.Linear(256 + 16, 128), nn.ELU(), nn.Linear(128, width)).to(self.device)
        self.alg.optimizer.add_param_group({"params": self.dyn_head.parameters(), "lr": HEAD_LR})
        self._dyn_buf, self._dyn_stats = [], {}
        inner_load, shapes = self.alg.load, [p.shape for p in self.dyn_head.parameters()]

        def load(loaded, load_cfg, strict):
            head = loaded.get("dyn_head")
            groups = loaded.get("optimizer_state_dict", {}).get("param_groups", [])
            if head and len(groups) > 1 and [v.shape for v in head.values()] != shapes:
                for key in groups[1]["params"]:  # a head with other targets: drop its Adam moments, keep the PPO ones
                    loaded["optimizer_state_dict"]["state"].pop(key, None)
            return inner_load(loaded, load_cfg, strict)

        self.alg.load = load
        print(f"[dyn28] coef {COEF} head_lr {HEAD_LR} targets {GROUPS}", flush=True)
        if log_dir:
            Path(log_dir, "it28_dynamics.txt").write_text(f"XT28_DYN_COEF={COEF}\nXT28_HEAD_LR={HEAD_LR}\nXT30_AUX={int(AUX)}\n")
        self._install()

    def _install(self):
        inner_step, robot = self.env.step, self.env.unwrapped.scene["robot"]

        def dyn_step(actions):
            obs, rew, dones, extras = inner_step(actions)
            # done envs were already reset, so their post-step state is not this transition's outcome
            state = robot_state(robot.data)
            if AUX:
                state = torch.cat([state, realism_params(self.env.unwrapped)], dim=-1)
            self._dyn_buf.append((state.to(self.device), (~dones.bool()).float().to(self.device)))
            return obs, rew, dones, extras

        self.env.step = dyn_step
        alg, regularizer = self.alg, self.alg.symmetry
        inner_update, inner_loss = alg.update, regularizer.compute_loss

        def dyn_compute_loss(actor, batch, original_batch_size):
            packed = batch.observations["dyn"][:original_batch_size]
            loss, r2 = dynamics_loss(self.dyn_head, actor, batch.observations["actor"][:original_batch_size],
                                     batch.actions[:original_batch_size], packed[:, :-1], packed[:, -1:])
            stats = self._dyn_stats
            stats["n"] = stats.get("n", 0) + 1
            for key, value in {"dynamics": float(loss.detach()), **r2}.items():
                stats[key] = stats.get(key, 0.0) + value
            # at COEF 0 the features are detached, so weight 1 trains the head alone (Adam ignores the scale)
            return inner_loss(actor, batch, original_batch_size) + (COEF or 1.0) * loss

        def dyn_update():
            st = alg.storage
            if len(self._dyn_buf) != st.num_transitions_per_env:
                raise RuntimeError(f"Dynamics buffer has {len(self._dyn_buf)} steps, storage {st.num_transitions_per_env}")
            state = torch.stack([s for s, _ in self._dyn_buf])
            valid = torch.stack([v for _, v in self._dyn_buf]).unsqueeze(-1)
            self._dyn_buf.clear()
            count = valid.sum().clamp(min=1.0)
            mean = (state * valid).sum((0, 1)) / count
            std = (((state - mean).square() * valid).sum((0, 1)) / count).sqrt().clamp(min=1e-3)
            st.observations["dyn"] = torch.cat([(state - mean) / std, valid], dim=-1)
            self._dyn_stats = {}
            try:
                result = inner_update()
            finally:
                del st.observations["dyn"]
            n = self._dyn_stats.pop("n")
            result.update({k: v / n for k, v in self._dyn_stats.items()})
            return result

        regularizer.compute_loss = dyn_compute_loss
        alg.update = dyn_update

    def save(self, path, infos=None):
        super().save(path, infos)
        checkpoint = torch.load(path, map_location="cpu", weights_only=False)
        checkpoint["dyn_head"] = self.dyn_head.state_dict()
        temporary = str(Path(path).with_suffix(".pending"))
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

    def load(self, path, load_cfg=None, strict=True, map_location=None):
        result = super().load(path, load_cfg, strict, map_location)
        checkpoint = torch.load(path, map_location=self.device, weights_only=False)
        head = checkpoint.get("dyn_head")
        if head and all(head[k].shape == v.shape for k, v in self.dyn_head.state_dict().items()):
            self.dyn_head.load_state_dict(head)
        elif head:
            print("[dyn28] checkpoint head has other targets (XT30_AUX); starting a fresh head", flush=True)
        return result
