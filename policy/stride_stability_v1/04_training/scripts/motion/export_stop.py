"""Replace only the active robust MLP in a pinned deployed composite."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import torch

PREFIX = "inner.outer.inner.m.fast.m.robust.expert.core.core."
EXPECTED = {f"{i}.{kind}" for i in (0, 2, 4, 6) for kind in ("weight", "bias")}
PARENT_SHA = "00122e9dec92d3778a6a9429ad71ae54ccdded87d5cec7ae9dd323bfdf415d88"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export(template, checkpoint, destination):
    template, checkpoint, destination = map(Path, (template, checkpoint, destination))
    if destination.exists():
        raise FileExistsError(destination)
    if sha(template) != PARENT_SHA:
        raise ValueError("This comparison pins trained_bridge as the composite template")
    policy = torch.jit.load(str(template), map_location="cpu").eval()
    before = {k: v.clone() for k, v in policy.named_parameters()}
    weights = torch.load(checkpoint, map_location="cpu", weights_only=False)["actor_state_dict"]
    state = {k.removeprefix("mlp."): v for k, v in weights.items() if k.startswith("mlp.")}
    if set(state) != EXPECTED or not all(torch.isfinite(v).all() for v in state.values()):
        raise ValueError("Actor checkpoint must contain exactly eight finite MLP tensors")
    sprint = policy.inner.outer.inner.m.fast.m.robust.expert
    if sprint.core.weight != .5:
        raise ValueError("Unexpected sprint reflection weight")
    sprint.core.core.load_state_dict(state, strict=True)
    after = dict(policy.named_parameters())
    changed = {k for k in before if not torch.equal(before[k], after[k])}
    if not changed <= {PREFIX + k for k in EXPECTED}:
        raise RuntimeError("A frozen specialist was modified")
    policy.reset()
    destination.mkdir(parents=True)
    torch.jit.save(policy, str(destination / "final.pt"))
    shutil.copyfile(template.parent / "deploy.yaml", destination / "deploy.yaml")
    (destination / "PROVENANCE.json").write_text(json.dumps({
        "template_sha256": sha(template), "checkpoint_sha256": sha(checkpoint),
        "policy_sha256": sha(destination / "final.pt"), "changed_actor": PREFIX.rstrip("."),
        "changed_parameters": sorted(changed), "reflection_weight": .5,
        "heading": "Existing sprint wrapper unchanged; legacy heading features retained",
        "governor_router_other_actors": "Existing composite retained unchanged",
        "training_checkpoint": str(checkpoint), "status": "Research export, not promoted",
        "hardware_certified": False,
    }, indent=2) + "\n")
    return destination / "final.pt"


def parent_roundtrip_check(template, checkpoint, destination):
    """Unmodified sprint donor must preserve the entire deployed control path."""
    output = export(template, checkpoint, destination)
    a = torch.jit.load(str(template), map_location="cpu").eval()
    b = torch.jit.load(str(output), map_location="cpu").eval()
    pa, pb = dict(a.named_parameters()), dict(b.named_parameters())
    if pa.keys() != pb.keys() or any(not torch.equal(pa[k], pb[k]) for k in pa):
        raise AssertionError("Parent-only sprint export changed model weights")
    # Term-major public histories, with turns, route crossings, full backfill,
    # asymmetric joints and previous sent actions. This is not a physics test.
    rng = torch.Generator().manual_seed(57157)
    history = torch.zeros(6, 60)
    prior = torch.zeros(16)
    segments = [(0., 0., 0.), (3., 0., 0.), (7.2, 0., 0.), (8.5, 0., 0.),
                (3., .5, .3), (0., 0., -.5), (2.2, 0., 0.), (0., 0., 0.)]
    errors = []
    with torch.inference_mode():
        for step in range(640):
            if step in (0, 320):
                a.reset(); b.reset(); prior.zero_()
            frame = torch.zeros(60)
            frame[:3] = torch.tensor(segments[(step // 80) % len(segments)])
            frame[3:6] = torch.randn(3, generator=rng) * .08
            g = torch.tensor([.05, -.03, -.9983]); frame[6:9] = g / g.norm()
            frame[9:25] = torch.randn(16, generator=rng) * .08
            frame[25:41] = torch.randn(16, generator=rng) * .12
            frame[41:57] = prior
            if step in (0, 320):
                history[:] = frame
            else:
                history = torch.cat((history[1:], frame[None]), dim=0)
            obs = torch.cat([history[:, i:j].reshape(-1) for i, j in
                             ((0, 3), (3, 6), (6, 9), (9, 25), (25, 41), (41, 57), (57, 60))])[None]
            left, right = a(obs), b(obs)
            torch.testing.assert_close(left, right, atol=0., rtol=0.)
            if not torch.isfinite(left).all():
                raise AssertionError("Nonfinite action during export parity check")
            errors.append(float((left - right).abs().max()))
            prior = left[0].clone()
    result = {"frames": 640, "max_action_error": max(errors), "all_parameters_identical": True,
              "explicit_resets": 2, "full_public_history_backfills": 2,
              "limitation": "Synthetic observation replay, not closed-loop physics qualification"}
    (Path(destination) / "PARENT_ROUNDTRIP.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-parent", action="store_true")
    args = parser.parse_args()
    if args.check_parent:
        print(parent_roundtrip_check(args.template, args.checkpoint, args.out))
    else:
        print(export(args.template, args.checkpoint, args.out))
