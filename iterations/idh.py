"""Intrinsic Dynamics Head (Arora & Ratha 2026) for the gallop chain. Off unless XT_IDH=1. Entry: iterations/idh_run.py.

Port of the IDH variant written for Stride (iterations/stride_rmaid/) to the gallop chain's own trainer
(it17_fastcap task, SprintRunner). Same method, same constants by default, except the
penalty share rho (see below).

What it adds, during training only:

1. An extra output layer on the actor's last hidden layer (128 -> 16), zero-initialised,
   that predicts the torque each joint's motor applied during the control step.
       target = mean over the physics substeps of qfrc_actuator / effort limit
       (hip/thigh 40, calf 80, wheel 14 N m), so every joint weighs the same.
2. Auxiliary loss:   L += alpha * sum_j (tau_pred_j - tau_j)^2
   Its gradient reaches the shared trunk, so the gallop's features must carry its own dynamics.
3. Dynamics reward:  r += w * mean_j (tau_j - tau_pred_j)^2 * dt,   w < 0.
   Unpredictable torque (foot slams, slips, saturation, jerky switching) costs reward.
   w is 0 for the first CALIB_ITERS iterations while the head learns, then fixed so the
   penalty is RHO of the mean |reward| per step (XT_IDH_W fixes w directly instead).

The head is NOT part of the policy. Checkpoints keep the gallop's exact format: the head's
weights and w are stored under the extra key "idh", never in actor_state_dict, so
make_submission.py, the anchor, pad/seed tools and every eval read them unchanged, and an
export is the same network shape as the shipped gallop.

Knobs:
    XT_IDH=1               turn it on (anything else: this module does nothing)
    XT_IDH_ALPHA  3e-3     auxiliary-loss weight after calibration (the Stride variant's value)
    XT_IDH_WARM_ALPHA 0.1  auxiliary-loss weight during calibration, so w is set against a
                           head that already predicts torque
    XT_IDH_RHO    0.02     penalty share of mean |reward|. the Stride variant used 0.05; a gallop
                           has flight phases and normal impacts, so it starts lower
    XT_IDH_CALIB_ITERS 10  iterations with w = 0
    XT_IDH_W               fixed w (skips calibration)
    XT_IDH_TD_MASK 0       1: no penalty on a control step in which any wheel touches down
                           (penalise slips and saturation, not the gallop's normal landings).
                           The auxiliary loss still trains on those steps.
"""
import json
import os
from pathlib import Path

import torch
from torch import nn

E = os.environ.get
ENABLED = E("XT_IDH", "0") == "1"
ALPHA = float(E("XT_IDH_ALPHA", "3e-3"))
WARM_ALPHA = float(E("XT_IDH_WARM_ALPHA", "0.1"))
RHO = float(E("XT_IDH_RHO", "0.02"))
CALIB_ITERS = int(E("XT_IDH_CALIB_ITERS", "10"))
FIXED_W = None if E("XT_IDH_W", "") == "" else float(E("XT_IDH_W"))
TD_MASK = E("XT_IDH_TD_MASK", "0") == "1"

TARGET_GROUP = "id_target"
CONTACT_SENSOR = "wheels_ground_contact"
JOINT_ORDER = [f"{leg}_{j}_joint" for leg in ("FL", "FR", "RL", "RR") for j in ("hip", "thigh", "calf", "wheel")]
EFFORT = {"hip": 40.0, "thigh": 40.0, "calf": 80.0, "wheel": 14.0}


def describe() -> dict:
    return dict(enabled=ENABLED, alpha=ALPHA, warm_alpha=WARM_ALPHA, rho=RHO, calib_iters=CALIB_ITERS,
                fixed_w=FIXED_W, td_mask=TD_MASK)


# ---------------------------------------------------------------- env side
def id_target_placeholder(env):
    """(num_envs, 16) zeros. The runner writes each transition's measured torques into this
    slot of the rollout storage after the env step, so PPO's minibatches carry them."""
    return torch.zeros(env.num_envs, 16, device=env.device)


def augment_env(cfg):
    """Add the id_target observation group. The actor and critic groups are untouched
    (agent.yaml maps actor -> [actor], critic -> [critic]), so the policy's inputs are unchanged."""
    if not ENABLED:
        return cfg
    from mjlab.managers.observation_manager import ObservationGroupCfg, ObservationTermCfg
    cfg.observations[TARGET_GROUP] = ObservationGroupCfg(
        terms={"tau": ObservationTermCfg(func=id_target_placeholder)},
        concatenate_terms=True, enable_corruption=False)
    return cfg


# ---------------------------------------------------------------- model side
def trunk(actor, obs):
    """The actor's last hidden layer (128). rsl-rl's MLP reuses one activation module, so
    walk _modules rather than children()."""
    x = actor.get_latent(obs)
    layers = list(actor.mlp._modules.values())
    for layer in layers[:-1]:
        x = layer(x)
    return x


def make_head(actor) -> nn.Linear:
    width = list(actor.mlp._modules.values())[-1].in_features
    head = nn.Linear(width, 16)
    nn.init.zeros_(head.weight)   # predict zero torque at first: a random head only adds noise
    nn.init.zeros_(head.bias)
    return head


# ---------------------------------------------------------------- runner side
def make_runner(base):
    if not ENABLED:
        return base

    class IdhRunner(base):
        def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
            # The base __init__ may warm-start (strict load): the head is attached after it,
            # so the donor gallop checkpoint loads exactly as before.
            super().__init__(env, train_cfg, log_dir, device, **kwargs)
            actor = self.alg.actor
            self.id_head = make_head(actor).to(self.device)
            self.alg.optimizer.add_param_group({"params": list(self.id_head.parameters())})
            self._w = FIXED_W if FIXED_W is not None else 0.0
            self._calibrated = FIXED_W is not None
            self._alpha = ALPHA if self._calibrated else WARM_ALPHA
            self._sums = torch.zeros(3, dtype=torch.float64)   # |reward|, error, count
            self._steps = 0
            self._stats = {}
            self._last_obs = None
            self._install_loss()
            self._install_torque_hooks()
            self._install_update_log()
            if log_dir:
                Path(log_dir, "idh.json").write_text(json.dumps(describe(), indent=2) + "\n")
            print(f"[idh] on: {describe()}", flush=True)

        # 2. auxiliary loss, riding on the mirror-loss call (as the it16 anchor does):
        #    PPO adds mirror_loss_coeff * compute_loss(...) to every minibatch loss.
        def _install_loss(self):
            sym = self.alg.symmetry
            if sym is None or not sym.use_mirror_loss:
                raise RuntimeError("[idh] the auxiliary loss rides on the mirror loss; enable it")
            coeff = float(sym.mirror_loss_coeff)
            inner = sym.compute_loss

            def compute_loss(actor, batch, original_batch_size):
                loss = inner(actor, batch, original_batch_size)
                obs = batch.observations[:original_batch_size]
                tau = obs[TARGET_GROUP]
                pred = self.id_head(trunk(actor, obs))
                dyn = (pred - tau).square().sum(dim=-1).mean()
                self._stats = {"idh_loss": float(dyn.detach()),
                               "tau_abs_leg": float(tau[:, [i for i in range(16) if i % 4 != 3]].abs().mean()),
                               "tau_abs_wheel": float(tau[:, 3::4].abs().mean())}
                return loss + (self._alpha / coeff) * dyn

            sym.compute_loss = compute_loss

        # 1/3. torque capture and dynamics reward
        def _install_torque_hooks(self):
            uenv = self.env.unwrapped
            robot = uenv.scene["robot"]
            if list(robot.joint_names) != JOINT_ORDER:
                raise ValueError(f"[idh] unexpected joint order {list(robot.joint_names)}")
            effort = torch.tensor([EFFORT[n.split("_")[1]] for n in JOINT_ORDER], device=uenv.device)
            acc = torch.zeros(uenv.num_envs, 16, device=uenv.device)
            count = [0]
            sim_step = uenv.sim.step

            def step_and_record(*args, **kwargs):
                out = sim_step(*args, **kwargs)
                acc.add_(robot.data.qfrc_actuator)
                count[0] += 1
                return out

            uenv.sim.step = step_and_record

            act = self.alg.act

            def act_and_remember(obs):
                self._last_obs = obs
                return act(obs)

            self.alg.act = act_and_remember
            env_step = self.env.step
            dt = float(uenv.step_dt)
            sensor = uenv.scene[CONTACT_SENSOR] if TD_MASK else None

            def step(actions):
                acc.zero_()
                count[0] = 0
                obs, rew, dones, extras = env_step(actions)
                tau = (acc / max(count[0], 1) / effort).to(rew.device)
                self._tau = tau
                if self._last_obs is not None:
                    with torch.no_grad():
                        pred = self.id_head(trunk(self.alg.actor, self._last_obs)).to(tau.device)
                    err = (tau - pred).square().mean(dim=-1)
                    if sensor is not None:
                        touchdown = sensor.compute_first_contact(uenv.step_dt).any(dim=-1)
                        err = torch.where(touchdown.to(err.device), torch.zeros_like(err), err)
                    warm = (CALIB_ITERS // 2) * int(self.cfg["num_steps_per_env"])
                    if self._steps >= warm:   # calibrate on the second half of the warm-up
                        self._sums += torch.tensor([float(rew.abs().mean()), float(err.mean()), 1.0],
                                                   dtype=torch.float64)
                    self._last_err = float(err.mean())
                    if self._w != 0.0:
                        rew = rew + self._w * err * dt
                self._steps += 1
                return obs, rew, dones, extras

            self.env.step = step
            process = self.alg.process_env_step

            def process_env_step(obs, rew, dones, extras):
                out = process(obs, rew, dones, extras)
                slot = self.alg.storage.observations[TARGET_GROUP]
                slot[self.alg.storage.step - 1] = self._tau.to(slot.device)
                return out

            self.alg.process_env_step = process_env_step

        def _maybe_calibrate(self):
            if self._calibrated:
                return
            done = self._steps // max(int(self.cfg["num_steps_per_env"]), 1)
            if done < CALIB_ITERS or self._sums[2] == 0:
                return
            mean_r = float(self._sums[0] / self._sums[2])
            mean_e = float(self._sums[1] / self._sums[2])
            dt = float(self.env.unwrapped.step_dt)
            self._w = -RHO * mean_r / max(mean_e * dt, 1e-8)
            self._calibrated = True
            self._alpha = ALPHA
            print(f"[idh] dynamics reward weight fixed at w = {self._w:.4g} "
                  f"(mean |reward| {mean_r:.4g}, mean torque error {mean_e:.4g}, rho {RHO})", flush=True)

        def _install_update_log(self):
            update = self.alg.update

            def logged_update():
                losses = update()
                self._maybe_calibrate()
                # upd = updates in this process (counts from 0 again after a resume);
                # TensorBoard uses the runner's iteration
                upd = self._steps // max(int(self.cfg["num_steps_per_env"]), 1) - 1
                it = self.current_learning_iteration
                line = dict(self._stats, w=self._w, err=getattr(self, "_last_err", 0.0), alpha=self._alpha)
                print(f"[idh] upd={upd} " + " ".join(f"{k}={v:.4g}" for k, v in line.items()), flush=True)
                writer = getattr(self.logger, "writer", None)
                if writer is not None:
                    for k, v in line.items():
                        writer.add_scalar(f"IDH/{k}", v, it)
                return losses

            self.alg.update = logged_update

        # checkpoints: gallop format + "idh"
        def save(self, path, infos=None):
            super().save(path, infos)
            ckpt = torch.load(path, map_location="cpu", weights_only=False)
            ckpt["idh"] = {"head": {k: v.detach().cpu() for k, v in self.id_head.state_dict().items()},
                           "w": self._w, "calibrated": self._calibrated, "config": describe()}
            tmp = str(Path(path).with_suffix(".idh_pending"))
            torch.save(ckpt, tmp)
            os.replace(tmp, path)

        def load(self, path, load_cfg=None, strict=True, map_location=None):
            infos = super().load(path, load_cfg, strict, map_location)
            head = getattr(self, "id_head", None)
            state = torch.load(path, map_location="cpu", weights_only=False).get("idh")
            if head is not None and state and (load_cfg is None or load_cfg.get("iteration", True)):
                # a true resume: keep the head and w; a warm start keeps the fresh head
                head.load_state_dict(state["head"])
                self._w, self._calibrated = float(state["w"]), bool(state["calibrated"])
                self._alpha = ALPHA if self._calibrated else WARM_ALPHA
                print(f"[idh] resumed head and w = {self._w:.4g}", flush=True)
            return infos

    IdhRunner.__name__ = f"Idh{base.__name__}"
    return IdhRunner
