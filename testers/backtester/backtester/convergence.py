"""Timestep convergence gate: does a policy's result survive a finer solver step?

The real robot is the limit of the simulation as the step goes to zero. A result
that changes a lot between 5 ms and 0.5 ms is a property of the integrator, not of
the policy, and should not be trusted (Stride v3 at cmd 8.5 measured 8.70 m/s with
RK4 at 5 ms and 6.39 m/s with implicitfast at 5 ms).

This runs the same suite, seed and mode once per timestep and compares every case
against the finest step:

    python -m backtester.convergence --policy ../../submission/final.pt \
        --deploy-cfg ../../submission/deploy.yaml --suite ../../multi_net_policy_training/testing_arena/levels/spd_flat.suite.json \
        --out results/convergence/spd_flat
    # any other backtester flag passes through, e.g. --physics team --action-delay-s 0.01

Writes <out>/dt_<step>/ (ordinary backtester runs), convergence.json and
convergence.md. Exit code 0 = every case converged, 3 = at least one diverged,
1/2 = a run failed or bad arguments.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

from backtester import runner

DEFAULT_TIMESTEPS = (0.005, 0.0025, 0.0005)


def _float(value):
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _bool(value):
    return str(value).strip().lower() == "true"


def _rows(run_dir: Path) -> dict[str, dict]:
    path = run_dir / "summary.csv"
    if not path.is_file():
        raise FileNotFoundError(f"missing {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["case_id"]: row for row in csv.DictReader(handle)}


def compare_case(ref: dict, other: dict, tol: dict) -> list[str]:
    """Reasons ``other`` disagrees with the finest-step ``ref``; empty = converged."""
    reasons = []
    if other.get("status") != "completed" or ref.get("status") != "completed":
        return [f"status {other.get('status')} vs {ref.get('status')}"]
    if _bool(other.get("safety_pass")) != _bool(ref.get("safety_pass")):
        reasons.append(f"safety_pass {other.get('safety_pass')} vs {ref.get('safety_pass')}")
    a, b = (_float(other.get("max_sustained_forward_2s_mps")),
            _float(ref.get("max_sustained_forward_2s_mps")))
    if a is not None and b is not None and abs(b) > 0.2:
        rel = abs(a - b) / abs(b)
        if rel > tol["speed_rel"]:
            reasons.append(f"best-2s speed {a:.2f} vs {b:.2f} m/s ({100 * rel:.1f}%)")
    a, b = _float(other.get("progress_fraction")), _float(ref.get("progress_fraction"))
    if a is not None and b is not None and abs(a - b) > tol["progress_abs"]:
        reasons.append(f"progress {a:.2f} vs {b:.2f}")
    a, b = _float(other.get("finish_time_s") or other.get("finish_100m_s")), \
        _float(ref.get("finish_time_s") or ref.get("finish_100m_s"))
    if (a is None) != (b is None):
        reasons.append(f"finish {a} vs {b}")
    elif a is not None and b is not None and abs(a - b) / b > tol["speed_rel"]:
        reasons.append(f"finish {a:.2f} vs {b:.2f} s")
    for key, label in (("max_roll_abs_deg", "roll"), ("max_pitch_abs_deg", "pitch"),
                       ("max_tilt_deg", "tilt")):
        a, b = _float(other.get(key)), _float(ref.get(key))
        if a is not None and b is not None and abs(a - b) > tol["angle_deg"]:
            reasons.append(f"max {label} {a:.1f} vs {b:.1f} deg")
    a, b = _float(other.get("yaw_rmse_radps")), _float(ref.get("yaw_rmse_radps"))
    if a is not None and b is not None and abs(a - b) > tol["yaw_rmse_abs"]:
        reasons.append(f"yaw RMSE {a:.2f} vs {b:.2f} rad/s")
    return reasons


def _md(report: dict) -> str:
    steps = report["timesteps"]
    lines = [f"# Timestep convergence: {report['suite']}", "",
             f"Policy `{report['policy']}`; reference = finest step {steps[-1]} s; "
             f"tolerances {report['tolerances']}.", "",
             f"**{report['verdict']}** - {report['n_diverged']} of {report['n_cases']} cases diverged.", "",
             "| case | " + " | ".join(f"best-2s @ {s:g}" for s in steps) +
             " | safe @ each | verdict | reasons |",
             "|---|" + "---:|" * len(steps) + "---|---|---|"]
    for case in report["cases"]:
        speeds = " | ".join("-" if v is None else f"{v:.2f}" for v in case["best_2s_mps"])
        safe = "/".join("Y" if s else "N" for s in case["safety_pass"])
        lines.append(f"| {case['case_id']} | {speeds} | {safe} | {case['verdict']} | "
                     f"{'; '.join(case['reasons']) or ''} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--policy", required=True)
    p.add_argument("--suite", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--timesteps", type=float, nargs="+", default=list(DEFAULT_TIMESTEPS),
                   help="Solver steps to compare, any order; the finest is the reference")
    p.add_argument("--speed-rel-tol", type=float, default=0.05,
                   help="Allowed relative change in best-2s speed / finish time (default 5%%)")
    p.add_argument("--progress-tol", type=float, default=0.05)
    p.add_argument("--angle-tol-deg", type=float, default=10.0)
    p.add_argument("--yaw-rmse-tol", type=float, default=0.1)
    p.add_argument("--reuse", action="store_true",
                   help="Resume runs already in <out>/dt_* instead of failing on them")
    args, passthrough = p.parse_known_args(argv)
    for flag in ("--sim-timestep", "--out"):
        if flag in passthrough:
            print(f"[convergence] error: {flag} is set per run by this tool", file=sys.stderr)
            return 2
    steps = sorted({float(s) for s in args.timesteps}, reverse=True)
    if len(steps) < 2 or any(s <= 0 for s in steps):
        print("[convergence] error: need at least two positive timesteps", file=sys.stderr)
        return 2
    out = Path(args.out)
    tol = {"speed_rel": args.speed_rel_tol, "progress_abs": args.progress_tol,
           "angle_deg": args.angle_tol_deg, "yaw_rmse_abs": args.yaw_rmse_tol}

    run_dirs = []
    for step in steps:
        run_dir = out / f"dt_{step:g}"
        cmd = ["--policy", args.policy, "--suite", args.suite, "--sim-timestep", repr(step),
               "--out", str(run_dir), *passthrough]
        if args.reuse and run_dir.exists():
            cmd.append("--resume")
        print(f"[convergence] timestep {step:g} s -> {run_dir}", flush=True)
        code = runner.main(cmd)
        if code != 0:
            print(f"[convergence] run at {step:g} s did not complete (exit {code})", file=sys.stderr)
            return 1
        run_dirs.append(run_dir)

    tables = [_rows(d) for d in run_dirs]
    ref = tables[-1]
    cases = []
    for case_id in ref:
        reasons = []
        for step, table in zip(steps[:-1], tables[:-1]):
            other = table.get(case_id)
            if other is None:
                reasons.append(f"{step:g}s: missing")
                continue
            reasons += [f"{step:g}s: {r}" for r in compare_case(ref[case_id], other, tol)]
        cases.append({
            "case_id": case_id,
            "best_2s_mps": [_float(t.get(case_id, {}).get("max_sustained_forward_2s_mps"))
                            for t in tables],
            "safety_pass": [_bool(t.get(case_id, {}).get("safety_pass")) for t in tables],
            "verdict": "DIVERGED" if reasons else "converged",
            "reasons": reasons,
        })
    n_div = sum(c["verdict"] == "DIVERGED" for c in cases)
    report = {
        "schema_version": 1, "policy": args.policy, "suite": args.suite,
        "timesteps": steps, "reference_timestep": steps[-1], "tolerances": tol,
        "passthrough_args": passthrough, "runs": [str(d) for d in run_dirs],
        "n_cases": len(cases), "n_diverged": n_div,
        "verdict": "CONVERGED" if n_div == 0 else "DIVERGED", "cases": cases,
    }
    runner.json_write(out / "convergence.json", report)
    (out / "convergence.md").write_text(_md(report), encoding="utf-8")
    print(f"[convergence] {report['verdict']}: {n_div}/{len(cases)} cases diverged -> "
          f"{out / 'convergence.md'}", flush=True)
    return 0 if n_div == 0 else 3


if __name__ == "__main__":
    sys.exit(main())
