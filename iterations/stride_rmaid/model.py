"""The PPO actor for the RMA / IDH / BOTH variants (training side).

PR #14 driver (unchanged in K):           x (372) -> 512 -> 256 -> 128 -> 16
RMA:     [x, z] (380) -> 512 -> 256 -> 128 -> 16,  z = mu(e) in phase 1, phi(history) in phase 2
IDH:     ... -> 128 -+-> 16 actions
                     +-> 16 predicted torques (the Intrinsic Dynamics Head, training only)
BOTH:    both of the above.

The paper puts the head on the policy's output layer (12 actions + 12 torques).
A separate Linear on the same last hidden layer is mathematically the same and
keeps ``mlp.*`` exactly PR #14's shape, so every PR #14 export, fold and search
tool still reads these checkpoints (they read ``mlp.*`` keys only).

Bookkeeping for PR #14's runner checks: the model reports obs_groups
["actor"] and obs_dim 372 (what StrideRunner and PriorRegularizer assert),
and reads its extra groups (rma_env, rma_hist) by name.
"""
import torch
from torch import nn

from rsl_rl.models import MLPModel
from rsl_rl.modules import MLP

from . import variant
from .nets import AdaptationModule, EnvEncoder


class AugActorModel(MLPModel):
    def __init__(self, obs, obs_groups, obs_set, output_dim, hidden_dims=(512, 256, 128),
                 activation="elu", obs_normalization=False, distribution_cfg=None):
        if obs_normalization:
            raise ValueError("PR #14 drivers use raw observations")
        restricted = dict(obs_groups)
        restricted[obs_set] = ["actor"]
        super().__init__(obs, restricted, obs_set, output_dim, hidden_dims, activation,
                         obs_normalization, distribution_cfg)
        self.rma = variant.RMA
        self.idh = variant.IDH
        self.use_adapt = variant.RMA and variant.PHASE == "adapt"
        if self.rma:
            self.env_encoder = EnvEncoder(obs["rma_env"].shape[-1], variant.Z_DIM)
            self.adapt = AdaptationModule(variant.HIST, variant.Z_DIM)
            out = self.distribution.input_dim if self.distribution is not None else output_dim
            self.mlp = MLP(self.obs_dim + variant.Z_DIM, out, list(hidden_dims), activation)
            if self.distribution is not None:
                self.distribution.init_mlp_weights(self.mlp)
        if self.idh:
            self.id_head = nn.Linear(hidden_dims[-1], 16)
            # Start by predicting zero torque: a random head is worse than that and
            # would only add noise to the first dynamics-reward estimates.
            nn.init.zeros_(self.id_head.weight)
            nn.init.zeros_(self.id_head.bias)
        self.last_tau_pred = None

    # ---- pieces ------------------------------------------------------------
    def z(self, obs):
        return self.adapt(obs["rma_hist"]) if self.use_adapt else self.env_encoder(obs["rma_env"])

    def get_latent(self, obs, masks=None, hidden_state=None):
        x = obs["actor"]
        return torch.cat([x, self.z(obs)], dim=-1) if self.rma else x

    def trunk(self, latent):
        # rsl-rl's MLP cannot be sliced (its constructor needs dims) and reuses one
        # activation module, so children() would drop repeats: walk _modules.
        layers = list(self.mlp._modules.values())
        for layer in layers[:-1]:
            latent = layer(latent)
        return latent

    def torque_prediction(self, obs):
        return self.id_head(self.trunk(self.get_latent(obs)))

    # ---- rsl-rl interface ----------------------------------------------------
    def forward(self, obs, masks=None, hidden_state=None, stochastic_output=False):
        latent = self.get_latent(obs)
        hidden = self.trunk(latent)
        out = self.mlp[-1](hidden)
        if self.idh:
            # Read by the runner after env.step for the dynamics reward.
            self.last_tau_pred = self.id_head(hidden).detach()
        if self.distribution is not None:
            if stochastic_output:
                self.distribution.update(out)
                return self.distribution.sample()
            return self.distribution.deterministic_output(out)
        return out

    def update_normalization(self, obs):
        return None
