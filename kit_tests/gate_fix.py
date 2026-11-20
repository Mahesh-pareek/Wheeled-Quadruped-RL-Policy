"""Re-teach PR #14's traction gate on our drivers' own gait (evaluation + small classifier training only).

Finding (kit_tests/speed_probe.py): in K and IDH the gate's classifiers never reach their 0.9 confidence
threshold, so the sprint driver never drives (0 % of an 8 m/s dash, against 97 % for PR #14). The
classifiers were trained on recordings of PR #14's own drivers; PR #14's augment_traction.py exists
exactly to "append new-gait trajectories" when the drivers change, and our re-run chain skips that step.

Stages (each skips work already done):
  open     compose <V>_open: <V>'s drivers in PR #14's package, gate threshold ~0 and grip cap off,
           so the sprint driver drives everywhere and its gait gets recorded too
  record   drive <V> and <V>_open over PR #14's 16 traction training tracks (mu 0.04-1.0, 0/5 kg, 8 m/s,
           team physics: 5 ms, 1 % motor noise) with the backtester
  train    PR #14 dataset (lineage/stride_control_v3/classifier/dataset.npz) + those 32 drives ->
           augment_traction.py -> train_traction.py (PR #14's own scripts, 3-model ensemble)
  build    <V>_newgate: <V>'s drivers + the retrained classifiers (grip classifiers, gate settings unchanged)
  team     9 team dashes (3 seeds x 7.5/8.0/8.5 m/s) for <V>_newgate
  safety   PR #14's 14 holdout traction tracks (mu 0.06-0.9, 0/5 kg, 8 m/s) for PR14, <V>, <V>_newgate

Usage (inside the container, from the run folder):
  python kit_tests/gate_fix.py --variants K IDH --stages open record train build team safety
"""
import argparse
import copy
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "stride_control"),
                str(ROOT / "scripts" / "stride_rmaid")]
OUT = ROOT / "analysis" / "rmaid" / "gatefix"
RMAID = ROOT / "analysis" / "rmaid"
PARENT = ROOT / "lineage" / "stride_control_v3" / "classifier" / "dataset.npz"
SLOTS = ("control", "robust", "sprint", "recovery")
PY = sys.executable
# recording-only variant: sprint confidence never blocks, low confidence never hands over to recovery
OPEN_GATE = {"threshold": 1e-6, "recovery_confidence_threshold": 0.0, "low_grip_cap": 8.0}


def say(msg):
    print(f"[gatefix {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def package(name, variant, gate=None, classifier=None):
    """compose() then, if asked, patch the gate settings / classifier ensemble and re-export."""
    import torch
    import yaml
    from compose import compose
    from scripts.stride_control.export_traction import build_traction, describe_composition
    dest = OUT / "policies" / name
    if (dest / "final.pt").exists() and (dest / "PATCHED").exists():
        return dest / "final.pt"
    if not (dest / "final.pt").exists():
        compose(ROOT / "lineage/stride_control_v3/submission", {s: RMAID / variant / "slots" / f"F_{s}" for s in SLOTS}, dest)
    if gate or classifier:
        bundle = torch.load(dest / "final_weights.pt", map_location="cpu", weights_only=False)
        if gate:
            bundle["gate"].update(gate)
        if classifier:
            bundle["classifier"]["models"] = torch.load(classifier, map_location="cpu", weights_only=False)["models"]
        model = build_traction(bundle)
        scripted = torch.jit.script(copy.deepcopy(model)).eval()
        g = torch.Generator().manual_seed(8511)
        err = 0.0
        with torch.inference_mode():
            for i in range(128):
                if i % 32 == 0:
                    model.reset(); scripted.reset()
                obs = torch.randn(1, 360, generator=g)
                err = max(err, float((model(obs) - scripted(obs)).abs().max()))
        if err > 1e-5:
            raise ValueError(f"{name}: TorchScript mismatch {err}")
        scripted.reset()
        scripted.save(str(dest / "final.pt"))
        torch.save(bundle, dest / "final_weights.pt")
        contract = yaml.safe_load((ROOT / "lineage/stride_control_v3/submission" / "deploy.yaml").read_text())
        (dest / "deploy.yaml").write_text(yaml.safe_dump(describe_composition(contract, bundle), sort_keys=False))
    (dest / "PATCHED").write_text(json.dumps(dict(variant=variant, gate=gate, classifier=str(classifier)), indent=1))
    say(f"built {name}")
    return dest / "final.pt"


def suite(split, cmd=8.0):
    import traction_data
    p = OUT / (f"traction_{split}.json" if cmd == 8.0 else f"traction_{split}_v{cmd:g}.json")
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        doc = traction_data.build(split)
        for sc in doc["scenarios"]:
            sc["cmd_vel"] = [cmd, 0.0, 0.0]
        p.write_text(json.dumps(doc, indent=2) + "\n")
    return p


def rec_name(name, cmd):
    return name if cmd == 8.0 else f"{name}_v{cmd:g}"


def backtest(policy, suite_path, out, seed, log):
    if (out / "metrics.json").exists():
        return out, "done"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w") as f:
        rc = subprocess.run([PY, "-m", "backtester", "--policy", str(policy), "--deploy-cfg",
                             str(policy.with_name("deploy.yaml")), "--suite", str(suite_path), "--mode", "nominal",
                             "--seed", str(seed), "--out", str(out)], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                            env={**os.environ, "OMP_NUM_THREADS": "1"}).returncode
    return out, rc


def parallel(jobs, workers):
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for f in as_completed([ex.submit(*j) for j in jobs]):
            say(f"  {f.result()}")


def summarise_suite(out):
    rows = []
    for s in sorted((out / "cases").glob("*/case_summary.json")):
        m = json.loads(s.read_text())["mission_metrics"]
        rows.append(dict(case=s.parent.name, safety_pass=m.get("safety_pass"), failures=m.get("failure_reasons"),
                         progress_m=m.get("useful_progress_m"), max_tilt=m.get("max_tilt_deg"),
                         self_collision="self_collision" in (m.get("failure_reasons") or [])))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=["K", "IDH"])
    ap.add_argument("--stages", nargs="+", default=["open", "record", "train", "build", "team", "safety"])
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--record-cmds", nargs="+", type=float, default=[8.0],
                    help="commanded speeds for the recording drives (each is one suite per policy)")
    ap.add_argument("--tag", default="", help="suffix for the gate / policy names of this round, e.g. _v2")
    a = ap.parse_args()
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    OUT.mkdir(parents=True, exist_ok=True)
    V = a.variants
    if "open" in a.stages:
        for v in V:
            package(f"{v}_open", v, gate=OPEN_GATE)
    if "record" in a.stages:
        jobs = []
        for cmd in a.record_cmds:
            s = suite("train", cmd)
            for v in V:
                for name, pol in ((v, RMAID / v / "final" / "final.pt"), (f"{v}_open", OUT / "policies" / f"{v}_open" / "final.pt")):
                    n = rec_name(name, cmd)
                    jobs.append((backtest, pol, s, OUT / "record" / n, 47101, OUT / "record" / f"{n}.log"))
        say(f"record: {len(jobs)} suites")
        parallel(jobs, a.workers)
    if "train" in a.stages:
        empty = OUT / "no_fine_trajectories.json"
        empty.write_text("[]\n")
        for v in V:
            gate_dir = OUT / "gates" / f"{v}{a.tag}"
            if (gate_dir / "gate.pt").exists():
                continue
            ds = OUT / "datasets"
            ds.mkdir(parents=True, exist_ok=True)
            parent = PARENT
            for cmd in a.record_cmds:
                for name in (v, f"{v}_open"):
                    n = rec_name(name, cmd)
                    out = ds / f"{v}{a.tag}__{n}.npz"
                    if not out.exists():
                        subprocess.run([PY, "scripts/stride_control/augment_traction.py", "--parent", str(parent),
                                        "--runs", str(OUT / "record" / n), "--fine-manifest", str(empty), "--out", str(out)],
                                       cwd=ROOT, check=True)
                    parent = out
            subprocess.run([PY, "scripts/stride_control/train_traction.py", "--dataset", str(parent), "--out", str(gate_dir)],
                           cwd=ROOT, check=True)
            say(f"trained classifiers for {v}: {json.loads((gate_dir / 'training.json').read_text())['reports']}")
    if "build" in a.stages:
        for v in V:
            package(f"{v}_newgate{a.tag}", v, classifier=OUT / "gates" / f"{v}{a.tag}" / "gate.pt")
    if "team" in a.stages:
        import diagnose
        out = OUT / "team"
        out.mkdir(parents=True, exist_ok=True)
        jobs = []
        for v in V:
            pol = OUT / "policies" / f"{v}_newgate{a.tag}" / "final.pt"
            for c in diagnose.COMMANDS:
                for sd in diagnose.OLD_SEEDS:
                    job = dict(label=f"{v}_newgate{a.tag}", name=f"{v}_newgate{a.tag}_cmd{c}_s{sd}", cmd_vx=c, seed=sd)
                    if not (out / job["label"] / job["name"] / "row.json").exists():
                        jobs.append((pol, job))
        say(f"team: {len(jobs)} dashes")
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(diagnose.run_case, p, j, out / j["label"] / j["name"]): j for p, j in jobs}
            for f in as_completed(futs):
                j = futs[f]
                try:
                    row = f.result()
                except Exception as e:  # noqa: BLE001
                    row = dict(name=j["name"], label=j["label"], error=repr(e))
                (out / j["label"] / j["name"]).mkdir(parents=True, exist_ok=True)
                (out / j["label"] / j["name"] / "row.json").write_text(json.dumps(row, indent=1))
                say(f"team {row['name']}: accepted={row.get('accepted_dash')} t={row.get('dash_time')} "
                    f"steady={row.get('steady_forward_world_mps')} collision={row.get('self_collision')}")
    if "safety" in a.stages:
        s = suite("holdout")
        pols = {"PR14": ROOT / "lineage/stride_control_v3/submission" / "final.pt"}
        for v in V:
            pols[v] = RMAID / v / "final" / "final.pt"
            pols[f"{v}_newgate{a.tag}"] = OUT / "policies" / f"{v}_newgate{a.tag}" / "final.pt"
        jobs = [(backtest, p, s, OUT / "safety" / n, 47201, OUT / "safety" / f"{n}.log") for n, p in pols.items()]
        say(f"safety: {len(jobs)} suites")
        parallel(jobs, a.workers)
        res = {n: summarise_suite(OUT / "safety" / n) for n in pols}
        (OUT / f"safety_summary{a.tag}.json").write_text(json.dumps(res, indent=1))
    say("finished")


if __name__ == "__main__":
    main()
