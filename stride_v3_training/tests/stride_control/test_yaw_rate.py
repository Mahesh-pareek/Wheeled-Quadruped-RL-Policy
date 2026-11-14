import numpy as np
import torch

from iterations.stride_control.policy import euler_yaw_rate


def test_gravity_based_yaw_rate_matches_orientation_finite_difference():
    rng = np.random.default_rng(719)
    for _ in range(100):
        yaw, pitch, roll = rng.uniform([-2.5, -0.6, -0.6], [2.5, 0.6, 0.6])
        cy, sy, cp, sp, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
        rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
        ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        rotation = rz @ ry @ rx
        gyro = rng.normal(size=3)
        gravity = rotation.T @ np.array([0, 0, -1])
        dt = 1e-7
        wx, wy, wz = gyro
        skew = np.array([[0, -wz, wy], [wz, 0, -wx], [-wy, wx, 0]])
        next_rotation = rotation @ (np.eye(3) + dt * skew)
        expected = (np.arctan2(next_rotation[1, 0], next_rotation[0, 0]) - yaw) / dt
        actual = euler_yaw_rate(torch.tensor(gyro).reshape(1, 3), torch.tensor(gravity).reshape(1, 3)).item()
        np.testing.assert_allclose(actual, expected, atol=1e-6, rtol=1e-6)
