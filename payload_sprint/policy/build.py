"""Build final.pt from policy/ and check it against a reference.

    python -I policy/build.py <out dir> [--check final.pt]

1. Every input network and actor must match policy/SHA256SUMS. The sprint (nets/stride_sprint.pt) is checked by
   content instead: its actor MLP must equal final_weights.pt's actor (archive bytes differ between saves).
2. tree.build() assembles PR #28's stability tree (unchanged code) with OVERRIDES below.
3. TorchScript debug members are stripped (as PR #28's builder), deploy.yaml is copied.
4. The rebuilt policy and the reference are replayed side by side over PR #28's 3,072-step stateful sweep
   (6 episodes x 512 steps: forward ramps 0->9 and 9->0 m/s, sideways 0.4, yaw 0.5, reverse -0.8, a lean episode,
   small noise). The build passes only at max action difference 0.
"""
import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

import torch
import yaml

P = Path(__file__).resolve().parent
ROOT = P.parent
sys.path.insert(0, str(P))
from tree import build  # noqa: E402  (PR #28 stability alternative, verbatim)

# H2: PR #35's sprint gate opened as in PR #35 (threshold 0, recovery confidence 0), sprint weight rises at
# 0.02 per 20 ms call (1 s) instead of 0.05 (0.4 s).
OVERRIDES = {"stride": {"threshold": 0.0, "recovery_confidence_threshold": 0.0, "sprint_rise": 0.02}}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def strip(src: Path, dst: Path) -> None:
    with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_STORED) as zo:
        for info in zi.infolist():
            if not info.filename.endswith(".debug_pkl"):
                zo.writestr(info, zi.read(info.filename), compress_type=zipfile.ZIP_STORED)


def sweep(a, b) -> float:
    """PR #28's stateful replay (02_source/build.py), unchanged."""
    g = torch.Generator().manual_seed(0)
    worst = 0.0
    for ep in range(6):
        a.reset(); b.reset()
        for t in range(512):
            x = 0.02 * torch.randn(1, 360, generator=g)
            vx = 9.0 * t / 511 if ep % 2 == 0 else 9.0 * (1 - t / 511)
            vy = 0.4 if ep == 2 else 0.0
            wz = 0.5 if ep == 3 else 0.0
            if ep == 4 and t >= 400: vx = -0.8
            for k in range(6):
                x[0, 3 * k:3 * k + 3] = torch.tensor([vx, vy, wz])
                x[0, 36 + 3 * k + 2] = -1.0
                x[0, 342 + 3 * k] = -0.05 if (ep == 5 and 200 <= t < 300) else 0.0
                x[0, 342 + 3 * k + 1] = 0.0; x[0, 342 + 3 * k + 2] = 0.0
            if t % 97 < 4: x[0, 33] = 0.8; x[0, 35] = 0.8
            with torch.no_grad():
                worst = max(worst, float((a(x) - b(x)).abs().max()))
    return worst


def check_inputs() -> int:
    sums = dict(line.split()[::-1] for line in (P / "SHA256SUMS").read_text().splitlines() if line.strip())
    for rel, expected in sums.items():
        assert sha(P / rel) == expected, f"input changed: {rel}"
    actor = torch.load(ROOT / "final_weights.pt", map_location="cpu", weights_only=False)["actor_state_dict"]
    net = torch.jit.load(str(P / "nets/stride_sprint.pt")).state_dict()
    mlp = {k: v for k, v in actor.items() if k.startswith("mlp.")}
    assert len(mlp) == 8 and all(torch.equal(net["expert.core.core." + k[4:]], v) for k, v in mlp.items()), \
        "nets/stride_sprint.pt is not final_weights.pt's actor: run policy/swap_sprint.py final_weights.pt nets/stride_sprint.pt"
    return len(sums)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--check", type=Path, default=ROOT / "final.pt")
    args = ap.parse_args()
    out = args.out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError("build into a directory outside this folder, e.g. /tmp/final-build")
    checked = check_inputs()
    deploy = yaml.safe_load((ROOT / "deploy.yaml").read_text())
    consts = json.loads((P / "clamp_consts.json").read_text())
    torch.set_num_threads(1)
    model = torch.jit.script(build(P / "nets", deploy, consts, OVERRIDES)).eval()
    model.reset()
    out.mkdir(parents=True, exist_ok=True)
    model.save(str(out / "debug.pt")); strip(out / "debug.pt", out / "final.pt"); (out / "debug.pt").unlink()
    shutil.copyfile(ROOT / "deploy.yaml", out / "deploy.yaml")
    error = sweep(torch.jit.load(str(out / "final.pt")), torch.jit.load(str(args.check)))
    result = {"stateful_replay_steps": 3072, "max_action_difference": error, "inputs_hash_checked": checked,
              "sprint_matches_final_weights": True, "overrides": OVERRIDES,
              "reference_sha256": sha(args.check), "rebuilt_sha256": sha(out / "final.pt")}
    (out / "rebuild_check.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    if error != 0.0:
        raise SystemExit(f"rebuild differs from reference: {error}")


if __name__ == "__main__":
    main()
