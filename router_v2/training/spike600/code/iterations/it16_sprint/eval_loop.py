#!/usr/bin/env python3
"""In-training checkpoint evaluation for it16. Stdlib only (host python); the
packaging and backtests run through the --wrapper command (e.g. a venv activation script).

    eval_loop.py --run_glob <host glob of the run's log dir> --wrapper <wrapper script>
                 --repo <host repo path> --ref <warm-start ckpt, repo-relative>
                 [--every 250]

For the reference (the warm start) and then every model_N.pt with N % every
== 0, it packages the checkpoint exactly like the submission
(make_submission.py --add_gI 12 --vx 5.5) and runs eval_suite.json, a
full-stick 100 m from standing at 0 and 5 kg, twice: with the training
motor law and with --overspeed-torque coast. Each result lands in
<run>/eval/eval_<N>.json (eval_ref.json for the warm start):

  t100       100 m time per payload (None = not finished)
  safe       every case safe in both runs
  calf_ratio worst calf speed / no-load speed over the nominal cases
  overtravel worst travel past a joint range [rad], nominal cases
  coast_safe both coast cases safe

<run>/eval/best.json keeps the fastest 0 kg checkpoint that is safe in both
runs with calf_ratio <= 1.05. The monitor reads these files.
"""

import argparse
import glob
import json
import os
import subprocess
import sys
import time

CALF_LIMIT = float(os.environ.get("XT_EVAL_CALF_LIMIT", "1.05"))
# it17 evaluates at a higher full-stick command and its own suite.
EVAL_VX = os.environ.get("XT_EVAL_VX", "5.5")
EVAL_SUITE = os.environ.get("XT_EVAL_SUITE", "iterations/it16_sprint/eval_suite.json")


def run_wrapped(wrapper, cmd, log):
    with open(log, "a") as f:
        return subprocess.run([wrapper, "bash", "-c", cmd], stdout=f, stderr=subprocess.STDOUT).returncode


def summarize(bt_dir):
    cases = {}
    for path in glob.glob(os.path.join(bt_dir, "cases", "*", "case_summary.json")):
        d = json.load(open(path))
        m = d.get("mission_metrics") or {}
        cases[d["scenario_id"]] = {
            "t100": m.get("finish_100m_s"), "safe": bool(m.get("safety_pass")),
            "reasons": m.get("failure_reasons"), "calf_ratio": m.get("calf_no_load_ratio_max"),
            "overtravel": m.get("joint_limit_violation_max_rad"),
            "wheel_over_40": m.get("wheel_over_40_radps_fraction"), "cot": m.get("cot_abs")}
    return cases


def evaluate(args, run_dir, ckpt_rel, tag):
    out_rel = os.path.relpath(os.path.join(run_dir, "eval"), args.repo)
    params_rel = os.path.relpath(os.path.join(run_dir, "params"), args.repo)
    pkg_rel = f"{out_rel}/pkg_{tag}"
    log = os.path.join(run_dir, "eval", f"eval_{tag}.log")
    env = "OMP_NUM_THREADS=2 MKL_NUM_THREADS=2"
    cmd = (f"{env} python iterations/it10_heading/make_submission.py {ckpt_rel} {params_rel} pkg_{tag} "
           f"--add_gI 12 --vx {EVAL_VX} --out_root {out_rel} && "
           f"{env} python -m backtester --policy {pkg_rel}/policy.pt --deploy-cfg {pkg_rel}/deploy.yaml "
           f"--suite {EVAL_SUITE} --mode nominal --seed 42 --out {out_rel}/bt_{tag} && "
           f"{env} python -m backtester --policy {pkg_rel}/policy.pt --deploy-cfg {pkg_rel}/deploy.yaml "
           f"--suite {EVAL_SUITE} --mode nominal --seed 42 --out {out_rel}/bt_{tag}_coast "
           f"--overspeed-torque coast")
    rc = run_wrapped(args.wrapper, cmd, log)
    nominal = summarize(os.path.join(run_dir, "eval", f"bt_{tag}"))
    coast = summarize(os.path.join(run_dir, "eval", f"bt_{tag}_coast"))
    res = {"tag": tag, "rc": rc, "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "t100": {k.rsplit("_", 1)[-1]: v["t100"] for k, v in nominal.items()},
           "coast_t100": {k.rsplit("_", 1)[-1]: v["t100"] for k, v in coast.items()},
           "safe": bool(nominal) and all(v["safe"] for v in nominal.values()),
           "coast_safe": bool(coast) and all(v["safe"] for v in coast.values()),
           "calf_ratio": max((v["calf_ratio"] or 0.0) for v in nominal.values()) if nominal else None,
           "overtravel": max((v["overtravel"] or 0.0) for v in nominal.values()) if nominal else None,
           "cases": {"nominal": nominal, "coast": coast}}
    path = os.path.join(run_dir, "eval", f"eval_{tag}.json")
    with open(path + ".tmp", "w") as f:
        json.dump(res, f, indent=1)
    os.replace(path + ".tmp", path)
    return res


def qualifies(res):
    t = res["t100"].get("0kg")
    return (t is not None and res["safe"] and res["coast_safe"]
            and res["calf_ratio"] is not None and res["calf_ratio"] <= CALF_LIMIT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run_glob", required=True)
    ap.add_argument("--wrapper", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--ref", required=True, help="warm-start checkpoint, repo-relative")
    ap.add_argument("--every", type=int, default=250)
    ap.add_argument("--poll_s", type=float, default=30)
    args = ap.parse_args()

    def log(msg):
        print(f"[eval {time.strftime('%H:%M:%S')}] {msg}", flush=True)

    while True:
        dirs = glob.glob(args.run_glob)
        if dirs and os.path.isdir(os.path.join(dirs[0], "params")):
            run_dir = dirs[0]
            break
        time.sleep(args.poll_s)
    os.makedirs(os.path.join(run_dir, "eval"), exist_ok=True)
    log(f"run dir {run_dir}")
    if not os.path.exists(os.path.join(run_dir, "eval", "eval_ref.json")):
        res = evaluate(args, run_dir, args.ref, "ref")
        log(f"ref: t100 {res['t100']} calf {res['calf_ratio']} safe {res['safe']}/{res['coast_safe']}")
    best = None
    while True:
        done = {os.path.basename(p)[5:-5] for p in glob.glob(os.path.join(run_dir, "eval", "eval_*.json"))}
        todo = []
        for p in glob.glob(os.path.join(run_dir, "model_*.pt")):
            n = int(os.path.basename(p)[6:-3])
            if n > 0 and n % args.every == 0 and str(n) not in done and time.time() - os.path.getmtime(p) > 60:
                todo.append((n, p))
        for n, p in sorted(todo):
            res = evaluate(args, run_dir, os.path.relpath(p, args.repo), str(n))
            log(f"model_{n}: t100 {res['t100']} coast {res['coast_t100']} calf {res['calf_ratio']} "
                f"overtravel {res['overtravel']} safe {res['safe']}/{res['coast_safe']} rc {res['rc']}")
            if qualifies(res) and (best is None or res["t100"]["0kg"] < best["t100"]["0kg"]):
                best = res
                with open(os.path.join(run_dir, "eval", "best.json"), "w") as f:
                    json.dump({"model": n, **res}, f, indent=1)
                log(f"new best: model_{n}")
        time.sleep(args.poll_s)


if __name__ == "__main__":
    sys.exit(main())
