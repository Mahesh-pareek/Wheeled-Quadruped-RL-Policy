import dataclasses
import os

from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import dhav1w_phase1_ppo_runner_cfg

from iterations.it1_leg_unlock.rl import GuardedRunner
from iterations.it3_symmetry_yaw.rl import SymmetricPpoCfg

__all__ = ["GuardedRunner", "straight_runner_cfg"]


def straight_runner_cfg(experiment_name="mjlab/dhav1w/it9_straight"):
    """The donor's PPO settings (its agent.yaml) plus it3's mirror loss.

    The adaptive-KL schedule stays: it bounds each update to KL 0.01, which is
    the trust region a fine-tune needs. No critic warmup, because a frozen actor
    leaves KL at 0 and the adaptive schedule would inflate the LR meanwhile.
    """
    cfg = dhav1w_phase1_ppo_runner_cfg()
    cfg.experiment_name = experiment_name
    cfg.save_interval = 100
    fields = {f.name: getattr(cfg.algorithm, f.name) for f in dataclasses.fields(cfg.algorithm)}
    # The shared rl_cfg.py has since moved to 3e-5 fixed / 2 epochs / 2 batches /
    # entropy 0.002; these are the values in the donor's params/agent.yaml.
    fields.update(learning_rate=1.0e-3, schedule="adaptive", num_learning_epochs=5,
                  num_mini_batches=8, entropy_coef=0.01)
    cfg.algorithm = SymmetricPpoCfg(
        **fields,
        symmetry_cfg={
            "data_augmentation_func": "iterations.it3_symmetry_yaw.symmetry:mirror",
            "use_data_augmentation": False,
            "use_mirror_loss": True,
            "mirror_loss_coeff": float(os.environ.get("XT_MIRROR_COEF", "0.2")),
        },
    )
    return cfg
