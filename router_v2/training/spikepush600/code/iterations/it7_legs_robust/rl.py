import dataclasses
import os

from iterations.it1_leg_unlock.rl import GuardedRunner, leg_unlock_runner_cfg
from iterations.it3_symmetry_yaw.rl import SymmetricPpoCfg

# Iterations with the actor frozen while the critic learns this task's reward
# scale. The first smoke run (smoke run 1) started from the donor's critic, hit
# value loss 39 by iteration 20, and the actor degraded on that noise
# (reward -1.3 -> -33.6). Safe with the fixed LR schedule; an adaptive one would
# raise the LR while KL is 0.
CRITIC_WARMUP_ITERS = int(os.environ.get("XT_CRITIC_WARMUP", "50"))


class CriticWarmupRunner(GuardedRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        for param in self.alg.actor.parameters():
            param.register_hook(self._actor_grad)

    def _actor_grad(self, grad):
        if self.current_learning_iteration < CRITIC_WARMUP_ITERS:
            return grad * 0.0
        return grad


def legs_robust_runner_cfg(experiment_name="mjlab/dhav1w/it7_legs_robust"):
    """it5's PPO settings plus it3's mirror loss (bilateral gait symmetry)."""
    cfg = leg_unlock_runner_cfg(experiment_name)
    fields = {f.name: getattr(cfg.algorithm, f.name) for f in dataclasses.fields(cfg.algorithm)}
    cfg.algorithm = SymmetricPpoCfg(
        **fields,
        symmetry_cfg={
            "data_augmentation_func": "iterations.it3_symmetry_yaw.symmetry:mirror",
            "use_data_augmentation": False,
            "use_mirror_loss": True,
            "mirror_loss_coeff": float(os.environ.get("XT_MIRROR_COEF", "0.5")),
        },
    )
    return cfg
