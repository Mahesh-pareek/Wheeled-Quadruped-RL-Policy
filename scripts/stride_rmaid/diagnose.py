"""Diagnostics after the stride_rmaid full runs (evaluation only, no training).

Parts (each skipped if its output folder already exists, so the job can be resubmitted):
  scenes   generate the MJCF scenes the v3 surface and terrain suites need
  swap     team dashes with the control driver exchanged between K and RMA / BOTH
  swap2    the same for the sprint, robust and recovery drivers (K <-> RMA)
  noise    RMA and BOTH team dashes with motor noise switched off
  team     K, IDH and shipped PR #14 team dashes on 9 seeds x 3 commands
  fine     shipped PR #14 on PR #14's fine benchmark
  suites   surface and terrain suites for PR #14, K and IDH

Output: analysis/rmaid/diagnose/<part>/...
"""
import argparse
import csv
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "scripts" / "stride_rmaid"),
                str(ROOT / "scripts" / "stride_control")]
OUT = ROOT / "analysis" / "rmaid" / "diagnose"
RMAID = ROOT / "analysis" / "rmaid"
BENCH = ROOT / "iterations" / "stride_control" / "benchmarks" / "v3"
OLD_SEEDS = [43701, 43703, 43711]
NEW_SEEDS = [43713, 43717, 43719, 43721, 43723, 43729]
COMMANDS = [7.5, 8.0, 8.5]
PY = sys.executable


def say(msg):
    print(f"[diagnose] {msg}", flush=True)


def run_case(policy, job, work, extra=()):
    """team_dash.run_team with optional extra backtester flags."""
    scenario = dict(id=job["name"], category="dash",
                    model="xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
                    cmd_vel=[job["cmd_vx"], 0., 0.], duration_s=30., sim_timestep=.005,
                    terminate_on_safety=True, target_distance_m=100., payload_kg=0.,
                    payload_com_x=0., payload_com_y=0., payload_com_z=.14,
                    friction_scale=1., coverage_bounds_m=[-1., 105., -5., 5.])
    work.mkdir(parents=True, exist_ok=True)
    suite = work / "suite.json"
    suite.write_text(json.dumps(dict(schema_version=3, name="team dash", scenarios=[scenario]), indent=2) + "\n")
    with (work / "execution.log").open("w") as stream:
        subprocess.run([PY, "-m", "backtester", "--policy", str(policy),
                        "--deploy-cfg", str(policy.with_name("deploy.yaml")), "--suite", str(suite),
                        "--mode", "nominal", "--seed", str(job["seed"]), "--out", str(work / "output"), *extra],
                       cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, check=True)
    summary = json.loads(next((work / "output/cases").glob("*/case_summary.json")).read_text())
    m = summary["mission_metrics"]
    trace = list(csv.DictReader(next((work / "output/cases").glob("*/analysis/mission.csv")).open()))
    t = np.array([float(r["time_s"]) for r in trace]); x = np.array([float(r["world_x_m"]) for r in trace])
    dur = min(4., float(t[-1] - t[0]))
    sustained = float((x[-1] - np.interp(t[-1] - dur, t, x)) / max(dur, 1e-9))
    finish = m["finish_100m_s"]
    return dict(name=job["name"], label=job["label"], cmd_vx=job["cmd_vx"], seed=job["seed"],
                accepted_dash=bool(m["safety_pass"] and m["coverage_pass"] and finish and dur >= 3.99),
                dash_time=finish, steady_forward_world_mps=sustained,
                self_collision="self_collision" in m["failure_reasons"],
                failure_reasons=m["failure_reasons"], first_failure_s=m.get("first_failure_s"),
                useful_progress_m=m["useful_progress_m"], max_tilt_deg=m["max_tilt_deg"],
                max_roll_abs_deg=m.get("max_roll_abs_deg"), max_pitch_abs_deg=m.get("max_pitch_abs_deg"),
                max_angular_rate_radps=m.get("max_angular_rate_radps"), lateral_excursion_m=m["lateral_excursion_m"],
                vx_rmse_mps=m.get("vx_rmse_mps"), yaw_rmse_radps=m.get("yaw_rmse_radps"),
                mechanical_energy_abs_J=m.get("mechanical_energy_abs_J"), policy=str(policy.relative_to(ROOT)))


def team_batch(part, policies, seeds, workers, extra=()):
    out = OUT / part
    if (out / "summary.json").exists():
        say(f"{part}: already done"); return
    out.mkdir(parents=True, exist_ok=True)
    jobs = [dict(label=label, name=f"{label}_cmd{c}_s{s}", cmd_vx=c, seed=s)
            for label in policies for c in COMMANDS for s in seeds]
    done = {}
    if (out / "runs.jsonl").exists():
        for line in (out / "runs.jsonl").read_text().splitlines():
            row = json.loads(line); done[row["name"]] = row
    say(f"{part}: {len(jobs)} cases ({len(done)} already done), {workers} workers")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(run_case, policies[j["label"]], j, out / j["label"] / j["name"], extra): j
                   for j in jobs if j["name"] not in done}
        for f in as_completed(futures):
            j = futures[f]
            try:
                row = f.result()
            except Exception as error:  # keep going; record the failure
                row = dict(name=j["name"], label=j["label"], cmd_vx=j["cmd_vx"], seed=j["seed"], error=repr(error))
            done[row["name"]] = row
            with (out / "runs.jsonl").open("a") as stream:
                stream.write(json.dumps(row) + "\n")
            say(f"{part}: {row['name']} accepted={row.get('accepted_dash')} collision={row.get('self_collision')}")
    (out / "summary.json").write_text(json.dumps(dict(runs=list(done.values())), indent=2) + "\n")


def scenes():
    out = OUT / "scenes"
    if (out / "check.json").exists():
        say("scenes: already done"); return
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([PY, "scripts/stride_control/surface_suite.py", "--seed", "42701",
                    "--out", str(out / "surface_suite_regenerated.json")], cwd=ROOT, check=True)
    subprocess.run([PY, "-m", "backtester.terrain_suite", "--tier", "regression", "--split", "holdout",
                    "--out", str(out / "terrain_suite_regenerated.json")], cwd=ROOT, check=True)
    missing = {}
    for name in ("surface_suite", "terrain_suite"):
        suite = json.loads((BENCH / f"{name}.json").read_text())
        missing[name] = sorted({s["model"] for s in suite["scenarios"] if not (ROOT / s["model"]).exists()})
    (out / "check.json").write_text(json.dumps(missing, indent=2) + "\n")
    say(f"scenes: missing after generation {missing}")
    if any(missing.values()):
        raise SystemExit("scene generation incomplete")


SWAPS = {"swap": (("RMA_ctlK", "RMA", "control", "K"), ("BOTH_ctlK", "BOTH", "control", "K"),
                  ("K_ctlRMA", "K", "control", "RMA"), ("K_ctlBOTH", "K", "control", "BOTH")),
         "swap2": (("RMA_spK", "RMA", "sprint", "K"), ("RMA_robK", "RMA", "robust", "K"),
                   ("RMA_recK", "RMA", "recovery", "K"), ("K_spRMA", "K", "sprint", "RMA"),
                   ("K_robRMA", "K", "robust", "RMA"), ("K_recRMA", "K", "recovery", "RMA"))}


def compose_swaps(part="swap"):
    """Each entry: (name, base variant, slot to replace, variant that supplies that slot)."""
    from compose import compose
    made = {}
    for name, base_variant, slot, donor in SWAPS[part]:
        dest = OUT / "policies" / name
        if not (dest / "final.pt").exists():
            slots = {s: RMAID / base_variant / "slots" / f"F_{s}" for s in ("control", "robust", "sprint", "recovery")}
            slots[slot] = RMAID / donor / "slots" / f"F_{slot}"
            compose(ROOT / "lineage/stride_control_v3/submission", slots, dest)
            say(f"composed {name}")
        made[name] = dest / "final.pt"
    return made


def fine_pr14(workers):
    out = OUT / "fine_pr14"
    if (out / "summary.json").exists():
        say("fine: already done"); return
    subprocess.run([PY, "scripts/stride_control/speed_campaign.py", "--policies", "lineage/stride_control_v3/submission/final.pt",
                    "--jobs", str(BENCH / "fine_jobs.json"), "--out", str(out), "--workers", str(workers)],
                   cwd=ROOT, check=True)


def suite_one(label, policy, suite, seed):
    out = OUT / "suites" / f"{label}_{suite}"
    if (out / "metrics.json").exists():
        return label, suite, "already done"
    out.parent.mkdir(parents=True, exist_ok=True)
    with (OUT / "suites" / f"{label}_{suite}.log").open("w") as stream:
        rc = subprocess.run([PY, "-m", "backtester", "--policy", str(policy), "--suite", str(BENCH / f"{suite}.json"),
                             "--seed", str(seed), "--out", str(out)],
                            cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT).returncode
    return label, suite, rc


def suites(policies, workers):
    jobs = [(label, p, s, seed) for label, p in policies.items()
            for s, seed in (("terrain_suite", 43801), ("surface_suite", 43811))]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for f in as_completed([pool.submit(suite_one, *j) for j in jobs]):
            say(f"suites: {f.result()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", nargs="+", default=["scenes", "swap", "noise", "team", "fine", "suites"])
    ap.add_argument("--workers", type=int, default=14)
    args = ap.parse_args()
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    OUT.mkdir(parents=True, exist_ok=True)
    final = {v: RMAID / v / "final" / "final.pt" for v in ("K", "RMA", "IDH", "BOTH")}
    pr14 = ROOT / "lineage/stride_control_v3/submission" / "final.pt"
    if "scenes" in args.parts:
        scenes()
    if "fine" in args.parts:
        fine_pr14(args.workers)
    if "team" in args.parts:
        team_batch("team_more_seeds", {"PR14": pr14, "K": final["K"], "IDH": final["IDH"]}, OLD_SEEDS + NEW_SEEDS,
                   args.workers)
    if "swap" in args.parts:
        team_batch("swap", compose_swaps("swap"), OLD_SEEDS, args.workers)
    if "swap2" in args.parts:
        team_batch("swap2", compose_swaps("swap2"), OLD_SEEDS, args.workers)
    if "noise" in args.parts:
        team_batch("no_motor_noise", {"RMA": final["RMA"], "BOTH": final["BOTH"]}, OLD_SEEDS, args.workers,
                   extra=("--motor-noise-std", "0"))
    if "suites" in args.parts:
        suites({"PR14": pr14, "K": final["K"], "IDH": final["IDH"]}, min(args.workers, 6))
    say("all parts finished")


if __name__ == "__main__":
    main()
