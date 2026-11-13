from mjlab.envs import ManagerBasedRlEnvCfg

from iterations.it1_leg_unlock.env_cfg import leg_unlock_env_cfg


def symmetry_yaw_env_cfg(play: bool = False) -> ManagerBasedRlEnvCfg:
    cfg = leg_unlock_env_cfg(play=play)
    cfg.rewards["track_ang_vel_z"].params["std_max"] = 0.5
    cfg.rewards["track_ang_vel_z"].weight = 1.5
    if not play:
        cfg.commands["twist"].ranges.ang_vel_z = (-1.5, 1.5)
    return cfg
