"""it17 reward wrappers: full stick means "as fast as possible", anything
below it means "track this speed".

The forward command splits into two regimes at FAST_CMD (deploy full stick):

  cmd_x <  FAST_CMD  progress pays up to cmd + PROG_MARGIN, tracking two-sided.
                     it16_c model_1500 ran +13..+28% over every command from
                     1 to 5 m/s, sitting on the old 1.15 * cmd + 0.2 progress cap.
  cmd_x >= FAST_CMD  progress pays up to LEGS_X_CEIL (7.0), the x tracking
                     terms stop penalising v_x > cmd_x, and lin_vel_z /
                     base_height are scaled by BOUNCE_SCALE (the flight phase
                     of the 6+ m/s flying trot is the gait, not an error).

it16_c's logs showed why this matters: its slow 20.4 s model_3000 out-scored
the 17.3 s model_1500 on the training reward, progress term included,
because speed above the command was taxed and the flying trot paid more in
lin_vel_z, base_height and the wheel pre-spin term.
"""

import os

import torch

from xterra_loco.mjlab.tasks.velocity.mdp import go2_parity_rewards as gpr

FAST_CMD = float(os.environ.get("XT17_FAST_CMD", "6.0"))
PROG_MARGIN = float(os.environ.get("XT17_PROG_MARGIN", "0.1"))
BOUNCE_SCALE = float(os.environ.get("XT17_BOUNCE_SCALE", "0.5"))


def fast_mask(env, command_name: str = "twist") -> torch.Tensor:
    return env.command_manager.get_command(command_name)[:, 0] >= FAST_CMD


def two_regime_progress(env, command_name="twist", command_threshold=0.1,
                        max_progress_rate=7.0, rel_cap=None, margin=None):
    """directional_progress capped at cmd + PROG_MARGIN below full stick and at
    max_progress_rate (LEGS_X_CEIL) at full stick. rel_cap/margin are accepted
    and ignored so the term can replace capped_directional_progress in place."""
    rate = gpr.directional_progress(env, command_name=command_name,
                                    command_threshold=command_threshold,
                                    max_progress_rate=max_progress_rate)
    cmd = torch.linalg.vector_norm(env.command_manager.get_command(command_name)[:, :2], dim=1)
    cap = torch.where(fast_mask(env, command_name), torch.full_like(cmd, max_progress_rate),
                      cmd + PROG_MARGIN)
    return torch.minimum(rate, cap)


def one_sided_x(inner, ema: bool = False):
    """Tracking term that pays its maximum (1) at full stick once v_x >= cmd_x.
    With ema=True the 1 s EMA velocity of track_avg_lin_vel_xy is compared
    (inner() refreshes env._xt_avgvel_ema before it is read)."""
    def term(env, command_name="twist", **kw):
        out = inner(env, command_name=command_name, **kw)
        if ema:
            vx = env._xt_avgvel_ema[:, 0]
        else:
            vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0]
        cmd_x = env.command_manager.get_command(command_name)[:, 0]
        return torch.where(fast_mask(env, command_name) & (vx >= cmd_x), torch.ones_like(out), out)
    term.__name__ = f"one_sided_{inner.__name__}"
    term.inner = inner
    return term


def fast_scaled(inner, command_name="twist"):
    """Penalty scaled by BOUNCE_SCALE at full stick."""
    def term(env, **kw):
        out = inner(env, **kw)
        return out * torch.where(fast_mask(env, command_name), BOUNCE_SCALE, 1.0)
    term.__name__ = f"fast_scaled_{inner.__name__}"
    term.inner = inner
    return term


LAUNCH_S = float(os.environ.get("XT18_LAUNCH_S", "1.5"))


def launch_speed(env, command_name="twist", max_rate=7.0):
    """it18: forward base speed (clamped to [0, max_rate]) during the first
    LAUNCH_S seconds of a full-stick episode, 0 otherwise. The dash loses
    ~1.7 s to its start (it17_a m2400 reaches 3.4 m/s after 1 s while all four
    wheels are still down), and gamma 0.99 at 50 Hz only looks ~2 s ahead, so
    the start is paid extra here."""
    vx = env.scene["robot"].data.root_link_lin_vel_b[:, 0].clamp(0.0, max_rate)
    early = env.episode_length_buf.float() * env.step_dt < LAUNCH_S
    return vx * (early & fast_mask(env, command_name)).float()


FREE_SCALE = float(os.environ.get("XT19_FREE_SCALE", "1.0"))


def fast_scaled_by(inner, scale, command_name="twist"):
    """it19: penalty scaled by `scale` at full stick (FREE_SCALE for the terms
    that price a bound/gallop: landing impact, ground force, pitch, bounce)."""
    def term(env, **kw):
        out = inner(env, **kw)
        return out * torch.where(fast_mask(env, command_name), scale, 1.0)
    term.__name__ = f"fast_scaled_by_{inner.__name__}"
    term.inner = inner
    return term


def pair_contact(env, sensor_name="wheels_ground_contact", command_name="twist"):
    """it19: 1 while exactly one front or rear pair is down (both wheels of the
    pair, the other pair airborne), at full stick. The flying trot never has
    two wheels down (it18_d: 0 or 1 always) and a bound lands pair by pair.
    Standing or rolling on all four pays 0, so the slow rolling gait gains
    nothing here."""
    c = env.scene[sensor_name].data.found.bool().reshape(env.num_envs, 4)  # FL FR RL RR
    front, rear = c[:, 0] & c[:, 1], c[:, 2] & c[:, 3]
    one_pair = (front & ~c[:, 2] & ~c[:, 3]) | (rear & ~c[:, 0] & ~c[:, 1])
    return one_pair.float() * fast_mask(env, command_name).float()
