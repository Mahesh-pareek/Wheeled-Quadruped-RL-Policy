"""Recorded obs trace -> deploy-contract obs (term-major, oldest first) + recorded raw actions.

The backtester stream (cases/*/streams/policy.csv) logs hist_0..359 frame-major, newest frame first
(hist[60*f + k], f = 0 newest). The policy input is term-major oldest-first with terms
cmd 3, ang_vel 3, gravity 3, joint_pos 16 (wheel slots = bias only), joint_vel 16, last_action 16, pose 3 (60 per frame, H = 6).
"""
import csv
import torch

TERMS = [3, 3, 3, 16, 16, 16, 3]
H = 6


def to_policy_obs(hist):
    out = torch.zeros(360)
    o = 0
    for n in TERMS:
        for f in range(H):
            out[H * o + (H - 1 - f) * n: H * o + (H - 1 - f) * n + n] = hist[60 * f + o: 60 * f + o + n]
        o += n
    return out


def load(case_dir):
    S = list(csv.DictReader(open(case_dir + "/streams/policy.csv")))
    obs = torch.stack([to_policy_obs(torch.tensor([float(r[f"hist_{i}"]) for i in range(360)])) for r in S])
    P = list(csv.DictReader(open(case_dir + "/analysis/timeseries_policy.csv")))
    names = [k for k in P[0] if k.startswith("act_raw_")]
    act = torch.tensor([[float(r[k]) for k in names] for r in P])
    return obs, act
