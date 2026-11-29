import json
import os
import hashlib
import shutil
from pathlib import Path

import torch

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import Dhav1wVelocityRunner, dhav1w_phase1_ppo_runner_cfg
from .observations import REALISM_WIDTH
from .regularizer import PriorRegularizer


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
    if os.environ.get("STRIDE_PROFILE") == "control":
        cfg.algorithm.entropy_coef = 0.001
        cfg.actor.distribution_cfg.update(init_std=0.5, std_range=(0.05, 0.7))
    return cfg


def pad_critic(loaded, width):
    """Widen the critic's first layer to `width` inputs with zero columns, in the weights and in Adam's moments."""
    weight = loaded["critic_state_dict"]["mlp.0.weight"]
    extra = width - weight.shape[1]
    if extra <= 0:
        return loaded
    pad = lambda t: torch.cat([t, t.new_zeros(t.shape[0], extra)], dim=1)  # noqa: E731
    loaded["critic_state_dict"]["mlp.0.weight"] = pad(weight)
    for state in loaded.get("optimizer_state_dict", {}).get("state", {}).values():
        for key, value in state.items():
            if torch.is_tensor(value) and value.shape == weight.shape:
                state[key] = pad(value)
    return loaded


class StrideRunner(Dhav1wVelocityRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self.logger.git_status_repos.clear()
        if not os.environ.get("XTERRA_WARM_START"):
            raise ValueError("This experiment requires an explicit warm-start checkpoint")
        if self.alg.actor.obs_dim != 372 or self.alg.critic.obs_dim != self._critic_dim():
            raise ValueError("Unexpected heading-augmented observation contract")
        self._install_critic_pad()
        self.alg.symmetry = PriorRegularizer(self.alg.actor,
            anchor=float(os.environ.get("STRIDE_ANCHOR", "0.05")),
            symmetry=float(os.environ.get("STRIDE_SYMMETRY", "0.1")))
        self.run_directory = Path(log_dir) if log_dir else None
        if log_dir:
            source = Path(__file__).parent
            shutil.copytree(source, Path(log_dir, "source_snapshot", "stride_control"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            warm = Path(os.environ["XTERRA_WARM_START"])
            Path(log_dir, "experiment.json").write_text(json.dumps({
                "warm_start": str(warm.relative_to(Path.cwd())),
                "warm_start_sha256": hashlib.sha256(warm.read_bytes()).hexdigest(),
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
        if os.environ.get("STRIDE_NAN_GUARD") == "1":
            # riskfix: a diverged env still returns NaN observations on the step nan_detection resets it, which aborts
            # PPO (rf1_b1 at iterations 212 and 249); zero them so only that env's one sample is affected
            step = self.env.step
            def guarded(actions):
                obs, rewards, dones, extras = step(actions)
                return obs.apply(lambda x: torch.nan_to_num(x, 0.0, 0.0, 0.0)), torch.nan_to_num(rewards, 0.0, 0.0, 0.0), dones, extras
            self.env.step = guarded
        return super().learn(*args, **kwargs)

    def add_git_repo_to_log(self, repo_file_path):
        return None

    @staticmethod
    def _critic_dim():
        return 416 + (REALISM_WIDTH if os.environ.get("STRIDE_PRIV_CRITIC") == "1" else 0) + (os.environ.get("STRIDE_LAW_CRITIC") == "1")

    def _install_critic_pad(self):
        """it30: zero-pad a 416-wide critic checkpoint so a wider privileged critic starts unchanged (once; the
        base constructor warm-starts before StrideRunner.__init__ runs)."""
        if self._critic_dim() == 416 or getattr(self.alg, "_critic_pad", False):
            return
        inner_load, width = self.alg.load, self._critic_dim()
        self.alg.load = lambda loaded, load_cfg, strict: inner_load(pad_critic(loaded, width), load_cfg, strict)
        self.alg._critic_pad = True

    def warm_start(self, path):
        self._install_critic_pad()
        super().warm_start(path)
        self._reset_std()

    def _reset_std(self):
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
        if hasattr(self.alg.symmetry, "teacher"):
            checkpoint["stride_teacher"] = self.alg.symmetry.teacher.state_dict()
        torch.save(checkpoint, temporary)
        os.replace(temporary, path)

    def load(self, path, load_cfg=None, strict=True, map_location=None):
        result = super().load(path, load_cfg, strict, map_location)
        if os.environ.get("STRIDE_RESET_STD") == "1":
            self._reset_std()  # it29: the entropy bonus let std creep 0.15 -> 0.29 across resumed links
        if load_cfg is None or load_cfg.get("iteration", False):
            checkpoint = torch.load(path, map_location=self.device, weights_only=False)
            if "stride_teacher" in checkpoint and hasattr(self.alg.symmetry, "teacher"):
                self.alg.symmetry.teacher.load_state_dict(checkpoint["stride_teacher"])
        return result
