"""Stage-2 (wheels free) reward terms.  Version 1 (legs-only v8 / v10).

Two terms, both only registered when STAGE=2 and their knob is set (see register.py):

  wheel_spin_l2      v10.  Negative reward on how fast the wheels turn.  The policy can only
                     reduce it by commanding wheel velocity targets that oppose the motion
                     the ground is giving the wheels, i.e. a braking torque.

  teacher_leg_match  v8.  Student-teacher guidance.  A FROZEN locked-wheel policy (the
                     teacher, e.g. v6w5 model_2999) is asked what its 12 LEG actions would be
                     for the observation the student just acted on, and the student is
                     charged for the squared difference.  The student's four wheel actions
                     are free: the task rewards decide them.  The charge fades to zero over
                     LEGS_TEACH_DECAY_ITERS iterations so the student can leave the teacher.
"""

import os

import torch
import torch.nn as nn

from mjlab.managers.scene_entity_config import SceneEntityCfg

WHEEL_LIMIT = 60.0                                       # rad/s, DHAV1W_WHEEL_VEL_LIMIT


def wheel_spin_l2(env, asset_cfg: SceneEntityCfg) -> torch.Tensor:
    """sum over wheels of (joint_vel / 60)^2 -> 0 at rest, 4 with all four wheels at the limit."""
    asset = env.scene[asset_cfg.name]
    w = asset.data.joint_vel[:, asset_cfg.joint_ids] / WHEEL_LIMIT
    return torch.sum(torch.square(w), dim=1)


# --------------------------------------------------------------------------- teacher
class _Teacher:
    """Frozen MLP actor read from an rsl_rl checkpoint (512-256-128, ELU, no obs normaliser)."""

    def __init__(self, path: str, device):
        sd = torch.load(path, map_location="cpu", weights_only=False)["actor_state_dict"]
        layers, idx = [], 0
        while f"mlp.{idx}.weight" in sd:
            w = sd[f"mlp.{idx}.weight"]
            lin = nn.Linear(w.shape[1], w.shape[0])
            lin.weight.data.copy_(w)
            lin.bias.data.copy_(sd[f"mlp.{idx}.bias"])
            layers.append(lin)
            layers.append(nn.ELU())
            idx += 2
        self.net = nn.Sequential(*layers[:-1]).to(device).eval()   # no activation after the output
        for p in self.net.parameters():
            p.requires_grad_(False)
        self.in_dim = self.net[0].in_features
        self.wheel_cols = None                           # filled on first call
        self.mask_slices = None

    def prepare(self, env):
        """Find which entries of the actor vector hold WHEEL joint_vel and WHEEL last-action.

        The teacher trained with the wheels locked, so it never saw them move.  For a fair
        question these entries are zeroed before asking it.
        """
        om = env.observation_manager
        names = list(om.active_terms["actor"])
        dims = [int(torch.tensor(d).prod()) for d in om.group_obs_term_dim["actor"]]
        assert sum(dims) == self.in_dim, f"actor obs {sum(dims)} != teacher input {self.in_dim}"
        robot = env.scene["robot"]
        jn = list(robot.joint_names)
        wheel_j = [i for i, n in enumerate(jn) if "wheel" in n]
        n_j = len(jn)
        off, self.mask_slices = 0, []
        for name, d in zip(names, dims):
            if name == "joint_vel":
                self.mask_slices.append((off, d, wheel_j, n_j))
            elif name == "actions":
                # last_action concatenates Pos_x(3)+Vel_x(1) per leg: wheel at 3,7,11,15
                self.mask_slices.append((off, d, [3, 7, 11, 15], 16))
            off += d

    @torch.no_grad()
    def __call__(self, env, obs: torch.Tensor) -> torch.Tensor:
        if self.mask_slices is None:
            self.prepare(env)
        x = obs.clone()
        for off, d, cols, width in self.mask_slices:
            blk = x[:, off:off + d].view(x.shape[0], -1, width)   # (N, history, width)
            blk[:, :, cols] = 0.0
        return self.net(x)


_TEACHERS: dict = {}


def teacher_leg_match(env, ckpt: str, leg_ids=(0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14),
                      decay_iters: float = 3000.0, steps_per_iter: int = 24) -> torch.Tensor:
    """mean over the 12 leg action dims of (student - teacher)^2, faded to 0 over decay_iters.

    Used with a NEGATIVE weight.  env.obs_buf["actor"] is still the observation the action
    being scored was computed from (the reward manager runs before the observations are
    recomputed in ManagerBasedRlEnv.step), so teacher and student see the same input.
    """
    key = (ckpt, str(env.device))
    t = _TEACHERS.get(key)
    if t is None:
        t = _TEACHERS[key] = _Teacher(ckpt, env.device)
        print(f"[teacher] loaded {ckpt}", flush=True)
    obs = env.obs_buf["actor"]
    a_t = t(env, obs)[:, list(leg_ids)]
    a_s = env.action_manager.action[:, list(leg_ids)]
    err = torch.mean(torch.square(a_s - a_t), dim=1)
    fade = max(0.0, 1.0 - env.common_step_counter / (decay_iters * steps_per_iter))
    return err * fade
