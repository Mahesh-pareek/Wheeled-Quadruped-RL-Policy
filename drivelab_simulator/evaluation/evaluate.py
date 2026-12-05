"""Run one short evaluation (or all of them together) on a policy and build its report.

    python drivelab_simulator/evaluation/evaluate.py --list
    python drivelab_simulator/evaluation/evaluate.py braking                 # about 3 minutes
    python drivelab_simulator/evaluation/evaluate.py full --workers 5        # all short tests in one report, about 40 minutes

Every test is a fixed part of the same case list (same commands, terrains and seeds for every policy), so results can be
compared between policies and with the full-protocol reports. Output: one folder per run under drivelab_simulator/eval_runs/ with
REPORT.html (open it in a browser), metrics_all.json (every run's numbers and events) and the figures and clips.
The raw per-run data (data/, spec/, full/) is deleted after the report is built unless --keep-data is given."""
import argparse
import hashlib
import signal
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

LEVEL = ("flat", "grass", "gravel")
SIZES = ("quick",)            # DriveLab keeps the short versions only; the full protocol runs on the batch runner


def _flat_core(c):
    return c["terrain"] == "flat" and c["rep"] == 0


# test -> (title, what it measures, {size: case filter})
TESTS = {
    "commands": ("Command combinations",
                 "Every forward / sideways / turn command on flat, grass, gravel and the 15° and 25° ramps (8 headings): events, "
                 "stability, reaching the command, wobble, erraticness, vibration, jerk, gait, path radius, cost of transport.",
                 {"quick": lambda c: c["block"] == "A1" and c["rep"] == 0 and c["cmd"][1] == 0 and c["cmd"][2] in (-1, 0, 1)
                           or c["block"] == "A2" and c["rep"] == 0 and c["cmd"][1] == 0 and c["cmd"][2] == 0
                           or c["block"] == "A3" and c["rep"] == 0 and c["terrain"] in ("r15_h000", "r15_h180", "r25_h000", "r25_h180") and c["cmd"][1] == 0,
                  "standard": lambda c: c["block"] in ("A1", "A2", "A3") and c["rep"] == 0,
                  "full": lambda c: c["block"] in ("A1", "A2", "A3")}),
    "braking": ("Braking",
                "Brakes to zero and straight into reverse from every speed on every terrain, plus brakes after a 14 s run-up.",
                {"quick": lambda c: c["block"] in ("E", "El") and _flat_core(c),
                 "standard": lambda c: c["block"] in ("E", "El") and c["rep"] == 0,
                 "full": lambda c: c["block"] in ("E", "El")}),
    "payload": ("16 payload settings",
                "No load, 5 to 12 kg rigid loads at the corners and up high, water, a loose box and a sandbag.",
                {"quick": lambda c: c["block"] == "B" and c["terrain"] == "flat" and c["payload"] in ("P0", "P2", "P3", "P4", "P13", "P14", "P15"),
                 "standard": lambda c: c["block"] == "B" and c["terrain"] in ("flat", "grass"),
                 "full": lambda c: c["block"] == "B"}),
    "latency": ("Latency",
                "Delay on the motor commands (0 to 40 ms) and on the sensor readings (5 to 20 ms).",
                {"quick": lambda c: c["block"] in ("C", "Cs") and c["terrain"] == "flat" and (c["latency"] in (0, 10, 40) or c["block"] == "Cs"),
                 "standard": lambda c: c["block"] in ("C", "Cs") and c["terrain"] in ("flat", "grass"),
                 "full": lambda c: c["block"] in ("C", "Cs")}),
    "pushes": ("Pushes",
               "0.1 s shoves of 150, 200, 250 and 300 N at 48 points on the body, while accelerating, cruising and braking.",
               {"quick": lambda c: c["block"] == "D" and c["terrain"] == "flat" and c["push"]["phase"] == "cruising" and c["push"]["height"] == "centre"
                         and c["cmd"][0] in (0, 4) and c["push"]["force"] == 250,
                "standard": lambda c: c["block"] == "D" and c["terrain"] == "flat" and c["push"]["height"] == "centre",
                "full": lambda c: c["block"] == "D"}),
    "noise": ("Noise build-up",
              "30 s of random driving with and without the training sensor noise; vibration growth over time.",
              {"quick": lambda c: c["block"] == "F" and c["terrain"] == "flat",
               "standard": lambda c: c["block"] == "F" and c["rep"] == 0,
               "full": lambda c: c["block"] == "F"}),
    "dash": ("100 m dashes",
             "A scripted 100 m dash on every terrain: time, top speed, where the robot really went, side-view strips.",
             {"quick": lambda c: c["block"] == "G" and c["terrain"] in ("flat", "grass", "gravel"),
              "standard": lambda c: c["block"] == "G" and (c["terrain"] in LEVEL or c["terrain"].endswith("h000") or c["terrain"].endswith("h180")),
              "full": lambda c: c["block"] == "G"}),
    "tilt": ("Filtered tilt",
             "The same commands with the gravity reading taken from a simple attitude filter instead of the true tilt.",
             {"quick": lambda c: c["block"] == "H" and c["terrain"] == "flat",
              "standard": lambda c: c["block"] == "H" and c["terrain"] in ("flat", "grass"),
              "full": lambda c: c["block"] == "H"}),
    "terrain": ("Terrain features and changes",
                "Holes and bumps, a change of surface within one world (grass, low friction), concave and convex runways, step waves "
                "and holes on a 15° ramp (protocol v3), with the terrain-change analysis.",
                {"quick": lambda c: (c["block"] == "I" and c["terrain"] in ("pot_down6_dense", "pot_up6_sparse") and c["cmd"] == [3.0, 0.0, 0.0])
                          or (c["block"] == "J" and c["terrain"] in ("tr_flat_grass", "tr_flat_ice") and c["cmd"][0] in (3.0, 5.0))
                          or (c["block"] == "K" and c["terrain"] in ("rw_concave10", "rw_convex10") and c["cmd"] == [3.0, 0.0, 0.0] and c["after"][0] == 0)
                          or (c["block"] == "L" and c["terrain"] in ("sq_h6_p15_d50", "sq_h6_var") and c["cmd"][0] == 3.0)
                          or (c["block"] == "M" and c["terrain"] == "rp15_holes_h000" and c["cmd"][0] == 3.0),
                 "standard": lambda c: c["block"] in ("I", "J", "K", "L", "M") and c["cmd"][0] in (3.0, 5.0),
                 "full": lambda c: c["block"] in ("I", "J", "K", "L", "M")}),
    "full": ("Run all short tests (bigger run)",
             "Every short test above, one after another, in one report.",
             {"quick": lambda c: any(TESTS[k][2]["quick"](c) for k in TESTS if k != "full"),
              "standard": lambda c: c["rep"] == 0,
              "full": lambda c: True}),
}
SECONDS_PER_RUN = 20.0          # CPU seconds per run on a laptop core, rough (14 s simulated on average)


def all_cases():
    import cases
    return cases.make()


def plan(test, size):
    flt = TESTS[test][2][size]
    return [c for c in all_cases() if flt(c)]


def listing(workers=6):
    out = []
    for key, (title, what, flts) in TESTS.items():
        sizes = {}
        for s in SIZES:
            cs = plan(key, s)
            sec = sum(c["hold"] + c["brake"] + 1.0 for c in cs) / 14.0 * SECONDS_PER_RUN / max(workers, 1)
            sizes[s] = dict(runs=len(cs), minutes=round(sec / 60 + 2 + 0.02 * len(cs), 1))
        out.append(dict(key=key, title=title, what=what, sizes=sizes))
    return out


def sha8(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:8]


def status(out, **kw):
    f = out / "status.json"
    s = json.loads(f.read_text()) if f.exists() else {}
    s.update(kw, updated=time.time())
    tmp = out / "status.json.tmp"
    tmp.write_text(json.dumps(s))
    os.replace(tmp, f)


def stage(out, name, args, env, log):
    status(out, stage=name)
    log.write(f"\n=== {name}: {' '.join(args)}\n")
    log.flush()
    r = subprocess.run([sys.executable, "-u", *args], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise RuntimeError(f"stage {name} failed (exit {r.returncode}); see {out / 'run.log'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("test", nargs="?", choices=list(TESTS))
    ap.add_argument("--size", default="quick", choices=SIZES)
    ap.add_argument("--policy", default=str(ROOT / "submission" / "final.pt"))
    ap.add_argument("--name", default=None, help="label for the report (default: the policy's folder name)")
    ap.add_argument("--out", default=None, help="output folder (default: drivelab_simulator/eval_runs/<time>_<test>_<size>_<name>)")
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) // 2)))
    ap.add_argument("--clips", type=int, default=None, help="largest number of video clips (default 40, full size 400)")
    ap.add_argument("--keep-data", action="store_true", help="keep the raw per-run data after the report is built")
    ap.add_argument("--resume", default=None, help="continue a stopped or interrupted evaluation folder (finished runs are kept)")
    ap.add_argument("--list", action="store_true", help="print the tests with their run counts and exit")
    ap.add_argument("--list-json", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.list_json:
        print(json.dumps(listing(a.workers)))
        return
    if a.resume:
        out = Path(a.resume).resolve()
        st = json.loads((out / "status.json").read_text())
        a.test, a.size, a.policy, a.name = st["test"], st["size"], st["policy"], st["name"]
    if a.list or not a.test:
        for t in listing(a.workers):
            print(f"{t['key']:9s} {t['title']}\n          {t['what']}\n          " +
                  "   ".join(f"{s}: {v['runs']} runs, ~{v['minutes']:.0f} min" for s, v in t["sizes"].items()))
        return
    policy = Path(a.policy).expanduser().resolve()
    if not (policy.is_file() and (policy.parent / "deploy.yaml").is_file()):
        raise SystemExit(f"need a policy file with deploy.yaml next to it: {policy}")
    name = a.name or (policy.parent.parent.name if policy.parent.name == "submission" else policy.parent.name) or policy.stem
    if not a.resume:
        out = Path(a.out) if a.out else HERE.parent / "eval_runs" / f"{time.strftime('%Y%m%d_%H%M%S')}_{a.test}_{a.size}_{name}"
        out = out.resolve()
        out.mkdir(parents=True, exist_ok=False)
    cs = plan(a.test, a.size)
    (out / "selection.json").write_text(json.dumps([c["id"] for c in cs]))
    side = [p for p in (policy.parent / "policy.json", policy.parent.parent / "policy.json") if p.is_file()]   # optional: speed bands
    cfg = json.loads(side[0].read_text()) if side else {"bands": []}
    cfg.update(pr=cfg.get("pr", name), label=f"{name}: {TESTS[a.test][0]} ({a.size})", commit=sha8(policy))
    (out / "policy.json").write_text(json.dumps(cfg))
    env = dict(os.environ, EVAL_ROOT=str(ROOT), POLICY_FILE=str(policy), POLICY_JSON=str(out / "policy.json"), RESDIR=str(out),
               CLIP_CAP=str(a.clips if a.clips is not None else (400 if a.size == "full" else 40)), MPLBACKEND="Agg",
               JITOPT="0", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", AXES_AUDIT=str(out / "axes_audit.txt"))
    status(out, test=a.test, size=a.size, title=TESTS[a.test][0], policy=str(policy), name=name, total=len(cs),
           blocks=dict(Counter(c["block"] for c in cs)), pid=os.getpid(), state="running", error=None)
    if not a.resume:
        status(out, started=time.time())
    w = str(a.workers)
    t0 = time.time()

    def on_term(*_):
        raise KeyboardInterrupt("stopped")
    signal.signal(signal.SIGTERM, on_term)
    with open(out / "run.log", "a") as log:
        log.write(f"{TESTS[a.test][0]}, size {a.size}: {len(cs)} runs on {a.workers} workers; policy {policy}\n")
        try:
            stage(out, "simulating", [str(HERE / "worker.py"), w, "1e9"], env, log)
            stage(out, "video clips", [str(HERE / "clips.py"), w, "1e9"], env, log)
            stage(out, "report", [str(HERE / "report.py"), w], env, log)
            stage(out, "full report", [str(HERE / "report_full.py"), w], env, log)
            if any(c["block"] in ("A1", "El") and c["terrain"] == "flat" for c in cs):
                stage(out, "gait shapes", [str(HERE / "fig_gaitshape.py")], env, log)
            stage(out, "final page", [str(HERE / "build_final.py"), str(out)], env, log)
            final = next(out.glob("PR*_FINAL_REPORT.html"))
            final.rename(out / "REPORT.html")
            if not a.keep_data:
                for d in ("data", "spec", "full", "claims"):
                    shutil.rmtree(out / d, ignore_errors=True)
            done = len(list((out / "done").iterdir())) if (out / "done").exists() else 0
            status(out, state="finished", stage="done", finished=time.time(), done=done, minutes=round((time.time() - t0) / 60, 1),
                   report="REPORT.html")
            log.write(f"\nfinished in {(time.time() - t0) / 60:.1f} min: {out / 'REPORT.html'}\n")
            print(out / "REPORT.html")
        except BaseException as e:  # noqa: BLE001  (also Ctrl+C / stop from the browser)
            status(out, state="failed" if not isinstance(e, KeyboardInterrupt) else "stopped", error=str(e), finished=time.time())
            log.write(f"\n{type(e).__name__}: {e}\n")
            raise


if __name__ == "__main__":
    main()
