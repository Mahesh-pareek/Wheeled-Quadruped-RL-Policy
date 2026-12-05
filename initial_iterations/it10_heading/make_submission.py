"""Package an it10/it11/it12 checkpoint as a submission folder (+ zip).

    python iterations/it10_heading/make_submission.py <model_N.pt> <run_params_dir> <name> \
        [--add_gI 12] [--sym 0.5] [--gate_v0 0.3] [--tau_i 4.0] [--vx 6.0] [--vx_rev 0.5]

Writes submissions/final/<name>/:
  policy.pt          TorchScript, 360-d deploy input -> 16 actions, stateful
                     heading integrator (declared in deploy.yaml policy_state)
  final_weights.pt   the actor/critic checkpoint actually exported (after --add_gI)
  deploy.yaml        stock contract, lin_vel_x set to [-vx_rev, vx]
  agent.yaml, env.yaml
  training/          the source needed to retrain, at repo paths
and submissions/final/<name>.zip.
"""

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from iterations.it10_heading.export_it10 import build, clean_deploy  # noqa: E402
from iterations.it10_heading.features import SCALE_I  # noqa: E402

TRAINING_FILES = [
    "iterations.py",
    "initial_iterations/train.py",
    "initial_iterations/__init__.py",
    "initial_iterations/it10_heading",
    "initial_iterations/it14_hwlimits",
    "initial_iterations/it15_cat",
    "initial_iterations/it16_sprint",
    "initial_iterations/it17_fastcap",
    "initial_iterations/it20_cheetah",
    "initial_iterations/it9_straight",
    "initial_iterations/it7_legs_robust/rewards.py",
    "initial_iterations/it7_legs_robust/__init__.py",
    "initial_iterations/it3_symmetry_yaw/symmetry.py",
    "initial_iterations/it3_symmetry_yaw/rl.py",
    "initial_iterations/it3_symmetry_yaw/__init__.py",
    "initial_iterations/it1_leg_unlock/rl.py",
    "initial_iterations/it1_leg_unlock/__init__.py",
    "initial_iterations/it6_trot/check_teacher.py",
    "initial_iterations/it6_trot/__init__.py",
    "scripts/chain",
]


def add_gain(ck, g):
    w = ck["actor_state_dict"]["mlp.0.weight"]
    for h in range(6):
        w[:, 360 + 2 * h] += w[:, 18 + 3 * h + 2] * 0.25 * g / SCALE_I


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt"); ap.add_argument("params"); ap.add_argument("name")
    ap.add_argument("--add_gI", type=float, default=0.0)
    ap.add_argument("--sym", type=float, default=0.5)
    ap.add_argument("--gate_v0", type=float, default=0.3)
    ap.add_argument("--tau_i", type=float, default=4.0)
    ap.add_argument("--vx", type=float, default=6.0)
    ap.add_argument("--vx_rev", type=float, default=0.5)
    ap.add_argument("--out_root", default=str(ROOT / "submissions" / "final"),
                    help="parent of the package folder (candidates: results/it14_eval/pkgs)")
    a = ap.parse_args()

    out = Path(a.out_root).resolve() / a.name
    if out.exists():
        raise SystemExit(f"{out} exists; pick a new name")
    out.mkdir(parents=True)
    params = Path(a.params)

    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    if a.add_gI:
        add_gain(ck, a.add_gI)
    ck.pop("optimizer_state_dict", None)
    torch.save(ck, out / "final_weights.pt")

    mod, with_feat = build(str(out / "final_weights.pt"), a.sym, a.tau_i, 0.5, a.gate_v0)
    mod.save(str(out / "policy.pt"))

    clean_deploy(params, out, with_feat)
    d = yaml.safe_load(open(out / "deploy.yaml"))
    d["twist_command"]["lin_vel_x"] = [-a.vx_rev, a.vx]
    if with_feat:
        d["policy_state"]["heading_integrator"] = {
            "tau_i_s": a.tau_i, "tau_e_s": 0.5, "speed_gate_v0_v1": [a.gate_v0, 0.8],
            "mirror_symmetrized": a.sym}
    yaml.safe_dump(d, open(out / "deploy.yaml", "w"), sort_keys=False)
    for f in ("agent.yaml", "env.yaml"):
        if (params / f).exists():
            shutil.copy(params / f, out / f)
    if (out / "params").exists():
        shutil.rmtree(out / "params")

    tr = out / "training"
    for rel in TRAINING_FILES:
        src = ROOT / rel
        dst = tr / rel
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "checkpoints", "warm"))
        elif src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dst)

    sha = hashlib.sha256((out / "policy.pt").read_bytes()).hexdigest()
    print(f"[submission] {out}  policy.pt sha256 {sha}")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "export_final.py"), "--check", str(out / "policy.pt")],
                   check=False)
    shutil.make_archive(str(out), "zip", out.parent, a.name)
    print(f"[submission] {out}.zip")
