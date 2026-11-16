"""Make an explicitly derived warm-start actor from an optimized sprint adapter.

This folds affine input/output maps into the MLP. Heading-state parity is checked
at fast/standing commands only: scaling a small nonzero command changes the old
heading gate, so this warm start is not a replacement for the low-speed experts.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.stride_control.export_mixture import build_expert
from iterations.stride_control.sprint import SprintAdapter


def fold(sprint):
    spec = copy.deepcopy(sprint["expert"])
    if sprint["adapter"].get("history_time_scale", 1.) != 1.:
        raise ValueError("History resampling is not supported by this affine fold")
    if sprint["adapter"].get("command_ceiling", 0.) > 0.:
        raise ValueError("A bounded command transform must remain an explicit policy wrapper")
    if sprint["adapter"].get("command_calibration"):
        raise ValueError("Piecewise command calibration must remain an explicit policy wrapper")
    if spec["export"].get("turn_gain") is not None:
        raise ValueError("Scheduled turn gain needs a separate folding implementation")
    adapted = SprintAdapter(build_expert(sprint["expert"]), **sprint["adapter"])
    actor = spec["weights"]["actor_state_dict"]
    first = actor["mlp.0.weight"]
    if first.shape[1] < 372:  # rmaid: RMA actors append z columns after the 372 inputs
        raise ValueError("Expected heading-augmented 372-input actor")
    first[:, :18:3] *= adapted.command_gain
    first[:, 150:246] *= adapted.velocity_scale.repeat(6)
    first[:, 246:342] *= adapted.action_history_gain
    if "adapt.embed.0.weight" in actor:  # rmaid: phi reads the same adjusted frames; fold its input too
        embed = actor["adapt.embed.0.weight"]
        embed[:, 0] *= adapted.command_gain
        embed[:, 25:41] *= adapted.velocity_scale
        embed[:, 41:57] *= adapted.action_history_gain
    last = max(int(key.split(".")[1]) for key in actor if key.startswith("mlp.") and key.endswith(".weight"))
    actor[f"mlp.{last}.weight"] *= adapted.scale[:, None]
    actor[f"mlp.{last}.bias"] *= adapted.scale
    actor[f"mlp.{last}.bias"] += adapted.bias
    spec["weights"].pop("optimizer_state_dict", None)
    # The next run creates its own anchor from this warm-start actor.
    spec["weights"].pop("stride_teacher", None)
    spec["weights"]["stride_adapter_fold"] = dict(adapter=sprint["adapter"],
        scope="fast or standing commands; preserve separate low-speed experts",
        critic="inherited unmodified warm-start critic; refitted by next PPO stage")
    return adapted.eval(), spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.set_num_threads(1)
    source = args.package / "final_weights.pt"
    bundle = torch.load(source, map_location="cpu", weights_only=False)
    if bundle["format"] != "stride_traction_policy_v1":
        raise ValueError("Expected traction ensemble bundle")
    before, spec = fold(bundle["sprint"])
    after = build_expert(spec).eval()
    generator = torch.Generator().manual_seed(8514)
    maximum = 0.
    with torch.inference_mode():
        for i in range(1024):
            if i % 64 == 0:
                before.reset(); after.reset()
            obs = torch.randn(1, 360, generator=generator)
            obs[:, :18:3] = 0. if i % 64 < 4 else 7. + (i % 11) * .25
            obs[:, 1:18:3] = 0.
            obs[:, 36:54] = torch.tensor([0., 0., -1.]).repeat(6)
            a, b = before(obs), after(obs)
            maximum = max(maximum, float((a-b).abs().max()))
            torch.testing.assert_close(a, b, rtol=5e-5, atol=5e-5)
    args.out.mkdir(parents=True)
    torch.save(spec["weights"], args.out / "final_weights.pt")
    (args.out / "manifest.json").write_text(json.dumps(dict(
        source_bundle_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        derived_weights_sha256=hashlib.sha256((args.out / "final_weights.pt").read_bytes()).hexdigest(),
        adapter=bundle["sprint"]["adapter"], heading_state=spec["state"],
        samples=1024, maximum_output_error=maximum, status="derived training warm start, not a submission",
        valid_parity_scope="zero lateral, standing or forward commands7–9.5m/s; low-speed heading gate differs",
        critic="inherited; requires value refitting"), indent=2) + "\n")
    print(json.dumps(dict(path=str(args.out), maximum_output_error=maximum)))


if __name__ == "__main__":
    main()
