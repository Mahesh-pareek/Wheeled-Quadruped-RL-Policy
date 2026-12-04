import os

from iterations.it3_symmetry_yaw import symmetry as it3_symmetry
from iterations.it9_straight.rl import GuardedRunner, straight_runner_cfg

__all__ = ["GuardedRunner", "heading_runner_cfg"]

# The heading features are yaw quantities: both flip sign under the
# left/right mirror. it3's map is looked up by term name.
it3_symmetry.FRAME_MAPS.setdefault("heading_feat", ([0, 1], [-1.0, -1.0]))


def heading_runner_cfg(experiment_name="mjlab/dhav1w/it10_heading"):
    cfg = straight_runner_cfg(experiment_name)
    cfg.algorithm.entropy_coef = float(os.environ.get("XT_ENTROPY", "0.01"))
    std_max = os.environ.get("XT_STD_MAX")
    if std_max is not None:
        dist = cfg.actor.distribution_cfg
        dist["std_range"] = (1.0e-6, float(std_max))
    lr = os.environ.get("XT_LR")
    if lr is not None:   # fixed learning rate (no adaptive-KL schedule): small, steady steps for close fine-tunes
        cfg.algorithm.learning_rate = float(lr)
        cfg.algorithm.schedule = "fixed"
    if os.environ.get("XT10_SYM_AUG", "0") == "1":
        cfg.algorithm.symmetry_cfg["use_data_augmentation"] = True
    return cfg
