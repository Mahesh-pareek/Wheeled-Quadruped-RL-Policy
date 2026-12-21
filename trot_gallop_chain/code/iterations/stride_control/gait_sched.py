"""Speed-scheduled gait: trot -> bound -> gallop (5 Dec), after Zhang et al., "A Novel Multi-Gait Strategy for Stable and
Efficient Quadruped Robot Locomotion" (arXiv 2410.09336), Sec. III-B.

The paper moves between gaits by changing the legs' phase offsets linearly (trot <-> bound, Eq. 3) and then the duty factor
(bound <-> run, Eq. 5: beta 0.5 -> 0.3, a flight phase). Our nets have no phase clock in their inputs, so the schedule is
rewarded from touchdown events instead (no clock needed, the 372-input trot net warm-starts unchanged):

  lateral phase  p_lat  = phase of a leg's touchdown relative to its left/right mate  (FL<->FR, RL<->RR)
  diagonal phase p_diag = phase relative to its diagonal mate                          (FL<->RR, FR<->RL)
  phase = (time since the mate's last touchdown) / (mean stride period of the two legs), folded to [0, 0.5]

  gait     p_lat   p_diag   duty
  trot     0.5     0        ~0.5   (diagonal pairs together)
  bound    0       0.5      ~0.5   (front pair together, rear pair together, half a stride apart)
  gallop   p_gal   0.5      <0.5   (bound with a small left/right lag and a flight phase)

The targets follow the forward command along GAIT_BANDS = b0:b1:b2:b3 (m/s):
  v <= b0 trot; b0..b1 trot -> bound (linear, as Eq. 3); b1..b2 bound; b2..b3 bound -> gallop (lateral lag 0 -> p_gal,
  flight reward 0 -> 1, as Eq. 5); v >= b3 gallop.
A speed drop while bounding is expected (the user's spec); the gallop band should recover it.
"""
import torch

_LAT = [1, 0, 3, 2]     # FL FR RL RR -> lateral mate
_DIAG = [3, 2, 1, 0]    # FL<->RR, FR<->RL


def _ramp(v, a, b):
    return ((v - a) / max(b - a, 1e-6)).clamp(0.0, 1.0)


def _targets(v, bands, p_gal):
    b0, b1, b2, b3 = bands
    to_bound = _ramp(v, b0, b1)                  # 0 trot .. 1 bound
    to_gallop = _ramp(v, b2, b3)                 # 0 bound .. 1 gallop
    p_lat = 0.5 * (1.0 - to_bound) + p_gal * to_gallop
    p_diag = 0.5 * to_bound
    return p_lat, p_diag, to_gallop


def _state(env, n):
    st = getattr(env, "_gs_state", None)
    if st is None or st[0].shape[0] != n:
        td = torch.full((n, 4), -1.0, device=env.device)     # last touchdown time per leg (-1: none yet)
        per = torch.zeros((n, 4), device=env.device)         # last stride period per leg
        st = (td, per, torch.full((n,), -1.0, device=env.device), torch.zeros((n,), device=env.device))
        env._gs_state = st
    return st


def _update(env, sensor_name):
    """Touchdown bookkeeping, done once per env step (both reward terms share it)."""
    n = env.num_envs
    td, per, last_t, lat_last = _state(env, n)
    t = env.episode_length_buf.float() * env.step_dt
    assert hasattr(env, "common_step_counter"), "gait_sched needs env.common_step_counter (one update per step)"
    step_key = int(env.common_step_counter)
    if getattr(env, "_gs_step", None) == step_key:
        return env._gs_cache
    reset = t < last_t                                       # new episode
    td[reset] = -1.0; per[reset] = 0.0; lat_last[reset] = 0.0
    first = env.scene[sensor_name].compute_first_contact(env.step_dt) > 0          # [N, 4]
    tt = t[:, None].expand_as(td)
    per.copy_(torch.where(first & (td >= 0), tt - td, per))
    td.copy_(torch.where(first, tt, td))
    last_t.copy_(t)
    T = per.clamp(min=0.0)

    def phase(mate):
        d = tt - td[:, mate]
        Tm = 0.5 * (T + T[:, mate])
        ok = first & (td[:, mate] >= 0) & (Tm > 0.08) & (Tm < 1.2) & (T > 0) & (d < 1.1 * Tm)   # mate stepped within a stride
                                                                                            # (a rolling mate's stale touchdown pays nothing)
        p = torch.remainder(d / Tm.clamp(min=1e-3), 1.0)
        return torch.minimum(p, 1.0 - p), ok

    found = env.scene[sensor_name].data.found > 0
    lat = phase(_LAT)
    k = lat[1].float().sum(dim=1)                            # legs with a valid lateral phase this step
    lat_last.copy_(torch.where(k > 0, (lat[0] * lat[1]).sum(dim=1) / k.clamp(min=1.0), lat_last))
    cache = (first, lat, phase(_DIAG), found, lat_last)
    env._gs_step, env._gs_cache = step_key, cache
    return cache


def gait_phase(env, command_name: str, sensor_name: str = "wheels_ground_contact",
               bands=(3.0, 3.5, 4.5, 5.0), p_gal: float = 0.1, std: float = 0.1, vmin: float = 2.5, std_gal: float = 0.1):
    """Per touchdown: exp(-((p_lat - p_lat*)/std)^2) + exp(-((p_diag - p_diag*)/std)^2), summed over legs; 0 below vmin."""
    first, (pl, okl), (pd, okd), _, _ = _update(env, sensor_name)
    v = env.command_manager.get_command(command_name)[:, 0]
    tl, tdg, tg = _targets(v, bands, p_gal)
    # 5 Dec stage 2: lateral tolerance narrows to std_gal over the gallop band (a pure bound, p_lat 0, no longer pays)
    sl = (std * (1.0 - tg) + std_gal * tg)[:, None]
    r = torch.exp(-((pl - tl[:, None]) / sl).square()) * okl + torch.exp(-((pd - tdg[:, None]) / std).square()) * okd
    return r.sum(dim=1) * (v > vmin)


def gait_flight(env, command_name: str, sensor_name: str = "wheels_ground_contact",
                bands=(3.0, 3.5, 4.5, 5.0), p_gal: float = 0.1, gate: bool = False):
    """Flight phase (no wheel on the ground), weighted 0 -> 1 over the bound -> gallop band (duty factor 0.5 -> 0.3).
    gate (stage 2): flight pays only in proportion to the last measured left/right lag (p_lat / p_gal, capped at 1),
    so flight in a pure bound earns nothing."""
    _, _, _, found, lat_last = _update(env, sensor_name)
    v = env.command_manager.get_command(command_name)[:, 0]
    _, _, w = _targets(v, bands, p_gal)
    if gate:
        w = w * (lat_last / max(p_gal, 1e-3)).clamp(0.0, 1.0)
    return (~found.any(dim=1)).float() * w


def apply(rw, RewardTermCfg):
    """STRIDE_GAIT_W > 0 turns the schedule on. Knobs: STRIDE_GAIT_BANDS b0:b1:b2:b3, STRIDE_GAIT_PGAL, STRIDE_GAIT_STD,
    STRIDE_GAIT_VMIN, STRIDE_GAIT_FLIGHT (flight weight), STRIDE_GAIT_TRACK_BOUND (forward tracking weight multiplier inside
    the bound band is not supported by the reward manager, so the speed drop is left to the policy)."""
    import os
    w = float(os.environ.get("STRIDE_GAIT_W", "0"))
    if not w:
        return
    bands = tuple(float(x) for x in os.environ.get("STRIDE_GAIT_BANDS", "3.0:3.5:4.5:5.0").split(":"))
    assert len(bands) == 4 and list(bands) == sorted(bands), bands
    p_gal = float(os.environ.get("STRIDE_GAIT_PGAL", "0.1"))
    rw["gait_phase"] = RewardTermCfg(func=gait_phase, weight=w, params={
        "command_name": "twist", "bands": bands, "p_gal": p_gal,
        "std": float(os.environ.get("STRIDE_GAIT_STD", "0.1")), "vmin": float(os.environ.get("STRIDE_GAIT_VMIN", "2.5")),
        "std_gal": float(os.environ.get("STRIDE_GAIT_STD_GAL", os.environ.get("STRIDE_GAIT_STD", "0.1")))})
    wf = float(os.environ.get("STRIDE_GAIT_FLIGHT", "0"))
    if wf:
        rw["gait_flight"] = RewardTermCfg(func=gait_flight, weight=wf, params={
            "command_name": "twist", "bands": bands, "p_gal": p_gal,
            "gate": os.environ.get("STRIDE_GAIT_FLIGHT_GATE", "0") == "1"})
    print(f"[stride] gait schedule trot->bound->gallop: w {w}, flight {wf}, bands {bands}, p_gal {p_gal}, "
          f"std_gal {os.environ.get('STRIDE_GAIT_STD_GAL', '-')}, flight gate {os.environ.get('STRIDE_GAIT_FLIGHT_GATE', '0')}", flush=True)
