"""Check the selected actors and training ancestry against preserved raw files."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from iterations.stride_control.policy import add_integral_gain


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return torch.load(path, map_location="cpu", weights_only=False)


def equal_state(expected, actual):
    if expected.keys() != actual.keys():
        raise ValueError("Actor state keys differ")
    for key in expected:
        torch.testing.assert_close(expected[key], actual[key], rtol=0, atol=0)


def verify(lineage, package):
    bundle = load(package / "final_weights.pt")
    actors = [
        ("control", "control_training/model_239.pt", bundle["baseline"]["control"], 8.),
        ("robust", "terrain_training/model_100.pt", bundle["robust"], 0.),
        ("sprint", "sprint_training/model_599.pt", bundle["sprint"]["expert"], 0.),
        ("pose", "prior_control/references/it11/model_600.pt", bundle["baseline"]["pose"], 12.),
    ]
    report = {"experts": []}
    for name, relative, spec, gain in actors:
        path = lineage / relative
        raw = load(path)
        if gain:
            add_integral_gain(raw, gain)
        equal_state(raw["actor_state_dict"], spec["weights"]["actor_state_dict"])
        report["experts"].append(dict(expert=name, checkpoint=path.as_posix(),
            checkpoint_sha256=digest(path), integral_gain_added=gain, actor_tensors_identical=True))

    warm_starts = {
        "sprint_training": "sprint_warm/final_weights.pt",
        "terrain_smoke": "adapted_warm/final_weights.pt",
        "terrain_training": "terrain_smoke_export/final_weights.pt",
        "control_training": "control_warm/final_weights.pt",
        "prior_control/mixed_commands_checkpoint_199": "prior_control/warm_start/final_weights.pt",
        "prior_control/control_checkpoint_399": "prior_control/control_warm_export/final_weights.pt",
    }
    source_count = 0
    for stage, warm in warm_starts.items():
        experiment = json.loads((lineage / stage / "experiment.json").read_text())
        if digest(lineage / warm) != experiment["warm_start_sha256"]:
            raise ValueError(f"Warm start hash mismatch: {stage}")
        for filename, expected in experiment["source_sha256"].items():
            source = lineage / stage / "source_snapshot/stride_control" / filename
            if digest(source) != expected:
                raise ValueError(f"Training source hash mismatch: {source}")
            source_count += 1
    report.update(warm_start_hashes_match=True, training_source_files_verified=source_count)

    folded = copy.deepcopy(load(lineage / "sprint_training/model_599.pt")["actor_state_dict"])
    index = max(int(k.split('.')[1]) for k in folded if k.startswith("mlp.") and k.endswith(".weight"))
    adapter = bundle["sprint"]["adapter"]
    scale = torch.tensor([1., adapter["thigh_gain"], adapter["calf_gain"], adapter["wheel_gain"]] * 4)
    folded[f"mlp.{index}.weight"].mul_(scale[:, None])
    folded[f"mlp.{index}.bias"].mul_(scale)
    equal_state(folded, load(lineage / "adapted_warm/final_weights.pt")["actor_state_dict"])
    report["folded_sprint_actor_tensors_identical"] = True
    gate = load(lineage / "grip_classifiers/gate.pt")
    for expected, actual in zip(gate["models"], bundle["classifier"]["models"], strict=True):
        equal_state(expected, actual)
    report["classifier_tensors_identical"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lineage", type=Path, default=Path("lineage/stride_control_v2"))
    parser.add_argument("--package", type=Path, default=Path("submission"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = json.dumps(verify(args.lineage, args.package), indent=2) + "\n"
    if args.out:
        args.out.write_text(result)
    print(result)
