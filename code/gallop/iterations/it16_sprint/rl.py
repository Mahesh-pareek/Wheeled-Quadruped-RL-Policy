"""it16 runner: it15's CatRunner (XT15_ENABLED=0 turns CaT off) plus an
anchor to the donor policy.

Every fine-tune from it11_b (it12-it15) drifted into a slower gait: it15's
model_2000 kept the stride frequency (3.4 Hz) but shortened the stride from
1.87 m to 1.50 m. The anchor is kickstarting (Schmitt et al. 2018): an MSE
between the actor's action mean and a frozen copy of the donor's, on the
same PPO minibatch, with a weight that decays to zero

    w(it) = XT16_ANCHOR_W * max(XT16_ANCHOR_FLOOR, 1 - it / XT16_ANCHOR_ITERS)

so the new terms (sprint lane, wheel pre-spin, CaT) reshape the donor gait
instead of replacing it, and the policy is free once the weight reaches 0. it16_a and it16_c both
fell into the slow gait within 500 iterations of the weight reaching 0, so
it17 keeps a floor (XT16_ANCHOR_FLOOR, default 0 = it16).

It rides on the mirror-loss call: rsl_rl's PPO adds
``mirror_loss_coeff * symmetry.compute_loss(...)`` to every minibatch loss,
so the wrapper returns ``mirror + (w / mirror_loss_coeff) * anchor``. The
donor weights come from XT16_ANCHOR_CKPT, not the current actor, so a
resumed run anchors to the same policy.
"""

import copy
import os

import torch

from iterations.it15_cat.cat import CatRunner

ANCHOR_CKPT = os.environ.get("XT16_ANCHOR_CKPT")
ANCHOR_W = float(os.environ.get("XT16_ANCHOR_W", "0"))
ANCHOR_ITERS = int(os.environ.get("XT16_ANCHOR_ITERS", "1500"))
ANCHOR_FLOOR = float(os.environ.get("XT16_ANCHOR_FLOOR", "0"))


def anchor_weight(iteration: int) -> float:
    return ANCHOR_W * max(ANCHOR_FLOOR, 1.0 - iteration / max(ANCHOR_ITERS, 1))


class SprintRunner(CatRunner):
    def __init__(self, env, train_cfg, log_dir=None, device="cpu", **kwargs):
        super().__init__(env, train_cfg, log_dir, device, **kwargs)
        self._anchor_sum = 0.0
        self._anchor_n = 0
        if ANCHOR_W > 0:
            self._install_anchor()

    def _install_anchor(self):
        alg = self.alg
        if alg.symmetry is None or not alg.symmetry.use_mirror_loss:
            raise RuntimeError("the anchor rides on the mirror loss; enable it")
        if not ANCHOR_CKPT or not os.path.isfile(ANCHOR_CKPT):
            raise SystemExit(f"[anchor] XT16_ANCHOR_CKPT missing: {ANCHOR_CKPT!r}")
        donor = copy.deepcopy(alg.actor)
        sd = torch.load(ANCHOR_CKPT, map_location=self.device, weights_only=False)["actor_state_dict"]
        donor.load_state_dict(sd, strict=True)
        donor.eval()
        for p in donor.parameters():
            p.requires_grad_(False)
        self._donor = donor
        coeff = float(alg.symmetry.mirror_loss_coeff)
        inner = alg.symmetry.compute_loss

        def compute_loss(actor, batch, original_batch_size):
            mirror = inner(actor, batch, original_batch_size)
            w = anchor_weight(self.current_learning_iteration)
            if w <= 0.0:
                return mirror
            # inner() has augmented batch.observations in place; the first
            # original_batch_size rows are the un-mirrored samples.
            obs = batch.observations[:original_batch_size]
            with torch.no_grad():
                target = self._donor(obs)
            anchor = torch.nn.functional.mse_loss(actor(obs), target)
            if self._anchor_n == 0:
                self._anchor_first = float(anchor.detach())
            self._anchor_sum += float(anchor.detach())
            self._anchor_n += 1
            return mirror + (w / coeff) * anchor

        alg.symmetry.compute_loss = compute_loss
        inner_update = alg.update

        def update():
            out = inner_update()
            it = self.current_learning_iteration
            mse = self._anchor_sum / max(self._anchor_n, 1)
            # first = the iteration's first minibatch, before this update moved the actor
            print(f"[anchor] it={it} w={anchor_weight(it):.4g} mse={mse:.5g} "
                  f"first={getattr(self, '_anchor_first', float('nan')):.5g}", flush=True)
            writer = getattr(self.logger, "writer", None)
            if writer is not None:
                writer.add_scalar("Anchor/mse", mse, it)
                writer.add_scalar("Anchor/weight", anchor_weight(it), it)
            self._anchor_sum, self._anchor_n = 0.0, 0
            return out

        alg.update = update
        print(f"[anchor] donor {ANCHOR_CKPT}, w {ANCHOR_W} -> {ANCHOR_W * ANCHOR_FLOOR:g} over {ANCHOR_ITERS} it", flush=True)
