"""Learner side of the stability arms: make_runner(Base) returns Base wrapped with the methods whose knobs are set.

Works with the two rsl_rl 5.4 runners these trees use (the gallop / slow-net SprintRunner and Stride's StrideRunner):
both route extra losses through alg.symmetry.compute_loss, which PPO adds to every minibatch loss as
mirror_loss_coeff * compute_loss(...). Every extra loss here is added the same way (divided by that coefficient, so its
own weight is what the knob says), as the it16 anchor and idh.py do.

Methods (knobs.py has every knob):
  CaT  (Chane-Sane et al. 2024)   termination probability delta per step from the rules; positive rewards x (1 - delta);
                                  GAE dones 1 - (1 - done)(1 - delta) where V(s') > 0 (it15_cat's two guards)
  Kim  (Kim et al. 2024)          log-barrier -(1/t) log(d_k - J_k(theta)) on each constraint's step rate, J_k(theta) from
                                  the importance-weighted cost advantage of a Monte-Carlo cost return (no cost critic);
                                  the symmetry constraint is the mean mirror error of the action mean
  LCP  (Chen, Peng et al. 2024)   lambda * mean ||d log pi(a|s) / d s||^2 at the stored actions
  CAPS (Mysore et al. 2021)       temporal ||mu(s_t) - mu(s_t+1)|| (s_t+1 from the same rollout, not across a reset)
                                  and spatial ||mu(s) - mu(s + noise)||, noise sigma x the batch std of each input
  EST  (Ji et al. 2022)           head on the actor's last hidden layer predicts body velocity and height; MSE
  RMA  (Kumar et al. 2021)        head on the same layer predicts the world facts (env_hooks.FACT_NAMES); MSE
  mirror augmentation (Mittal et al. 2024), Stride trainer only: every minibatch also trains on its mirror image
  ACS  (Tao et al. 2026)          new forward-speed commands within +-dv of the current speed

Heads are training-only: they live under the checkpoint key "stab", never in actor_state_dict, so exports are the
same network shape as the shipped nets (as idh.py).
"""
import json
import math
import os
from pathlib import Path

import torch
from torch import nn

from . import knobs as K
from .env_hooks import EST_DIM, FACT_DIM, FACT_NAMES, kim_rules, kim_stored, wheels_in_base
from .idh import trunk
from .surfaces import WHEELS

HIP_CORNER, KNEE_CORNER = 9.94, 4.97      # measured curve corner speeds, rad/s (knee 2:1)


def p_soft(it):
    frac = min(max(it / max(K.CAT_RAMP, 1), 0.0), 1.0)
    return K.CAT_P0 + (K.CAT_P1 - K.CAT_P0) * frac


def cat_rules():
    out = []
    for item in filter(None, K.CAT_RULES.split(",")):
        name, kind, lim = item.split(":")
        out.append((name, kind, float(lim)))
    return out


def soft_dones(dones, delta, values, last_values):
    next_values = torch.cat((values[1:], last_values.unsqueeze(0)), dim=0)
    delta_eff = delta * (next_values > 0).float()
    return 1.0 - (1.0 - dones.float()) * (1.0 - delta_eff)


def barrier(z, t, eps=1e-3):
    """-(1/t) log z for z > eps, continued linearly below eps (infeasible start stays differentiable)."""
    lin = -math.log(eps) / t + (eps - z) / (t * eps)
    return torch.where(z > eps, -torch.log(z.clamp(min=eps)) / t, lin)


def make_runner(base):
    if not K.any_learner():
        return base

    class StabRunner(base):
        def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
            super().__init__(env, train_cfg, log_dir, device, **kwargs)
            self.uenv = self.env.unwrapped
            self.robot = self.uenv.scene["robot"]
            names = list(self.robot.joint_names)
            self._stab_leg = torch.tensor([i for i, n in enumerate(names) if "wheel" not in n], device=self.device)
            self._stab_corner = torch.tensor([KNEE_CORNER if "calf" in names[i] else HIP_CORNER for i in self._stab_leg.tolist()],
                                        device=self.device)
            self._stab_calf = torch.tensor([i for i, n in enumerate(names) if "calf" in n], device=self.device)
            self._stab_stats = {}
            self._stab_h_samples, self._stab_h_nom = [], None
            self._stab_iter_in_run = 0
            self._stab_next_ok = None
            actor = self.alg.actor
            width = list(actor.mlp._modules.values())[-1].in_features
            self.heads = nn.ModuleDict()
            if K.EST:
                self.heads["est"] = nn.Linear(width, EST_DIM)
            if K.RMA:
                self.heads["rma"] = nn.Linear(width, FACT_DIM)
            self.heads.to(self.device)
            if len(self.heads):
                self.alg.optimizer.add_param_group({"params": list(self.heads.parameters())})
            self._stab_pending = {}
            self._stab_cat_buf, self._stab_cost_buf, self._stab_c_max = [], [], {}
            self._stab_cost_adv = None
            self._stab_fact_ref = None
            self._stab_install_step()
            self._stab_install_storage()
            self._stab_install_returns()
            self._stab_install_loss()
            self._stab_install_update_log()
            if K.MIRROR_AUG:
                self._stab_install_mirror_aug()
            if K.ACS:
                self._stab_install_acs()
            if log_dir:
                Path(log_dir, "stability.json").write_text(json.dumps(K.describe(), indent=2, default=str) + "\n")
            print(f"[stab] learner on: CaT={K.CAT} Kim={K.KIM} LCP={K.LCP} CAPS={K.CAPS_T}/{K.CAPS_S} EST={K.EST} "
                  f"RMA={K.RMA} mirror_aug={K.MIRROR_AUG} ACS={K.ACS}", flush=True)

        # ------------------------------------------------------------ signals
        def _stab_height(self):
            w = wheels_in_base(self.uenv)          # base frame: -z of the wheels = body height over the wheel centres
            return -w[..., 2].mean(-1)

        def _stab_tilt(self):
            g = self.robot.data.projected_gravity_b
            roll = torch.atan2(g[:, 1], -g[:, 2]).abs()
            pitch = torch.atan2(-g[:, 0], -g[:, 2]).abs()
            return roll, pitch

        def _stab_self_contact(self):
            hit = torch.zeros(self.uenv.num_envs, device=self.device, dtype=torch.bool)
            for i in range(4):
                d = self.uenv.scene[f"stab_self_{i}"].data
                h = (d.found > 0).any(dim=-1)
                if d.force_history is not None:
                    h = h | (d.force_history.abs().sum(dim=-1) > 0).any(dim=-1).any(dim=-1)
                hit = hit | h.to(self.device)
            return hit

        def _stab_jspeed_ratio(self):
            dq = self.robot.data.joint_vel[:, self._stab_leg].abs()
            return dq / self._stab_corner

        def _stab_facts(self):
            m = self.uenv.sim.model
            if not hasattr(self, "_fact_ids"):
                from mjlab.managers import SceneEntityCfg
                cfg = SceneEntityCfg("robot", geom_names=WHEELS[:1], body_names=("base",))
                cfg.resolve(self.uenv.scene)
                self._stab_fact_ids = (int(self.robot.indexing.geom_ids[cfg.geom_ids][0]),
                                  int(self.robot.indexing.body_ids[cfg.body_ids][0]))
            g, b = self._stab_fact_ids
            n = self.uenv.num_envs

            def per_world(x):
                return x if x.dim() >= 1 and x.shape[0] == n else x.expand(n, *x.shape)

            fr = per_world(m.geom_friction)[:, g]
            sr = per_world(m.geom_solref)[:, g]
            mass = per_world(m.body_mass)[:, b]
            ipos = per_world(m.body_ipos)[:, b]
            raw = torch.stack([fr[:, 0], fr[:, 2], sr[:, 0], mass, ipos[:, 0], ipos[:, 1]], dim=-1).float()
            if self._stab_fact_ref is None:
                self._stab_fact_ref = raw.median(dim=0).values.clone()
            scale = torch.tensor([0.3, 0.01, 0.02, 5.0, 0.04, 0.04], device=raw.device)
            return ((raw - self._stab_fact_ref) / scale).to(self.device)

        # ------------------------------------------------------------ env step / storage
        def _stab_install_step(self):
            act = self.alg.act

            def act_and_targets(obs):
                if K.EST:
                    v = self.robot.data.root_link_lin_vel_b
                    self._stab_pending["stab_est"] = torch.cat([v, self._stab_height()[:, None]], dim=-1).to(self.device)
                if K.RMA:
                    self._stab_pending["stab_facts"] = self._stab_facts()
                return act(obs)

            self.alg.act = act_and_targets
            env_step = self.env.step

            def step(actions):
                obs, rew, dones, extras = env_step(actions)
                need_h = K.CAT or K.KIM
                if need_h:
                    # 0.25 s moving average of the body height over the wheel centres: a gallop's leg extension swings
                    # several cm every stride (local check: a raw 4 cm floor fired on 33-42 % of steps), so the posture
                    # rules look at sustained crouching, not the stride
                    raw = self._stab_height()
                    a = float(self.uenv.step_dt) / 0.25
                    ema = getattr(self, "_stab_h_ema", None)
                    if ema is None:
                        ema = raw.clone()
                    done_f = dones.float().to(raw.device)
                    ema = done_f * raw + (1.0 - done_f) * ((1.0 - a) * ema + a * raw)
                    self._stab_h_ema = ema
                    h = ema
                    if self._stab_h_nom is None and self._stab_iter_in_run >= 1:
                        self._stab_h_samples.append(h.median().item())
                        if self._stab_iter_in_run > K.CALIB_ITERS:
                            self._stab_h_nom = float(torch.tensor(self._stab_h_samples).median())
                            print(f"[stab] stance height over the wheel centres fixed at {self._stab_h_nom:.4f} m", flush=True)
                    roll, pitch = self._stab_tilt()
                    contact = self._stab_self_contact()
                if K.CAT:
                    delta = self._stab_cat_delta(h, roll, pitch, contact)
                    delta = delta * (1.0 - dones.float().to(delta.device))
                    self._stab_cat_buf.append(delta)
                    rew = torch.where(rew > 0, rew * (1.0 - delta.to(rew.device)), rew)
                if K.KIM:
                    self._stab_pending["stab_cost"] = self._stab_kim_costs(h, roll, pitch, contact)
                return obs, rew, dones, extras

            self.env.step = step

        def _stab_cat_delta(self, h, roll, pitch, contact):
            p = p_soft(self.current_learning_iteration)
            delta = torch.zeros(self.uenv.num_envs, device=self.device)
            s = self._stab_stats
            for name, kind, lim in cat_rules():
                if name == "self":
                    c = contact.float()
                elif name == "low":
                    c = torch.zeros_like(h) if self._stab_h_nom is None else (self._stab_h_nom - lim) - h
                elif name == "roll":
                    c = roll - lim
                elif name == "pitch":
                    c = pitch - lim
                elif name == "jspeed":
                    c = (self._stab_jspeed_ratio() - lim).amax(dim=-1)
                elif name == "calfstop":
                    q = self.robot.data.joint_pos[:, self._stab_calf]
                    qmax = self.robot.data.joint_pos_limits[:, self._stab_calf, 1]
                    c = (q - qmax).amax(dim=-1)
                else:
                    raise KeyError(f"[stab] unknown CaT rule {name}")
                c = c.to(self.device).clamp(min=0.0)
                if kind == "h":
                    d = (c > 0).float()
                else:
                    bm = c.max()
                    self._stab_c_max[name] = K.CAT_TAU * self._stab_c_max.get(name, bm) + (1.0 - K.CAT_TAU) * bm
                    d = p * (c / self._stab_c_max[name].clamp(min=1e-6)).clamp(0.0, 1.0)
                delta = torch.maximum(delta, d)
                s[f"cat_{name}"] = s.get(f"cat_{name}", 0.0) + float((c > 0).float().mean())
            s["cat_delta"] = s.get("cat_delta", 0.0) + float(delta.mean())
            s["_n"] = s.get("_n", 0) + 1
            return delta

        def _stab_kim_costs(self, h, roll, pitch, contact):
            out = []
            d = self.robot.data
            for name, _ in kim_stored():
                if name == "posture":
                    low = torch.zeros_like(h, dtype=torch.bool) if self._stab_h_nom is None else h < self._stab_h_nom - 0.05
                    c = ((roll > 0.175) | (pitch > 0.26) | low).float()
                elif name == "self":
                    c = contact.float()
                elif name == "jrange":
                    q = d.joint_pos[:, self._stab_leg]
                    lim = d.joint_pos_limits[:, self._stab_leg]
                    c = ((q > lim[..., 1] - 0.05) | (q < lim[..., 0] + 0.05)).any(dim=-1).float()
                elif name == "ortho":
                    v, w = d.root_link_lin_vel_b, d.root_link_ang_vel_b
                    c = v[:, 2].abs() + w[:, 0].abs() + w[:, 1].abs()
                else:
                    raise KeyError(f"[stab] unknown Kim rule {name}")
                out.append(c.to(self.device))
            return torch.stack(out, dim=-1)

        def _stab_install_storage(self):
            process = self.alg.process_env_step

            def process_env_step(obs, rew, dones, extras):
                out = process(obs, rew, dones, extras)
                st = self.alg.storage
                for group, val in self._stab_pending.items():
                    slot = st.observations[group]
                    slot[st.step - 1] = val.to(slot.device)
                return out

            self.alg.process_env_step = process_env_step
            if K.CAPS_T or K.KIM:
                self._stab_install_generator()

        def _stab_install_generator(self):
            """rsl_rl 5.4's mini_batch_generator, unchanged, plus batch.stab_idx (flat index t * N + n) so the losses can
            look up the next state of the same env (CAPS) and per-sample cost advantages (Kim)."""
            from rsl_rl.storage.rollout_storage import RolloutStorage
            st = self.alg.storage

            def mini_batch_generator(num_mini_batches, num_epochs=8):
                batch_size = st.num_envs * st.num_transitions_per_env
                mini_batch_size = batch_size // num_mini_batches
                indices = torch.randperm(num_mini_batches * mini_batch_size, requires_grad=False, device=st.device)
                observations = st.observations.flatten(0, 1)
                actions = st.actions.flatten(0, 1)
                values = st.values.flatten(0, 1)
                returns = st.returns.flatten(0, 1)
                old_actions_log_prob = st.actions_log_prob.flatten(0, 1)
                advantages = st.advantages.flatten(0, 1)
                old_distribution_params = tuple(p.flatten(0, 1) for p in st.distribution_params)
                not_done = (1.0 - st.dones.float()).flatten(0, 1).squeeze(-1)
                n_env = st.num_envs
                self._stab_flat_obs, self._stab_flat_not_done, self._stab_flat_n = observations, not_done, batch_size
                for _ in range(num_epochs):
                    for i in range(num_mini_batches):
                        batch_idx = indices[i * mini_batch_size:(i + 1) * mini_batch_size]
                        b = RolloutStorage.Batch(
                            observations=observations[batch_idx], actions=actions[batch_idx], values=values[batch_idx],
                            advantages=advantages[batch_idx], returns=returns[batch_idx],
                            old_actions_log_prob=old_actions_log_prob[batch_idx],
                            old_distribution_params=tuple(p[batch_idx] for p in old_distribution_params))
                        b.stab_idx = batch_idx
                        b.stab_nenv = n_env
                        yield b

            st.mini_batch_generator = mini_batch_generator

        # ------------------------------------------------------------ returns (CaT dones, Kim cost advantages)
        def _stab_install_returns(self):
            alg = self.alg
            inner = alg.compute_returns

            def compute_returns(obs):
                st = alg.storage
                if K.KIM:
                    self._stab_kim_returns(st)
                if not K.CAT:
                    return inner(obs)
                if len(self._stab_cat_buf) != st.num_transitions_per_env:
                    raise RuntimeError(f"[stab] CaT buffer {len(self._stab_cat_buf)} != {st.num_transitions_per_env}")
                delta = torch.stack(self._stab_cat_buf).unsqueeze(-1).to(st.dones.device)
                self._stab_cat_buf.clear()
                last_values = alg.critic(obs).detach()
                byte = st.dones
                st.dones = soft_dones(byte, delta, st.values, last_values)
                try:
                    inner(obs)
                finally:
                    st.dones = byte

            alg.compute_returns = compute_returns

        def _stab_kim_returns(self, st):
            c = st.observations["stab_cost"]                       # (T, N, k)
            done = st.dones.float()                                # (T, N, 1)
            gamma = float(self.alg.gamma)
            G = torch.zeros_like(c)
            run = torch.zeros_like(c[0])
            for t in reversed(range(c.shape[0])):
                run = c[t] + gamma * run * (1.0 - done[t])
                G[t] = run
            G = G * (1.0 - gamma)                                  # rate units, comparable with the per-step limit
            self._stab_kim_J = c.flatten(0, 1).mean(dim=0)              # current per-step rate of each constraint
            if not hasattr(self, "_stab_kim_lim"):
                self._stab_kim_lim = {}
            for k, (name, lim) in enumerate(kim_stored()):
                if name not in self._stab_kim_lim:
                    v = float(lim[1:]) * float(self._stab_kim_J[k]) if lim.startswith("a") else float(lim)
                    self._stab_kim_lim[name] = v
                    print(f"[stab] Kim limit {name} = {v:.4g}", flush=True)
            adv = G.flatten(0, 1)
            self._stab_cost_adv = adv - adv.mean(dim=0, keepdim=True)

        # ------------------------------------------------------------ losses
        def _stab_install_loss(self):
            sym = self.alg.symmetry
            if sym is None or not sym.use_mirror_loss:
                raise RuntimeError("[stab] the extra losses ride on the mirror-loss call; this trainer has none")
            coeff = float(sym.mirror_loss_coeff)
            inner = sym.compute_loss

            def compute_loss(actor, batch, original_batch_size):
                loss = inner(actor, batch, original_batch_size)
                n = original_batch_size
                obs = batch.observations[:n]
                extra = torch.zeros((), device=self.device)
                st = self._stab_stats
                if len(self.heads):
                    hid = trunk(actor, obs)
                    if K.EST:
                        l = (self.heads["est"](hid) - obs["stab_est"]).square().sum(-1).mean()
                        extra = extra + K.EST * l
                        st["est_mse"] = float(l.detach())
                    if K.RMA:
                        l = (self.heads["rma"](hid) - obs["stab_facts"]).square().sum(-1).mean()
                        extra = extra + K.RMA * l
                        st["rma_mse"] = float(l.detach())
                need_lat = K.LCP or K.CAPS_T or K.CAPS_S or K.KIM
                if need_lat:
                    lat = actor.get_latent(obs).detach()
                    mu_fn = lambda x: actor.distribution.deterministic_output(actor.mlp(x))  # noqa: E731
                if K.LCP:
                    x = lat.clone().requires_grad_(True)
                    mu = mu_fn(x)
                    std = actor.output_std[:n].detach()
                    a = batch.actions[:n].detach()
                    logp = -0.5 * ((a - mu) / std).square().sum(-1)
                    g, = torch.autograd.grad(logp.sum(), x, create_graph=True)
                    l = g.square().sum(-1).mean()
                    lam = K.LCP
                    if K.LCP_AUTO:
                        if getattr(self, "_stab_lcp_lam", None) is None:
                            self._stab_lcp_lam = K.LCP_AUTO / max(float(l.detach()), 1e-8)
                            print(f"[stab] LCP lambda fixed at {self._stab_lcp_lam:.4g} "
                                  f"(first gradient term {float(l.detach()):.4g}, start penalty {K.LCP_AUTO})", flush=True)
                        lam = self._stab_lcp_lam
                    extra = extra + lam * l
                    st["lcp_grad2"] = float(l.detach())
                    st["lcp_lambda"] = lam
                if K.CAPS_T or K.CAPS_S:
                    mu0 = mu_fn(lat)
                if K.CAPS_T:
                    idx = batch.stab_idx
                    nxt = idx + batch.stab_nenv
                    ok = (nxt < self._stab_flat_n) & (self._stab_flat_not_done[idx] > 0.5)
                    nxt = torch.where(ok, nxt, idx)
                    lat1 = actor.get_latent(self._stab_flat_obs[nxt]).detach()
                    l = ((mu_fn(lat1) - mu0).norm(dim=-1) * ok.float()).sum() / ok.float().sum().clamp(min=1.0)
                    extra = extra + K.CAPS_T * l
                    st["caps_t"] = float(l.detach())
                if K.CAPS_S:
                    noise = torch.randn_like(lat) * lat.std(dim=0, keepdim=True) * K.CAPS_SIGMA
                    l = (mu_fn(lat + noise) - mu0).norm(dim=-1).mean()
                    extra = extra + K.CAPS_S * l
                    st["caps_s"] = float(l.detach())
                if K.KIM and self._stab_cost_adv is not None:
                    extra = extra + K.KIM_W * self._stab_kim_loss(actor, batch, obs, n, mu_fn, lat)
                return loss + extra / coeff

            sym.compute_loss = compute_loss

        def _stab_kim_loss(self, actor, batch, obs, n, mu_fn, lat):
            st = self._stab_stats
            logp = actor.get_output_log_prob(batch.actions)[:n]
            ratio = torch.exp(logp - batch.old_actions_log_prob[:n].squeeze(-1)).clamp(0.0, 3.0)
            adv = self._stab_cost_adv[batch.stab_idx]
            total = torch.zeros((), device=self.device)
            for k, (name, _) in enumerate(kim_stored()):
                d = self._stab_kim_lim[name]
                J = self._stab_kim_J[k] + ((ratio - 1.0) * adv[:, k]).mean()
                total = total + barrier(d - J, K.KIM_T)
                st[f"kim_{name}"] = float(self._stab_kim_J[k])
            lim = dict(kim_rules()).get("sym")
            if lim is not None:
                asym = self._stab_mirror_error(actor, obs, mu_fn, lat)
                if asym is not None:
                    if "sym" not in self._stab_kim_lim:
                        v = float(lim[1:]) * float(asym.detach()) if lim.startswith("a") else float(lim)
                        self._stab_kim_lim["sym"] = v
                        print(f"[stab] Kim limit sym = {v:.4g}", flush=True)
                    total = total + barrier(self._stab_kim_lim["sym"] - asym, K.KIM_T)
                    st["kim_sym"] = float(asym.detach())
            return total

        def _stab_mirror_error(self, actor, obs, mu_fn, lat):
            sym = self.alg.symmetry
            if hasattr(sym, "op"):       # Stride's PriorRegularizer: index/sign reflection maps on the raw actor input
                x = obs["actor"]
                m = actor.mlp(x[:, sym.op] * sym.os)[:, sym.ap] * sym.ass
                return (actor.mlp(x) - m).square().mean()
            f = getattr(sym, "data_augmentation_func", None)
            if f is None:
                return None
            o2, _ = f(env=sym.env, obs=obs, actions=None)
            n = obs.batch_size[0]
            mean = actor(o2)
            _, mirrored = f(env=sym.env, obs=None, actions=mean[:n])
            return (mean[n:] - mirrored[n:]).square().mean()

        # ------------------------------------------------------------ mirror augmentation (Stride trainer)
        def _stab_install_mirror_aug(self):
            sym = self.alg.symmetry
            if not hasattr(sym, "op"):
                print("[stab] STAB_MIRROR_AUG is for the Stride trainer; this one uses XT10_SYM_AUG=1", flush=True)
                return

            def augment_batch(batch, original_batch_size):
                o = batch.observations
                m = o.clone()
                m["actor"] = o["actor"][:, sym.op] * sym.os
                # the critic group keeps the original state: by symmetry V(mirror s) = V(s), and the repeated returns
                # below are the original's, so the value targets stay right without a critic reflection map
                batch.observations = torch.cat([o, m], dim=0)
                batch.actions = torch.cat([batch.actions, batch.actions[:, sym.ap] * sym.ass], dim=0)
                batch.old_actions_log_prob = batch.old_actions_log_prob.repeat(2, 1)
                batch.values = batch.values.repeat(2, 1)
                batch.advantages = batch.advantages.repeat(2, 1)
                batch.returns = batch.returns.repeat(2, 1)

            sym.augment_batch = augment_batch
            print("[stab] mirror data augmentation on (Stride reflection maps)", flush=True)

        # ------------------------------------------------------------ adaptive command scheduling
        def _stab_install_acs(self):
            cm = self.uenv.command_manager
            term = None
            for name in ("twist", "base_velocity"):
                try:
                    term = cm.get_term(name)
                    break
                except Exception:  # noqa: BLE001
                    continue
            if term is None or not hasattr(term, "vel_command_b"):
                print("[stab] ACS: no velocity command term found; left off", flush=True)
                return
            inner = term._resample_command

            def resample(env_ids):
                inner(env_ids)
                if env_ids is None or len(env_ids) == 0:
                    return
                pick = torch.rand(len(env_ids), device=term.vel_command_b.device) < K.ACS_FRAC
                ids = env_ids[pick] if torch.is_tensor(env_ids) else torch.as_tensor(env_ids)[pick]
                if len(ids) == 0:
                    return
                v = self.robot.data.root_link_lin_vel_b[ids, 0].to(term.vel_command_b.device)
                c = term.vel_command_b[ids, 0]
                term.vel_command_b[ids, 0] = torch.minimum(torch.maximum(c, v - K.ACS), v + K.ACS)

            term._resample_command = resample
            print(f"[stab] ACS on: new forward commands within +-{K.ACS} m/s of the current speed "
                  f"on {K.ACS_FRAC:.2f} of resamples", flush=True)

        # ------------------------------------------------------------ logging, checkpoints
        def _stab_install_update_log(self):
            update = self.alg.update

            def logged_update():
                frozen = self._stab_iter_in_run < K.CRITIC_WARMUP
                if frozen:
                    params = list(self.alg.actor.parameters())
                    for q in params:
                        q.requires_grad_(False)
                try:
                    out = update()
                finally:
                    if frozen:
                        for q in params:
                            q.requires_grad_(True)
                if frozen:
                    self._stab_stats["critic_warmup"] = 1.0
                self._stab_iter_in_run += 1
                it = self.current_learning_iteration
                s = self._stab_stats
                n = s.pop("_n", 0)
                row = {k: (v / n if k.startswith("cat_") and n else v) for k, v in s.items()}
                if K.CAT:
                    row["cat_p"] = p_soft(it)
                print(f"[stab] it={it} " + " ".join(f"{k}={v:.4g}" for k, v in sorted(row.items())), flush=True)
                writer = getattr(self.logger, "writer", None)
                if writer is not None:
                    for k, v in row.items():
                        writer.add_scalar(f"Stab/{k}", v, it)
                self._stab_stats = {}
                return out

            self.alg.update = logged_update

        def save(self, path, infos=None):
            super().save(path, infos)
            ckpt = torch.load(path, map_location="cpu", weights_only=False)
            ckpt["stab"] = {"heads": {k: v.detach().cpu() for k, v in self.heads.state_dict().items()},
                            "h_nom": self._stab_h_nom, "kim_lim": getattr(self, "_stab_kim_lim", None), "fact_ref": None if self._stab_fact_ref is None else self._stab_fact_ref.cpu(),
                            "knobs": {k: str(v) for k, v in K.describe().items()}}
            tmp = str(Path(path).with_suffix(".stab_pending"))
            torch.save(ckpt, tmp)
            os.replace(tmp, path)

        def load(self, path, load_cfg=None, strict=True, map_location=None):
            infos = super().load(path, load_cfg, strict, map_location)
            state = torch.load(path, map_location="cpu", weights_only=False).get("stab")
            heads = getattr(self, "heads", None)
            if state and heads is not None and (load_cfg is None or load_cfg.get("iteration", True)):
                own = heads.state_dict()
                own.update({k: v for k, v in state["heads"].items() if k in own and own[k].shape == v.shape})
                heads.load_state_dict(own)
                self._stab_h_nom = state.get("h_nom")
                if state.get("kim_lim"):
                    self._stab_kim_lim = dict(state["kim_lim"])
                print(f"[stab] resumed heads, stance height {self._stab_h_nom}", flush=True)
            return infos

    StabRunner.__name__ = f"Stab{base.__name__}"
    return StabRunner
