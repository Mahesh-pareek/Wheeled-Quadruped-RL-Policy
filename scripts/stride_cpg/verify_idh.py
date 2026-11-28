"""Reproduce and verify the stride-cpg-idh/version-1 submission from the files in this branch.

    python scripts/stride_cpg/verify_idh.py

1. Lineage: the sprint_idh run warm-started from S0 model_2999 (sha256 recorded in its experiment.json) and S0
   model_2999 resumed S0 model_200 (params/agent.yaml load_run / load_checkpoint).
2. submission/final_weights.pt is byte-identical to the run's model_1999.pt.
3. A fresh export of that checkpoint (iterations/stride_cpg/deploy.py + strip_debug) acts exactly like
   submission/final.pt (1000 stateful steps, random observations).
4. deploy.yaml / agent.yaml: scripts/stride_cpg/verify_contract.py (PR check 1).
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
from iterations.stride_cpg.deploy import build  # noqa: E402

RUNS = ROOT / "runs/stride-cpg-idh_v1"
S0A, S0B = RUNS / "2026-11-27_03-35-56_s0_base", RUNS / "2026-11-27_04-34-31_s0_base"
IDH = RUNS / "2026-11-27_21-48-06_sprint_idh"
SUB = ROOT / "submission"
ok = True


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def report(name, good, detail=""):
    global ok
    ok &= bool(good)
    print(f"[{'PASS' if good else 'FAIL'}] {name}{(' - ' + detail) if detail else ''}")


# 1. lineage
exp = json.loads((IDH / "experiment.json").read_text())
report("sprint_idh warm start == S0 model_2999", exp["warm_start_sha256"] == sha(S0B / "model_2999.pt"),
       exp["warm_start_sha256"][:16])
report("sprint_idh trained with XT_VARIANT=IDH", exp["campaign_variables"].get("XT_VARIANT") == "IDH")
s0b = yaml.unsafe_load((S0B / "params/agent.yaml").read_text())   # rsl_rl writes !!python/tuple tags
report("S0 model_2999 resumed S0 model_200",
       s0b.get("resume") and s0b.get("load_run") == S0A.name and s0b.get("load_checkpoint") == "model_200.pt")

# 2. final_weights.pt
report("final_weights.pt byte-identical to sprint_idh model_1999.pt",
       sha(SUB / "final_weights.pt") == sha(IDH / "model_1999.pt"), sha(IDH / "model_1999.pt")[:16])

# 3. final.pt rebuilt from the checkpoint
with tempfile.TemporaryDirectory() as tmp:
    fresh = build(str(IDH / "model_1999.pt"), "free")
    sub = torch.jit.load(str(SUB / "final.pt"))
    torch.manual_seed(7)
    worst = 0.0
    for _ in range(4):
        fresh.reset(); sub.reset()
        for _ in range(250):
            x = torch.randn(1, 360) * 0.5
            with torch.no_grad():
                worst = max(worst, (fresh(x) - sub(x)).abs().max().item())
    report("submission/final.pt == fresh export of model_1999", worst == 0.0, f"max diff {worst:g}")

# 4. contract
rc = subprocess.run([sys.executable, str(ROOT / "scripts/stride_cpg/verify_contract.py"), str(IDH)],
                    cwd=ROOT, capture_output=True, text=True)
report("verify_contract.py (deploy.yaml / agent.yaml from the run's params)", rc.returncode == 0 and "PASS" in rc.stdout,
       rc.stdout.strip().splitlines()[-1] if rc.stdout.strip() else rc.stderr[-200:])

print("ALL CHECKS:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
