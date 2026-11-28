"""PR #14's anchor + mirror regulariser, extended for the new inputs and outputs.

PR #14 (``PriorRegularizer``), unchanged in the K variant:
    loss = anchor * |pi(x) - teacher(x)|^2 + symmetry * |pi(x) - M_a pi(M_o x)|^2
with joint scales (1, 1, 1, 0.25 for the wheel).

Extended here (RMA / IDH / BOTH), riding the same rsl-rl hook (the PPO loss adds
``mirror_loss_coeff * compute_loss``):
    RMA:  the actor input is [x, z]. The teacher sees the same z (detached);
          the mirrored pass uses z(M_e e), the encoder applied to mirrored facts.
          + ADAPT_COEF * |phi(history) - sg(mu(e))|^2   (phase 1: phi learns
          alongside PPO, so every saved checkpoint can be deployed and tested)
    IDH:  + IDH_ALPHA * sum_j (tau_pred_j - tau_applied_j)^2   (the paper's L_dyn;
          its gradient reaches the shared trunk, as in the paper)
"""
import copy

import torch

from . import variant
from .mirror import facts_maps, history_maps, action_maps


class AugRegularizer:
    use_mirror_loss = True
    mirror_loss_coeff = 1.0

    def __init__(self, actor, anchor=0.05, symmetry=0.1):
        self.teacher = copy.deepcopy(actor.mlp).eval().requires_grad_(False)
        self.anchor = float(anchor)
        self.symmetry = float(symmetry)
        device = next(actor.parameters()).device
        op, os_ = history_maps(6, heading=True)
        ap, as_ = action_maps()
        self.op, self.os, self.ap, self.ass = op.to(device), os_.to(device), ap.to(device), as_.to(device)
        if actor.rma:
            ep, es = facts_maps()
            self.ep, self.es = ep.to(device), es.to(device)
        self.scales = torch.tensor([1.0, 1.0, 1.0, 0.25] * 4, device=device)
        self.idh_alpha = variant.IDH_ALPHA   # the runner raises it during w calibration
        self.stats = {}

    def augment_batch(self, batch, original_batch_size):
        return None

    def compute_loss(self, actor, batch, original_batch_size):
        obs = batch.observations[:original_batch_size]
        x = obs["actor"]
        if actor.rma:
            z = actor.env_encoder(obs["rma_env"])
            z_mirror = actor.env_encoder(obs["rma_env"][:, self.ep] * self.es)
            latent = torch.cat([x, z], dim=-1)
            latent_mirror = torch.cat([x[:, self.op] * self.os, z_mirror], dim=-1)
            teacher_in = torch.cat([x, z.detach()], dim=-1)
        else:
            latent, latent_mirror, teacher_in = x, x[:, self.op] * self.os, x
        hidden = actor.trunk(latent)
        output = actor.mlp[-1](hidden)
        with torch.no_grad():
            target = self.teacher(teacher_in)
        reflected = actor.mlp(latent_mirror)[:, self.ap] * self.ass
        anchor_loss = ((output - target) * self.scales).square().mean()
        symmetry_loss = ((output - reflected) * self.scales).square().mean()
        loss = self.anchor * anchor_loss + self.symmetry * symmetry_loss
        stats = {"anchor": float(anchor_loss.detach()), "mirror": float(symmetry_loss.detach())}
        if actor.rma:
            z_hat = actor.adapt(obs["rma_hist"])
            adapt_loss = (z_hat - z.detach()).square().mean()
            loss = loss + variant.ADAPT_COEF * adapt_loss
            stats["rma_adapt_mse"] = float(adapt_loss.detach())
            stats["rma_z_rms"] = float(z.detach().square().mean().sqrt())
        if actor.idh:
            tau_pred = actor.id_head(hidden)
            dyn_loss = (tau_pred - obs["id_target"]).square().sum(dim=-1).mean()
            loss = loss + self.idh_alpha * dyn_loss
            stats["idh_loss"] = float(dyn_loss.detach())
            target = obs["id_target"].abs()
            stats["tau_abs_leg"] = float(target[:, [i for i in range(16) if i % 4 != 3]].mean())
            stats["tau_abs_wheel"] = float(target[:, 3::4].mean())
        self.stats = stats
        return loss
