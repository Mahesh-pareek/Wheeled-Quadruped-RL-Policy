"""Adapter-search measurement using the current versioned, team-derived backtester."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def run_team(policy, job, work):
    root = Path(__file__).resolve().parents[2]
    scenario = dict(id=job["name"], category="dash",
        model="xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
        cmd_vel=[job["cmd_vx"], 0., 0.], duration_s=30., sim_timestep=.005,
        terminate_on_safety=True, target_distance_m=100., payload_kg=0.,
        payload_com_x=0., payload_com_y=0., payload_com_z=.14,
        friction_scale=1., coverage_bounds_m=[-1., 105., -5., 5.])
    work.mkdir(parents=True, exist_ok=False)
    suite = work / "suite.json"
    suite.write_text(json.dumps(dict(schema_version=3, name="Mixed-physics optimization case",
                                     scenarios=[scenario]), indent=2) + "\n")
    with (work / "execution.log").open("w") as stream:
        subprocess.run([sys.executable, "-m", "backtester", "--policy", str(policy),
            "--deploy-cfg", str(policy.with_name("deploy.yaml")), "--suite", str(suite),
            "--mode", "nominal", "--seed", str(job["seed"]), "--out", str(work / "output")],
            cwd=root, stdout=stream, stderr=subprocess.STDOUT, check=True)
    summaries = list((work / "output/cases").glob("*/case_summary.json"))
    if len(summaries) != 1:
        raise RuntimeError("Expected one complete team-backtester case")
    summary = json.loads(summaries[0].read_text())
    metrics = summary["mission_metrics"]
    with (summaries[0].parent / "analysis/mission.csv").open() as stream:
        trace = list(csv.DictReader(stream))
    times = np.array([float(row["time_s"]) for row in trace])
    positions = np.array([float(row["world_x_m"]) for row in trace])
    duration = min(4., float(times[-1] - times[0]))
    sustained = float((positions[-1] - np.interp(times[-1] - duration, times, positions)) / max(duration, 1e-9))
    finish = metrics["finish_100m_s"]
    accepted = bool(metrics["safety_pass"] and metrics["coverage_pass"] and finish and duration >= 3.99)
    return dict(name=job["name"], cmd_vx=job["cmd_vx"], job=job,
        protocol="team backtester5ms,impratio10,motor noise1%; last4s world displacement/time",
        policy=str(policy.relative_to(root)), accepted_dash=accepted,
        steady_forward_world_mps=sustained, dash_avg_v=100. / finish if finish else 0.,
        dash_time=finish, fell=not metrics["safety_pass"],
        self_collision="self_collision" in metrics["failure_reasons"],
        fall_reason=",".join(metrics["failure_reasons"]) or None,
        lost_lane=not metrics["coverage_pass"], max_abs_y=metrics["lateral_excursion_m"],
        useful_progress_m=metrics["useful_progress_m"], max_tilt_deg=metrics["max_tilt_deg"],
        mission_success=metrics["mission_success"], mission_failure_reasons=metrics["mission_failure_reasons"],
        max_sustained_forward_2s_mps=metrics["max_sustained_forward_2s_mps"],
        realized_seed=summary["seed"])
