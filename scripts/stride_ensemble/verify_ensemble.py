"""Verify the stride-ensemble/version-1 submission against the runs that trained its experts (PR check 1 and 2).

    python scripts/stride_ensemble/verify_ensemble.py

1. submission/agent.yaml is byte-identical to the forward expert's run params/agent.yaml.
2. submission/deploy.yaml == derive_contract(forward run params/deploy.yaml) with only `policy_state` replaced by
   the ensemble's (router, experts, fade). Prints every field that differs from the run's own file.
3. The three expert packages under experts/packages/ act exactly like a fresh export of their run checkpoints
   (forward: iterations/stride_cpg/deploy.py; lateral / spin: the stride-locked code's scripts/stride_control/export.py).
4. submission/final.pt acts exactly like an ensemble rebuilt from those packages (iterations/stride_ensemble/build.py).
5. submission/final_weights.pt holds the three run checkpoints' actor and critic weights unchanged.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from iterations.stride_cpg.deploy import derive_contract, build as build_cpg  # noqa: E402
from iterations.stride_ensemble.build import build as build_ensemble  # noqa: E402

FWD_RUN = ROOT / "runs/stride-cpg_v1/2026-11-27_08-17-10_sprint"
LAT_RUN = ROOT / "runs/stride-locked-gate_v2/2026-11-27_03-54-41_lk_free"
SPN_RUN = ROOT / "runs/stride-locked-bench_v2/2026-11-27_04-47-58_bk_free"
PKG = ROOT / "experts/packages"
SUB = ROOT / "submission"
ok = True


def report(name, good, detail=""):
    global ok
    ok &= bool(good)
    print(f"[{'PASS' if good else 'FAIL'}] {name}{(' - ' + detail) if detail else ''}")


def same_actions(a, b, cmds=((6, 0, 0), (0, .4, 0), (0, 0, .8), (0, 0, 0), (2, .3, 0)), steps=80):
    torch.manual_seed(11)
    worst = 0.0
    for cmd in cmds:
        a.reset(); b.reset()
        for _ in range(steps):
            x = torch.randn(1, 360) * 0.4
            for f in range(6):
                x[0, 3 * f:3 * f + 3] = torch.tensor(cmd, dtype=torch.float32)
            with torch.no_grad():
                worst = max(worst, (a(x) - b(x)).abs().max().item())
    return worst


# 1. agent.yaml
report("agent.yaml byte-identical to the forward run's params/agent.yaml",
       (SUB / "agent.yaml").read_bytes() == (FWD_RUN / "params/agent.yaml").read_bytes())

# 2. deploy.yaml
run_deploy = yaml.safe_load((FWD_RUN / "params/deploy.yaml").read_text())
expected = derive_contract(run_deploy)
sub_deploy = yaml.safe_load((SUB / "deploy.yaml").read_text())
expected["policy_state"] = sub_deploy["policy_state"]
report("deploy.yaml = derive_contract(forward run) + ensemble policy_state", expected == sub_deploy)
print("   ensemble policy_state:", json.dumps(sub_deploy["policy_state"]["experts"]), "fade",
      sub_deploy["policy_state"]["fade_s"], "s")

# 3. expert packages
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    sys_env = {**__import__("os").environ, "PYTHONUTF8": "1"}
    fwd = build_cpg(str(FWD_RUN / "model_1999.pt"), "free")
    report("forward package == fresh export of runs/stride-cpg_v1 sprint model_1999",
           same_actions(torch.jit.load(str(PKG / "forward_stride-cpg-v1/final.pt")), fwd) == 0.0)
    code = ROOT / "experts/stride_locked/code"
    for name, run, ck in (("lateral_stride-locked-gate-v2", LAT_RUN, "model_2950.pt"),
                          ("spin_stride-locked-bench-v2", SPN_RUN, "model_2850.pt")):
        dest = tmp / name
        subprocess.run([sys.executable, "scripts/stride_control/export.py", str(run / ck), str(run / "params"), str(dest),
                        "--tau-i", "20", "--yaw-rate-blend", "1.0"], cwd=code, check=True, env=sys_env,
                       stdout=subprocess.DEVNULL)
        d = same_actions(torch.jit.load(str(PKG / name / "final.pt")), torch.jit.load(str(dest / "final.pt")))
        report(f"{name} package == fresh export of {run.relative_to(ROOT)}/{ck}", d == 0.0, f"max diff {d:g}")

    # 4. ensemble
    out = build_ensemble(PKG / "forward_stride-cpg-v1/final.pt", PKG / "lateral_stride-locked-gate-v2/final.pt",
                         PKG / "spin_stride-locked-bench-v2/final.pt", tmp / "ens",
                         names=("stride-cpg/version-1", "stride-locked-gate_v2", "stride-locked-bench_v2"))
    d = same_actions(torch.jit.load(str(SUB / "final.pt")), torch.jit.load(str(out)))
    report("submission/final.pt == ensemble rebuilt from the three packages", d == 0.0, f"max diff {d:g}")

# 5. final_weights.pt
fw = torch.load(SUB / "final_weights.pt", map_location="cpu", weights_only=False)
for key, run, ck in (("forward", FWD_RUN, "model_1999.pt"), ("lateral", LAT_RUN, "model_2950.pt"), ("spin", SPN_RUN, "model_2850.pt")):
    src = torch.load(run / ck, map_location="cpu", weights_only=False)
    same = all(torch.equal(fw[key][g][k], src[g][k]) for g in ("actor_state_dict", "critic_state_dict") for k in src[g])
    report(f"final_weights.pt[{key}] == {run.relative_to(ROOT)}/{ck} (actor + critic; optimizer dropped)", same,
           "sha256 of source " + hashlib.sha256((run / ck).read_bytes()).hexdigest()[:16])

print("ALL CHECKS:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
