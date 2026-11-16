import argparse
import copy
import hashlib
import json
import shutil
import sys
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from iterations.stride_control.policy import (
    HeadingActor, ReflectedActor, TurnGainActor, add_integral_gain, build_mlp, restore_heading,
)


def export(checkpoint, params, destination, donor=None, symmetry=0.0,
           gain=0.0, tau_i=4.0, reset_when_stopped=False, legacy_reset=False, turn_gain=None,
           yaw_rate_blend=0.0):
    if destination.exists():
        raise FileExistsError(f"Preserving existing package: {destination}")
    contract = yaml.safe_load((params / "deploy.yaml").read_text())
    if contract.get("history_layout") != "term_major_oldest_first" or contract.get("history_size") != 6:
        raise ValueError("Expected six term-major observation frames")
    agent_text = (params / "agent.yaml").read_text()
    lines = agent_text.splitlines()
    actor_start = lines.index("actor:")
    activation = None
    for line in lines[actor_start + 1:]:
        if line and not line[0].isspace():
            break
        if line.strip().startswith("activation:"):
            activation = line.split(":", 1)[1].strip()
    if activation is None:
        raise ValueError("Actor activation missing from agent.yaml")
    weights = torch.load(checkpoint, map_location="cpu", weights_only=False)
    if donor:
        weights = restore_heading(weights, torch.load(donor, map_location="cpu", weights_only=False))
    else:
        weights.pop("optimizer_state_dict", None)
    if gain:
        add_integral_gain(weights, gain)
    width = weights["actor_state_dict"]["mlp.0.weight"].shape[1]
    from iterations.stride_rmaid.deploy import build_rma_driver, is_rma  # rmaid
    if is_rma(weights["actor_state_dict"]):  # rmaid: RMA driver = MLP on [x, phi(own frame history)]
        module = build_rma_driver(weights, activation,
            dict(symmetry_weight=symmetry, integral_gain_added=gain, turn_gain=turn_gain),
            dict(tau_i_s=tau_i, tau_e_s=0.5, reset_when_stopped=reset_when_stopped,
                 legacy_gyro_backfill_reset=legacy_reset, yaw_rate_blend=yaw_rate_blend))
        width = 372
    else:
        if width not in (360, 372):
            raise ValueError(f"Unsupported actor input width: {width}")
        mlp = build_mlp(weights["actor_state_dict"], activation)
        if turn_gain is not None:
            if width != 372:
                raise ValueError("Scheduled heading gain requires a heading-augmented actor")
            mlp = TurnGainActor(mlp, gain, turn_gain)
        core = ReflectedActor(mlp, width == 372, symmetry)
        module = (HeadingActor(core, tau_i=tau_i, reset_when_stopped=reset_when_stopped,
                               legacy_reset=legacy_reset, yaw_rate_blend=yaw_rate_blend) if width == 372 else core).eval()
    for parameter in module.parameters():
        parameter.requires_grad_(False)
    scripted = torch.jit.script(copy.deepcopy(module))
    with torch.inference_mode():
        for _ in range(8):
            obs = torch.randn(1, 360)
            torch.testing.assert_close(scripted(obs), module(obs), rtol=1e-5, atol=1e-6)
    if width == 372:
        scripted.reset()
    destination.mkdir(parents=True)
    scripted.save(str(destination / "final.pt"))
    torch.save(weights, destination / "final_weights.pt")
    shutil.copy2(params / "agent.yaml", destination / "agent.yaml")
    contract["observations"] = [term for term in contract["observations"] if term["name"] != "heading_feat"]
    contract["num_one_step_obs"] = 60
    contract["history_size"] = 6
    contract["history_length"] = 5
    contract["stride_control_export"] = {"symmetry_weight": symmetry, "integral_gain_added": gain,
                                         "turn_gain": turn_gain}
    if "rmaid" in weights:  # rmaid: record the variant and its training constants
        contract["rmaid"] = weights["rmaid"]
    if width == 372:
        contract["policy_state"] = {
            "stateful": True, "kind": "heading_error_filters", "batch_size": 1,
            "call": "one chronological call every 0.02 seconds",
            "reset": "call reset() at episode start; full observation backfill also resets",
            "tau_i_s": tau_i, "tau_e_s": 0.5, "integral_clip_rad": 1.5,
            "reset_when_stopped": reset_when_stopped, "legacy_gyro_backfill_reset": legacy_reset,
            "yaw_rate_blend": yaw_rate_blend,
        }
    else:
        contract.pop("policy_state", None)
    (destination / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    manifest = {"checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                "donor_sha256": hashlib.sha256(donor.read_bytes()).hexdigest() if donor else None,
                "actor_width": width, "symmetry": symmetry, "gain": gain, "tau_i": tau_i, "turn_gain": turn_gain,
                "yaw_rate_blend": yaw_rate_blend,
                "policy_sha256": hashlib.sha256((destination / "final.pt").read_bytes()).hexdigest(),
                "torch": torch.__version__, "status": "candidate_not_validated"}
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return destination / "final.pt"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("params", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--donor", type=Path)
    parser.add_argument("--symmetry", type=float, default=0.0)
    parser.add_argument("--gain", type=float, default=0.0)
    parser.add_argument("--turn-gain", type=float)
    parser.add_argument("--yaw-rate-blend", type=float, default=0.0)
    parser.add_argument("--tau-i", type=float, default=4.0)
    parser.add_argument("--reset-when-stopped", action="store_true")
    parser.add_argument("--legacy-reset", action="store_true")
    args = vars(parser.parse_args())
    print(export(**args))


if __name__ == "__main__":
    main()
