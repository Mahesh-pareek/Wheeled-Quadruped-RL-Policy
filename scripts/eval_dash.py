#!/usr/bin/env python3
"""The frozen 100 m test: picks checkpoints on evaluator physics, not training reward.

Uses the same control loop and ``deploy.yaml`` contract as the sweep evaluator, on
native MuJoCo at the evaluator's 0.5 ms RK4, with no GPU. Each dash is a standing
start at full stick over 100 m, and ``SelfContactProbe`` counts self-collisions.

    python scripts/eval_dash.py --policy logs/.../model_750.pt --scenes flat --runs 20

The scenes and draws are seeded, so two checkpoints always face the same set.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS))
sys.path.insert(0, str(_SCRIPTS.parent))

DASH_M = 100.0
DASH_TIMEOUT_S = 70.0
FALL_GZ = -0.342  # Projected gravity z at 70 degrees of tilt, the safety limit.
FIELD_SCENES = {
    "dipbump": dict(kind="dip_bump", amplitude=0.10, radius=(0.4, 0.8), count=(80, 80)),
    "undulate": dict(kind="perlin", amplitude=0.05, lattice=3.0),
    "waves": dict(kind="wave", amplitude=0.05, wavelength=(1.0, 1.5)),
}
SELF_CONTACT_SETTLE_S = 0.2


def _build_model(scene: str, payload_kg: float, com_z: float, seed: int):
    import mujoco

    import _scene_builder as scenebuild
    from _scene_load import PAYLOAD_BODY, PAYLOAD_HALF_SIZE

    spec = mujoco.MjSpec.from_file(str(scenebuild.resolve_scene("flat")))
    if payload_kg:
        body = spec.body("base").add_body(name=PAYLOAD_BODY, pos=[0.0, 0.0, float(com_z)])
        geom = body.add_geom(
            name=f"{PAYLOAD_BODY}_geom",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=list(PAYLOAD_HALF_SIZE),
            contype=0,
            conaffinity=0,
        )
        geom.mass = float(payload_kg)
    if scene in FIELD_SCENES:
        from xterra_loco.mjlab.terrains.field_terrain import FieldTerrainCfg, field_heights

        cfg = FieldTerrainCfg(proportion=1.0, size=(130.0, 14.0), **FIELD_SCENES[scene])
        z = field_heights(cfg, 1.0, np.random.default_rng(seed))
        # Keep the standing start clear. Column 0 of z is x = -5 m in the scene.
        x = np.linspace(-5.0, 125.0, z.shape[0])
        z = z * np.clip((x - 2.0) / 2.0, 0.0, 1.0)[:, None]
        z_min, z_max = float(z.min()), float(z.max())
        height = max(z_max - z_min, 1e-3)
        # MuJoCo stores rows along y, and z is indexed [x, y].
        field = spec.add_hfield(
            name="dash_field",
            size=[65.0, 7.0, height, max(height, 0.2)],
            nrow=z.shape[1],
            ncol=z.shape[0],
            userdata=((z.T - z_min) / height).astype(np.float32).flatten().tolist(),
        )
        spec.geom("floor").pos = [0.0, 0.0, -0.5]
        spec.worldbody.add_geom(
            name="dash_field_geom",
            type=mujoco.mjtGeom.mjGEOM_HFIELD,
            hfieldname=field.name,
            pos=[60.0, 0.0, z_min],
            contype=1,
            conaffinity=1,
        )
    elif scene != "flat":
        raise ValueError(f"unknown scene {scene!r}")
    return spec.compile()


_RUNTIMES: dict = {}


def _runtime(policy: str, deploy_cfg: str | None):
    key = (policy, deploy_cfg)
    if key not in _RUNTIMES:
        import eval_policy_dhav1w as ev
        from _actuator import add_actuator_args

        parser = argparse.ArgumentParser()
        add_actuator_args(parser)
        _RUNTIMES[key] = ev.build_runtime(
            Path(policy).stem, policy, deploy_cfg, False, None, actuator_args=parser.parse_args([])
        )
    return _RUNTIMES[key]


def _run_one(job: dict) -> dict:
    """One rollout in a worker process."""
    import mujoco
    import torch

    torch.set_num_threads(1)
    import eval_policy_dhav1w as ev
    import sim2sim_mujoco_dhav1w as drv
    from _contacts import SelfContactProbe

    rt = _runtime(job["policy"], job["deploy_cfg"])
    model = _build_model(job["scene"], job["payload_kg"], job["com_z"], job["scene_seed"])
    for name in drv.FOOT_GEOM_NAMES:
        gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
        model.geom_friction[gid, 0] = job["friction"]
    data = mujoco.MjData(model)
    idx = ev.index_model(model)
    probe = SelfContactProbe(model)
    self_contacts = [0]
    settle_steps = int(SELF_CONTACT_SETTLE_S / model.opt.timestep)
    steps = [0]
    base_id = idx.base_id
    is_dash = job["type"] == "dash"

    def hook(m, d) -> bool:
        steps[0] += 1
        count, _, _ = probe.read(m, d)
        if steps[0] > settle_steps:
            self_contacts[0] += count
        if is_dash and d.xpos[base_id][0] >= DASH_M:
            return True
        # Inverted: a fall has no re-run, and there is nothing further to learn.
        return bool(d.xmat[base_id][8] < -0.5)

    log = ev.rollout(model, data, rt, idx, job["cmd"], job["duration"], step_hook=hook)
    t, px, py, pz, gz = log["t"], log["px"], log["py"], log["pz"], log["gz"]
    fell = bool((gz > FALL_GZ).any()) or not np.isfinite(pz).all()
    result = {**job, "fell": fell, "self_contacts": self_contacts[0]}
    clearance = probe.min_clearance
    result["min_clearance"] = None if clearance == float("inf") else float(clearance)
    if is_dash:
        reached = np.nonzero(px >= DASH_M - 0.5)[0]
        finished = reached.size > 0 and not fell
        result["finished"] = finished
        result["time_s"] = float(t[reached[0]]) if finished else None
        result["distance_m"] = float(np.nanmax(px))
        result["lateral_m"] = float(np.abs(py).max())
        steady = log["vx"][t > 5.0]
        result["speed_mps"] = float(np.mean(steady)) if steady.size else 0.0
    elif job["type"] == "stand":
        result["height_err_m"] = float(abs(np.mean(pz[-50:]) - 0.44049))
    else:
        settled = t > 5.0
        result["yaw_rms"] = float(np.sqrt(np.mean((log["yaw"][settled] - job["cmd"][2]) ** 2)))
    return result


def make_jobs(policy, deploy_cfg, scenes, runs, payload_kg, com_z, command, seed):
    """The fixed list of rollouts. Every checkpoint at a stage gets the same one."""
    rng = np.random.default_rng(seed)
    base = dict(policy=policy, deploy_cfg=deploy_cfg, scene_seed=seed)
    jobs = []
    for scene in scenes:
        for i in range(runs):
            loaded = bool(payload_kg) and i % 5 != 0
            jobs.append({
                **base,
                "type": "dash",
                "scene": scene,
                "scene_seed": seed + i,
                "friction": float(rng.uniform(0.3, 1.0)),
                "payload_kg": payload_kg if loaded else 0.0,
                "com_z": float(rng.uniform(0.0, com_z)) if loaded else 0.0,
                "cmd": [command, 0.0, 0.0],
                "duration": DASH_TIMEOUT_S,
            })
    jobs.append({**base, "type": "stand", "scene": "flat", "friction": 0.6, "payload_kg": 0.0,
                 "com_z": 0.0, "cmd": [0.0, 0.0, 0.0], "duration": 6.0})
    for wz in (0.5, -0.5):
        jobs.append({**base, "type": "yaw", "scene": "flat", "friction": 0.6, "payload_kg": payload_kg,
                     "com_z": com_z / 2.0, "cmd": [3.0, 0.0, wz], "duration": 12.0})
    return jobs


def summarise(results: list[dict]) -> dict:
    dashes = [r for r in results if r["type"] == "dash"]
    flat = [r for r in dashes if r["scene"] == "flat"]
    finished = [r for r in dashes if r["finished"]]
    clearances = [r["min_clearance"] for r in results if r["min_clearance"] is not None]
    stand = [r["height_err_m"] for r in results if r["type"] == "stand"]
    yaw = [r["yaw_rms"] for r in results if r["type"] == "yaw" and not r["fell"]]
    by_scene = {}
    for scene in sorted({r["scene"] for r in dashes}):
        rows = [r for r in dashes if r["scene"] == scene]
        by_scene[scene] = {
            "runs": len(rows),
            "completion": sum(r["finished"] for r in rows) / len(rows),
            "median_speed_mps": statistics.median(r["speed_mps"] for r in rows),
        }
    return {
        "runs": len(dashes),
        "falls": sum(r["fell"] for r in dashes),
        "self_contact_runs": sum(r["self_contacts"] > 0 for r in results),
        "completion": len(finished) / max(len(dashes), 1),
        "median_time_s": statistics.median(r["time_s"] for r in finished) if finished else None,
        "flat_median_speed_mps": statistics.median(r["speed_mps"] for r in flat) if flat else None,
        "min_clearance_m": min(clearances) if clearances else None,
        "stance_error_m": stand[0] if stand else None,
        "yaw_rms_at_3mps": max(yaw) if len(yaw) == 2 else None,
        "by_scene": by_scene,
    }


def selection_key(summary: dict) -> tuple:
    """Smaller is better: no self-contact, no falls, completion, then 100 m time."""
    time_s = summary["median_time_s"]
    clearance = summary["min_clearance_m"]
    return (
        summary["self_contact_runs"],
        summary["falls"],
        -round(summary["completion"] / 0.02) * 0.02,
        time_s if time_s is not None else float("inf"),
        -(clearance if clearance is not None else 0.0),
    )


def evaluate(policy, scenes, runs, workers, payload_kg=0.0, com_z=0.0, command=3.44, seed=7, deploy_cfg=None) -> dict:
    import _scene_builder as scenebuild

    scenebuild.resolve_scene("flat")  # Write the file once, before the workers race for it.
    jobs = make_jobs(policy, deploy_cfg, scenes, runs, payload_kg, com_z, command, seed)
    if workers <= 1:
        results = [_run_one(job) for job in jobs]
    else:
        with ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn")) as pool:
            results = list(pool.map(_run_one, jobs))
    return {"policy": policy, "summary": summarise(results), "results": results}


def main() -> None:
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--deploy-cfg", default=None)
    parser.add_argument("--scenes", nargs="+", default=["flat"], choices=["flat", *FIELD_SCENES])
    parser.add_argument("--runs", type=int, default=10, help="Dashes per scene.")
    parser.add_argument("--workers", type=int, default=max((os.cpu_count() or 2) - 1, 1))
    parser.add_argument("--payload-kg", type=float, default=0.0)
    parser.add_argument("--com-z", type=float, default=0.0)
    parser.add_argument("--command", type=float, default=3.44, help="Full-stick vx in m/s.")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    report = evaluate(
        args.policy, args.scenes, args.runs, args.workers, args.payload_kg, args.com_z,
        args.command, args.seed, args.deploy_cfg,
    )
    print(json.dumps(report["summary"], indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
