import torch

from xterra_loco.deploy.mjlab_writer import dump_deploy_descriptor
from xterra_loco.mjlab.tasks.velocity.config.dhav1w.rl_cfg import (
    Dhav1wVelocityRunner,
    dhav1w_phase1_ppo_runner_cfg,
)


class GuardedRunner(Dhav1wVelocityRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self._install_nan_guard()

    def _install_nan_guard(self):
        inner_step = self.env.step
        self._nan_guard_hits = 0

        def guarded_step(actions):
            obs, rew, dones, extras = inner_step(actions)
            bad = []
            for group in obs.keys():
                if not torch.isfinite(obs[group]).all():
                    bad.append(group)
                    obs[group] = torch.nan_to_num(obs[group], nan=0.0, posinf=100.0, neginf=-100.0)
            if not torch.isfinite(rew).all():
                bad.append("reward")
                rew = torch.nan_to_num(rew, nan=0.0, posinf=0.0, neginf=0.0)
            if bad:
                self._nan_guard_hits += 1
                if self._nan_guard_hits <= 5 or self._nan_guard_hits % 100 == 0:
                    print(f"[nan_guard] iter {self.current_learning_iteration} hit #{self._nan_guard_hits}: {bad}", flush=True)
            return obs, rew, dones, extras

        self.env.step = guarded_step

    def save(self, path, infos=None):
        super().save(path, infos)
        log_dir = getattr(self.logger, "log_dir", None)
        if log_dir is None:
            return
        try:
            dump_deploy_descriptor(
                self.env.unwrapped,
                log_dir,
                num_one_step_obs=self._num_one_step_obs(),
                raw_action_clip=self.cfg.get("clip_actions"),
            )
        except Exception as e:
            print(f"[WARN] deploy.yaml not refreshed: {e}")


def leg_unlock_runner_cfg(experiment_name="mjlab/dhav1w/it1_leg_unlock"):
    cfg = dhav1w_phase1_ppo_runner_cfg()
    cfg.experiment_name = experiment_name
    cfg.max_iterations = 5_000
    cfg.save_interval = 200
    cfg.critic.obs_normalization = True
    cfg.algorithm.num_mini_batches = 4
    cfg.algorithm.entropy_coef = 0.005
    return cfg
