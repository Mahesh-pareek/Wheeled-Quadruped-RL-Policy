"""Verify the submitted composition, raw training ancestry, and replay parity."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.stride_control.export_traction import build_traction
from scripts.stride_control.fold_adapter import fold
from scripts.stride_control.verify_lineage import equal_state, verify as verify_v2
from iterations.stride_control.policy import add_integral_gain


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return torch.load(path, map_location="cpu", weights_only=False)


def verify():
    torch.set_num_threads(1)
    line = ROOT / "lineage/stride_control_v3"
    prior = ROOT / "lineage/stride_control_v2"
    package = ROOT / "submission"
    bundle = load(package / "final_weights.pt")
    manifest = json.loads((package / "manifest.json").read_text())
    assert sha(package / "final.pt") == manifest["policy_sha256"]
    assert sha(package / "final_weights.pt") == manifest["weights_sha256"]
    report = {"policy_sha256": manifest["policy_sha256"],
              "weights_sha256": manifest["weights_sha256"], "experts": []}
    contract = yaml.safe_load((package / "deploy.yaml").read_text())
    descriptor = yaml.safe_load((package / "agent.yaml").read_text())
    assert descriptor["gate"] == bundle["gate"]
    assert contract["sprint_adapter"] == bundle["sprint"]["adapter"]
    assert contract["twist_command"]["lin_vel_x"] == [-1.0, 8.5]
    assert contract["policy_dt"] == .02
    assert contract["history_size"] * contract["num_one_step_obs"] == 360
    for key, value in bundle["gate"].items():
        assert contract["traction_gate"][key] == value, key
    entries = [
        ("control", prior / "control_training", "model_239.pt", bundle["baseline"]["control"], 8.),
        ("pose", prior / "prior_control/references/it11", "model_600.pt", bundle["baseline"]["pose"], 12.),
        ("robust", prior / "terrain_training", "model_100.pt", bundle["robust"], 0.),
        ("sprint", line / "selected_sprint", "model_400.pt", bundle["sprint"]["expert"], 0.),
        ("recovery", line / "selected_recovery", "model_200.pt", bundle["recovery"], 0.),
    ]
    keys = ["joint_names", "action_joint_order", "actions", "default_joint_pos",
            "stiffness", "damping", "effort_limit", "actuator", "policy_dt", "history_layout"]
    for name, run, checkpoint, spec, gain in entries:
        raw = load(run / checkpoint)
        if gain:
            add_integral_gain(raw, gain)
        equal_state(raw["actor_state_dict"], spec["weights"]["actor_state_dict"])
        source = yaml.safe_load((run / "params/deploy.yaml").read_text())
        for key in keys:
            assert source[key] == contract[key], (name, key)
        learner = yaml.load((run / "params/agent.yaml").read_text(), Loader=yaml.FullLoader)
        assert learner["actor"]["activation"] == spec["activation"]
        assert contract["policy_state"]["experts"][name] == spec["state"]
        for filename, raw_name in [("agent.yaml", "agent.yaml"), ("training_deploy.yaml", "deploy.yaml")]:
            assert (package / "experts" / name / filename).read_bytes() == (run / "params" / raw_name).read_bytes()
        report["experts"].append({"name": name, "checkpoint": str((run/checkpoint).relative_to(ROOT)),
            "checkpoint_sha256": sha(run/checkpoint), "actor_tensors_match": True,
            "same_run_parameter_bytes_match": True, "integral_gain_added": gain})
    warm_starts = {
        "sprint_initial_checkpoint": "sprint_folded_adapter_seed", "sprint_drive_checkpoint_599": "sprint_initial_warm_start",
        "sprint_refinement_smoke": "sprint_drive_warm_start", "sprint_refinement_checkpoint_550": "sprint_refinement_smoke_export",
        "sprint_push_initial_checkpoint": "sprint_refinement_warm_start", "selected_sprint": "sprint_push_initial_warm_start",
        "recovery_smoke": "recovery_warm", "selected_recovery": "recovery_smoke_export",
    }
    report["stages"] = []
    for stage, warm in warm_starts.items():
        experiment = json.loads((line/stage/"experiment.json").read_text())
        assert sha(line/warm/"final_weights.pt") == experiment["warm_start_sha256"], stage
        for filename, expected in experiment["source_sha256"].items():
            assert sha(line/stage/"source_snapshot/stride_control"/filename) == expected, (stage,filename)
        report["stages"].append({"stage":stage, "warm_start":warm,
            "warm_start_sha256":experiment["warm_start_sha256"], "source_files":len(experiment["source_sha256"])})
    for name, stage, checkpoint in [
        ("sprint_initial_warm_start","sprint_initial_checkpoint","model_initial.pt"),
        ("sprint_drive_warm_start","sprint_drive_checkpoint_599","model_599.pt"),
        ("sprint_refinement_smoke_export","sprint_refinement_smoke","model_0.pt"),
        ("sprint_refinement_warm_start","sprint_refinement_checkpoint_550","model_550.pt"),
        ("sprint_push_initial_warm_start","sprint_push_initial_checkpoint","model_initial.pt"),
        ("recovery_smoke_export","recovery_smoke","model_39.pt")]:
        exported = json.loads((line/name/"manifest.json").read_text())
        assert exported["checkpoint_sha256"] == sha(line/stage/checkpoint), name
        equal_state(load(line/name/"final_weights.pt")["actor_state_dict"],
                    load(line/stage/checkpoint)["actor_state_dict"])
    seed = load(line / "sprint_command_adapter_seed/final_weights.pt")
    seed_manifest = json.loads((line/"sprint_folded_adapter_seed/manifest.json").read_text())
    assert sha(line/"sprint_command_adapter_seed/final_weights.pt") == seed_manifest["source_bundle_sha256"]
    _, folded = fold(seed["sprint"])
    equal_state(folded["weights"]["actor_state_dict"],load(line/"sprint_folded_adapter_seed/final_weights.pt")["actor_state_dict"])
    v2 = load(line / "frozen_v2/final_weights.pt")
    equal_state(seed["sprint"]["expert"]["weights"]["actor_state_dict"],
                v2["sprint"]["expert"]["weights"]["actor_state_dict"])
    for expected, actual in zip(load(line/"sprint_confidence_classifiers/gate.pt")["models"], bundle["classifier"]["models"], strict=True):
        equal_state(expected,actual)
    for expected, actual in zip(v2["classifier"]["models"], bundle["grip_classifier"]["models"], strict=True):
        equal_state(expected,actual)
    v2_report = verify_v2(prior, line/"frozen_v2")
    # Verification records use portable repository-relative paths.
    for row in v2_report["experts"]:
        row["checkpoint"] = str(Path(row["checkpoint"]).relative_to(ROOT))
    report["v2_ancestry"] = v2_report
    report["seed_fold_and_classifier_tensors_match"] = True

    saved = torch.jit.load(str(package/"final.pt"), map_location="cpu").eval()
    rebuilt = build_traction(bundle).eval()
    count, active, error = 0, 0, 0.
    with torch.inference_mode():
        for path in sorted((package/"verification/replay").glob("*.npz")):
            saved.reset(); rebuilt.reset()
            with np.load(path,allow_pickle=False) as trace:
                for row in trace["observations"]:
                    x=torch.tensor(row,dtype=torch.float32).reshape(1,360)
                    expected,actual=rebuilt(x),saved(x)
                    torch.testing.assert_close(actual,expected,rtol=0,atol=0)
                    error=max(error,float((actual-expected).abs().max()));count+=1
                    selected=(rebuilt.guard_ticks>0)|(rebuilt.recovery_hold_ticks>0)
                    if bool(selected.item()) and x[0,15]>7. and rebuilt.noisy_ticks.item()==0:
                        active+=1
    assert count == 1669
    report["chronological_rebuild"]={"inputs":count,"active_recovery_inputs":active,"maximum_action_error":error}
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    report=verify()
    text=json.dumps(report,indent=2)+"\n"
    if args.out:args.out.write_text(text)
    print(text)
