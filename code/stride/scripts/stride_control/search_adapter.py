"""Seeded gait-adapter search using fixed physics and explicit safety rejection.

Search episodes are optimization data, not held-out validation. Every trial keeps
its configuration, metrics and hashes; each generation retains its best package.
"""
import argparse
import json
import shutil
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import torch

from speed_campaign import ROOT, candidate, run_one, sc, sha
from team_dash import run_team
from sprint_search import package as sprint_candidate


KEYS = ("front_thigh_scale", "rear_thigh_scale", "front_calf_scale", "rear_calf_scale",
        "wheel_gain", "command_gain", "front_thigh_bias", "rear_thigh_bias",
        "front_calf_bias", "rear_calf_bias", "hip_bias", "hip_gain")
SIGMA = np.array([.045, .045, .045, .045, .09, .055, .015, .015, .012, .012, .003, .055])
LOW = np.array([1., 1., 1., 1., 1.0, 1.05, -.18, -.18, -.12, -.12, -.01, .65])
HIGH = np.array([1.8, 1.8, 1.8, 1.8, 1.9, 1.48, .04, .04, .06, .06, .05, 1.35])


def vector(config):
    adapter = config["adapter"]
    return np.array([
        *[adapter.get(joint + "_gain", 1.) * adapter.get(side + "_" + joint + "_scale", 1.)
          for joint in ("thigh", "calf") for side in ("front", "rear")],
        adapter.get("wheel_gain", 1.), adapter.get("command_gain", 1.),
        *[adapter.get(joint + "_bias", 0.) + adapter.get(side + "_" + joint + "_bias", 0.)
          for joint in ("thigh", "calf") for side in ("front", "rear")],
        adapter.get("hip_bias", 0.), adapter.get("hip_gain", 1.)])


def config(values):
    # Explicitly replace inherited global terms; front/rear values are absolute.
    return {"adapter": dict(thigh_gain=1., calf_gain=1., thigh_bias=0., calf_bias=0.,
                            **dict(zip(KEYS, map(float, values))))}


def make_candidate(source, destination, cfg, sprint_only):
    return (sprint_candidate(source, destination, cfg["adapter"]) if sprint_only
            else candidate(source, destination, cfg))


def evaluate(source, work, trial, values, jobs, sprint_only=False):
    torch.set_num_threads(1)
    cfg = config(values)
    rows = []
    with tempfile.TemporaryDirectory(prefix=f"trial_{trial:05d}_", dir=work) as temporary:
        policy = make_candidate(source, Path(temporary) / "package", cfg, sprint_only)
        manifest = json.loads(policy.with_name("manifest.json").read_text())
        for job in jobs:
            row = (run_team(policy, job, Path(temporary) / job["name"])
                   if job.get("protocol") == "team" else run_one(policy, job))
            if job.get("endurance_gate"):
                row["accepted_dash"] = bool(not row["fell"] and not row.get("lost_lane")
                    and row["elapsed_sim_s"] >= job["duration"] - .001
                    and row["useful_progress_m"] >= 100.)
                row["dash_avg_v"] = row["useful_progress_m"] / max(row["elapsed_sim_s"], 1e-9)
            # This ephemeral package is exactly reconstructible from the config.
            row.pop("policy")
            rows.append(row)
            if not row["accepted_dash"]:
                break
    valid = len(rows) == len(jobs) and all(row["accepted_dash"] for row in rows)
    speeds = [row["steady_forward_world_mps"] for row in rows]
    if valid:
        score = (min(speeds) + .10 * np.mean(speeds)
                 + .04 * min(row["dash_avg_v"] for row in rows)
                 - .035 * max(row["max_abs_y"] for row in rows))
    else:
        score = -100. + min(row["useful_progress_m"] for row in rows) / 100.
    return dict(trial=trial, config=cfg, vector=list(map(float, values)), score=float(score),
                valid=valid, manifest=manifest, runs=rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("submission"))
    parser.add_argument("--initial", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--generations", type=int, default=8)
    parser.add_argument("--population", type=int, default=40)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--seed", type=int, default=854211)
    parser.add_argument("--resume-from", type=Path)
    parser.add_argument("--team-check", action="store_true")
    parser.add_argument("--qualification-stress", action="store_true",
                        help="Add endurance and two formerly failing team cases to optimization")
    parser.add_argument("--bounds", type=Path,
                        help="Explicit lower, upper and sigma arrays in the documented parameter order")
    parser.add_argument("--sprint-only", action="store_true",
                        help="Optimize a raw sprint actor; separate integration and terrain qualification remain required")
    args = parser.parse_args()
    if args.population < 8 or args.generations < 1:
        raise ValueError("Use at least eight candidates and one generation")
    torch.set_num_threads(1)
    args.source = args.source.resolve()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    work = args.out / "scratch"
    work.mkdir()
    jobs = [sc._job(f"search_nominal_{command:g}", "dash", command, 25., stand=0., ramp=0.,
                    steer=False, stop_at_x=100.) for command in (8.5, 9.5)]
    jobs.append(sc._job("search_jitter_9411", "dash", 8.5, 30., stand=0., ramp=0.,
                       steer=False, stop_at_x=100., seed=9411, initial_joint_jitter=.01))
    if args.team_check:
        jobs.append(dict(name="search_team_cmd8.5", protocol="team", cmd_vx=8.5, seed=9417))
    if args.qualification_stress:
        jobs.append(sc._job("search_endurance_30s", "dash", 9.5, 30., stand=0., ramp=0.,
            steer=False, stop_at_x=1000., endurance_gate=True))
        for command in (8., 8.5):
            jobs.append(dict(name=f"development_dash_cmd{command:g}_0kg", protocol="team",
                             cmd_vx=command, seed=42))
    sc._scene_path("flat")
    initial = json.loads(args.initial.read_text())
    initial = initial.get("config", initial)
    mean = vector(initial)
    bounds = json.loads(args.bounds.read_text()) if args.bounds else {}
    low, high = np.asarray(bounds.get("lower", LOW)), np.asarray(bounds.get("upper", HIGH))
    initial_sigma = np.asarray(bounds.get("sigma", SIGMA))
    if any(a.shape != (len(KEYS),) or not np.isfinite(a).all() for a in (low, high, initial_sigma)):
        raise ValueError("Bounds must contain twelve finite values per array")
    if not ((low < high).all() and (initial_sigma > 0).all() and (mean >= low).all() and (mean <= high).all()):
        raise ValueError("Invalid bounds, sigma or initial adapter")
    sigma = initial_sigma.copy()
    best_vector, best = mean.copy(), None
    rng = np.random.default_rng(args.seed)
    start_generation = 0
    if args.resume_from:
        previous = json.loads((args.resume_from / "metadata.json").read_text())
        if previous.get("sprint_only", False) != args.sprint_only:
            raise ValueError("Resume policy composition differs")
        if previous["seed"] != args.seed or previous["population"] != args.population or previous["source_sha256"] != sha(args.source / "final.pt") or previous["jobs"] != json.loads(json.dumps(jobs)):
            raise ValueError("Resume seed, population or source policy differs")
        prior_bounds = previous.get("bounds", dict(lower=LOW.tolist(), upper=HIGH.tolist(), sigma=SIGMA.tolist()))
        if prior_bounds != dict(lower=low.tolist(), upper=high.tolist(), sigma=initial_sigma.tolist()):
            raise ValueError("Resume parameter bounds differ")
        completed = max(args.resume_from.glob("generation_*.json"))
        state = json.loads(completed.read_text())
        start_generation = state["generation"] + 1
        mean, sigma = np.array(state["mean"]), np.array(state["sigma"])
        best = json.loads((args.resume_from / "best.json").read_text())
        best_vector = np.array(best["vector"])
        for _ in range(start_generation):
            rng.standard_normal((args.population, len(KEYS)))
    snapshot = args.out / "source_snapshot"
    snapshot.mkdir()
    for source in (Path(__file__), ROOT / "iterations/stride_control/sprint.py",
                   ROOT / "scripts/stride_control/speed_campaign.py", ROOT / "scripts/stride_control/team_dash.py",
                   ROOT / "scripts/stride_control/sprint_search.py"):
        shutil.copy2(source, snapshot / source.name)
    (args.out / "metadata.json").write_text(json.dumps(dict(
        keys=KEYS, initial=initial, jobs=jobs, seed=args.seed, population=args.population,
        generations=args.generations, source_sha256=sha(args.source / "final.pt"),
        sprint_only=args.sprint_only,
        bounds=dict(lower=low.tolist(), upper=high.tolist(), sigma=initial_sigma.tolist()),
        resume_from=str(args.resume_from) if args.resume_from else None,
        first_generation=start_generation,
        evaluation_sha256=sha(sc.__file__), robot_sha256=sha(sc.SCENE_DIR / "dhav1w.xml"),
        team_harness_sha256={name: sha(ROOT / name) for name in (
            "backtester/runner.py", "backtester/telemetry.py", "backtester/scenario.py",
            "scripts/sim2sim_mujoco_dhav1w.py", "scripts/_actuator.py")}
            if args.team_check or args.qualification_stress else None,
        score="min sustained + .10 mean sustained + .04 min course speed - .035 max lateral offset; reject any unsafe/incomplete dash",
        status="optimization episodes; independent validation required"), indent=2) + "\n")
    started = time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for generation in range(start_generation, args.generations):
            samples = np.clip(rng.normal(mean, sigma, (args.population, len(KEYS))), low, high)
            samples[0], samples[1] = best_vector, mean
            futures = [pool.submit(evaluate, args.source, work, generation * args.population + i,
                                   values, jobs, args.sprint_only) for i, values in enumerate(samples)]
            rows = []
            for future in as_completed(futures):
                row = future.result()
                row["generation"] = generation
                rows.append(row)
                with (args.out / "trials.jsonl").open("a") as stream:
                    stream.write(json.dumps(row, allow_nan=False) + "\n")
            rows.sort(key=lambda row: row["score"], reverse=True)
            if best is None or rows[0]["score"] > best["score"]:
                best = rows[0]
                best_vector = np.array(best["vector"])
            elites = np.array([row["vector"] for row in rows[:max(4, args.population // 5)]])
            mean = .25 * mean + .75 * elites.mean(axis=0)
            sigma = np.maximum(.25 * sigma + .75 * elites.std(axis=0), initial_sigma * .15)
            kept = make_candidate(args.source, args.out / f"generation_{generation:02d}", rows[0]["config"], args.sprint_only)
            report = dict(generation=generation, valid=sum(row["valid"] for row in rows),
                          best_score=best["score"], best_trial=best["trial"],
                          best_sustained=[row["steady_forward_world_mps"] for row in best["runs"]],
                          generation_policy=str(kept.relative_to(ROOT)),
                          mean=list(map(float, mean)), sigma=list(map(float, sigma)),
                          elapsed_s=time.monotonic() - started)
            (args.out / f"generation_{generation:02d}.json").write_text(json.dumps(report, indent=2) + "\n")
            (args.out / "best.json").write_text(json.dumps(best, indent=2) + "\n")
            print(json.dumps(report), flush=True)
    make_candidate(args.source, args.out / "best_package", best["config"], args.sprint_only)


if __name__ == "__main__":
    main()
