"""Reproducibly compose two frozen exports without changing their saved weights."""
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
    HeadingActor, PoseControlPolicy, ReflectedActor, SpeedControlPolicy, TurnGainActor, build_mlp,
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expert_spec(package):
    contract = yaml.safe_load((package / "deploy.yaml").read_text())
    lines = (package / "agent.yaml").read_text().splitlines()
    activation = None
    for line in lines[lines.index("actor:") + 1:]:
        if line and not line[0].isspace():
            break
        if line.strip().startswith("activation:"):
            activation = line.split(":", 1)[1].strip()
    if activation is None:
        raise ValueError("Missing actor activation")
    return {
        "weights": torch.load(package / "final_weights.pt", map_location="cpu", weights_only=False),
        "activation": activation, "export": contract["stride_control_export"],
        "state": contract["policy_state"],
        "source_policy_sha256": digest(package / "final.pt"),
        "source_weights_sha256": digest(package / "final_weights.pt"),
    }, contract


def build_expert(spec):
    # The checkpoint already contains its integral-gain initialization. Never add it twice.
    from iterations.stride_rmaid.deploy import build_rma_driver, is_rma  # rmaid
    if is_rma(spec["weights"]["actor_state_dict"]):  # rmaid: RMA driver keeps its own frame history
        return build_rma_driver(spec["weights"], spec["activation"], spec["export"], spec["state"])
    core = build_mlp(spec["weights"]["actor_state_dict"], spec["activation"])
    cfg, state = spec["export"], spec["state"]
    if cfg.get("turn_gain") is not None:
        core = TurnGainActor(core, cfg["integral_gain_added"], cfg["turn_gain"])
    core = ReflectedActor(core, heading=True, weight=cfg["symmetry_weight"])
    return HeadingActor(core, tau_i=state["tau_i_s"], tau_e=state["tau_e_s"],
                        reset_when_stopped=state["reset_when_stopped"],
                        legacy_reset=state["legacy_gyro_backfill_reset"],
                        yaw_rate_blend=state.get("yaw_rate_blend", 0.0))


def build_bundle(bundle):
    if bundle["format"] not in ("stride_control_mixture_v1", "stride_control_mixture_v2"):
        raise ValueError("Unknown policy bundle format")
    module = SpeedControlPolicy(build_expert(bundle["fast"]), build_expert(bundle["control"]),
                                **bundle["gate"]).eval()
    if "pose" in bundle:
        module = PoseControlPolicy(module, build_expert(bundle["pose"]), **bundle["pose_gate"]).eval()
    for parameter in module.parameters():
        parameter.requires_grad_(False)
    return module


def compatible_contract(fast, control):
    # Noise belongs to the training sampler; deployment consumes the same measured gyro.
    a, b = copy.deepcopy(fast), copy.deepcopy(control)
    for contract in (a, b):
        for term in contract["observations"]:
            if term["name"] == "base_ang_vel":
                if term["func"] not in ("builtin_sensor", "measured_gyro"):
                    raise ValueError("Unknown gyro observation semantics")
                term["func"] = "builtin_sensor"
                term.pop("noise", None)
        for key in ("stride_control_export", "policy_state", "pose_command", "twist_command"):
            contract.pop(key, None)
    if a != b:
        raise ValueError("Expert observation/action/deployment contracts do not match")
    result = copy.deepcopy(fast)
    for key in ("pose_command", "twist_command"):
        for field, bounds in result[key].items():
            other = control[key][field]
            if isinstance(bounds, list):
                result[key][field] = [max(bounds[0], other[0]), min(bounds[1], other[1])]
                if result[key][field][0] > result[key][field][1]:
                    raise ValueError("Expert command ranges do not overlap")
            elif bounds != other:
                raise ValueError("Expert nominal pose mismatch")
    return result


def export_mixture(fast, control, destination, low_speed=1.5, high_speed=3.0, pose=None):
    if destination.exists():
        raise FileExistsError(destination)
    fast_spec, fast_contract = expert_spec(fast)
    control_spec, control_contract = expert_spec(control)
    contract = compatible_contract(fast_contract, control_contract)
    fast_x = fast_contract["twist_command"]["lin_vel_x"]
    control_x = control_contract["twist_command"]["lin_vel_x"]
    if min(fast_x[1], control_x[1]) < high_speed:
        raise ValueError("Both experts must cover the entire forward-speed blending interval")
    # The control expert owns reverse/slow commands; the fast expert owns the upper end.
    contract["twist_command"]["lin_vel_x"] = [max(control_x[0], -low_speed), fast_x[1]]
    gate = {"low_speed": low_speed, "high_speed": high_speed}
    bundle = {"format": "stride_control_mixture_v1", "fast": fast_spec,
              "control": control_spec, "gate": gate}
    sources = {"fast": fast, "control": control}
    if pose is not None:
        pose_spec, pose_contract = expert_spec(pose)
        # Check the shared physical/observation contract; preserve the nominal speed range.
        pose_compatible = compatible_contract(fast_contract, pose_contract)
        for field in contract["pose_command"]:
            if isinstance(contract["pose_command"][field], list):
                a, b = contract["pose_command"][field], pose_compatible["pose_command"][field]
                contract["pose_command"][field] = [max(a[0], b[0]), min(a[1], b[1])]
        bundle.update(format="stride_control_mixture_v2", pose=pose_spec,
                      pose_gate={"height_scale": 0.06, "pitch_scale": 0.08, "roll_scale": 0.06, "crouch_only": True})
        contract["conditional_command_limits"] = {
            "crouch_pitch_roll": pose_contract["twist_command"],
            "note": "Crouch, pitch or roll requests use the pose expert; speeds beyond its envelope are diagnostic only"}
        sources["pose"] = pose
    module = build_bundle(bundle)
    scripted = torch.jit.script(copy.deepcopy(module))
    originals = [torch.jit.load(str(p / "final.pt")).eval() for p in sources.values()]
    rebuilt = [build_expert(bundle[name]) for name in sources]
    for original in originals:
        original.reset()
    generator = torch.Generator().manual_seed(8723)
    with torch.inference_mode():
        for speed in [0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 5.5, 7.0, 0.0] * 4:
            observation = torch.randn(1, 360, generator=generator)
            observation[:, 15:17] = torch.tensor([speed, 0.0])
            for expected, actual in zip(originals, rebuilt):
                torch.testing.assert_close(actual(observation), expected(observation), rtol=1e-5, atol=1e-6)
            torch.testing.assert_close(scripted(observation), module(observation), rtol=1e-5, atol=1e-6)
    scripted.reset()
    destination.mkdir(parents=True)
    scripted.save(str(destination / "final.pt"))
    torch.save(bundle, destination / "final_weights.pt")
    for name, source in sources.items():
        shutil.copytree(source, destination / "experts" / name)
    contract.pop("stride_control_export", None)
    contract["policy_state"] = {
        "stateful": True, "kind": "multiple_expert_heading_filters", "batch_size": 1,
        "call": "one chronological call every 0.02 seconds; all experts advance on every call",
        "reset": "call reset() at episode start; full observation backfill also resets each expert",
        "experts": {name: bundle[name]["state"] for name in sources},
    }
    contract["expert_gate"] = dict(gate, function="smoothstep(norm(latest_command_xy))")
    if pose is not None:
        contract["pose_gate"] = bundle["pose_gate"]
    (destination / "deploy.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))
    agent = {"class_name": "iterations.stride_control.policy." + ("PoseControlPolicy" if pose else "SpeedControlPolicy"),
             "architecture": "frozen HeadingActor experts, each with reflection symmetry",
             "raw_observation_width": 360, "action_width": 16, "gate": gate,
             "weights_format": bundle["format"], "rebuild": "scripts.stride_control.export_mixture.build_bundle",
             "learner_configs": [f"experts/{name}/agent.yaml" for name in sources]}
    if pose is not None:
        agent["pose_gate"] = bundle["pose_gate"]
    (destination / "agent.yaml").write_text(yaml.safe_dump(agent, sort_keys=False))
    manifest = {"architecture": bundle["format"], "gate": gate,
                "policy_sha256": digest(destination / "final.pt"),
                "weights_sha256": digest(destination / "final_weights.pt"),
                "experts": {name: {k: spec[k] for k in ("source_policy_sha256", "source_weights_sha256")}
                            for name, spec in ((name, bundle[name]) for name in sources)},
                "torch": torch.__version__, "status": "candidate_not_validated"}
    if pose is not None:
        manifest["pose_gate"] = bundle["pose_gate"]
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return destination / "final.pt"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fast", type=Path, required=True)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--low-speed", type=float, default=1.5)
    parser.add_argument("--high-speed", type=float, default=3.0)
    parser.add_argument("--pose", type=Path)
    print(export_mixture(**vars(parser.parse_args())))
