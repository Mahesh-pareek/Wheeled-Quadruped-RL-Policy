"""The two new RMA networks. Both are TorchScript-safe; phi also runs on the robot.

Environment-factor encoder mu (paper: 3-layer MLP, hidden 256, 128):
    e (20 env facts) -> 256 -> 128 -> z (8)

Adaptation module phi (paper: 2-layer MLP embedding to 32, three 1-D convs, linear):
    last T frames x 60 values
      -> per frame: 60 -> 32 -> 32            (shared MLP, ELU)
      -> Conv1d over time, 3 layers, 32 channels
      -> flatten -> linear -> z_hat (8)
The paper's convs ([k8, s4], [k5, s1], [k5, s1]) are sized for T = 50; for the
T = 25 frames of 0.5 s at 50 Hz we use [k5, s2], [k5, s1], [k5, s1] (25 -> 11 -> 7 -> 3).
"""
from typing import List, Tuple

import torch
from torch import nn

from .mirror import FRAME_TERMS

FRAME_DIM = sum(FRAME_TERMS)


class EnvEncoder(nn.Module):
    def __init__(self, e_dim: int, z_dim: int, hidden: Tuple[int, int] = (256, 128)):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(e_dim, hidden[0]), nn.ELU(),
                                 nn.Linear(hidden[0], hidden[1]), nn.ELU(),
                                 nn.Linear(hidden[1], z_dim))

    def forward(self, e: torch.Tensor) -> torch.Tensor:
        return self.net(e)


def _conv_lengths(frames: int, convs):
    length = frames
    for _, kernel, stride in convs:
        length = (length - kernel) // stride + 1
        if length < 1:
            raise ValueError(f"History of {frames} frames is too short for convs {convs}")
    return length


def default_convs(frames: int):
    return ((32, 8, 4), (32, 5, 1), (32, 5, 1)) if frames >= 50 else ((32, 5, 2), (32, 5, 1), (32, 5, 1))


class AdaptationModule(nn.Module):
    def __init__(self, frames: int, z_dim: int, embed: int = 32, convs=None):
        super().__init__()
        convs = tuple(convs or default_convs(frames))
        self.frames = int(frames)
        self.embed = nn.Sequential(nn.Linear(FRAME_DIM, embed), nn.ELU(),
                                   nn.Linear(embed, embed), nn.ELU())
        layers: List[nn.Module] = []
        channels = embed
        for out, kernel, stride in convs:
            layers += [nn.Conv1d(channels, out, kernel, stride), nn.ELU()]
            channels = out
        self.conv = nn.Sequential(*layers)
        self.head = nn.Linear(channels * _conv_lengths(frames, convs), z_dim)
        widths = torch.tensor(FRAME_TERMS)
        self.register_buffer("term_widths", widths)

    def forward_frames(self, frames: torch.Tensor) -> torch.Tensor:
        """frames: (B, T, 60), oldest first."""
        x = self.embed(frames)                 # (B, T, E)
        x = self.conv(x.transpose(1, 2))       # (B, C, L)
        return self.head(x.flatten(1))

    def forward(self, history: torch.Tensor) -> torch.Tensor:
        """history: (B, T*60) in mjlab's term-major, oldest-first layout."""
        return self.forward_frames(term_major_to_frames(history, self.frames))


def term_major_to_frames(history: torch.Tensor, frames: int) -> torch.Tensor:
    widths: List[int] = [3, 3, 3, 16, 16, 16, 3]          # FRAME_TERMS, typed for TorchScript
    blocks: List[torch.Tensor] = []
    offset = 0
    for width in widths:
        blocks.append(history[:, offset:offset + frames * width].reshape(-1, frames, width))
        offset += frames * width
    return torch.cat(blocks, dim=-1)


def newest_frame(obs360: torch.Tensor) -> torch.Tensor:
    """The newest 60-value frame of PR #14's 6-frame, term-major 360 observation."""
    widths: List[int] = [3, 3, 3, 16, 16, 16, 3]
    parts: List[torch.Tensor] = []
    offset = 0
    for width in widths:
        parts.append(obs360[:, offset + 5 * width:offset + 6 * width])
        offset += 6 * width
    return torch.cat(parts, dim=-1)
