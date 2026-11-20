"""Runner hooks for the RMA / IDH / BOTH variants, layered on any PR #14 StrideRunner.

``make_runner(StrideRunner)`` returns a subclass of the stage's own runner
(whatever source snapshot the stage uses), so PR #14's warm start, anchor
teacher, std reset, checkpoint format and provenance files stay as they were.
In the K variant this module is not used at all.

Added:
1. Warm start from any checkpoint: a PR #14 driver (372 inputs, no head) is
   widened with zero columns for z and given fresh mu / phi / head weights, so
   the stage starts with exactly the warm-start driver's actions.
2. Torque capture (IDH): the applied joint torques of every physics substep are
   averaged over the control step and divided by the effort limits. They become
   the head's regression target (written into the rollout storage) and feed the
   dynamics reward r = w * mean_j (tau - tau_pred)^2 * dt, added to the env reward.
3. Per-stage dynamics-reward weight (IDH): w = 0 for the first IDH_CALIB_ITERS
   iterations while the head learns, then fixed so the penalty is IDH_RHO of the
   mean |reward| per step (or XT_IDH_W if set).
4. RMA phase 2 (XT_RMA_PHASE=adapt): PPO is replaced by the paper's adaptation
   step. The actor and mu are frozen, the robot drives with z_hat = phi(history)
   (on-policy, DAgger-style), and phi is regressed onto mu(e).
"""
import json
import os
import shutil
import tempfile
from pathlib import Path

import torch

from . import variant
from .regularizer import AugRegularizer

JOINT_ORDER = [f"{leg}_{j}_joint" for leg in ("FL", "FR", "RL", "RR")
               for j in ("hip", "thigh", "calf", "wheel")]


def widen_checkpoint(checkpoint, model):
    """Return actor weights shaped like ``model``: pad z columns, keep or init new parts."""
    source = checkpoint["actor_state_dict"]
    target = model.state_dict()
    result = {}
    for key, value in target.items():
        if key in source and source[key].shape == value.shape:
            result[key] = source[key]
        elif key == "mlp.0.weight" and key in source and source[key].shape[1] < value.shape[1]:
            padded = torch.zeros_like(value)
            padded[:, :source[key].shape[1]] = source[key]
            result[key] = padded
        elif key.startswith(("env_encoder.", "adapt.", "id_head.")) and key not in source:
            result[key] = value.clone()
        else:
            raise ValueError(f"Warm start does not fit {key}: "
                             f"{tuple(source[key].shape) if key in source else 'missing'} vs {tuple(value.shape)}")
    extra = set(source) - set(target)
    if extra:
        raise ValueError(f"Warm-start checkpoint has parts this variant lacks: {sorted(extra)[:4]}")
    widened = dict(checkpoint)
    widened["actor_state_dict"] = result
    return widened


def make_runner(base):
    class AugRunner(base):
        def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
            self._rmaid_tmp = None
            super().__init__(env, train_cfg, log_dir, device, **kwargs)
            prior = self.alg.symmetry
            self.alg.symmetry = AugRegularizer(self.alg.actor, anchor=prior.anchor, symmetry=prior.symmetry)
            self._idh_w = variant.IDH_W if variant.IDH_W is not None else 0.0
            self._idh_calibrated = variant.IDH_W is not None
            self._idh_sums = torch.zeros(3, dtype=torch.float64)   # |r|, err, count
            self._step_count = 0
            if variant.IDH:
                self._install_torque_hooks()
                if not self._idh_calibrated:
                    self.alg.symmetry.idh_alpha = variant.IDH_WARM_ALPHA
            self._install_update_log()
            if log_dir:
                here = Path(__file__).parent
                shutil.copytree(here, Path(log_dir, "source_snapshot", "stride_rmaid"),
                                ignore=shutil.ignore_patterns("__pycache__", "tests"), dirs_exist_ok=True)
                Path(log_dir, "rmaid_variant.json").write_text(json.dumps(variant.describe(), indent=2) + "\n")

        # ---- 1. warm start -------------------------------------------------
        def warm_start(self, path):
            checkpoint = torch.load(path, map_location="cpu", weights_only=False)
            widened = widen_checkpoint(checkpoint, self.alg.actor)
            handle, temporary = tempfile.mkstemp(suffix=".pt", prefix="rmaid_warm_")
            os.close(handle)
            torch.save(widened, temporary)
            self._rmaid_tmp = temporary
            try:
                super().warm_start(temporary)
            finally:
                os.remove(temporary)
            if variant.IDH and "rmaid" in checkpoint:
                # A later stage keeps the head but recalibrates w for its own rewards.
                pass

        # ---- 2/3. torque capture and dynamics reward -------------------------
        def _install_torque_hooks(self):
            uenv = self.env.unwrapped
            robot = uenv.scene["robot"]
            if list(robot.joint_names) != JOINT_ORDER:
                raise ValueError(f"Unexpected joint order {list(robot.joint_names)}")
            effort = torch.tensor([variant.EFFORT[name.split("_")[1]] for name in JOINT_ORDER],
                                  device=uenv.device)
            accumulator = torch.zeros(uenv.num_envs, 16, device=uenv.device)
            count = [0]
            sim_step = uenv.sim.step

            def step_and_record(*args, **kwargs):
                result = sim_step(*args, **kwargs)
                accumulator.add_(robot.data.qfrc_actuator)
                count[0] += 1
                return result

            uenv.sim.step = step_and_record
            env_step = self.env.step
            dt = float(uenv.step_dt)

            def step(actions):
                accumulator.zero_()
                count[0] = 0
                obs, rewards, dones, extras = env_step(actions)
                tau = (accumulator / max(count[0], 1) / effort).to(rewards.device)
                self._tau_target = tau
                prediction = self.alg.actor.last_tau_pred
                if prediction is not None:
                    error = (tau - prediction.to(tau.device)).square().mean(dim=-1)
                    warm_steps = (variant.IDH_CALIB_ITERS // 2) * int(self.cfg["num_steps_per_env"])
                    if self._step_count >= warm_steps:   # calibrate on the second half of the warm-up
                        self._idh_sums += torch.tensor([float(rewards.abs().mean()), float(error.mean()), 1.0],
                                                       dtype=torch.float64)
                    self._last_err = float(error.mean())
                    if self._idh_w != 0.0:
                        rewards = rewards + self._idh_w * error * dt
                self._step_count += 1
                return obs, rewards, dones, extras

            self.env.step = step
            process = self.alg.process_env_step

            def process_env_step(obs, rewards, dones, extras):
                result = process(obs, rewards, dones, extras)
                slot = self.alg.storage.observations["id_target"]
                slot[self.alg.storage.step - 1] = self._tau_target.to(slot.device)
                return result

            self.alg.process_env_step = process_env_step

        def _maybe_calibrate(self):
            if not variant.IDH or self._idh_calibrated:
                return
            iterations_done = self._step_count // max(int(self.cfg["num_steps_per_env"]), 1)
            if iterations_done < variant.IDH_CALIB_ITERS or self._idh_sums[2] == 0:
                return
            mean_reward = float(self._idh_sums[0] / self._idh_sums[2])
            mean_error = float(self._idh_sums[1] / self._idh_sums[2])
            dt = float(self.env.unwrapped.step_dt)
            self._idh_w = -variant.IDH_RHO * mean_reward / max(mean_error * dt, 1e-8)
            self._idh_calibrated = True
            self.alg.symmetry.idh_alpha = variant.IDH_ALPHA
            print(f"[rmaid] dynamics reward weight fixed at w = {self._idh_w:.4g} "
                  f"(mean |reward| {mean_reward:.4g}, mean torque error {mean_error:.4g})", flush=True)

        def _install_update_log(self):
            update = self.alg.update

            def logged_update():
                losses = update()
                for key, value in getattr(self.alg.symmetry, "stats", {}).items():
                    losses[f"rmaid_{key}"] = value
                if variant.IDH:
                    losses["rmaid_idh_w"] = self._idh_w
                    losses["rmaid_idh_err"] = getattr(self, "_last_err", 0.0)
                self._maybe_calibrate()
                return losses

            self.alg.update = logged_update

        # ---- checkpoints -----------------------------------------------------
        def save(self, path, infos=None):
            super().save(path, infos)
            checkpoint = torch.load(path, map_location="cpu", weights_only=False)
            checkpoint["rmaid"] = dict(variant.describe(), idh_w=self._idh_w,
                                       idh_calibrated=self._idh_calibrated)
            temporary = str(Path(path).with_suffix(".rmaid_pending"))
            torch.save(checkpoint, temporary)
            os.replace(temporary, path)

        # ---- 4. RMA phase 2 ------------------------------------------------------
        def learn(self, num_learning_iterations, init_at_random_ep_len=False):
            if not (variant.RMA and variant.PHASE == "adapt"):
                return super().learn(num_learning_iterations, init_at_random_ep_len)
            return self._learn_adaptation(num_learning_iterations)

        def _learn_adaptation(self, iterations):
            actor = self.alg.actor
            actor.use_adapt = True
            for parameter in actor.parameters():
                parameter.requires_grad_(False)
            for parameter in actor.adapt.parameters():
                parameter.requires_grad_(True)
            optimizer = torch.optim.Adam(actor.adapt.parameters(), lr=variant.ADAPT_LR)
            steps = int(self.cfg["num_steps_per_env"])
            log_dir = Path(self.logger.log_dir) if getattr(self.logger, "log_dir", None) else None
            if log_dir and not (log_dir / "model_initial.pt").exists():
                self.save(str(log_dir / "model_initial.pt"))
            obs = self.env.get_observations().to(self.device)
            history = []
            for iteration in range(iterations):
                histories, targets = [], []
                with torch.inference_mode():
                    for _ in range(steps):
                        histories.append(obs["rma_hist"].clone())
                        targets.append(actor.env_encoder(obs["rma_env"]).clone())
                        actions = actor(obs)               # deterministic, driven by z_hat = phi(history)
                        obs, _, _, _ = self.env.step(actions.to(self.env.device))
                        obs = obs.to(self.device)
                h = torch.cat(histories).detach()
                z = torch.cat(targets).detach()
                total, batches = 0.0, 0
                for _ in range(variant.ADAPT_EPOCHS):
                    order = torch.randperm(h.shape[0], device=h.device)
                    for chunk in order.chunk(variant.ADAPT_MINIBATCHES):
                        loss = (actor.adapt(h[chunk]) - z[chunk]).square().mean()
                        optimizer.zero_grad()
                        loss.backward()
                        optimizer.step()
                        total += float(loss)
                        batches += 1
                record = dict(iteration=iteration, adapt_mse=total / max(batches, 1),
                              z_rms=float(z.square().mean().sqrt()))
                history.append(record)
                print(f"[rmaid adapt] {json.dumps(record)}", flush=True)
                self.current_learning_iteration = iteration
                if log_dir and (iteration % int(self.cfg["save_interval"]) == 0 or iteration == iterations - 1):
                    self.save(str(log_dir / f"model_{iteration}.pt"))
            if log_dir:
                (log_dir / "adaptation_log.json").write_text(json.dumps(history, indent=1) + "\n")

    AugRunner.__name__ = f"RmaidRunner_{base.__name__}"
    return AugRunner
