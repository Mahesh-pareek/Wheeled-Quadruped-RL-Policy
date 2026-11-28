"""Pure tensor functions, independent of mjlab, for meaningful CPU checks."""
import math
import torch
from .config import MotionSettings


def lane_mask(env_ids, lanes):
    return (env_ids.remainder(20)[:, None] == env_ids.new_tensor(lanes)[None]).any(-1)


def transition_velocity(age_s, cap_mps, settings: MotionSettings):
    """Analytic minimum-jerk ramps; no dt integration or observation-history edits."""
    if not settings.transition_middle_mps < cap_mps:
        raise ValueError("Transition middle speed must be below the training ceiling")
    t = settings.transition_knots_s
    low, middle = settings.transition_low_mps, settings.transition_middle_mps
    values = (low, low, middle, middle, cap_mps, cap_mps, low, low)
    output = torch.full_like(age_s, low)
    for start, stop, before, after in zip(t, t[1:], values, values[1:]):
        u = ((age_s - start) / (stop - start)).clamp(0., 1.)
        smooth = u.pow(3) * (10. - 15. * u + 6. * u.square())
        output = output + (after - before) * smooth
    return output


def sample_push_times(uniform, settings: MotionSettings):
    """Uniform in the allowed continuous window, excluding the 6 s test window."""
    lo, hi = settings.push_time_range_s
    exlo, exhi = settings.push_time_exclusion_s
    value = uniform * ((hi - lo) - (exhi - exlo))
    return lo + value + (value >= exlo - lo).to(value.dtype) * (exhi - exlo)


def push_ceiling(step, settings: MotionSettings):
    fraction = min(1., max(0., float(step) / (settings.push_ramp_updates * settings.rollout_steps)))
    return settings.push_start_mps + fraction * (settings.push_end_mps - settings.push_start_mps)


def body_motion_components(gravity_b, angular_velocity_b, settings: MotionSettings, target_pose=None):
    """Return true roll/pitch and body wx/wy, then four bounded costs.

    The simulator's unit projected gravity is used directly, not the actor's
    delayed/filtered IMU feature. Body wx/wy are not Euler-angle derivatives.
    """
    pitch = gravity_b[..., 0].clamp(-1., 1.).asin()
    roll = torch.atan2(-gravity_b[..., 1], -gravity_b[..., 2])
    motion = torch.stack((roll, pitch, angular_velocity_b[..., 0], angular_velocity_b[..., 1]), -1)
    bands = motion.new_tensor([math.radians(settings.attitude_band_deg)] * 2 + [settings.rate_band_rad_s] * 2)
    scales = motion.new_tensor([math.radians(settings.attitude_scale_deg)] * 2 + [settings.rate_scale_rad_s] * 2)
    error = motion
    if target_pose is not None:
        # Base-pose command order is [height deviation, pitch, roll]. Preserve
        # commanded-attitude semantics even though this experiment pins zero.
        angle_error = motion[..., :2] - target_pose[..., [2, 1]]
        angle_error = torch.atan2(angle_error.sin(), angle_error.cos())
        error = torch.cat((angle_error, motion[..., 2:]), -1)
    excess = (error.abs() - bands).clamp(min=0.) / scales
    costs = excess.square().clamp(max=settings.component_cap)
    return motion, costs, excess > 0., excess.square() >= settings.component_cap
