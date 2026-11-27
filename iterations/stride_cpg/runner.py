"""stride-cpg runner: PR #14's StrideRunner without the mandatory warm start.

* From scratch (no --warm_start): mirror-symmetry loss only (anchor 0).
* Warm start (S1 specialists from S0): optional anchor to the parent via STRIDE_ANCHOR.
"""
import copy
import hashlib
import json
import os
import shutil
from pathlib import Path

import torch

from xterra_loco.mjlab.tasks.velocity.config.dhav1w import rl_cfg as _dhav
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import dhav1w_phase1_ppo_runner_cfg

FRAMES = 6
# (indices, signs) per actor term, term-major with FRAMES frames each (PR #14 layout + cpg_state)
_JOINT_INDEX = [4 * leg + joint for leg in (1, 0, 3, 2) for joint in range(4)]
_JOINT_SIGN = [-1.0, 1.0, 1.0, 1.0] * 4
_CPG_INDEX = [3 * leg + k for leg in (1, 0, 3, 2) for k in range(3)]
OBS_TERMS = [
    ([0, 1, 2], [1.0, -1.0, -1.0]),          # command vx, vy, wz
    ([0, 1, 2], [-1.0, 1.0, -1.0]),          # gyro
    ([0, 1, 2], [1.0, -1.0, 1.0]),           # gravity
    (_JOINT_INDEX, _JOINT_SIGN),             # joint_pos
    (_JOINT_INDEX, _JOINT_SIGN),             # joint_vel
    (_JOINT_INDEX, _JOINT_SIGN),             # actions (deploy units)
    ([0, 1, 2], [1.0, 1.0, -1.0]),           # pose commands
    ([0, 1], [-1.0, -1.0]),                  # heading_feat
    (_CPG_INDEX, [1.0] * 12),                # cpg_state
]
ACTION_INDEX = [7 * leg + k for leg in (1, 0, 3, 2) for k in range(7)]
ACTION_SIGN = [1.0, 1.0, 1.0, -1.0, 1.0, 1.0, 1.0] * 4     # dq_hip flips; mu, f, dz, wheel do not
ACTION_SCALE = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.25] * 4


def obs_reflection():
    perm, signs, offset = [], [], 0
    for indices, sign in OBS_TERMS:
        width = len(indices)
        for frame in range(FRAMES):
            perm.extend(offset + frame * width + i for i in indices)
            signs.extend(sign)
        offset += FRAMES * width
    return torch.tensor(perm), torch.tensor(signs)


ACTOR_DIM = sum(FRAMES * len(i) for i, _ in OBS_TERMS)   # 444
ACTION_DIM = 28


class SymmetryRegularizer:
    use_mirror_loss = True
    mirror_loss_coeff = 1.0

    def __init__(self, actor, anchor=0.0, symmetry=0.1):
        device = next(actor.parameters()).device
        op, os_ = obs_reflection()
        self.op, self.os = op.to(device), os_.to(device)
        self.ap = torch.tensor(ACTION_INDEX, device=device)
        self.ass = torch.tensor(ACTION_SIGN, device=device)
        self.scales = torch.tensor(ACTION_SCALE, device=device)
        self.anchor = float(anchor)
        self.symmetry = float(symmetry)
        self.teacher = copy.deepcopy(actor.mlp).eval().requires_grad_(False) if self.anchor > 0 else None

    def augment_batch(self, batch, original_batch_size):
        return None

    def compute_loss(self, actor, batch, original_batch_size):
        x = batch.observations["actor"][:original_batch_size]
        if getattr(actor, "obs_normalization", False):
            x = actor.obs_normalizer(x)
        output = actor.mlp(x)
        reflected = actor.mlp(x[:, self.op] * self.os)[:, self.ap] * self.ass
        loss = self.symmetry * ((output - reflected) * self.scales).square().mean()
        if self.teacher is not None:
            with torch.no_grad():
                target = self.teacher(x)
            loss = loss + self.anchor * ((output - target) * self.scales).square().mean()
        return loss


def runner_cfg():
    cfg = dhav1w_phase1_ppo_runner_cfg()
    cfg.experiment_name = "mjlab/stride_cpg"
    cfg.save_interval = int(os.environ.get("STRIDE_SAVE_INTERVAL", "100"))
    cfg.num_steps_per_env = 24
    cfg.max_iterations = int(os.environ.get("STRIDE_MAX_ITERATIONS", "3000"))
    cfg.algorithm.learning_rate = float(os.environ.get("STRIDE_LR", "0.0003"))
    cfg.algorithm.schedule = os.environ.get("STRIDE_LR_SCHEDULE", "adaptive")
    cfg.algorithm.clip_param = 0.2
    cfg.algorithm.entropy_coef = float(os.environ.get("STRIDE_ENTROPY", "0.005"))
    cfg.algorithm.num_learning_epochs = 5
    cfg.algorithm.num_mini_batches = 4
    cfg.algorithm.desired_kl = 0.01
    cfg.actor.distribution_cfg.update(init_std=float(os.environ.get("STRIDE_INIT_STD", "0.6")), std_range=(0.05, 1.0))
    return cfg


def _assert_cpg_contract(env):
    am = getattr(env, "unwrapped", env).action_manager
    assert list(am.active_terms) == _dhav._EXPECTED_ACTION_TERMS, list(am.active_terms)
    assert list(am.action_term_dim) == [6, 1] * 4, list(am.action_term_dim)
    flat = [n for t in _dhav._EXPECTED_ACTION_TERMS for n in am.get_term(t).target_names]
    assert flat == _dhav._EXPECTED_JOINT_ORDER, flat
    assert list(getattr(env, "unwrapped", env).scene["robot"].joint_names) == _dhav._EXPECTED_JOINT_ORDER


class CpgRunner(_dhav.XTerraOnPolicyRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        _assert_cpg_contract(env)
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self.logger.git_status_repos.clear()
        if self.alg.actor.obs_dim != ACTOR_DIM:
            raise ValueError(f"Actor input {self.alg.actor.obs_dim} != expected {ACTOR_DIM}")
        warm = os.environ.get("XTERRA_WARM_START")
        anchor = float(os.environ.get("STRIDE_ANCHOR", "0.0")) if warm else 0.0
        self.alg.symmetry = SymmetryRegularizer(self.alg.actor, anchor=anchor,
            symmetry=float(os.environ.get("STRIDE_SYMMETRY", "0.1")))
        self.run_directory = Path(log_dir) if log_dir else None
        if log_dir:
            source = Path(__file__).parent
            shutil.copytree(source, Path(log_dir, "source_snapshot", "stride_cpg"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            Path(log_dir, "experiment.json").write_text(json.dumps({
                "warm_start": warm or None,
                "warm_start_sha256": hashlib.sha256(Path(warm).read_bytes()).hexdigest() if warm else None,
                "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.glob("*.py")},
                "anchor": anchor, "symmetry": self.alg.symmetry.symmetry,
                "profile": os.environ.get("STRIDE_PROFILE", "mixed"),
                "campaign_variables": {k: v for k, v in os.environ.items() if k.startswith(("STRIDE_", "XT_"))},
                "train_physics_dt": env.unwrapped.step_dt / env.unwrapped.cfg.decimation,
                "control_dt": env.unwrapped.step_dt,
            }, indent=2) + "\n")

    def learn(self, *args, **kwargs):
        if self.run_directory and not (self.run_directory / "model_initial.pt").exists():
            self.save(str(self.run_directory / "model_initial.pt"))
        return super().learn(*args, **kwargs)

    def add_git_repo_to_log(self, repo_file_path):
        return None
