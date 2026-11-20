"""Run the teammates' test kits on one policy (evaluation only, no training).

Kits (unpacked under kit_tests/, runs/ of the original left out):
  kit_tests/base       xterra_gauntlet from grass_env.zip: grass worlds, gauntlet, ladders, envsuite
  kit_tests/drivelab   drivelab.zip + selfcol.py stand-in

Each policy gets its own copy of the base kit (kit_tests/kit_<label>) with the policy's final.pt and
deploy.yaml in submission/, so every harness (including gauntlet.ladder, which always reads
submission/final.pt) tests that policy and outputs never mix.

Parts (each skips work that already finished, so a job can be resubmitted):
  dash       DriveLab headless 100 m grass dash, with video: 6 worlds x {0 kg @ 7 m/s, 10 kg @ 7 m/s, 0 kg @ 8 m/s}
  gauntlet   every config list under ladders/ + presets baseline/flat/smoke (presets with video)
  envsuite   Env B + C: --quick, then the full list with 2 seeds
  ladders    the escalate-and-bisect ladder specs (slow; optional)

Usage (inside the container):
  python kit_tests/kit_run.py --label K --policy analysis/rmaid/K/final/final.pt --parts dash gauntlet envsuite
  add --smoke for a few short runs only.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent            # .../kit_tests
ROOT = HERE.parent                                 # run folder (/workspace/xterra in the container)
BASE, DL = HERE / "base", HERE / "drivelab"
PY = sys.executable
WORLDS = ["xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"] + [
    f"testbench/scenes/{w}.xml" for w in
    ("g100_pitch_dry", "g100_pitch_wet", "g100_park_wet", "g100_drivelab_grass", "w11_grass_holes")]
DASH_CASES = [(w, 0.0, 7.0) for w in WORLDS] + [(w, 10.0, 7.0) for w in WORLDS] + [(w, 0.0, 8.0) for w in WORLDS]


def say(msg):
    print(f"[kit {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def env():
    e = dict(os.environ)
    e.pop("PYTHONPATH", None)                      # the kit must import its own scripts, not the repo's
    e.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MUJOCO_GL="egl")
    return e


def run(cmd, cwd, log, timeout):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(f"\n$ {' '.join(map(str, cmd))}\n")
        f.flush()
        try:
            return subprocess.run(list(map(str, cmd)), cwd=cwd, env=env(), stdout=f, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            f.write(f"[kit] TIMEOUT after {timeout} s\n")
            return "timeout"


def make_kit(label, policy):
    kit = HERE / f"kit_{label}"
    if not kit.exists():
        shutil.copytree(BASE, kit, ignore=shutil.ignore_patterns("final.pt", "final_weights.pt", "deploy.yaml"))
        shutil.copy2(policy, kit / "submission" / "final.pt")
        shutil.copy2(policy.with_name("deploy.yaml"), kit / "submission" / "deploy.yaml")
        (kit / "POLICY.json").write_text(json.dumps({"label": label, "source": str(policy.relative_to(ROOT)),
                                                     "md5": md5(policy)}, indent=1) + "\n")
        say(f"made {kit.name} from {policy.relative_to(ROOT)}")
    assert md5(kit / "submission" / "final.pt") == md5(policy), "kit policy differs from requested policy"
    return kit


def dash(kit, label, workers, smoke):
    cases = [(WORLDS[0], 0.0, 7.0)] if smoke else DASH_CASES
    jobs = []
    for world, kg, vx in cases:
        name = f"{Path(world).stem}_{kg:g}kg_v{vx:g}" + ("_smoke" if smoke else "")
        od = kit / "runs" / "drivelab_grass" / name
        if (od / "summary.json").exists() and (od / "video.mp4").exists():
            continue
        cmd = [PY, HERE / "dash_wrap.py", kit / "scripts" / "drivelab_grass_dash.py", "--drivelab", DL,
               "--policy", kit / "submission" / "final.pt", "--world", world, "--payload", kg, "--vx", vx,
               "--name", name] + (["--duration", "8"] if smoke else [])
        jobs.append((name, cmd))
    say(f"dash {label}: {len(jobs)} to run")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run, cmd, kit, HERE / "logs" / label / "dash" / f"{n}.log", 3600): n for n, cmd in jobs}
        for f in as_completed(futs):
            n = futs[f]
            s = kit / "runs" / "drivelab_grass" / n / "summary.json"
            v = json.loads(s.read_text()) if s.exists() else {}
            say(f"dash {label} {n}: rc={f.result()} {v.get('verdict')} t100={v.get('t_finish_s')} "
                f"self-col={v.get('self_collisions')} tilt={v.get('max_tilt_deg')}")


def gauntlet_cfgs(kit, smoke):
    lists, specs = [], []
    for f in sorted((kit / "ladders").rglob("*.json")):
        d = json.loads(f.read_text())
        if isinstance(d, list) and d and "name" in d[0]:
            lists += [dict(c, _file=str(f.relative_to(kit))) for c in d]
        else:
            specs.append(f)
    if smoke:
        lists = [c for c in lists if c["name"] == "pitch_dry_0kg_s301"][:1]
    return lists, specs


def gauntlet(kit, label, workers, smoke):
    logd = HERE / "logs" / label / "gauntlet"
    presets = ["smoke"] if smoke else ["baseline", "flat", "smoke"]
    for p in presets:                              # with video
        name = {"baseline": "baseline/baseline_field", "flat": "baseline/flat_plane_100m", "smoke": "smoke/smoke_30m"}[p]
        if not (kit / "runs" / name / "metrics.json").exists():
            rc = run([PY, "-m", "gauntlet.run", "--preset", p, "--jobs", 1], kit, logd / f"preset_{p}.log", 3600)
            say(f"gauntlet {label} preset {p}: rc={rc}")
    cfgs, _ = gauntlet_cfgs(kit, smoke)
    for attempt in (1, 2):
        todo = [c for c in cfgs if not (kit / "runs" / c.get("campaign", "adhoc") / c["name"] / "metrics.json").exists()]
        say(f"gauntlet {label}: {len(todo)} of {len(cfgs)} configs to run (attempt {attempt})")
        if not todo:
            break
        size = max(workers * 2, 1)
        for i in range(0, len(todo), size):
            chunk = [{k: v for k, v in c.items() if k != "_file"} for c in todo[i:i + size]]
            cf = logd / "chunks" / f"a{attempt}_c{i // size:03d}.json"
            cf.parent.mkdir(parents=True, exist_ok=True)
            cf.write_text(json.dumps(chunk))
            # the harness can deadlock when forking workers (kit's own q.sh note), hence the timeout + retry
            rc = run([PY, "-m", "gauntlet.run", "--cfg", cf, "--jobs", min(workers, len(chunk)), "--no-video"],
                     kit, logd / "batch.log", 2400)
            say(f"gauntlet {label}: chunk {cf.name} ({len(chunk)} cfgs) rc={rc}")


def envsuite(kit, label, workers, smoke):
    logd = HERE / "logs" / label / "envsuite"
    pol = kit / "submission" / "final.pt"
    variants = ([("smoke", ["--only", "C_dash100_nominal", "B_speed_vx3", "--seeds", "1"])] if smoke else
                [("quick", ["--quick"]), ("full_s2", ["--seeds", "2"])])
    for name, extra in variants:
        out = kit / "analysis" / "envsuite" / name
        if (out / "runs.csv").exists():
            continue
        rc = run([PY, "-m", "envsuite.suite", "--policy", pol, "--env", "all", "--jobs", workers, "--out", out, *extra],
                 kit, logd / f"{name}.log", 4 * 3600)
        say(f"envsuite {label} {name}: rc={rc}")


def ladders(kit, label, workers):
    _, specs = gauntlet_cfgs(kit, False)
    for f in specs:
        rc = run([PY, "-m", "gauntlet.ladder", "--spec", f, "--jobs", min(workers, 6)], kit,
                 HERE / "logs" / label / "ladders" / f"{f.stem}.log", 3 * 3600)
        say(f"ladder {label} {f.relative_to(kit)}: rc={rc}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--policy", required=True, help="final.pt with deploy.yaml beside it (path relative to the run folder)")
    ap.add_argument("--parts", nargs="+", default=["dash", "gauntlet", "envsuite"])
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    policy = (ROOT / a.policy).resolve()
    kit = make_kit(a.label, policy)
    # skip_parts.json: {"<part>": ["<label>", ...]} -- parts that a separate (CPU-only) job runs for that label.
    # Read at start-up, so a job already running is unaffected.
    skip_file = HERE / "skip_parts.json"
    skip = json.loads(skip_file.read_text()) if skip_file.exists() else {}
    for part in a.parts:
        if a.label in skip.get(part, []):
            say(f"{part} {a.label}: skipped, a separate job runs it (skip_parts.json)")
            continue
        t = time.time()
        if part == "dash":
            dash(kit, a.label, a.workers, a.smoke)
        elif part == "gauntlet":
            gauntlet(kit, a.label, a.workers, a.smoke)
        elif part == "envsuite":
            envsuite(kit, a.label, a.workers, a.smoke)
        elif part == "ladders":
            ladders(kit, a.label, a.workers)
        say(f"{part} {a.label} done in {time.time() - t:.0f} s")
    say("all parts finished")


if __name__ == "__main__":
    main()
