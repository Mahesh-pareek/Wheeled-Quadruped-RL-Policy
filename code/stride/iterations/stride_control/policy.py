import copy

import torch
from torch import nn


def reflection_maps(heading=False):
    joint_index = [4 * leg + joint for leg in (1, 0, 3, 2) for joint in range(4)]
    joint_sign = [-1.0, 1.0, 1.0, 1.0] * 4
    terms = [
        ([0, 1, 2], [1.0, -1.0, -1.0]),
        ([0, 1, 2], [-1.0, 1.0, -1.0]),
        ([0, 1, 2], [1.0, -1.0, 1.0]),
        (joint_index, joint_sign),
        (joint_index, joint_sign),
        (joint_index, joint_sign),
        ([0, 1, 2], [1.0, 1.0, -1.0]),
    ]
    if heading:
        terms.append(([0, 1], [-1.0, -1.0]))
    permutation, signs, offset = [], [], 0
    for indices, sign in terms:
        width = len(indices)
        for frame in range(6):
            permutation.extend(offset + frame * width + index for index in indices)
            signs.extend(sign)
        offset += 6 * width
    return (torch.tensor(permutation), torch.tensor(signs),
            torch.tensor(joint_index), torch.tensor(joint_sign))


def build_mlp(state, activation):
    factories = {"elu": nn.ELU, "relu": nn.ReLU, "tanh": nn.Tanh}
    if activation not in factories:
        raise ValueError(f"Unsupported activation: {activation}")
    indices = sorted(int(key.split(".")[1]) for key in state
                     if key.startswith("mlp.") and key.endswith(".weight"))
    if indices != list(range(0, 2 * len(indices), 2)):
        raise ValueError("Expected consecutive Linear/activation layers")
    layers = []
    for i, index in enumerate(indices):
        weight = state[f"mlp.{index}.weight"]
        layers.append(nn.Linear(weight.shape[1], weight.shape[0]))
        if i < len(indices) - 1:
            layers.append(factories[activation]())
    module = nn.Sequential(*layers)
    module.load_state_dict({key[4:]: value for key, value in state.items()
                           if key.startswith("mlp.")}, strict=True)
    return module.eval()


def restore_heading(speed_checkpoint, donor_checkpoint, strength=1.0):
    result = copy.deepcopy(speed_checkpoint)
    result.pop("optimizer_state_dict", None)
    for group, width, added in (("actor_state_dict", 360, 12),
                                ("critic_state_dict", 414, 2)):
        base = result[group]
        donor = donor_checkpoint[group]
        weight = base["mlp.0.weight"]
        donor_weight = donor["mlp.0.weight"]
        if weight.shape[1] != width or donor_weight.shape != (weight.shape[0], width + added):
            raise ValueError(f"Incompatible {group} input widths")
        for key, tensor in base.items():
            if key != "mlp.0.weight" and (key not in donor or tensor.shape != donor[key].shape):
                raise ValueError(f"Incompatible architecture at {group}.{key}")
        base["mlp.0.weight"] = torch.cat([weight, strength * donor_weight[:, width:]], dim=1)
    result["stride_control_lineage"] = {"operation": "restore_heading_columns", "strength": strength}
    return result


def add_integral_gain(checkpoint, gain):
    weight = checkpoint["actor_state_dict"]["mlp.0.weight"]
    if weight.shape[1] != 372:
        raise ValueError("Integral gain requires a 372-input actor")
    for frame in range(6):
        weight[:, 360 + 2 * frame] += weight[:, 18 + 3 * frame + 2] * (0.125 * gain)


def heading_update(integral: torch.Tensor, filtered: torch.Tensor, error: torch.Tensor,
                   dt: float, tau_i: float, tau_e: float):
    decay = 1.0 - dt / tau_i if tau_i > 0.0 else 1.0
    integral = (decay * integral + dt * error).clamp(-1.5, 1.5)
    filtered = filtered + (dt / tau_e) * (error - filtered)
    return integral, filtered


def euler_yaw_rate(gyro: torch.Tensor, gravity: torch.Tensor):
    # For ZYX attitude: yaw_dot = (wy sin(roll) + wz cos(roll)) / cos(pitch).
    # Projected gravity is R.T @ [0, 0, -1]. The floor avoids the Euler singularity.
    denominator = gravity[:, 1:].square().sum(dim=1).clamp(min=0.25)
    return -(gyro[:, 1:] * gravity[:, 1:]).sum(dim=1) / denominator


class ReflectedActor(nn.Module):
    def __init__(self, core, heading=False, weight=0.5):
        super().__init__()
        if not 0.0 <= weight <= 0.5:
            raise ValueError("Reflection weight must lie in [0, 0.5]")
        self.core = core
        self.weight = float(weight)
        op, os, ap, ass = reflection_maps(heading)
        self.register_buffer("observation_permutation", op)
        self.register_buffer("observation_sign", os)
        self.register_buffer("action_permutation", ap)
        self.register_buffer("action_sign", ass)

    def forward(self, observation):
        action = self.core(observation)
        if self.weight == 0.0:
            return action
        mirrored = observation[:, self.observation_permutation] * self.observation_sign
        reflected_action = self.core(mirrored)[:, self.action_permutation] * self.action_sign
        return (1.0 - self.weight) * action + self.weight * reflected_action


class TurnGainActor(nn.Module):
    def __init__(self, core, base_gain, turn_gain):
        super().__init__()
        self.core = core
        self.extra_gain = float(turn_gain - base_gain)

    def forward(self, observation):
        adjusted = observation.clone()
        for frame in range(6):
            turn_fraction = (observation[:, 3 * frame + 2].abs() / 0.5).clamp(0.0, 1.0)
            adjusted[:, 18 + 3 * frame + 2] += (
                0.125 * self.extra_gain * turn_fraction * observation[:, 360 + 2 * frame])
        return self.core(adjusted)


class HeadingActor(nn.Module):
    def __init__(self, core, tau_i=4.0, tau_e=0.5, gate_start=0.3,
                 reset_when_stopped=False, legacy_reset=False, yaw_rate_blend=0.0):
        super().__init__()
        if tau_i < 0.0 or 0.0 < tau_i < 0.02 or tau_e < 0.02 or not 0 <= gate_start < 0.8:
            raise ValueError("Invalid heading filter parameters")
        self.core = core
        self.tau_i = float(tau_i)
        self.tau_e = float(tau_e)
        self.gate_start = float(gate_start)
        self.reset_when_stopped = bool(reset_when_stopped)
        self.legacy_reset = bool(legacy_reset)
        if not 0.0 <= yaw_rate_blend <= 1.0:
            raise ValueError("Yaw-rate blend must lie in [0, 1]")
        self.yaw_rate_blend = float(yaw_rate_blend)
        self.register_buffer("integral", torch.zeros(1))
        self.register_buffer("filtered", torch.zeros(1))
        self.register_buffer("feature_history", torch.zeros(1, 12))
        self.register_buffer("started", torch.zeros(1, dtype=torch.bool))

    @torch.jit.export
    def reset(self):
        self.integral.zero_()
        self.filtered.zero_()
        self.feature_history.zero_()
        self.started.zero_()

    def forward(self, observation):
        if observation.dim() != 2 or observation.size(0) != 1 or observation.size(1) != 360:
            raise ValueError("HeadingActor requires one 360-input observation per control step")
        backfilled = True
        offset = 0
        for width in [3, 3, 3, 16, 16, 16, 3]:
            block = observation[:, offset:offset + width * 6].reshape(6, width)
            backfilled = backfilled and bool(torch.all(block == block[-1:]))
            offset += width * 6
        if self.legacy_reset:
            gyro = observation[:, 18:36].reshape(6, 3)
            backfilled = bool(torch.all(gyro == gyro[-1:]))
        if backfilled or not bool(self.started.item()):
            self.reset()
        speed = torch.linalg.vector_norm(observation[:, 15:17], dim=1)
        gate = ((speed - self.gate_start) / (0.8 - self.gate_start)).clamp(0.0, 1.0)
        measured = observation[:, 35] / 0.25
        if self.yaw_rate_blend > 0.0:
            yaw_rate = euler_yaw_rate(observation[:, 33:36] / 0.25, observation[:, 51:54])
            straight_fraction = 1.0 - (observation[:, 17].abs() / 0.3).clamp(0.0, 1.0)
            measured = measured + self.yaw_rate_blend * straight_fraction * (yaw_rate - measured)
        error = gate * (measured - observation[:, 17])
        integral, filtered = heading_update(self.integral, self.filtered, error,
                                             0.02, self.tau_i, self.tau_e)
        if self.reset_when_stopped:
            moving = speed > self.gate_start
            integral = torch.where(moving, integral, torch.zeros_like(integral))
            filtered = torch.where(moving, filtered, torch.zeros_like(filtered))
        self.integral.copy_(integral)
        self.filtered.copy_(filtered)
        feature = 2.0 * torch.stack([integral, filtered], dim=-1)
        if bool(self.started.item()):
            self.feature_history.copy_(torch.cat([self.feature_history[:, 2:], feature], dim=1))
        else:
            self.feature_history.copy_(feature.repeat(1, 6))
        self.started.fill_(True)
        return self.core(torch.cat([observation, self.feature_history], dim=1))


class SpeedControlPolicy(nn.Module):
    """Two frozen experts with a smooth command-speed gate and independent state."""

    def __init__(self, fast, control, low_speed=1.5, high_speed=3.0):
        super().__init__()
        if not 0 <= low_speed < high_speed:
            raise ValueError("Expected 0 <= low_speed < high_speed")
        self.fast = fast
        self.control = control
        self.low_speed = float(low_speed)
        self.high_speed = float(high_speed)

    @torch.jit.export
    def reset(self):
        self.fast.reset()
        self.control.reset()

    def forward(self, observation):
        # Always advance both filters, even while an expert has zero weight.
        fast_action = self.fast(observation)
        control_action = self.control(observation)
        speed = torch.linalg.vector_norm(observation[:, 15:17], dim=1, keepdim=True)
        fraction = ((speed - self.low_speed) / (self.high_speed - self.low_speed)).clamp(0.0, 1.0)
        weight = fraction.square() * (3.0 - 2.0 * fraction)
        return weight * fast_action + (1.0 - weight) * control_action


class PoseControlPolicy(nn.Module):
    """Give explicit body-pose requests to a separately validated pose expert."""

    def __init__(self, nominal, pose, height_scale=0.06, pitch_scale=0.08, roll_scale=0.06, crouch_only=False):
        super().__init__()
        if min(height_scale, pitch_scale, roll_scale) <= 0.0:
            raise ValueError("Pose transition scales must be positive")
        self.nominal = nominal
        self.pose = pose
        self.crouch_only = bool(crouch_only)
        self.register_buffer("pose_scales", torch.tensor([height_scale, pitch_scale, roll_scale]))

    @torch.jit.export
    def reset(self):
        self.nominal.reset()
        self.pose.reset()

    def forward(self, observation):
        nominal_action = self.nominal(observation)
        pose_action = self.pose(observation)
        requested_pose = observation[:, 357:360].abs()
        if self.crouch_only:
            requested_pose[:, 0] = (-observation[:, 357]).clamp(min=0.0)
        amount = torch.amax(requested_pose / self.pose_scales, dim=1, keepdim=True).clamp(0.0, 1.0)
        weight = amount.square() * (3.0 - 2.0 * amount)
        return (1.0 - weight) * nominal_action + weight * pose_action
