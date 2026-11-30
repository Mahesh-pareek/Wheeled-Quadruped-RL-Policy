"""Make a Stride training checkpoint for the robust net, whose raw checkpoint #37 does not keep.

    python -I scripts/stability/robust_ckpt.py policy/nets/stride_robust.pt <template.pt> <out.pt>

policy/nets/stride_robust.pt is a TorchScript export: HeadingActor(ReflectedActor(MLP 372-512-256-128-16)). Its MLP
weights (core.core.*) become actor_state_dict mlp.*; the critic, the action std and the rest come from <template.pt>,
a Stride checkpoint with the same network shapes (the sprint net's gallop_sprint/02 model_1999). The critic therefore
starts from the sprint's and is retrained alone first (STAB_CRITIC_WARMUP), and the std is reset by Stride's own
warm_start (STRIDE_LEG_STD / STRIDE_WHEEL_STD). Every arm of the robust net starts from this same file.
"""
import sys

import torch


def main(export, template, out):
    m = torch.jit.load(export, map_location="cpu")
    sd = m.state_dict()
    t = torch.load(template, map_location="cpu", weights_only=False)
    actor = dict(t["actor_state_dict"])
    n = 0
    for k in list(actor):
        if k.startswith("mlp."):
            src = "core.core." + k[len("mlp."):]
            if src not in sd or sd[src].shape != actor[k].shape:
                sys.exit(f"{export}: no tensor {src} with shape {tuple(actor[k].shape)}")
            actor[k] = sd[src].clone()
            n += 1
    ck = {"actor_state_dict": actor, "critic_state_dict": t["critic_state_dict"], "iter": 0,
          "infos": {"robust_from_export": export, "critic_from": template}}
    torch.save(ck, out)
    print(f"[robust_ckpt] {n} actor tensors from {export}; critic from {template} -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
