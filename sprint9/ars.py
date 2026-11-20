"""Augmented Random Search (ARS V2-t, Mania et al. 2018) for the sprint residual (residual.py), with every rollout run
in the scoring simulator itself (backtester, MuJoCo RK4 5 ms, impratio 10, motor noise on).

    python sprint9/ars.py --out <dir> --scratch <node-local dir> --workers 120 --iters 60 --dirs 48 --top 16

Rollout fitness: mean forward speed over t in [T0, T] of a flat dash from rest at cmd 8.5 (less noisy than best-2 s),
minus 6 if it fell / failed safety, minus 0.05 per degree of max tilt above 40. Each +/- pair shares a seed
(common random numbers). The centre policy is scored every iteration on --center-seeds seeds and logged; the best
centre (by mean fitness) is saved as best_W.npy. Everything is logged to <out>/ars.jsonl; theta saved each iteration.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import residual  # noqa: E402


def suite(cmd, dur, payload):
    sc = {"category": "arena", "model": "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
          "cmd_vel": [cmd, 0, 0], "duration_s": dur, "sim_timestep": 0.005, "terminate_on_safety": True, "id": "d"}
    if payload:
        sc["payload_kg"] = payload
    return {"name": "ars", "schema_version": 2, "split": "arena", "scenarios": [sc]}


def rollout(pt, seed, a, tag, keep_obs=False):
    d = Path(a.scratch) / tag
    d.mkdir(parents=True, exist_ok=True)
    sp = d / "suite.json"
    sp.write_text(json.dumps(suite(a.cmd, a.duration, a.payload)))
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    p = subprocess.run([sys.executable, "-m", "backtester", "--policy", str(pt), "--deploy-cfg",
                        str(REPO / "submission/deploy.yaml"), "--suite", str(sp), "--mode", "nominal",
                        "--seed", str(seed), "--out", str(d / "bt"), "--analyze-decim", "1"],
                       cwd=REPO, env=env, capture_output=True, text=True)
    res = {"tag": tag, "seed": seed, "ok": False}
    cs = sorted((d / "bt" / "cases").glob("*/case_summary.json"))
    if cs:
        s = json.load(open(cs[0]))
        rows = list(csv.DictReader(open(cs[0].parent / "analysis" / "timeseries_policy.csv")))
        t = np.array([float(r["t"]) for r in rows])
        v = np.array([float(r["v_x"]) for r in rows])
        m = t >= a.t0
        unsafe = bool(s.get("fell")) or not bool(s.get("safety_pass"))
        vmean = float(v[m].mean()) if m.any() else 0.0
        # if it ended early, the missing time counts as zero speed
        frac = float(min(1.0, (t[-1] - a.t0) / (a.duration - a.t0))) if m.any() else 0.0
        fit = vmean * frac - (6.0 if unsafe else 0.0) - 0.05 * max(0.0, (s.get("max_tilt_deg") or 0) - 40.0)
        res.update(ok=True, fit=fit, vmean=vmean, best2s=s.get("max_sustained_forward_2s_mps"), unsafe=unsafe,
                   tilt=s.get("max_tilt_deg"))
        if keep_obs:
            sp_csv = cs[0].parent / "streams" / "policy.csv"
            if not sp_csv.exists():
                sp_csv = next((cs[0].parent).glob("**/policy.csv"))
            R = list(csv.DictReader(open(sp_csv)))
            O = np.array([[float(r[f"hist_{i}"]) for i in residual.NEWEST] for r in R
                          if float(r["step"]) * 0.02 >= a.t0])
            res["obs"] = O
    else:
        res["err"] = p.stderr[-500:]
        res["fit"] = -20.0
    shutil.rmtree(d, ignore_errors=True)   # job-local scratch only
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--base", default=str(REPO / "submission/final.pt"))
    ap.add_argument("--workers", type=int, default=120)
    ap.add_argument("--iters", type=int, default=60)
    ap.add_argument("--dirs", type=int, default=48)
    ap.add_argument("--top", type=int, default=16)
    ap.add_argument("--nu", type=float, default=0.03, help="exploration noise std on W")
    ap.add_argument("--lr", type=float, default=0.02)
    ap.add_argument("--cmd", type=float, default=8.5)
    ap.add_argument("--duration", type=float, default=18.0)
    ap.add_argument("--t0", type=float, default=6.0)
    ap.add_argument("--payload", type=float, default=0.0)
    ap.add_argument("--center-seeds", type=int, default=4)
    ap.add_argument("--limit-scale", type=float, default=1.0)
    ap.add_argument("--resume", default=None, help="W .npy to start from")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    Path(a.scratch).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    log = open(out / "ars.jsonl", "a")
    pool = ThreadPoolExecutor(a.workers)
    limit = np.array(residual.DEFAULT_LIMIT) * a.limit_scale

    # 1) feature normalisation from baseline rollouts (sprint phase only)
    stats = out / "norm.npz"
    if stats.exists():
        z = np.load(stats)
        mu, sd = z["mu"], z["sd"]
    else:
        base_runs = list(pool.map(lambda s: rollout(a.base, 1000 + s, a, f"norm{s}", keep_obs=True), range(4)))
        O = np.concatenate([r["obs"] for r in base_runs if "obs" in r])
        mu, sd = O.mean(0), np.maximum(O.std(0), 1e-3)
        np.savez(stats, mu=mu, sd=sd)
        print("[ars] baseline", [(round(r["fit"], 3), r.get("best2s")) for r in base_runs], "feat", O.shape, flush=True)
        log.write(json.dumps({"baseline": [{k: v for k, v in r.items() if k != "obs"} for r in base_runs]}) + "\n")

    W = np.load(a.resume) if a.resume else np.zeros((residual.NA, residual.NF))
    best = (-1e9, None)
    cand_dir = out / "cands"
    cand_dir.mkdir(exist_ok=True)

    def make(Wx, tag):
        pt = Path(a.scratch) / f"{tag}.pt"
        residual.build(a.base, pt, Wx, mu, sd, limit)
        return pt

    for it in range(a.iters):
        t0 = time.time()
        deltas = rng.standard_normal((a.dirs,) + W.shape)
        seeds = rng.integers(1, 2**31 - 1, size=a.dirs)
        jobs = []
        for k in range(a.dirs):
            for sgn in (+1, -1):
                jobs.append((W + sgn * a.nu * deltas[k], int(seeds[k]), f"i{it:03d}_{k:02d}{'p' if sgn > 0 else 'm'}"))
        cseeds = [int(s) for s in rng.integers(1, 2**31 - 1, size=a.center_seeds)]
        cjobs = [(W, s, f"i{it:03d}_c{j}") for j, s in enumerate(cseeds)]

        def run(job):
            Wx, s, tag = job
            pt = make(Wx, tag)
            r = rollout(pt, s, a, tag)
            pt.unlink(missing_ok=True)
            return r
        R = list(pool.map(run, jobs + cjobs))
        Rd, Rc = R[:len(jobs)], R[len(jobs):]
        fp = np.array([Rd[2 * k]["fit"] for k in range(a.dirs)])
        fm = np.array([Rd[2 * k + 1]["fit"] for k in range(a.dirs)])
        order = np.argsort(-np.maximum(fp, fm))[:a.top]
        sr = np.concatenate([fp[order], fm[order]]).std() + 1e-6
        step = sum((fp[k] - fm[k]) * deltas[k] for k in order) / (a.top * sr)
        cfit = [r["fit"] for r in Rc]
        cmean = float(np.mean(cfit))
        if cmean > best[0]:
            best = (cmean, W.copy())
            np.save(out / "best_W.npy", W)
        rec = {"it": it, "center_fit": cfit, "center_mean": cmean,
               "center_best2s": [r.get("best2s") for r in Rc], "center_unsafe": [r.get("unsafe") for r in Rc],
               "dir_fit_max": float(max(fp.max(), fm.max())), "dir_fit_med": float(np.median(np.r_[fp, fm])),
               "dir_unsafe": int(sum(bool(r.get("unsafe")) for r in Rd)), "sr": float(sr),
               "W_norm": float(np.linalg.norm(W)), "wall": time.time() - t0,
               "errors": [r.get("err") for r in R if r.get("err")][:2]}
        log.write(json.dumps(rec) + "\n")
        log.flush()
        print(f"[ars it {it}] centre fit {cmean:.3f} best2s {[round(x or 0, 3) for x in rec['center_best2s']]} "
              f"| dirs max {rec['dir_fit_max']:.3f} med {rec['dir_fit_med']:.3f} unsafe {rec['dir_unsafe']} "
              f"| |W| {rec['W_norm']:.3f} | {rec['wall']:.0f}s | best centre {best[0]:.3f}", flush=True)
        W = W + a.lr * step
        np.save(out / f"W_{it:03d}.npy", W)
    if best[1] is not None:
        residual.build(a.base, out / "final_best.pt", best[1], mu, sd, limit)
        print("[ars] wrote", out / "final_best.pt", "centre fit", best[0])


if __name__ == "__main__":
    main()
