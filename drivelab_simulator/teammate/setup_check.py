#!/usr/bin/env python3
"""DriveLab setup check: run it after installing; every line prints PASS / FAIL / WARN / INFO.

    python drivelab_simulator/teammate/setup_check.py --repo /path/to/xterra_final_submission \
        [--worlds /path/to/scenes] [--policy /path/to/final.pt]

Read-only: it writes nothing; it only loads files and simulates in memory.
  1. Python + packages (mujoco, numpy, torch, pyyaml)
  2. organisers' repo: driver scripts and robot model present and UNMODIFIED (sha256 vs the
     original challenge release)
  3. worlds: every .xml compiles in MuJoCo and stays finite for 0.5 s (robot unpowered)
  4. policy (optional): loads, deploy.yaml next to it, and 2 s of the real DriveLab loop runs;
     prints the real-time factor
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = {  # organisers' xterra_high_speed_challenge release
    "xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml": "bf8c277906ab0d9710fb5b4d85e9466d24ad0eb38d5b3861e52f892baa1e5d40",
    "xterra_loco/mjlab/assets/dhav1w/urdf/dhav1w_rl.urdf": "9da58451ad0a30c7cfe598c430fe4e954acfec0af43b88f48061f744d702a5fb",
    "xterra_loco/mjlab/assets/dhav1w/dhav1w_constants.py": "44cffcf0c7a7229c1863b93ec896a67743e1da5e28ecead26f2a2d2c3257dee0",
    "scripts/sim2sim_mujoco_dhav1w.py": "9efc2cfa5f0a1d692e17db90336cade436541023a4c9d2fa5fc8adb6a9e4bf5c",
    "scripts/_actuator.py": "7bf762cbda235f13ecaaab409913488e7dcd8937e83d080998586234ff9e9220",
    "scripts/_scene_load.py": "aa0d1ffcdd9322bee2b49d8735753956f7cc4cb5ff9b9d2c849a642c4466d9ce",
}
fails = 0


def say(tag, msg):
    global fails
    fails += tag == "FAIL"
    print(f"[{tag}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--worlds", default=None, help="default: <repo>/testbench/scenes")
    ap.add_argument("--policy", default=None)
    a = ap.parse_args()
    repo = Path(a.repo).expanduser().resolve()
    worlds = Path(a.worlds).expanduser() if a.worlds else repo / "testbench" / "scenes"

    # 1 ---------------------------------------------------------------- python + packages
    v = sys.version_info
    say("PASS" if v >= (3, 10) else "FAIL", f"python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    for mod, want in (("mujoco", "3.10.0 tested"), ("numpy", "any 1.26+/2.x"), ("torch", "2.x, CPU is enough"),
                      ("yaml", "pyyaml")):
        try:
            m = importlib.import_module(mod)
            say("PASS", f"{mod} {getattr(m, '__version__', '?')}  ({want})")
        except Exception as e:  # noqa: BLE001
            say("FAIL", f"{mod} missing: {e}  -> pip install -r drivelab_simulator/teammate/requirements.txt")
    if fails:
        sys.exit("fix the packages first")

    # 2 ---------------------------------------------------------------- organisers' repo
    if not (repo / "scripts" / "sim2sim_mujoco_dhav1w.py").is_file():
        say("FAIL", f"{repo} is not the organisers' repo (no scripts/sim2sim_mujoco_dhav1w.py)")
        sys.exit(1)
    for rel, h in ORIGINAL.items():
        p = repo / rel
        if not p.is_file():
            say("FAIL", f"missing {rel}")
            continue
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        say("PASS" if got == h else "WARN", f"{rel} " + ("unmodified (matches the challenge release)" if got == h
                                                         else f"DIFFERS from the challenge release ({got[:12]}...)"))

    # 3 ---------------------------------------------------------------- worlds
    import mujoco
    import numpy as np

    xs = sorted(worlds.glob("*.xml")) if worlds.is_dir() else []
    if not xs:
        say("FAIL", f"no world files in {worlds} (copy worlds/*.xml there)")
    for x in xs:
        try:
            m = mujoco.MjModel.from_xml_path(str(x))
            d = mujoco.MjData(m)
            t0, steps = time.perf_counter(), 0
            while steps < 1000 and time.perf_counter() - t0 < 3.0:   # at most 3 s wall per world
                mujoco.mj_step(m, d)
                steps += 1
            wall = time.perf_counter() - t0
            ok = bool(np.all(np.isfinite(d.qpos)))
            media = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_TEXT, "drivelab_media") >= 0
            note = ", soft-ground/water physics" if media else ""
            if not ok:
                say("FAIL", f"world {x.stem:<24} compiles but the simulation blew up (non-finite state)")
            elif steps < 1000:
                rtf = steps * m.opt.timestep / wall
                say("WARN", f"world {x.stem:<24} compiles, finite, but SLOW: ~{rtf:.2f}x real time{note}")
            else:
                say("PASS", f"world {x.stem:<24} compiles, finite=True{note}")
        except Exception as e:  # noqa: BLE001
            say("FAIL", f"world {x.stem}: {type(e).__name__}: {str(e)[:160]}")

    # 4 ---------------------------------------------------------------- policy + real loop
    if a.policy:
        pol = Path(a.policy).expanduser().resolve()
        if not (pol.parent / "deploy.yaml").is_file():
            say("FAIL", f"no deploy.yaml next to {pol}")
        else:
            sys.path.insert(0, str(HERE.parent))
            sys.path.insert(0, str(repo / "scripts"))
            import sim2sim_mujoco_dhav1w as smod  # noqa: E402

            import drivelab  # noqa: E402
            flat = repo / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
            world = str(flat if flat.is_file() else xs[0])
            try:
                import contextlib
                import io
                with contextlib.redirect_stdout(io.StringIO()):
                    sim = drivelab.Sim(smod, str(pol), world, 0.0, 0.0)
                n = int(2.0 / (sim.decimation * sim.model.opt.timestep))
                t0 = time.perf_counter()
                for _ in range(n):
                    sim.step(np.array([1.0, 0, 0], np.float32), np.asarray(sim.c.cmd_pose, np.float32), None)
                wall = time.perf_counter() - t0
                z = float(sim.data.xpos[sim.base_id][2])
                say("PASS" if z > 0.2 else "WARN", f"policy runs: 2.0 s at vx=1 in {wall:.2f} s (real-time factor "
                    f"{2.0 / wall:.2f}), base height {z:.2f} m{'' if z > 0.2 else ' (fell?)'}")
            except Exception as e:  # noqa: BLE001
                say("FAIL", f"policy run: {type(e).__name__}: {str(e)[:200]}")
    print(f"\n{'ALL GOOD' if not fails else f'{fails} FAIL'}"
          + ("" if fails else "  -> start: python drivelab_simulator/drivelab.py --policy <final.pt> --repo <repo> --worlds <scenes>"))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
