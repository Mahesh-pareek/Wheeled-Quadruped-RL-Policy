"""CPU unit tests for the RMA / IDH additions (no simulator needed).

    PYTHONPATH=. python -m pytest iterations/stride_rmaid/tests -q
"""
import copy
import importlib
import os
from pathlib import Path

import pytest
import torch
from tensordict import TensorDict

ROOT = Path(__file__).resolve().parents[3]
SPRINT = ROOT / "lineage/stride_control_v3/selected_sprint/model_400.pt"


def _reload(variant_name):
    os.environ["XT_VARIANT"] = variant_name
    import iterations.stride_rmaid.variant as variant
    importlib.reload(variant)
    for name in ("nets", "regularizer", "model", "runner", "deploy"):
        module = importlib.import_module(f"iterations.stride_rmaid.{name}")
        importlib.reload(module)
    return variant


def _obs(n=4):
    from iterations.stride_rmaid import variant
    return TensorDict({"actor": torch.randn(n, 372), "critic": torch.randn(n, 416),
                       "rma_env": torch.randn(n, 20), "rma_hist": torch.randn(n, variant.HIST * 60),
                       "id_target": torch.randn(n, 16)}, batch_size=[n])


def _model(variant_name):
    _reload(variant_name)
    from iterations.stride_rmaid.model import AugActorModel
    return AugActorModel(_obs(), {"actor": ["actor"], "critic": ["critic"]}, "actor", 16,
                         hidden_dims=(512, 256, 128), activation="elu",
                         distribution_cfg={"class_name": "GaussianDistribution", "init_std": 0.25,
                                           "std_type": "scalar"})


def test_mirror_maps_match_pr14():
    from iterations.stride_control.policy import reflection_maps
    from iterations.stride_rmaid.mirror import history_maps
    op, os_, _, _ = reflection_maps(True)
    hp, hs = history_maps(6, heading=True)
    assert torch.equal(op, hp) and torch.equal(os_, hs)


def test_newest_frame_and_history_layout():
    from iterations.stride_rmaid.nets import newest_frame, term_major_to_frames
    frames = torch.randn(1, 6, 60)
    widths = (3, 3, 3, 16, 16, 16, 3)
    blocks, offset = [], 0
    for w in widths:
        blocks.append(frames[:, :, offset:offset + w].reshape(1, -1))
        offset += w
    term_major = torch.cat(blocks, dim=1)
    assert torch.equal(term_major_to_frames(term_major, 6), frames)
    assert torch.equal(newest_frame(term_major), frames[:, -1])


@pytest.mark.parametrize("variant_name", ["RMA", "IDH", "BOTH"])
def test_model_shapes_and_widen_from_pr14(variant_name):
    model = _model(variant_name)
    from iterations.stride_rmaid.runner import widen_checkpoint
    plain = {"actor_state_dict": {k: v for k, v in model.state_dict().items() if k.startswith(("mlp.", "distribution."))}}
    plain["actor_state_dict"]["mlp.0.weight"] = torch.randn(512, 372)
    widened = widen_checkpoint(plain, model)
    model.load_state_dict(widened["actor_state_dict"], strict=True)
    assert model.obs_dim == 372 and list(model.obs_groups) == ["actor"]
    obs = _obs()
    out = model(obs)
    assert out.shape == (4, 16)
    # Zero z columns: the RMA actor acts exactly like the 372-input driver it was widened from.
    reference = torch.nn.Sequential(*[copy.deepcopy(m) for m in model.mlp])
    reference[0] = torch.nn.Linear(372, 512)
    reference[0].weight.data = plain["actor_state_dict"]["mlp.0.weight"]
    reference[0].bias.data = model.mlp[0].bias.data
    torch.testing.assert_close(out, reference(obs["actor"]))
    if model.idh:
        assert model.last_tau_pred.shape == (4, 16)


@pytest.mark.parametrize("variant_name", ["RMA", "BOTH"])
def test_rma_driver_matches_pr14_driver_at_warm_start(variant_name):
    """An exported RMA driver with zero z columns = PR #14's exported driver, call by call."""
    if not SPRINT.exists():
        pytest.skip("PR #14 lineage not present")
    model = _model(variant_name)
    from iterations.stride_rmaid.runner import widen_checkpoint
    from iterations.stride_rmaid.deploy import build_rma_driver
    from iterations.stride_control.policy import HeadingActor, ReflectedActor, build_mlp
    checkpoint = torch.load(SPRINT, map_location="cpu", weights_only=False)
    widened = widen_checkpoint(checkpoint, model)
    state = dict(tau_i_s=20.0, tau_e_s=0.5, reset_when_stopped=False,
                 legacy_gyro_backfill_reset=False, yaw_rate_blend=1.0)
    export = dict(symmetry_weight=0.5, integral_gain_added=0.0, turn_gain=None)
    rma = torch.jit.script(build_rma_driver(widened, "elu", export, state))
    pr14 = HeadingActor(ReflectedActor(build_mlp(checkpoint["actor_state_dict"], "elu"), True, 0.5),
                        tau_i=20.0, yaw_rate_blend=1.0).eval()
    generator = torch.Generator().manual_seed(3)
    with torch.inference_mode():
        for i in range(64):
            if i % 16 == 0:
                rma.reset(); pr14.reset()
            obs = torch.randn(1, 360, generator=generator)
            torch.testing.assert_close(rma(obs), pr14(obs), rtol=1e-5, atol=1e-5)


def test_rma_history_mirror_and_reset():
    _reload("RMA")
    from iterations.stride_rmaid.deploy import RMAReflectedCore
    from iterations.stride_rmaid.nets import AdaptationModule
    mlp = torch.nn.Sequential(torch.nn.Linear(380, 16))
    core = RMAReflectedCore(mlp, AdaptationModule(25, 8), weight=0.5)
    scripted = torch.jit.script(core)
    x = torch.randn(1, 372)
    first = scripted(x)
    scripted.reset()
    torch.testing.assert_close(scripted(x), first)       # reset restores the backfilled history
    assert bool(scripted.started.item())


def test_fold_scales_phi_input():
    """fold_adapter: an RMA sprint wrapped by an adapter = the folded RMA sprint."""
    _reload("RMA")
    import sys
    sys.path.insert(0, str(ROOT / "scripts" / "stride_control"))
    from scripts.stride_control.fold_adapter import fold
    from scripts.stride_control.export_mixture import build_expert
    model = _model("RMA")
    from iterations.stride_rmaid.runner import widen_checkpoint
    weights = widen_checkpoint({"actor_state_dict": {k: v for k, v in model.state_dict().items()
                                                     if k.startswith(("mlp.", "distribution."))}}, model)
    with torch.no_grad():
        weights["actor_state_dict"]["mlp.0.weight"][:, 372:] = 0.05 * torch.randn(512, 8)
    spec = dict(weights=weights, activation="elu",
                export=dict(symmetry_weight=0.5, integral_gain_added=0.0, turn_gain=None),
                state=dict(tau_i_s=20.0, tau_e_s=0.5, reset_when_stopped=False,
                           legacy_gyro_backfill_reset=False, yaw_rate_blend=1.0))
    sprint = dict(expert=spec, adapter=dict(thigh_gain=1.1, calf_gain=1.2, wheel_gain=1.45,
                                            command_gain=1.2, leg_velocity_gain=0.9, action_history_gain=1.1))
    before, folded = fold(sprint)
    after = build_expert(folded).eval()
    with torch.inference_mode():
        before.reset(); after.reset()
        for _ in range(20):
            obs = torch.randn(1, 360)
            obs[:, :18:3] = 8.0
            obs[:, 1:18:3] = 0.0
            obs[:, 36:54] = torch.tensor([0., 0., -1.]).repeat(6)
            torch.testing.assert_close(before(obs), after(obs), rtol=5e-5, atol=5e-5)
