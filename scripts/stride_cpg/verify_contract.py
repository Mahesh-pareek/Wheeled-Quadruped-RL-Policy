"""PR check 1 for a stride-cpg submission: do deploy.yaml / agent.yaml come from the run that trained the weights?

    python scripts/stride_cpg/verify_contract.py <run folder> [submission folder]

1. submission/agent.yaml is byte-identical to <run>/params/agent.yaml.
2. submission/final_weights.pt is byte-identical to the run's checkpoint it names (sha256 printed).
3. submission/deploy.yaml is byte-identical to derive_contract(<run>/params/deploy.yaml), the fixed, scripted
   translation of the run's TRAINING contract into the evaluator's 360-in / 16-out contract
   (iterations/stride_cpg/deploy.py). Every field that differs from the run's file is listed, and
   every field outside that list is checked equal.
Exit code 0 only if all three pass.
"""
import hashlib
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from iterations.stride_cpg.deploy import derive_contract  # noqa: E402

run = Path(sys.argv[1])
sub = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "submission"
ok = True


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


same = (sub / "agent.yaml").read_bytes() == (run / "params" / "agent.yaml").read_bytes()
print(f"[{'PASS' if same else 'FAIL'}] agent.yaml byte-identical to {run.name}/params/agent.yaml")
ok &= same

weights = sha(sub / "final_weights.pt")
match = [p.name for p in run.glob("model_*.pt") if sha(p) == weights]
print(f"[{'PASS' if match else 'FAIL'}] final_weights.pt sha256 {weights[:16]} = {run.name}/{match[0] if match else '?'}")
ok &= bool(match)

run_deploy = yaml.safe_load((run / "params" / "deploy.yaml").read_text())
expected = yaml.safe_dump(derive_contract(run_deploy), sort_keys=False)
same = (sub / "deploy.yaml").read_text() == expected
print(f"[{'PASS' if same else 'FAIL'}] deploy.yaml byte-identical to derive_contract({run.name}/params/deploy.yaml)")
ok &= same


def flat(d, p=""):
    if isinstance(d, dict):
        return {k2: v2 for k, v in d.items() for k2, v2 in flat(v, f"{p}.{k}" if p else str(k)).items()}
    if isinstance(d, list) and d and isinstance(d[0], dict):
        return {k2: v2 for i, v in enumerate(d) for k2, v2 in flat(v, f"{p}[{v.get('name', i)}]").items()}
    return {p: d}


a, b = flat(run_deploy), flat(yaml.safe_load((sub / "deploy.yaml").read_text()))
changed = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
print(f"  derived fields ({len(changed)}), everything else equal to the run's file:")
for k in changed:
    print(f"    {k}: run={a.get(k)!r} -> submission={b.get(k)!r}")
print("CHECK 1:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
