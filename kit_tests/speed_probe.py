"""Why are K / IDH slower than shipped PR #14? Gate probe + driver-swap test (evaluation only).

Each variant is built in memory exactly like scripts/stride_rmaid/compose.py does (PR #14's
lineage/stride_control_v3/submission/final_weights.pt bundle, with some driver slots replaced by a run's F_<slot> package),
optionally with gate changes, and driven through DriveLab's copy of the organisers' rollout on the
organisers' flat floor (kit_tests/base, no motor noise). DriveLab reproduces the gap seen in the team
test (8 m/s: PR #14 14.24 s, K 15.26 s). Every 20 ms the gate's internal state is recorded, so we see
which driver is actually steering.

Run inside the container from the run folder:
    python kit_tests/speed_probe.py --out analysis/rmaid/speed_probe [--only NAME ...] [--workers 14]
"""
import argparse
import csv
import importlib.util
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT, DL = HERE / "base", HERE / "drivelab"
RMAID = ROOT / "analysis" / "rmaid"
WORLD = KIT / "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"
SLOTS = ("control", "robust", "sprint", "recovery")

# name: (slot -> run that supplies it; slots not named keep PR #14's), gate changes
VARIANTS = {
    "PR14": ({}, {}),
    "K": ({s: "K" for s in SLOTS}, {}),
    "IDH": ({s: "IDH" for s in SLOTS}, {}),
    # PR #14 with one of K's drivers: which slot costs the speed?
    "PR14_ctlK": ({"control": "K"}, {}),
    "PR14_robK": ({"robust": "K"}, {}),
    "PR14_spK": ({"sprint": "K"}, {}),
    "PR14_recK": ({"recovery": "K"}, {}),
    # same for IDH's robust and sprint drivers
    "PR14_robIDH": ({"robust": "IDH"}, {}),
    "PR14_spIDH": ({"sprint": "IDH"}, {}),
    # K / IDH with the gate's classifiers ignored (diagnostic: is the gate holding them back?)
    "K_noclf": ({s: "K" for s in SLOTS}, {"no_classifiers": True}),
    "IDH_noclf": ({s: "IDH" for s in SLOTS}, {"no_classifiers": True}),
    "PR14_noclf": ({}, {"no_classifiers": True}),
    # after kit_tests/gate_fix.py: classifiers retrained on the run's own gait
    "K_newgate": ({s: "K" for s in SLOTS}, {"classifier": "analysis/rmaid/gatefix/gates/K/gate.pt"}),
    "IDH_newgate": ({s: "IDH" for s in SLOTS}, {"classifier": "analysis/rmaid/gatefix/gates/IDH/gate.pt"}),
    "IDH_newgate_v2": ({s: "IDH" for s in SLOTS}, {"classifier": "analysis/rmaid/gatefix/gates/IDH_v2/gate.pt"}),
}
DEFAULT = [n for n in VARIANTS if not n.endswith("_newgate")]
CMDS = (8.0, 8.5)


def load_by_path(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def build(name):
    """PR #14 bundle with replaced slots -> python TractionPolicy (not scripted, so buffers are readable)."""
    import torch
    from torch import nn
    sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "stride_control")]
    from scripts.stride_control.export_mixture import expert_spec
    from scripts.stride_control.export_traction import build_traction
    slots, gate = VARIANTS[name]
    bundle = torch.load(ROOT / "lineage/stride_control_v3/submission" / "final_weights.pt", map_location="cpu", weights_only=False)
    for slot, run in slots.items():
        spec, _ = expert_spec(RMAID / run / "slots" / f"F_{slot}")
        if slot == "control":
            bundle["baseline"]["control"] = spec
        elif slot == "sprint":
            bundle["sprint"]["expert"] = spec
        else:
            bundle[slot] = spec
    if gate.get("classifier"):
        bundle["classifier"]["models"] = torch.load(ROOT / gate["classifier"], map_location="cpu",
                                                    weights_only=False)["models"]
    model = build_traction(bundle)

    class One(nn.Module):
        def forward(self, obs):
            return torch.ones(obs.shape[0], 1)

    if gate.get("no_classifiers"):
        model.classifiers = nn.ModuleList([One()])
        model.grip_classifiers = nn.ModuleList([One()])
    model.eval()
    return model, dict(bundle["gate"])


def run_one(name, cmd, out):
    import torch
    torch.set_num_threads(1)
    sys.path[:0] = [str(DL), str(KIT / "scripts")]
    smod = load_by_path("sim2sim_mujoco_dhav1w", KIT / "scripts" / "sim2sim_mujoco_dhav1w.py")
    import contextlib
    import io
    dl = load_by_path("drivelab", DL / "drivelab.py")
    model, gate = build(name)
    with contextlib.redirect_stdout(io.StringIO()):
        sim = dl.Sim(smod, str(ROOT / "lineage/stride_control_v3/submission" / "final.pt"), str(WORLD), 0.0, 0.0)
    sim.policy = model                     # same rollout, our in-memory policy
    model.reset()
    d, c = sim.data, sim.c
    dt = sim.decimation * sim.model.opt.timestep
    pose = np.asarray(c.cmd_pose, np.float32)
    rows, t, t100, fell = [], 0.0, None, None
    for k in range(int(30.0 / dt)):
        sim.step(np.array([cmd, 0.0, 0.0], np.float32), pose, None)
        t += dt
        rot = smod._rot_from_quat(d.xquat[sim.base_id])
        vx = float((rot.T @ d.qvel[sim.base_dof:sim.base_dof + 3])[0])
        x = float(d.xpos[sim.base_id][0])
        tilt = math.degrees(math.acos(float(np.clip(rot[2, 2], -1, 1))))
        b = {k2: float(getattr(model, k2)) for k2 in ("sprint_weight", "sprint_score", "traction_score",
                                                      "confidence_ticks", "guard_ticks", "noisy_ticks",
                                                      "recovery_hold_ticks")}
        rows.append(dict(t=round(t, 3), x=round(x, 3), vx=round(vx, 3), tilt=round(tilt, 2), **b))
        if t100 is None and x >= 100.0:
            t100 = t
        if tilt > 70 and fell is None:
            fell = t
            break
        if t100 is not None and t > t100 + 1.0:
            break
    od = out / name
    od.mkdir(parents=True, exist_ok=True)
    with (od / f"ticks_v{cmd:g}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    # which driver is steering, tick by tick (command >= 7.5 so the terrain blend is fully "fast")
    after = [r for r in rows if r["t"] > 1.5]
    n = max(1, len(after))
    rec = [r for r in after if (r["guard_ticks"] > 0 or r["recovery_hold_ticks"] > 0)]
    noisy = [r for r in after if r["noisy_ticks"] > 0 and r not in rec]
    rest = [r for r in after if r not in rec and r not in noisy]
    share = dict(recovery=len(rec) / n, control_noise_fallback=len(noisy) / n,
                 sprint=sum(r["sprint_weight"] for r in rest) / n,
                 robust=sum(1 - r["sprint_weight"] for r in rest) / n,
                 robust_low_grip_cap=sum((1 - r["sprint_weight"]) for r in rest if r["traction_score"] <= 0.6) / n)
    tail = [r for r in rows if r["t"] > rows[-1]["t"] - 4.0]
    first_sprint = next((r["t"] for r in rows if r["sprint_weight"] >= 0.5), None)
    summ = dict(name=name, cmd=cmd, t100=None if t100 is None else round(t100 - 0.0, 2), fell=fell,
                steady_vx_last4s=round(float(np.mean([r["vx"] for r in tail])), 3),
                peak_vx=round(max(r["vx"] for r in rows), 3), share={k: round(v, 3) for k, v in share.items()},
                first_sprint_weight_half_s=first_sprint,
                mean_sprint_score=round(float(np.mean([r["sprint_score"] for r in after])), 4),
                min_sprint_score_after_3s=round(min([r["sprint_score"] for r in rows if r["t"] > 3] or [0]), 4),
                mean_traction_score=round(float(np.mean([r["traction_score"] for r in after])), 4),
                gate_threshold=gate.get("threshold"), slots=VARIANTS[name][0], gate_changes=VARIANTS[name][1])
    (od / f"summary_v{cmd:g}.json").write_text(json.dumps(summ, indent=1))
    return summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="analysis/rmaid/speed_probe")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--cmds", nargs="*", type=float, default=list(CMDS))
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args()
    os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", MUJOCO_GL="egl")
    out = (ROOT / a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    names = a.only or DEFAULT
    jobs = [(n, c) for n in names for c in a.cmds if not (out / n / f"summary_v{c:g}.json").exists()]
    print(f"[probe] {len(jobs)} runs", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(run_one, n, c, out): (n, c) for n, c in jobs}
        for f in as_completed(futs):
            n, c = futs[f]
            try:
                s = f.result()
                print(f"[probe] {n:12s} v{c:g}: t100={s['t100']} steady={s['steady_vx_last4s']} "
                      f"share={s['share']} sprint_score={s['mean_sprint_score']} traction={s['mean_traction_score']}",
                      flush=True)
            except Exception as e:  # noqa: BLE001
                import traceback
                print(f"[probe] {n} v{c:g}: ERROR {e!r}\n{traceback.format_exc()[-1500:]}", flush=True)
    rows = [json.loads(p.read_text()) for p in sorted(out.glob("*/summary_v*.json"))]
    (out / "summary.json").write_text(json.dumps(rows, indent=1))
    print(f"[probe] done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
