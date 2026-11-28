"""Explicit research objectives and the curriculum shared by both arms."""
from dataclasses import asdict, dataclass
import math
import os


@dataclass(frozen=True)
class MotionSettings:
    # These are research targets, not measured hardware operating limits.
    attitude_band_deg: float = 5.0
    attitude_scale_deg: float = 5.0
    rate_band_rad_s: float = 0.75
    rate_scale_rad_s: float = 1.5
    component_cap: float = 25.0
    reward_weight: float = -2.0
    transition_lanes: tuple[int, ...] = (8, 9, 10, 11)
    loaded_push_lanes: tuple[int, ...] = (12, 13)
    # Hold 3, ramp 3->5.5, hold, ramp 5.5->cap, hold, ramp cap->3, hold.
    transition_knots_s: tuple[float, ...] = (0., 2., 4., 7., 10., 15., 19., 22.)
    transition_low_mps: float = 3.0
    transition_middle_mps: float = 5.5
    push_time_range_s: tuple[float, float] = (4.5, 9.5)
    push_time_exclusion_s: tuple[float, float] = (5.8, 6.2)
    push_start_mps: float = 0.4
    push_end_mps: float = 1.6
    push_ramp_updates: int = 200
    rollout_steps: int = 24

    def __post_init__(self):
        positive = (self.attitude_scale_deg, self.rate_scale_rad_s,
                    self.component_cap, self.push_start_mps, self.push_end_mps)
        nonnegative = (self.attitude_band_deg, self.rate_band_rad_s)
        if not all(math.isfinite(x) and x > 0. for x in positive):
            raise ValueError("Motion scales, cap and push magnitudes must be finite and positive")
        if not all(math.isfinite(x) and x >= 0. for x in nonnegative):
            raise ValueError("Motion deadbands must be finite and nonnegative")
        if not math.isfinite(self.reward_weight) or self.reward_weight >= 0.:
            raise ValueError("Motion cost needs a negative finite reward weight")
        if len(self.transition_knots_s) != 8 or self.transition_knots_s[0] != 0.:
            raise ValueError("Transition needs eight knots starting at zero")
        if any(not math.isfinite(x) for x in self.transition_knots_s) or any(
                a >= b for a, b in zip(self.transition_knots_s, self.transition_knots_s[1:])):
            raise ValueError("Transition knots must be finite and strictly increasing")
        if not 0. <= self.transition_low_mps < self.transition_middle_mps:
            raise ValueError("Invalid transition speeds")
        lo, hi = self.push_time_range_s
        exlo, exhi = self.push_time_exclusion_s
        if not 0. < lo < exlo < exhi < hi < self.transition_knots_s[-1]:
            raise ValueError("Push window must contain a strictly internal held-out exclusion")
        if self.push_end_mps < self.push_start_mps or self.push_ramp_updates <= 0 or self.rollout_steps <= 0:
            raise ValueError("Invalid push curriculum")
        lanes = self.transition_lanes + self.loaded_push_lanes
        if len(set(lanes)) != len(lanes) or any(not 0 <= x < 14 for x in lanes):
            raise ValueError("Motion lanes must be disjoint subsets of straight lanes 0..13")

    def dictionary(self):
        return asdict(self)


def settings_from_environment():
    overrides = {}
    for field in ("attitude_band_deg", "attitude_scale_deg", "rate_band_rad_s",
                  "rate_scale_rad_s", "component_cap", "reward_weight",
                  "push_start_mps", "push_end_mps"):
        key = "MOTION_" + field.upper()
        if key in os.environ:
            overrides[field] = float(os.environ[key])
    if "MOTION_PUSH_RAMP_UPDATES" in os.environ:
        overrides["push_ramp_updates"] = int(os.environ["MOTION_PUSH_RAMP_UPDATES"])
    return MotionSettings(**overrides)


def experiment_arm():
    arm = os.environ.get("MOTION_ARM")
    if arm not in ("control", "corridor"):
        raise ValueError("Explicit MOTION_ARM=control|corridor required")
    return arm


def motor_objective():
    value = os.environ.get("MOTION_MOTOR_OBJECTIVE")
    if value not in ("severity", "frequency"):
        raise ValueError("Choose MOTION_MOTOR_OBJECTIVE=severity|frequency after parent review")
    return value
