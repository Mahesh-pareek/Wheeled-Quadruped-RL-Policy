"""Rigid box payload mass moments, in the robot base frame."""
import torch


def box_payload_pseudo_inertia(mass, position, half_size=(0.10, 0.08, 0.05)):
    """Return additive 4x4 mass moments, including the payload's own inertia.

    This describes a rigid attached box at ``position``, rather than translating
    or scaling the robot trunk. A zero-mass sample contributes exactly zero.
    """
    half = mass.new_tensor(half_size)
    second_moment = position.unsqueeze(-1) * position.unsqueeze(-2)
    second_moment = second_moment + torch.diag(half.square() / 3.0)
    result = mass.new_zeros(*mass.shape, 4, 4)
    result[..., :3, :3] = mass[..., None, None] * second_moment
    result[..., :3, 3] = mass[..., None] * position
    result[..., 3, :3] = mass[..., None] * position
    result[..., 3, 3] = mass
    return result
