"""it29 self-check: training's IMU-filtered tilt matches the backtester's complementary filter. usage: python -m iterations.it29_realism.test_imu"""
from types import SimpleNamespace

import numpy as np
import torch

from backtester.noise_model import complementary_gravity
from iterations.stride_control.observations import imu_gravity, reset_filters

N, DT, TAU, ACC = 2, 0.02, 1.0, 3.0  # env 0 filtered, env 1 exact; constant 3 m/s^2 forward
data = SimpleNamespace(gravity_vec_w=torch.tensor([[0.0, 0.0, -1.0]] * N),
                       root_link_quat_w=torch.tensor([[1.0, 0.0, 0.0, 0.0]] * N),
                       root_link_lin_vel_w=torch.zeros(N, 3))
data.projected_gravity_b = data.gravity_vec_w.clone()
env = SimpleNamespace(num_envs=N, device="cpu", step_dt=DT, common_step_counter=0,
                      scene={"robot": SimpleNamespace(data=data)})
torch.manual_seed(0)
reset_filters(env, torch.arange(N), imu_tau=(TAU, TAU), imu_exact=0.0)
env._stride_imu["tau"][1] = 0.0
assert torch.allclose(imu_gravity(env), data.gravity_vec_w)  # fresh reset reads the truth

ref = np.array([0.0, 0.0, -1.0])
for k in range(1, 51):  # 1 s; backtester integrates at 5 ms
    for _ in range(4):
        ref = complementary_gravity(ref, np.zeros(3), np.array([ACC, 0.0, 9.81]), DT / 4, TAU)
    data.root_link_lin_vel_w = data.root_link_lin_vel_w + torch.tensor([ACC * DT, 0.0, 0.0])
    env.common_step_counter = k
    out = imu_gravity(env)
assert np.allclose(out[0].numpy(), ref, atol=2e-3), (out[0], ref)
assert out[0, 0] < -0.1  # leans: forward acceleration reads as nose-up tilt
assert torch.allclose(out[1], data.projected_gravity_b[1])

reset_filters(env, torch.tensor([0]), imu_tau=(TAU, TAU), imu_exact=0.0)
assert torch.allclose(imu_gravity(env)[0], data.gravity_vec_w[0])  # same-step reset restarts from the truth
print("imu ok", out[0].numpy().round(4), ref.round(4))

# it29_n sub-step delay: env 0 at f 0.25 reads 1/4 of the way back to the last step, env 1 at f 0 reads now
from iterations.stride_control.observations import delayed
sig = lambda e: torch.full((N, 1), float(e.common_step_counter))
reset_filters(env, torch.arange(N), obs_delay=0.5)
env._stride_imu["delay"][:] = torch.tensor([0.25, 0.0])
env.common_step_counter = 100
assert torch.equal(delayed(env, "t", sig), sig(env))  # fresh reset: no history to lag behind
env.common_step_counter = 101
assert torch.allclose(delayed(env, "t", sig).squeeze(1), torch.tensor([100.75, 101.0]))
reset_filters(env, torch.tensor([1]), obs_delay=0.5)  # env 1 resets after its read: only it restarts
env._stride_imu["delay"][1] = 0.5
assert torch.allclose(delayed(env, "t", sig).squeeze(1), torch.tensor([100.75, 101.0]))
env.common_step_counter = 102
assert torch.allclose(delayed(env, "t", sig).squeeze(1), torch.tensor([101.75, 101.5]))
print("obs delay ok")
