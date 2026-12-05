"""export.py <checkpoint .pt from train.py> <out tilt_est.pt>: the estimator as a stateful TorchScript module.

forward(frame) takes the newest 60-value observation frame (command 3, gyro 3, projected gravity 3, joint positions 16,
joint velocities 16, last actions 16, pose commands 3, all as the policy sees them) and returns the estimated projected
gravity (1, 3), unit length. It keeps the GRU state between calls; reset() zeroes it."""
import sys

import torch
from torch import nn


class TiltEstimator(nn.Module):
    def __init__(self, state, mu, sd, h: int = 64):
        super().__init__()
        self.cell = nn.GRUCell(60, h)
        self.head = nn.Sequential(nn.Linear(h + 60, 64), nn.ELU(), nn.Linear(64, 3))
        self.cell.weight_ih.data.copy_(state["gru.weight_ih_l0"]); self.cell.weight_hh.data.copy_(state["gru.weight_hh_l0"])
        self.cell.bias_ih.data.copy_(state["gru.bias_ih_l0"]); self.cell.bias_hh.data.copy_(state["gru.bias_hh_l0"])
        self.head.load_state_dict({k[5:]: v for k, v in state.items() if k.startswith("head.")})
        self.register_buffer("mu", torch.as_tensor(mu, dtype=torch.float32))
        self.register_buffer("sd", torch.as_tensor(sd, dtype=torch.float32))
        self.register_buffer("hx", torch.zeros(1, h))

    def forward(self, o: torch.Tensor) -> torch.Tensor:
        x = (o - self.mu) / self.sd
        h = self.cell(x, self.hx)
        self.hx.copy_(h)
        g = o[:, 6:9] + self.head(torch.cat([h, x], 1))
        return g / torch.linalg.vector_norm(g, dim=1, keepdim=True).clamp_min(1e-6)

    @torch.jit.export
    def reset(self):
        self.hx.zero_()


if __name__ == "__main__":
    ck = torch.load(sys.argv[1], map_location="cpu", weights_only=False)
    torch.jit.script(TiltEstimator(ck["state"], ck["mu"], ck["sd"])).save(sys.argv[2])
    print(f"wrote {sys.argv[2]}")
