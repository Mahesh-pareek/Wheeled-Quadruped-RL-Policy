"""Turn a Stride sprint training checkpoint into the deploy sprint network.

    python -I policy/swap_sprint.py <model_N.pt> <out stride_sprint.pt>

The deploy wrapper (command calibration, history, observation/action permutation, scales) is PR #35's
policy/nets/stride_sprint.pt, kept as policy/templates/stride_sprint_rf2_s3.pt. Only the 4-layer actor MLP is
replaced: checkpoint actor_state_dict["mlp.<i>.*"] -> wrapper "expert.core.core.<i>.*". The template itself holds
rf2_s3 model_3996, so swapping that checkpoint in reproduces the template's weights exactly (checked below).
"""
import hashlib
import sys
from pathlib import Path

import torch

TEMPLATE = Path(__file__).resolve().parent / "templates" / "stride_sprint_rf2_s3.pt"
TEMPLATE_SHA = "264e69d372641af28c7121482dc28a08c0d80211313d814a8848261e76aa0343"


def swap(ckpt: Path, out: Path) -> None:
    assert hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() == TEMPLATE_SHA, "template changed"
    actor = torch.load(ckpt, map_location="cpu", weights_only=False)["actor_state_dict"]
    net = torch.jit.load(str(TEMPLATE), map_location="cpu")
    params = dict(net.named_parameters())
    mlp = {k: v for k, v in actor.items() if k.startswith("mlp.")}
    assert len(mlp) == 8, f"expected a 4-layer MLP, got {sorted(mlp)}"
    with torch.no_grad():
        for k, v in mlp.items():
            params["expert.core.core." + k[4:]].copy_(v)
    net.save(str(out))
    back = torch.jit.load(str(out)).state_dict()
    assert all(torch.equal(back["expert.core.core." + k[4:]], v) for k, v in mlp.items()), "swap did not stick"


if __name__ == "__main__":
    swap(Path(sys.argv[1]), Path(sys.argv[2]))
    print("wrote", sys.argv[2])
