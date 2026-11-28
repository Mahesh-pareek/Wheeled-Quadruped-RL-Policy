"""Evaluate one policy over a scenario suite and score it.

    python -m scoring.evaluate --policy submission/final.pt --label stride-cpg-v1 --suite standard \
        --drivelab <DriveLab dir> --repo <organisers' repo> [--motor dc|measured|both] [--results scoring/results]

Layout: <results>/<policy id>/<motor>/<scenario>/{meta,metrics,score,timeseries,actuator,scene}.json + replay.bin
        <results>/<policy id>/policy.json, <results>/_scenes/<world>/ (meshes, height fields)
Finished runs are skipped, so a stopped evaluation can be resumed by running the same command.
"""
import argparse
import json
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

from .runner import dumps, run_scenario, sha16
from .scenarios import SCENARIOS, SUITES
from .score import score_policy, score_run

HERE = Path(__file__).resolve().parent


def policy_id(label, path):
    base = re.sub(r"[^A-Za-z0-9_.-]+", "-", label or Path(path).parent.name)
    return f"{base}__{sha16(path)[:8]}"


def rescore(policy_dir, cfg=None):
    """Recompute score.json for every run and policy_score.json (after a weights.json edit)."""
    policy_dir = Path(policy_dir)
    out = {}
    for motor_dir in sorted(p for p in policy_dir.iterdir() if p.is_dir() and p.name in ("dc", "measured")):
        runs = {}
        for run in sorted(p for p in motor_dir.iterdir() if (p / "metrics.json").exists()):
            s = score_run(json.loads((run / "metrics.json").read_text()), json.loads((run / "meta.json").read_text()), cfg)
            (run / "score.json").write_text(dumps(s, indent=1))
            runs[run.name] = s
        out[motor_dir.name] = score_policy(runs, cfg)
    (policy_dir / "policy_score.json").write_text(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--label")
    ap.add_argument("--suite", default="standard", help=f"one of {list(SUITES)} or a comma list of scenarios")
    ap.add_argument("--motor", default="dc", choices=["dc", "measured", "both"])
    ap.add_argument("--drivelab", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--results", default=str(HERE / "results"))
    ap.add_argument("--status", help="write progress JSON here (the web app's job view)")
    ap.add_argument("--notes", default="")
    a = ap.parse_args(argv)
    names = SUITES.get(a.suite) or [s.strip() for s in a.suite.split(",") if s.strip()]
    unknown = [n for n in names if n not in SCENARIOS]
    if unknown:
        raise SystemExit(f"unknown scenarios {unknown}")
    results = Path(a.results)
    pid = policy_id(a.label, a.policy)
    pdir = results / pid
    pdir.mkdir(parents=True, exist_ok=True)
    # keep a copy of the package so the results folder is self-contained
    pkg = pdir / "package"
    pkg.mkdir(exist_ok=True)
    for f in ("final.pt", "deploy.yaml", "agent.yaml", "MODEL_CARD.md"):
        src = Path(a.policy).with_name(f) if f != "final.pt" else Path(a.policy)
        if src.exists() and not (pkg / f).exists():
            shutil.copy2(src, pkg / f)
    info = {"id": pid, "label": a.label or pid, "policy": str(Path(a.policy).resolve()), "sha16": sha16(a.policy),
            "notes": a.notes, "updated": time.strftime("%Y-%m-%d %H:%M:%S")}
    old = json.loads((pdir / "policy.json").read_text()) if (pdir / "policy.json").exists() else {}
    (pdir / "policy.json").write_text(json.dumps({**old, **info}, indent=1))
    motors = ["dc", "measured"] if a.motor == "both" else [a.motor]
    todo = [(m, n) for m in motors for n in names]
    status = {"policy": pid, "total": len(todo), "done": 0, "current": None, "errors": [], "state": "running",
              "started": time.strftime("%H:%M:%S")}

    def write_status():
        if a.status:
            Path(a.status).write_text(json.dumps(status))

    write_status()
    for motor, name in todo:
        out = pdir / motor / name
        status["current"] = f"{motor}/{name}"
        write_status()
        if (out / "score.json").exists():
            status["done"] += 1
            continue
        try:
            run_scenario(a.policy, SCENARIOS[name], out, a.drivelab, a.repo, motor=motor,
                         scenes_root=results / "_scenes", label=a.label)
            s = score_run(json.loads((out / "metrics.json").read_text()), json.loads((out / "meta.json").read_text()))
            (out / "score.json").write_text(dumps(s, indent=1))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            status["errors"].append(f"{motor}/{name}: {e}")
        status["done"] += 1
        write_status()
    rescore(pdir)
    status.update(state="done", current=None, finished=time.strftime("%H:%M:%S"))
    write_status()
    print(f"[score] {pid}: done ({len(status['errors'])} errors)")


if __name__ == "__main__":
    sys.exit(main())
