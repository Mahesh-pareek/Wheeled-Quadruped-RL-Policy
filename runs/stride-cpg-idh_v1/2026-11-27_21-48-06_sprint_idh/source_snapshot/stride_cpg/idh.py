"""Intrinsic Dynamics Head (IDH) on the stride-cpg actor (XT_VARIANT=IDH).

Reuses stride-rmaid/version-1's IDH code unchanged (iterations/stride_rmaid: AugActorModel, the torque
capture, the calibrated dynamics reward and the checkpoint widening). Only the regulariser is swapped:
stride_rmaid's AugRegularizer mirrors PR #14's 372-input / 16-output actor, so here the CPG actor's own
mirror loss (444 inputs / 28 outputs, runner.SymmetryRegularizer) is kept and the IDH loss is added:

    loss = symmetry * |pi(x) - M_a pi(M_o x)|^2 (+ anchor term)  +  alpha * sum_j (tau_pred_j - tau_applied_j)^2

The head (Linear 128 -> 16 on the last hidden layer) is training-only: deploy.py reads mlp.* keys only.
"""
from iterations.stride_rmaid import runner as _rmaid_runner
from iterations.stride_rmaid import variant

from .runner import CpgRunner, SymmetryRegularizer

if variant.RMA:
    raise ValueError("stride-cpg supports XT_VARIANT=K or IDH only (RMA's mirror maps are PR #14's)")


class CpgIdhRegularizer(SymmetryRegularizer):
    def __init__(self, actor, anchor=0.0, symmetry=0.1):
        super().__init__(actor, anchor=anchor, symmetry=symmetry)
        self.idh_alpha = variant.IDH_ALPHA        # the runner raises it during w calibration
        self.stats = {}

    def compute_loss(self, actor, batch, original_batch_size):
        loss = super().compute_loss(actor, batch, original_batch_size)
        obs = batch.observations
        hidden = actor.trunk(obs["actor"][:original_batch_size])
        target = obs["id_target"][:original_batch_size]
        dyn = (actor.id_head(hidden) - target).square().sum(dim=-1).mean()
        self.stats = {"idh_loss": float(dyn.detach()),
                      "tau_abs_leg": float(target[:, [i for i in range(16) if i % 4 != 3]].abs().mean()),
                      "tau_abs_wheel": float(target[:, 3::4].abs().mean())}
        return loss + self.idh_alpha * dyn


_rmaid_runner.AugRegularizer = CpgIdhRegularizer
CpgIdhRunner = _rmaid_runner.make_runner(CpgRunner)
ACTOR_CLASS = "iterations.stride_rmaid.model:AugActorModel"
