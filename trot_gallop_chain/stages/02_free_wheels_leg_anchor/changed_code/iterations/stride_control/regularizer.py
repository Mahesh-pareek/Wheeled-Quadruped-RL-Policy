import copy
import os

import torch

from .policy import reflection_maps


class PriorRegularizer:
    use_mirror_loss = True
    mirror_loss_coeff = 1.0

    def __init__(self, actor, anchor=0.05, symmetry=0.1):
        if actor.obs_normalization or tuple(actor.obs_groups) != ("actor",):
            raise ValueError("Regularizer requires the raw actor observation group")
        self.teacher = copy.deepcopy(actor.mlp).eval().requires_grad_(False)
        self.anchor = float(anchor)
        self.symmetry = float(symmetry)
        device = next(actor.parameters()).device
        self.op, self.os, self.ap, self.ass = [x.to(device) for x in reflection_maps(True)]
        # 4 Dec: STRIDE_ANCHOR_WHEEL (default 0.25) = the wheel outputs' weight in the anchor (0: legs only, wheels free);
        # STRIDE_ANCHOR_VMIN (unset: every sample) = anchor only samples whose newest forward command obs[:, 15] >= this.
        wheel = float(os.environ.get("STRIDE_ANCHOR_WHEEL", "0.25"))
        self.scales = torch.tensor([1.0, 1.0, 1.0, wheel] * 4, device=device)
        vmin = os.environ.get("STRIDE_ANCHOR_VMIN")
        self.vmin = float(vmin) if vmin else None

    def augment_batch(self, batch, original_batch_size):
        return None

    def compute_loss(self, actor, batch, original_batch_size):
        x = batch.observations["actor"][:original_batch_size]
        output = actor.mlp(x)
        with torch.no_grad():
            target = self.teacher(x)
        reflected = actor.mlp(x[:, self.op] * self.os)[:, self.ap] * self.ass
        err = ((output - target) * self.scales).square()
        if self.vmin is not None:
            mask = (x[:, 15] >= self.vmin).float().unsqueeze(1)
            anchor_loss = (err * mask).sum() / (mask.sum() * err.shape[1]).clamp(min=1.0)
        else:
            anchor_loss = err.mean()
        symmetry_loss = ((output - reflected) * self.scales).square().mean()
        return self.anchor * anchor_loss + self.symmetry * symmetry_loss
