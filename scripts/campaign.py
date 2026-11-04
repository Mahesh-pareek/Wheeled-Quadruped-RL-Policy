#!/usr/bin/env python3
"""Run the S1 to S5 sprint stages unattended, one seed per GPU.

Each stage trains every seed in parallel, tests the newest checkpoints with
``eval_dash.py``, and warm-starts the next stage from the best one. A missed target
is logged and the campaign carries on. It stops early only on serious failure: every
seed crashing, or flat speed under 1.5 m/s after S1.

Run inside the team container, on a GPU node. Progress lives in
``logs/campaign/<id>/`` (``state.json`` and ``report.md``), so resubmitting with the
same id continues where the last job stopped.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

EXPERIMENT = "mjlab/dhav1w/sprint"
LOG_ROOT = REPO / "logs" / "him_rsl_rl"
MIN_FLAT_SPEED = 1.5


@dataclass(frozen=True)
class Stage:
    name: str
    iters: int
    fresh_critic: bool
    scenes: tuple[str, ...]
    payload_kg: float
    com_z: float
    min_flat_speed: float
    min_completion: float


# Warm starts use a fresh critic only where the rewards change.
STAGES = (
    Stage("S1", 750, False, ("flat",), 0.0, 0.0, 3.0, 1.0),
    Stage("S2", 750, True, ("flat",), 10.0, 0.10, 2.9, 1.0),
    Stage("S3", 1250, False, ("flat", "dipbump", "undulate", "waves"), 10.0, 0.14, 2.8, 0.95),
    Stage("S4", 1500, True, ("flat", "dipbump", "undulate", "waves"), 10.0, 0.14, 2.8, 0.90),
    Stage("S5", 1000, False, ("flat", "dipbump", "undulate", "waves"), 10.0, 0.14, 2.8, 0.95),
)


def log(message: str) -> None:
    print(f"[campaign {time.strftime('%H:%M:%S')}] {message}", flush=True)


def write_json(path: Path, value) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2))
    os.replace(tmp, path)


def checkpoints(run_name: str) -> list[Path]:
    """All of a run's checkpoints across its resumes, newest iteration first."""
    found = []
    for path in LOG_ROOT.glob(f"*/*/*/*_{run_name}/model_*.pt"):
        match = re.fullmatch(r"model_(\d+)\.pt", path.name)
        if match:
            found.append((int(match.group(1)), str(path.stat().st_mtime), path))
    return [p for _, _, p in sorted(found, key=lambda x: (x[0], x[1]), reverse=True)]


def train_stage(stage: Stage, args, id_: str, warm_start: Path | None, deadline: float, out_dir: Path) -> dict:
    """Train one seed per GPU in parallel, until done or the deadline."""
    iters = max(int(round(stage.iters * args.iters_scale)), args.min_iters)
    processes = {}
    for gpu, seed in enumerate(args.seeds):
        run = f"mahesh_{id_}_{stage.name.lower()}_seed{seed}"
        env = {
            **os.environ,
            "RUN_NAME": run,
            "TASK": f"xTerra-Mjlab-Velocity-Sprint-Dhav1w-{stage.name}",
            "NUM_ENVS": str(args.num_envs),
            "MAX_ITER": str(iters),
            "DEVICE": f"cuda:{gpu}",
            "EXPERIMENT": EXPERIMENT,
            "LOG_ROOT": str(LOG_ROOT.relative_to(REPO)),
        }
        env.pop("WARM_START", None)
        if warm_start is not None:
            env["WARM_START"] = str(warm_start)
            env["XTERRA_WARM_START_CRITIC"] = "0" if stage.fresh_critic else "1"
        out = open(out_dir / f"{run}.log", "ab")
        processes[run] = (
            subprocess.Popen(
                ["bash", "scripts/pragya/train_resilient.sh", "--seed", str(seed)],
                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True,
            ),
            out,
        )
        log(f"{stage.name}: started {run} on cuda:{gpu}, {iters} iterations")

    truncated = False
    while any(p.poll() is None for p, _ in processes.values()):
        if time.time() > deadline:
            truncated = True
            log(f"{stage.name}: time share used, stopping training at the newest checkpoints")
            for process, _ in processes.values():
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
            time.sleep(15)
            for process, _ in processes.values():
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
            break
        time.sleep(10)
    outcome = {}
    for run, (process, out) in processes.items():
        out.close()
        outcome[run] = process.wait()
        log(f"{stage.name}: {run} exit code {outcome[run]}")
    return {"iters": iters, "truncated": truncated, "exit_codes": outcome}


def evaluate_stage(stage: Stage, args, id_: str, out_dir: Path) -> dict | None:
    """Screen each seed's newest checkpoints, then confirm the winner with more runs."""
    import eval_dash

    candidates = []
    for seed in args.seeds:
        run = f"mahesh_{id_}_{stage.name.lower()}_seed{seed}"
        for path in checkpoints(run)[: args.eval_candidates]:
            try:
                report = eval_dash.evaluate(
                    str(path), stage.scenes, args.eval_runs, args.eval_workers,
                    stage.payload_kg, stage.com_z,
                )
            except Exception as e:  # noqa: BLE001 - one bad file must not end the campaign
                log(f"{stage.name}: could not evaluate {path}: {e}")
                continue
            summary = report["summary"]
            log(f"{stage.name}: {path.parent.name}/{path.name} {json.dumps({k: summary[k] for k in ('falls', 'self_contact_runs', 'completion', 'median_time_s', 'flat_median_speed_mps')})}")
            candidates.append({"path": str(path), "seed": seed, "summary": summary})
    if not candidates:
        return None
    candidates.sort(key=lambda c: eval_dash.selection_key(c["summary"]))
    best = candidates[0]
    confirm = eval_dash.evaluate(
        best["path"], stage.scenes, args.confirm_runs, args.eval_workers,
        stage.payload_kg, stage.com_z, seed=11,
    )
    write_json(out_dir / f"{stage.name}_best_dash.json", confirm)
    return {"best": best["path"], "seed": best["seed"], "summary": confirm["summary"], "candidates": candidates}


def targets_missed(stage: Stage, summary: dict) -> list[str]:
    missed = []
    if summary["self_contact_runs"]:
        missed.append(f"{summary['self_contact_runs']} runs with self-contact (target 0)")
    if summary["completion"] < stage.min_completion:
        missed.append(f"completion {summary['completion']:.0%} (target {stage.min_completion:.0%})")
    flat = summary["flat_median_speed_mps"]
    if flat is not None and flat < stage.min_flat_speed:
        missed.append(f"flat speed {flat:.2f} m/s (target {stage.min_flat_speed})")
    if summary["stance_error_m"] is not None and summary["stance_error_m"] > 0.02:
        missed.append(f"stance error {summary['stance_error_m'] * 100:.1f} cm (target 2)")
    if stage.name != "S1" and (summary["yaw_rms_at_3mps"] is None or summary["yaw_rms_at_3mps"] > 0.15):
        missed.append(f"yaw RMS at 3 m/s: {summary['yaw_rms_at_3mps']} (target 0.15)")
    return missed


def write_report(path: Path, state: dict) -> None:
    lines = [f"# Campaign {state['id']}", "", f"Status: **{state['status']}**", ""]
    if state.get("stop_reason"):
        lines += [f"Stopped early: {state['stop_reason']}", ""]
    lines += [
        "| Stage | Iterations | Cut short | Falls | Self-contact runs | Completion | 100 m time | Flat speed | Best checkpoint |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, done in state["stages"].items():
        if "summary" not in done:
            lines.append(f"| {name} | {done.get('iters', '')} | {done.get('truncated', '')} | no result | | | | | |")
            continue
        s = done["summary"]
        time_s = f"{s['median_time_s']:.1f} s" if s["median_time_s"] else "none finished"
        flat = f"{s['flat_median_speed_mps']:.2f} m/s" if s["flat_median_speed_mps"] is not None else ""
        lines.append(
            f"| {name} | {done['iters']} | {done['truncated']} | {s['falls']}/{s['runs']} | "
            f"{s['self_contact_runs']} | {s['completion']:.0%} | {time_s} | {flat} | `{Path(done['best']).parent.name}/{Path(done['best']).name}` |"
        )
    lines.append("")
    for name, done in state["stages"].items():
        if done.get("missed"):
            lines += [f"{name} missed: " + "; ".join(done["missed"]), ""]
    tmp = path.with_suffix(".tmp")
    tmp.write_text("\n".join(lines))
    os.replace(tmp, path)


def export_final(best: Path, out_dir: Path) -> None:
    """Copy the winner and its contract from the same run. Leaves submission/ alone."""
    final = out_dir / "final"
    final.mkdir(exist_ok=True)
    shutil.copy2(best, final / "final.pt")
    for name in ("deploy.yaml", "agent.yaml"):
        source = best.parent / "params" / name
        if source.exists():
            shutil.copy2(source, final / name)
    log(f"final policy copied to {final}")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="Campaign name. Letters, digits and _ only.")
    parser.add_argument("--stages", default="S1,S2,S3,S4,S5")
    parser.add_argument("--seeds", default="1,2,3", help="One per GPU.")
    parser.add_argument("--num-envs", type=int, default=4096)
    parser.add_argument("--budget-s", type=float, required=True, help="Time left for this job.")
    parser.add_argument("--iters-scale", type=float, default=1.0)
    parser.add_argument("--min-iters", type=int, default=5)
    parser.add_argument("--eval-candidates", type=int, default=2, help="Newest checkpoints per seed.")
    parser.add_argument("--eval-runs", type=int, default=6, help="Screening dashes per scene.")
    parser.add_argument("--confirm-runs", type=int, default=25, help="Winner's dashes per scene.")
    parser.add_argument("--eval-workers", type=int, default=20)
    parser.add_argument("--eval-reserve-s", type=float, default=900.0, help="Kept back per stage for testing.")
    args = parser.parse_args()
    args.seeds = [int(s) for s in args.seeds.split(",")]
    args.stages = args.stages.split(",")
    if not re.fullmatch(r"[A-Za-z0-9_]+", args.id):
        parser.error("--id may only use letters, digits and _")
    return args


def main() -> int:
    args = parse_args()
    start = time.time()
    out_dir = REPO / "logs" / "campaign" / args.id
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = out_dir / "state.json"
    state = (
        json.loads(state_path.read_text())
        if state_path.exists()
        else {"id": args.id, "status": "running", "stages": {}}
    )
    state["status"] = "running"
    state.pop("stop_reason", None)
    stages = [s for s in STAGES if s.name in args.stages]
    todo = [s for s in stages if "summary" not in state["stages"].get(s.name, {})]
    best: Path | None = None
    for stage in stages:
        done = state["stages"].get(stage.name, {})
        if "best" in done:
            best = Path(done["best"])
    log(f"{len(todo)} stages to run, {args.budget_s / 3600:.2f} h budget, seeds {args.seeds}, best so far {best}")

    def save() -> None:
        write_json(state_path, state)
        write_report(out_dir / "report.md", state)

    save()
    for position, stage in enumerate(todo):
        remaining_s = args.budget_s - (time.time() - start) - args.eval_reserve_s * (len(todo) - position)
        if remaining_s < 120:
            state["status"] = "out of time"
            state["stop_reason"] = f"no time left for {stage.name}; resubmit with the same id to continue"
            save()
            log(state["stop_reason"])
            break
        share = stage.iters / sum(s.iters for s in todo[position:])
        result = train_stage(stage, args, args.id, best, time.time() + remaining_s * share, out_dir)
        state["stages"][stage.name] = result
        save()
        if not result["truncated"] and all(code != 0 for code in result["exit_codes"].values()):
            state["status"] = "stopped"
            state["stop_reason"] = f"every seed crashed in {stage.name}"
            save()
            log(state["stop_reason"])
            break
        evaluated = evaluate_stage(stage, args, args.id, out_dir)
        if evaluated is None:
            state["status"] = "stopped"
            state["stop_reason"] = f"no checkpoint from {stage.name} could be evaluated"
            save()
            log(state["stop_reason"])
            break
        result.update(evaluated)
        result["missed"] = targets_missed(stage, evaluated["summary"])
        best = Path(evaluated["best"])
        export_final(best, out_dir)
        save()
        log(f"{stage.name}: best {best}, missed: {result['missed'] or 'nothing'}")
        flat = evaluated["summary"]["flat_median_speed_mps"]
        if flat is not None and flat < MIN_FLAT_SPEED:
            state["status"] = "stopped"
            state["stop_reason"] = f"flat speed {flat:.2f} m/s after {stage.name}, under {MIN_FLAT_SPEED} m/s"
            save()
            log(state["stop_reason"])
            break
    else:
        state["status"] = "finished"
        save()
    log(f"campaign {state['status']}: see {out_dir / 'report.md'}")
    return 0 if state["status"] == "finished" else 1


if __name__ == "__main__":
    raise SystemExit(main())
