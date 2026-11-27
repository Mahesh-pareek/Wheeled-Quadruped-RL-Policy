import torch

from iterations.stride_cpg.measured_envelope import clip_effort, motoring_limit


def test_hip_curve_points():
    w = torch.tensor([0.0, 9.9, 15.0, 19.0, 24.4, 30.0])
    tau = motoring_limit(w)
    expected = torch.tensor([38.71, 38.71, 27.47, 16.76, 0.0, 0.0])
    assert torch.allclose(tau, expected, atol=0.1)


def test_knee_is_double_torque_half_speed():
    assert torch.allclose(motoring_limit(torch.tensor([7.5]), 2.0),
                          2 * motoring_limit(torch.tensor([15.0])))


def test_braking_uses_constant_clamp():
    out = clip_effort(torch.tensor([-100.0, 100.0]), torch.tensor([20.0, 20.0]))
    assert torch.allclose(out, torch.tensor([-40.0, 13.83]), atol=0.1)
