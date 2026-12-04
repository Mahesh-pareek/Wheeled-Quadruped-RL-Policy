import copy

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
        self.scales = torch.tensor([1.0, 1.0, 1.0, 0.25] * 4, device=device)

    def augment_batch(self, batch, original_batch_size):
        return None

    def compute_loss(self, actor, batch, original_batch_size):
        x = batch.observations["actor"][:original_batch_size]
        output = actor.mlp(x)
        with torch.no_grad():
            target = self.teacher(x)
        reflected = actor.mlp(x[:, self.op] * self.os)[:, self.ap] * self.ass
        anchor_loss = ((output - target) * self.scales).square().mean()
        symmetry_loss = ((output - reflected) * self.scales).square().mean()
        return self.anchor * anchor_loss + self.symmetry * symmetry_loss
