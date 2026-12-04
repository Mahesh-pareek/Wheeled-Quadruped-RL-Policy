import dataclasses
import os

from mjlab.rl import RslRlPpoAlgorithmCfg

from iterations.it1_leg_unlock.rl import leg_unlock_runner_cfg


@dataclasses.dataclass
class SymmetricPpoCfg(RslRlPpoAlgorithmCfg):
    symmetry_cfg: dict | None = None


def symmetry_runner_cfg(experiment_name="mjlab/dhav1w/it3_symmetry_yaw"):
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
