"""Constraints as Terminations (CaT, Chane-Sane et al. 2024, arXiv:2403.18765)
for the calf hardware limits, on top of it14's env.

it14 priced the calf with reward shoulders and lost 2.4-5.2 s on the top-speed
dash (iterations/it14_hwlimits/README.md). CaT instead turns each constraint
violation into a probability of ending the future return:

    delta = max_i p_i * clip(c_i+ / c_i_max, 0, 1)
    c_i_max <- tau * c_i_max + (1 - tau) * max_batch c_i+
    reward <- reward * (1 - delta);  done <- delta  (paper, Algorithm 1)

so a violation costs a share of the value still to come, normalised by how
large violations currently are, with no per-term weight to tune. p ramps
from XT15_P0 to XT15_P1 over XT15_RAMP iterations, as the paper's soft
constraints ramp 0.05 -> 0.25.

Constraints (calf only; the wheel limits are left to the motor clip, which the
organizers accept: clarifications Q35):
  calf_speed  |dq_calf| - XT15_CALF_VLIM. Default 1.05 x the 9.52 rad/s
              no-load speed. Above no-load the knee is back-driven and
              regenerating, which a DC motor can do (Hound, arXiv:2312.17507,
              models a wider regenerative region), so only the tail is
              constrained, not the limit itself.
  calf_stop   q_calf - q_max: any travel past the -0.86 extension stop.

Two guards for this env, where the reward is not always positive (CaT assumes
it is; otherwise ending the return would pay):
  * the reward is shrunk towards zero only when it is positive;
  * the discount cut applies only where the next state's value is positive.

Constraints are read once per policy step (50 Hz), the same rate as it14's
terms, so a swing that overshoots for one or two physics substeps can be
missed; the soft probability makes this an unbiased-in-expectation sample,
not a gate.
"""

import os

import torch

from iterations.it10_heading.rl import GuardedRunner
from xterra_loco.mjlab.assets.dhav1w.dhav1w_constants import KNEE_NO_LOAD_SPEED

CALF_VLIM = float(os.environ.get("XT15_CALF_VLIM", str(1.05 * KNEE_NO_LOAD_SPEED)))
P0 = float(os.environ.get("XT15_P0", "0.05"))
P1 = float(os.environ.get("XT15_P1", "0.25"))
RAMP = int(os.environ.get("XT15_RAMP", "2000"))
# Per policy step. 0.95 dropped c_max 0.83 -> 0.09 in two iterations on a
# 16-env run; 0.99 keeps a few iterations of memory.
TAU = float(os.environ.get("XT15_TAU", "0.99"))
# XT15_CONSTRAINTS picks what ends the return; wheel_speed is |dq_wheel| - XT15_WHEEL_VLIM.
CONSTRAINTS = tuple(os.environ.get("XT15_CONSTRAINTS", "calf_speed,calf_stop").split(","))
WHEEL_VLIM = float(os.environ.get("XT15_WHEEL_VLIM", "34.0"))
ENABLED = os.environ.get("XT15_ENABLED", "1") == "1"


def p_max(iteration: int) -> float:
    """Linear ramp from P0 at iteration 0 to P1 at RAMP, then held."""
    frac = min(max(iteration / max(RAMP, 1), 0.0), 1.0)
    return P0 + (P1 - P0) * frac


def termination_probability(violations: dict, c_max: dict, p: float, tau: float = TAU):
    """CaT eqs. 6-7. ``violations`` maps name -> (num_envs, k) raw c values.

    Updates ``c_max`` (0-d tensors, kept on device) in place and returns delta
    of shape (num_envs,).
    """
    delta = None
    for name, c in violations.items():
        c_pos = c.clamp(min=0.0)
        batch_max = c_pos.max()
        c_max[name] = tau * c_max.get(name, batch_max) + (1.0 - tau) * batch_max
        scale = c_max[name].clamp(min=1e-6)
        d = (p * (c_pos / scale).clamp(0.0, 1.0)).amax(dim=1)
        delta = d if delta is None else torch.maximum(delta, d)
    return delta


def shrink_reward(rewards: torch.Tensor, delta: torch.Tensor) -> torch.Tensor:
    """reward * (1 - delta), applied only to positive rewards."""
    return torch.where(rewards > 0, rewards * (1.0 - delta), rewards)


def soft_dones(dones: torch.Tensor, delta: torch.Tensor, values: torch.Tensor,
               last_values: torch.Tensor) -> torch.Tensor:
    """Float dones for rsl_rl's GAE: 1 - (1 - done)(1 - delta_eff).

    ``dones``/``delta`` are (T, N, 1); ``values`` are V(s_t), so V(s_{t+1}) is
    values shifted by one with ``last_values`` appended. delta_eff is delta
    where V(s_{t+1}) > 0, else 0, so cutting the return never removes a
    negative future.
    """
    next_values = torch.cat((values[1:], last_values.unsqueeze(0)), dim=0)
    delta_eff = delta * (next_values > 0).float()
    return 1.0 - (1.0 - dones.float()) * (1.0 - delta_eff)


class CatRunner(GuardedRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        robot = self.env.unwrapped.scene["robot"]
        ids, names = robot.find_joints(".*_calf_joint")
        self._calf_ids = torch.as_tensor(ids, device=self.device, dtype=torch.long)
        print(f"[cat] calf joints {names}, vlim {CALF_VLIM:.3f} rad/s, "
              f"p {P0}->{P1} over {RAMP} it, tau {TAU}", flush=True)
        wids, _ = robot.find_joints(".*_wheel_joint")
        self._wheel_ids = torch.as_tensor(wids, device=self.device, dtype=torch.long)
        print(f"[cat] constraints {CONSTRAINTS}, wheel vlim {WHEEL_VLIM} rad/s", flush=True)
        self._cat_c_max = {}
        self._cat_buf = []
        self._cat_stats = self._empty_stats()
        if ENABLED:
            self._install_cat()
        else:
            print("[cat] disabled (XT15_ENABLED=0)", flush=True)

    def _empty_stats(self):
        z = lambda: torch.zeros((), device=self.device)  # noqa: E731
        return {"steps": 0, "delta_sum": z(), "speed_over": z(), "noload_over": z(),
                "stop_over": z(), "peak": z(), "wheel_over": z(), "wheel_peak": z()}

    def _install_cat(self):
        inner_step = self.env.step

        def cat_step(actions):
            obs, rew, dones, extras = inner_step(actions)
            data = self.env.unwrapped.scene["robot"].data
            dq = data.joint_vel[:, self._calf_ids].abs()
            q = data.joint_pos[:, self._calf_ids]
            q_max = data.joint_pos_limits[:, self._calf_ids, 1]
            dw = data.joint_vel[:, self._wheel_ids].abs()
            every = {"calf_speed": dq - CALF_VLIM, "calf_stop": q - q_max, "wheel_speed": dw - WHEEL_VLIM}
            violations = {k: every[k] for k in CONSTRAINTS}
            p = p_max(self.current_learning_iteration)
            delta = termination_probability(violations, self._cat_c_max, p)
            # A reset env's state is its new episode's start, not the step
            # that ended the old one; never terminate it twice.
            delta = delta * (1.0 - dones.float())
            self._cat_buf.append(delta.to(self.device))
            s = self._cat_stats
            s["steps"] += dq.shape[0]
            s["delta_sum"] += delta.sum()
            s["speed_over"] += (dq > CALF_VLIM).any(dim=1).sum()
            s["noload_over"] += (dq > KNEE_NO_LOAD_SPEED).any(dim=1).sum()
            s["stop_over"] += (q > q_max).any(dim=1).sum()
            s["peak"] = torch.maximum(s["peak"], dq.max())
            s["wheel_over"] += (dw > WHEEL_VLIM).any(dim=1).sum()
            s["wheel_peak"] = torch.maximum(s["wheel_peak"], dw.max())
            return obs, shrink_reward(rew, delta.to(rew.device)), dones, extras

        self.env.step = cat_step

        alg = self.alg
        inner_returns = alg.compute_returns

        def cat_compute_returns(obs):
            st = alg.storage
            if len(self._cat_buf) != st.num_transitions_per_env:
                raise RuntimeError(f"CaT buffer has {len(self._cat_buf)} steps, storage "
                                   f"{st.num_transitions_per_env}")
            delta = torch.stack(self._cat_buf).unsqueeze(-1)
            self._cat_buf.clear()
            last_values = alg.critic(obs).detach()
            byte_dones = st.dones
            st.dones = soft_dones(byte_dones, delta, st.values, last_values)
            try:
                inner_returns(obs)
            finally:
                st.dones = byte_dones
            self._log_cat()

        alg.compute_returns = cat_compute_returns

    def _log_cat(self):
        s = self._cat_stats
        n = max(s["steps"], 1)
        it = self.current_learning_iteration
        row = {"p": p_max(it), "delta_mean": float(s["delta_sum"]) / n,
               "calf_over_vlim": float(s["speed_over"]) / n,
               "calf_over_noload": float(s["noload_over"]) / n,
               "calf_past_stop": float(s["stop_over"]) / n, "calf_peak": float(s["peak"]),
               "c_max_speed": float(self._cat_c_max.get("calf_speed", 0.0)),
               "c_max_stop": float(self._cat_c_max.get("calf_stop", 0.0)),
               "wheel_over_vlim": float(s["wheel_over"]) / n, "wheel_peak": float(s["wheel_peak"]),
               "c_max_wheel": float(self._cat_c_max.get("wheel_speed", 0.0))}
        print("[cat] it=%d " % it + " ".join(f"{k}={v:.5g}" for k, v in row.items()), flush=True)
        writer = getattr(self.logger, "writer", None)
        if writer is not None:
            for k, v in row.items():
                writer.add_scalar(f"CaT/{k}", v, it)
        self._cat_stats = self._empty_stats()
