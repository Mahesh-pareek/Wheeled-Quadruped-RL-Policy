"""Left-right mirror maps, generalised from PR #14's ``policy.reflection_maps``.

PR #14 averages every driver with its mirror image at export (weight 0.5) and
trains with a mirror loss. The new inputs need maps too:

* the per-frame policy observation (60 values) and its T-frame history,
* the env facts e (payload COM y flips sign, per-wheel values swap sides),
* the 16 joint torques (same permutation and signs as the actions).
"""
import torch

# Per-frame policy observation, in PR #14's term order (term-major history).
FRAME_TERMS = (3, 3, 3, 16, 16, 16, 3)
JOINT_INDEX = [4 * leg + joint for leg in (1, 0, 3, 2) for joint in range(4)]
JOINT_SIGN = [-1.0, 1.0, 1.0, 1.0] * 4
_TERM_MAPS = [
    ([0, 1, 2], [1.0, -1.0, -1.0]),     # command vx, vy, wz
    ([0, 1, 2], [-1.0, 1.0, -1.0]),     # gyro
    ([0, 1, 2], [1.0, -1.0, 1.0]),      # projected gravity
    (JOINT_INDEX, JOINT_SIGN),          # joint position
    (JOINT_INDEX, JOINT_SIGN),          # joint velocity
    (JOINT_INDEX, JOINT_SIGN),          # last action
    ([0, 1, 2], [1.0, 1.0, -1.0]),      # pose command height, pitch, roll
]
_HEADING = ([0, 1], [-1.0, -1.0])


def history_maps(frames: int, heading: bool = False):
    """Permutation and signs for a term-major, oldest-first history of ``frames``.

    ``history_maps(6, heading=True)`` equals PR #14's ``reflection_maps(True)[:2]``.
    """
    terms = list(_TERM_MAPS) + ([_HEADING] if heading else [])
    permutation, signs, offset = [], [], 0
    for indices, sign in terms:
        width = len(indices)
        for frame in range(frames):
            permutation.extend(offset + frame * width + index for index in indices)
            signs.extend(sign)
        offset += frames * width
    return torch.tensor(permutation), torch.tensor(signs)


def frame_maps():
    """Permutation and signs for one 60-value frame (frames-major layout)."""
    return history_maps(1, heading=False)


def action_maps():
    return torch.tensor(JOINT_INDEX), torch.tensor(JOINT_SIGN)


# Env facts layout (facts.py): [dmass, com_x, com_y, com_z, mu x4, rolling x4,
# softness x4, terrain x4]; per-wheel order FL, FR, RL, RR.
_WHEEL_SWAP = [1, 0, 3, 2]


def facts_maps(e_dim: int = 20):
    if e_dim != 20:
        raise ValueError("facts_maps expects the 20-value env-fact layout of facts.py")
    permutation = [0, 1, 2, 3]
    signs = [1.0, 1.0, -1.0, 1.0]
    for block in range(4):
        permutation.extend(4 + 4 * block + w for w in _WHEEL_SWAP)
        signs.extend([1.0] * 4)
    return torch.tensor(permutation), torch.tensor(signs)
