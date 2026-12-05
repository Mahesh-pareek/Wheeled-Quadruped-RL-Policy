import json
import os
import hashlib
import shutil
from pathlib import Path

import torch

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import Dhav1wVelocityRunner, dhav1w_phase1_ppo_runner_cfg
from .regularizer import PriorRegularizer


SCRATCH = os.environ.get("STRIDE_SCRATCH", "0") == "1"   # train from random weights (no warm start, no anchor)


def runner_cfg():
    cfg = dhav1w_phase1_ppo_runner_cfg()
    cfg.experiment_name = "mjlab/stride_control"
    cfg.save_interval = int(os.environ.get("STRIDE_SAVE_INTERVAL", "100"))
    cfg.num_steps_per_env = 24
    cfg.max_iterations = 500
    cfg.algorithm.learning_rate = float(os.environ.get("STRIDE_LR", "0.00005"))
    cfg.algorithm.schedule = "fixed"
    cfg.algorithm.clip_param = 0.1
    cfg.algorithm.entropy_coef = float(os.environ.get("STRIDE_ENTROPY", "0.0"))
    cfg.algorithm.num_learning_epochs = 3
    cfg.algorithm.num_mini_batches = 4
    cfg.algorithm.desired_kl = 0.005
    cfg.actor.distribution_cfg.update(init_std=0.25, std_range=(0.05, 0.5))
    if os.environ.get("STRIDE_HIDDEN"):                 # 4 Dec: wider actor + critic, e.g. 1024,512,256 (warm from a widened ckpt)
        dims = tuple(int(v) for v in os.environ["STRIDE_HIDDEN"].replace("x", ",").split(","))   # 1024x512x256 (shell-safe) or 1024,512,256
        cfg.actor.hidden_dims = dims
        cfg.critic.hidden_dims = dims
    if os.environ.get("STRIDE_PROFILE") == "control":
        cfg.algorithm.entropy_coef = 0.001
        cfg.actor.distribution_cfg.update(init_std=0.5, std_range=(0.05, 0.7))
    if SCRATCH:   # 24 Nov: training from random weights needs ordinary PPO settings, not the fine-tune ones above
        cfg.algorithm.learning_rate = float(os.environ.get("STRIDE_LR", "0.001"))
        cfg.algorithm.schedule = "adaptive"
        cfg.algorithm.clip_param = 0.2
        cfg.algorithm.entropy_coef = float(os.environ.get("STRIDE_ENTROPY", "0.005"))
        cfg.algorithm.num_learning_epochs = 5
        cfg.algorithm.desired_kl = 0.01
        cfg.actor.distribution_cfg.update(init_std=1.0, std_range=(0.05, 1.2))
    return cfg


class StrideRunner(Dhav1wVelocityRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self.logger.git_status_repos.clear()
        # STRIDE_RESUMED=1 (gate_stage.sh, 29 Nov): a crash-resume of a warm-started run continues its own checkpoint;
        # without it every restart stopped here and the restarts of long training runs never trained
        if not os.environ.get("XTERRA_WARM_START") and not SCRATCH and os.environ.get("STRIDE_RESUMED") != "1":
            raise ValueError("This experiment requires an explicit warm-start checkpoint (or STRIDE_SCRATCH=1)")
        if self.alg.actor.obs_dim != 372 or self.alg.critic.obs_dim != 416:
            raise ValueError("Unexpected heading-augmented observation contract")
        self.alg.symmetry = PriorRegularizer(self.alg.actor,
            anchor=float(os.environ.get("STRIDE_ANCHOR", "0.05")),
            symmetry=float(os.environ.get("STRIDE_SYMMETRY", "0.1")))
        self.run_directory = Path(log_dir) if log_dir else None
        if log_dir:
            source = Path(__file__).parent
            shutil.copytree(source, Path(log_dir, "source_snapshot", "stride_control"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            warm = Path(os.environ["XTERRA_WARM_START"]) if os.environ.get("XTERRA_WARM_START") else None
            Path(log_dir, "experiment.json").write_text(json.dumps({
                "warm_start": str(warm.relative_to(Path.cwd())) if warm else None,
                "warm_start_sha256": hashlib.sha256(warm.read_bytes()).hexdigest() if warm else None,
                "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.glob("*.py")},
                "anchor": self.alg.symmetry.anchor, "symmetry": self.alg.symmetry.symmetry,
                "profile": os.environ.get("STRIDE_PROFILE", "mixed"),
                "campaign_variables": {k: v for k, v in os.environ.items() if k.startswith("STRIDE_")},
                "speed_cap": float(os.environ.get("STRIDE_SPEED_CAP", "7.0")),
                "heading_tau": float(os.environ.get("STRIDE_HEADING_TAU", "4.0")),
                "train_physics_dt": env.unwrapped.step_dt / env.unwrapped.cfg.decimation,
                "control_dt": env.unwrapped.step_dt,
                "note": "Training timestep recorded above; candidate selection uses the unchanged official XML RK4 at 0.5 ms."
            }, indent=2) + "\n")

    def learn(self, *args, **kwargs):
        if self.run_directory and not (self.run_directory / "model_initial.pt").exists():
            self.save(str(self.run_directory / "model_initial.pt"))
        return super().learn(*args, **kwargs)

    def add_git_repo_to_log(self, repo_file_path):
        return None

    def warm_start(self, path):
        super().warm_start(path)
        with torch.no_grad():
            std = self.alg.actor.distribution.std_param
            std.fill_(float(os.environ.get("STRIDE_LEG_STD", "0.3")))
            std[3::4] = float(os.environ.get("STRIDE_WHEEL_STD", "0.2"))
            if os.environ.get("STRIDE_PROFILE") == "control":
                std.fill_(0.5)
                std[3::4] = 0.25

    def save(self, path, infos=None):
        temporary = str(Path(path).with_suffix(".pending"))
        super().save(temporary, infos)
        checkpoint = torch.load(temporary, map_location="cpu", weights_only=False)
        if hasattr(self.alg.symmetry, "teacher") and not getattr(self.alg.symmetry, "external", False):
            checkpoint["stride_teacher"] = self.alg.symmetry.teacher.state_dict()
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

    def load(self, path, load_cfg=None, strict=True, map_location=None):
        result = super().load(path, load_cfg, strict, map_location)
        if load_cfg is None or load_cfg.get("iteration", False):
            checkpoint = torch.load(path, map_location=self.device, weights_only=False)
            if "stride_teacher" in checkpoint and hasattr(self.alg.symmetry, "teacher") and not getattr(self.alg.symmetry, "external", False):
                self.alg.symmetry.teacher.load_state_dict(checkpoint["stride_teacher"])
        return result
