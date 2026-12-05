"""Hand-over training (round 5.1, 4 Dec): a frozen neighbour net drives first, then hands the robot to the net in training.

Why: in r41 the tree switches nets on the commanded speed with a 0.2 s action cross-fade (brakes and the recovery net
switch at once). The nets never saw a hand-over in training: the incoming net gets a robot in another net's gait, at a
speed outside its band, with another net's actions in its 5-frame action history.

What this does, per episode with probability XTHO_P:
  1. lead-in (XTHO_LEAD s, or the spec's own range): a frozen r41 neighbour net drives at a command in its own band;
  2. switch: the command moves to the learner's band (a step, or a ramp of 1.5-6 m/s^2 like the tree's band limiter);
     the applied action cross-fades from the neighbour to the learner over a random fade (0 = instant, as the tree's
     brake and recovery switches);
  3. the learner drives for the rest of the episode.
The applied (blended) action is what the simulator executes, so the obs action history, the action-rate terms and the
dynamics all see exactly what the deployed tree would produce. PPO stores the learner's own sampled action; the
neighbour's share is part of the environment.

The neighbours are the r41 TorchScript exports (XTHO_NETS). Their 12 heading-filter inputs are recomputed here in batch
(same filter law as each export; tau 4 s for the gallop-tree / slow nets, 20 s for the Stride nets).

Installed by sitecustomize.py at the repo root when XTHO_NET is set (it patches mjlab's RslRlVecEnvWrapper.step).
Knobs: XTHO_NET (gallop|gallop_lo|robust|sprint), XTHO_NETS (folder), XTHO_P (0.4), XTHO_LEAD (1.0:3.5),
XTHO_FADE (0.1:0.6), XTHO_INSTANT (0.15), XTHO_STEP (0.5: share of up-switches that step the command).
"""
import math
import os

import torch

E = os.environ.get
NET = E("XTHO_NET", "")
NETS = E("XTHO_NETS", "handover_nets")   # folder of the neighbour exports, relative to the working directory
P = float(E("XTHO_P", "0.4"))
LEAD = tuple(float(x) for x in E("XTHO_LEAD", "1.0:3.5").split(":"))
FADE = tuple(float(x) for x in E("XTHO_FADE", "0.1:0.6").split(":"))
INSTANT = float(E("XTHO_INSTANT", "0.15"))
STEP = float(E("XTHO_STEP", "0.5"))

# (neighbour, weight, lead command range, after command range, brake?, lead seconds or None)
# brake: the tree's brake path (instant switch in half of them, else 0.05-0.3 s; command falls at 1.5-6 m/s^2)
SPECS = {
    "gallop": [
        ("slow_calm", 0.25, (2.0, 3.0), (3.2, 4.25), False, None),       # slow -> gallop at 3.05
        ("gallop_lo", 0.15, (4.8, 5.5), (5.75, 7.0), False, None),       # gallop_lo -> gallop at 5.75
        ("gallop_lo", 0.10, (4.8, 5.5), (3.2, 4.25), True, None),        # gallop_lo -> gallop at 4.25 (down)
        ("stride_sprint", 0.25, (7.5, 8.5), (3.0, 6.5), True, None),     # brake from the sprint: gallop at once
        ("stride_robust", 0.15, (7.0, 7.5), (5.75, 6.5), True, None),    # Stride -> gallop band below 6.0
        ("stride_recovery", 0.10, (2.5, 3.0), (4.0, 6.5), False, (0.5, 1.5)),   # recovery hand-back (its command is capped at 3)
    ],
    "gallop_lo": [
        ("gallop", 0.5, (3.3, 4.25), (4.75, 5.5), False, None),          # up through 4.75
        ("gallop", 0.5, (5.75, 6.5), (4.75, 5.5), True, None),           # down through 5.5
    ],
    "robust": [
        ("gallop", 0.5, (5.5, 7.0), (7.0, 8.0), False, None),            # nominal (gallop) -> robust from 7.0
        ("stride_sprint", 0.3, (7.5, 8.5), (7.0, 7.5), True, None),      # sprint -> robust below 7.5
        ("stride_recovery", 0.2, (2.5, 3.0), (7.0, 8.0), False, (0.5, 1.5)),
    ],
    "sprint": [
        ("stride_robust", 0.4, (7.0, 7.5), (7.5, 8.5), False, None),     # robust -> sprint from 7.5
        ("gallop", 0.4, (6.0, 7.0), (7.5, 8.5), False, None),            # nominal -> sprint (quick ramps)
        ("stride_recovery", 0.2, (2.5, 3.0), (7.5, 8.5), False, (0.5, 1.5)),
    ],
}
# heading filter of each export: (tau_i, clip_i, euler yaw-rate blend, blend only when running straight)
# (checked against the r41 exports, batch 1, 150 steps: action difference 0 for all six)
FILTER = {"gallop": (4.0, 1.5, 1.0, 0.0), "gallop_lo": (4.0, 1.5, 1.0, 0.0), "slow_calm": (4.0, 1e9, 0.0, 0.0),
          "stride_robust": (20.0, 1e9, 1.0, 1.0), "stride_sprint": (20.0, 1e9, 1.0, 1.0),
          "stride_recovery": (20.0, 1e9, 1.0, 1.0)}
TAU_E, GATE_V0, GATE_V1, ANG_SCALE, CMD_X, CMD_Z, HIST = 0.5, 0.3, 0.8, 0.25, 15, 17, 6


def _load(name, device):
    m = torch.jit.load(os.path.join(NETS, f"{name}.pt"), map_location=device).eval()
    if name == "stride_recovery":
        return m.core, None, None                      # no output clamp on the recovery export
    inner = m.m.core if name.startswith("stride_") else m.m.mlp
    return inner, m.lo.to(device), m.hi.to(device)


class Handover:
    def __init__(self, wrapper):
        self.w_env = wrapper
        env = wrapper.unwrapped
        self.env, self.n, self.dev = env, wrapper.num_envs, wrapper.device
        self.dt = float(env.step_dt)
        specs = SPECS[NET]
        self.names = sorted({s[0] for s in specs})
        self.nets = {k: _load(k, self.dev) for k in self.names}
        self.spec_nb = torch.tensor([self.names.index(s[0]) for s in specs], device=self.dev)
        self.spec_w = torch.tensor([s[1] for s in specs], device=self.dev)
        self.spec_lead = torch.tensor([s[2] for s in specs], device=self.dev)
        self.spec_after = torch.tensor([s[3] for s in specs], device=self.dev)
        self.spec_brake = torch.tensor([s[4] for s in specs], device=self.dev)
        self.spec_secs = torch.tensor([s[5] or LEAD for s in specs], device=self.dev)
        self.flt = torch.tensor([FILTER[k] for k in self.names], device=self.dev)   # per neighbour: tau_i, clip, blend
        self.term = next(t for t in env.command_manager._terms.values() if hasattr(t, "vel_command_b"))
        z = lambda dt=torch.float32: torch.zeros(self.n, device=self.dev, dtype=dt)
        self.mode, self.nb, self.cnt, self.fsteps = z(torch.long), z(torch.long), z(torch.long), z(torch.long)
        self.w, self.cl, self.ca, self.rate, self.cur = z(), z(), z(), z(), z()
        self.ramp, self.since = z(torch.bool), z(torch.long) - 1
        self.integ, self.filt, self.fh, self.fstart = z(), z(), torch.zeros(self.n, 12, device=self.dev), z(torch.bool)
        self.obs = self._policy(wrapper.get_observations())
        assert self.obs.shape[1] == 372, f"[handover] policy obs {tuple(self.obs.shape)}, expected 372"
        self.n_switch = self.n_fall = self.n_fall_ref = self.n_ref = 0.0
        self.steps = 0
        self._sample(torch.arange(self.n, device=self.dev))
        print(f"[handover] {NET}: neighbours {self.names}, p {P}, lead {LEAD} s, fade {FADE} s (instant {INSTANT}), "
              f"dt {self.dt}, envs {self.n}", flush=True)

    @staticmethod
    def _policy(obs):
        keys = list(obs.keys()) if hasattr(obs, "keys") else []
        for k in ("actor", "policy"):  # the wheelcap trees name the actor's group "actor"
            if k in keys:
                return obs[k]
        assert not keys, f"[handover] no actor/policy group in obs {keys}"
        return obs

    def _sample(self, ids):
        if ids.numel() == 0:
            return
        k = ids.numel()
        on = torch.rand(k, device=self.dev) < P
        self.mode[ids] = 0; self.ramp[ids] = False; self.since[ids] = -1; self.w[ids] = 0.0
        ids = ids[on]; k = ids.numel()
        if k == 0:
            return
        s = torch.multinomial(self.spec_w, k, replacement=True)
        u = lambda lo_hi: lo_hi[:, 0] + torch.rand(k, device=self.dev) * (lo_hi[:, 1] - lo_hi[:, 0])
        brake = self.spec_brake[s]
        self.nb[ids] = self.spec_nb[s]
        self.cnt[ids] = (u(self.spec_secs[s]) / self.dt).round().long().clamp(min=1)
        self.cl[ids] = u(self.spec_lead[s]); self.ca[ids] = u(self.spec_after[s])
        fade = FADE[0] + torch.rand(k, device=self.dev) * (FADE[1] - FADE[0])
        fade_b = 0.05 + torch.rand(k, device=self.dev) * 0.25
        inst = torch.rand(k, device=self.dev) < torch.where(brake, torch.full_like(fade, 0.5), torch.full_like(fade, INSTANT))
        fade = torch.where(brake, fade_b, fade)
        self.fsteps[ids] = torch.where(inst, torch.zeros_like(fade), fade / self.dt).round().long()
        rate_up = torch.where(torch.rand(k, device=self.dev) < STEP, torch.full_like(fade, math.inf),
                              1.5 + torch.rand(k, device=self.dev) * 2.5)
        rate_dn = 1.5 + torch.rand(k, device=self.dev) * 4.5
        self.rate[ids] = torch.where(brake, rate_dn, rate_up)
        self.mode[ids] = 1; self.fstart[ids] = False; self.integ[ids] = 0.0; self.filt[ids] = 0.0

    def _features(self, ids, obs):
        """The neighbour's heading-filter inputs (export law), for envs ids. obs: their 360-value observations."""
        tau_i, clip, blend, straight = self.flt[self.nb[ids]].unbind(1)
        w = obs[:, 33:36] / ANG_SCALE
        g = obs[:, 51:54]
        rate = -(w[:, 1] * g[:, 1] + w[:, 2] * g[:, 2]) / (g[:, 1] ** 2 + g[:, 2] ** 2).clamp(min=0.25)
        blend = blend * torch.where(straight > 0, 1.0 - (obs[:, CMD_Z].abs() / 0.3).clamp(0.0, 1.0), torch.ones_like(blend))
        wz = w[:, 2] + (rate - w[:, 2]) * blend
        v = obs[:, CMD_X:CMD_X + 2].norm(dim=1)
        gate = ((v - GATE_V0) / (GATE_V1 - GATE_V0)).clamp(0.0, 1.0)
        err = gate * (wz - obs[:, CMD_Z])
        i = torch.maximum(torch.minimum(self.integ[ids] * (1.0 - self.dt / tau_i) + err * self.dt, clip), -clip)
        e = self.filt[ids] + (err - self.filt[ids]) * (self.dt / TAU_E)
        self.integ[ids], self.filt[ids] = i, e
        f = torch.stack([2.0 * i, 2.0 * e], 1)
        fresh = ~self.fstart[ids]
        fh = torch.where(fresh[:, None], f.repeat(1, HIST), torch.cat([self.fh[ids, 2:], f], 1))
        self.fh[ids] = fh; self.fstart[ids] = True
        return fh

    def _set_command(self, ids, vx):
        if ids.numel() == 0:
            return
        c = self.term.vel_command_b
        c[ids, 0] = vx; c[ids, 1] = 0.0; c[ids, 2] = 0.0
        if hasattr(self.term, "vel_command_w"):
            self.term.vel_command_w[ids] = c[ids]
        if hasattr(self.term, "time_left"):   # no resample while the hand-over owns the command
            self.term.time_left[ids] = torch.clamp(self.term.time_left[ids], min=1.0)

    @torch.no_grad()
    def before(self, actions):
        self.steps += 1
        lead = (self.mode == 1).nonzero().flatten()
        fading = (self.mode == 2).nonzero().flatten()
        # commands: lead-in at the neighbour's band, then the ramp to the learner's band
        self._set_command(lead, self.cl[lead])
        r = self.ramp.nonzero().flatten()
        if r.numel():
            step = torch.where(torch.isinf(self.rate[r]), torch.full_like(self.cur[r], 1e9), self.rate[r] * self.dt)
            d = self.ca[r] - self.cur[r]
            self.cur[r] = self.cur[r] + d.sign() * torch.minimum(d.abs(), step)
            self._set_command(r, self.cur[r])
            self.ramp[r] = (self.ca[r] - self.cur[r]).abs() > 1e-4
        act = torch.cat([lead, fading])
        out = actions
        if act.numel():
            obs = self.obs[act, :360]
            fh = self._features(act, obs)
            x = torch.cat([obs, fh], 1)
            a_n = torch.zeros_like(actions[act])
            nb = self.nb[act]
            for j, name in enumerate(self.names):
                sel = (nb == j).nonzero().flatten()
                if sel.numel():
                    inner, lo, hi = self.nets[name]
                    y = inner(x[sel])
                    if lo is not None:
                        y = torch.maximum(torch.minimum(y, hi), lo)
                    a_n[sel] = y.to(a_n.dtype)
            # weights: 0 in the lead-in; in the fade, the step towards 1 (fsteps 0 = instant)
            fsel = self.mode[act] == 2
            inc = 1.0 / self.fsteps[act].clamp(min=1).float()
            self.w[act] = torch.where(fsel, torch.where(self.fsteps[act] == 0, torch.ones_like(inc),
                                                        (self.w[act] + inc).clamp(max=1.0)), torch.zeros_like(inc))
            w = self.w[act][:, None]
            out = actions.clone()
            out[act] = (1.0 - w) * a_n + w * actions[act]
        # state advance
        self.cnt[lead] -= 1
        sw = lead[self.cnt[lead] <= 0]
        if sw.numel():
            self.mode[sw] = 2; self.w[sw] = 0.0; self.cur[sw] = self.cl[sw]; self.ramp[sw] = True; self.since[sw] = 0
            self.n_switch += float(sw.numel())
        done_f = fading[self.w[fading] >= 1.0]
        self.mode[done_f] = 0
        on = self.since >= 0
        self.since[on] += 1
        self.since[self.since > int(round(2.0 / self.dt))] = -1
        return out

    @torch.no_grad()
    def after(self, out):
        obs, rew, dones, extras = out
        self.obs = self._policy(obs)
        d = dones.bool()
        to = extras.get("time_outs")
        fell = d & ~to.bool() if to is not None else d
        self.n_fall += float((fell & (self.since >= 0)).sum())
        # reference: terminations of envs with no hand-over, per 2 s of driving, to compare against
        idle = (self.mode == 0) & (self.since < 0)
        self.n_fall_ref += float((fell & idle).sum()); self.n_ref += float(idle.sum()) * self.dt / 2.0
        ids = d.nonzero().flatten()
        self._sample(ids)
        log = {"Handover/active_frac": float((self.mode > 0).float().mean()),
               "Handover/fall_2s_after_switch": self.n_fall / max(self.n_switch, 1.0),
               "Handover/fall_per_2s_no_handover": self.n_fall_ref / max(self.n_ref, 1.0)}
        if isinstance(extras.get("log"), dict) and extras["log"]:   # only beside the env's own episode log (rsl_rl
            extras["log"].update(log)                                # reads the keys of its first collected dict)
        if self.steps % 2400 == 0:
            print(f"[handover] step {self.steps}: switches {self.n_switch:.0f}, terminations within 2 s of a switch "
                  f"{self.n_fall:.0f} ({log['Handover/fall_2s_after_switch']:.4f}), reference per 2 s "
                  f"{log['Handover/fall_per_2s_no_handover']:.4f}", flush=True)


def install():
    if not NET:
        return
    if NET not in SPECS:
        raise ValueError(f"[handover] unknown XTHO_NET {NET}")
    from mjlab.rl import vecenv_wrapper as vw
    cls = vw.RslRlVecEnvWrapper
    if getattr(cls, "_ho_installed", False):
        return
    orig = cls.step

    def step(self, actions):
        ho = self.__dict__.get("_ho")
        if ho is None:
            ho = self._ho = Handover(self)
        out = orig(self, ho.before(actions))
        ho.after(out)
        return out

    cls.step = step
    cls._ho_installed = True
    print(f"[handover] installed for {NET} (nets {NETS})", flush=True)
