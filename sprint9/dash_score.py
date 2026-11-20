"""Multi-seed flat-dash score for one or more final.pt files (the sprint9 acceptance protocol).

    python sprint9/dash_score.py --out <dir> --seeds 42 43 44 --workers 12 [--cmd 8.5] [--duration 30]
                                 [--sim-timestep 0.005] [--impratio 10] [--payload-kg 0] label=path.pt ...

Per policy and seed: one backtester nominal run (motor noise on, as in the arena), flat ground, from rest.
Reports best-2 s forward speed (backtester's max_sustained_forward_2s_mps), mean vx over the last 10 s, 100 m time,
fall / safety. Summary line per policy: mean and min over seeds. Writes <out>/score.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def one(label, pt, seed, a):
    d = Path(a.out) / f"{label}__s{seed}"
    suite = {"name": "dash", "schema_version": 2, "split": "arena", "scenarios": [{
        "category": "arena", "model": "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
        "cmd_vel": [a.cmd, 0, 0], "duration_s": a.duration, "sim_timestep": a.sim_timestep,
        "terminate_on_safety": True, "id": "dash", **({"payload_kg": a.payload_kg} if a.payload_kg else {})}]}
    d.mkdir(parents=True, exist_ok=True)
    (d / "suite.json").write_text(json.dumps(suite))
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    cmd = [sys.executable, "-m", "backtester", "--policy", str(pt), "--deploy-cfg", a.deploy, "--suite",
           str(d / "suite.json"), "--mode", "nominal", "--seed", str(seed), "--out", str(d / "bt"),
           "--impratio", str(a.impratio)]
    p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True)
    cs = sorted((d / "bt" / "cases").glob("*/case_summary.json"))
    if not cs:
        return {"label": label, "seed": seed, "error": p.stderr[-600:]}
    s = json.load(open(cs[0]))
    ts = cs[0].parent / "analysis" / "timeseries_policy.csv"
    last10 = None
    if ts.exists():
        rows = list(csv.DictReader(open(ts)))
        t_end = float(rows[-1]["t"])
        v = [float(r["v_x"]) for r in rows if float(r["t"]) >= t_end - 10.0]
        last10 = sum(v) / len(v) if v else None
    return {"label": label, "seed": seed, "best2s": s.get("max_sustained_forward_2s_mps"), "last10": last10,
            "finish100": s.get("finish_100m_s"), "fell": s.get("fell"), "safe": s.get("safety_pass"),
            "tilt": s.get("max_tilt_deg"), "fail": s.get("failure_reasons")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--cmd", type=float, default=8.5)
    ap.add_argument("--duration", type=float, default=30.0)
    ap.add_argument("--sim-timestep", type=float, default=0.005)
    ap.add_argument("--impratio", type=float, default=10.0)
    ap.add_argument("--payload-kg", type=float, default=0.0)
    ap.add_argument("--deploy", default=str(REPO / "submission/deploy.yaml"))
    ap.add_argument("policies", nargs="+", help="label=path")
    a = ap.parse_args()
    jobs = [(l, p, s) for l, p in (x.split("=", 1) for x in a.policies) for s in a.seeds]
    with ThreadPoolExecutor(a.workers) as ex:
        R = list(ex.map(lambda j: one(*j, a), jobs))
    out = {}
    for r in R:
        out.setdefault(r["label"], []).append(r)
        print("RUN", json.dumps(r))
    for l, rs in out.items():
        b = [r["best2s"] for r in rs if r.get("best2s") is not None]
        t = [r["last10"] for r in rs if r.get("last10") is not None]
        uns = sum(1 for r in rs if r.get("fell") or not r.get("safe"))
        print(f"SUMMARY {l:28s} best2s mean {sum(b)/max(1,len(b)):.3f} min {min(b, default=0):.3f} | "
              f"last10 mean {sum(t)/max(1,len(t)):.3f} | unsafe {uns}/{len(rs)} | cmd {a.cmd} dt {a.sim_timestep} "
              f"imp {a.impratio} payload {a.payload_kg}")
    Path(a.out, "score.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
