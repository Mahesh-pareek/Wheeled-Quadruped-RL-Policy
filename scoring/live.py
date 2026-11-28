"""Live MuJoCo viewer for a policy driven by a scripted command sequence (loops), in the organisers' evaluator
physics (DriveLab's copy of their loop, 0.5 ms substeps).

    python -m scoring.live --policy <final.pt> --drivelab <DriveLab dir> --repo <organisers' repo> [--world flat]

For an ensemble final.pt the overlay shows which expert is driving (its `mode` buffer) and the blend weights.
Close the window to stop.
"""
import argparse
import contextlib
import io
import time
from pathlib import Path

import numpy as np

from .runner import _import_drivelab, resolve_world

# (duration s, vx, vy, wz, label)
DEMO = [(1.5, 0.0, 0.0, 0.0, "stand"), (6.0, 6.0, 0.0, 0.0, "sprint 6 m/s"), (3.0, 0.0, 0.0, 0.0, "stop"),
        (4.0, 0.0, 0.4, 0.0, "sideways left 0.4 m/s"), (4.0, 0.0, 0.0, 0.8, "spin left 0.8 rad/s"),
        (4.0, 0.0, -0.4, 0.0, "sideways right 0.4 m/s"), (4.0, 0.0, 0.0, -0.8, "spin right 0.8 rad/s"),
        (5.0, 4.0, 0.0, 0.0, "forward 4 m/s"), (3.0, 0.0, 0.0, 0.0, "stop")]
MODES = {0: "FORWARD (stride-cpg v1)", 1: "SIDEWAYS (stride-locked gate v2)", 2: "SPIN (stride-locked bench v2)"}


def segment(t):
    acc = 0.0
    for s in DEMO:
        if t < acc + s[0]:
            return s
        acc += s[0]
    return DEMO[-1]


def record(sim, pose, dt, total, path, mujoco, width=960, height=540, fps=25):
    """One pass of the sequence, rendered offscreen from a chase camera, with a text banner per frame."""
    import imageio
    from PIL import Image, ImageDraw, ImageFont
    sim.model.vis.global_.offwidth = max(int(sim.model.vis.global_.offwidth), width)
    sim.model.vis.global_.offheight = max(int(sim.model.vis.global_.offheight), height)
    r = mujoco.Renderer(sim.model, height=height, width=width)
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
    cam.trackbodyid = sim.base_id
    cam.distance, cam.elevation, cam.azimuth = 3.2, -18.0, 135.0
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    every = max(1, int(round(1.0 / (fps * dt))))
    frames, n = [], int(total / dt)
    for k in range(n):
        t = k * dt
        seg = segment(t)
        cmd = np.array(seg[1:4], np.float32)
        sim.step(cmd, pose, None)
        if k % every:
            continue
        pol = sim.policy
        mode = int(pol.mode.item()) if hasattr(pol, "mode") else -1
        vb = sim.smod.root_link_lin_vel_b(sim.data, sim.base_id, sim.smod._rot_from_quat(sim.data.xquat[sim.base_id]))
        wz = float(sim.data.qvel[sim.base_dof + 5])
        r.update_scene(sim.data, camera=cam)
        img = Image.fromarray(r.render())
        dr = ImageDraw.Draw(img)
        dr.rectangle([8, 8, 520, 112], fill=(13, 17, 23))
        dr.text((18, 14), f"{seg[4]}", fill=(255, 179, 71), font=font)
        dr.text((18, 40), f"expert: {MODES.get(mode, 'single policy')}", fill=(76, 194, 255), font=font)
        dr.text((18, 66), f"cmd vx {cmd[0]:.1f}  vy {cmd[1]:.2f}  wz {cmd[2]:.2f}", fill=(223, 230, 238), font=font)
        dr.text((18, 88), f"got vx {vb[0]:.2f}  vy {vb[1]:.2f}  wz {wz:.2f}    t {t:4.1f} s", fill=(223, 230, 238), font=font)
        frames.append(np.asarray(img))
    imageio.mimsave(path, frames, fps=fps, macro_block_size=8)
    print("video", path, len(frames), "frames")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy", required=True)
    ap.add_argument("--drivelab", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--world", default="flat")
    ap.add_argument("--speed", type=float, default=1.0, help="playback speed (1 = real time)")
    ap.add_argument("--video", help="instead of a window: record one pass of the sequence to this .mp4")
    a = ap.parse_args()
    import mujoco
    import mujoco.viewer
    dl, _, _, smod = _import_drivelab(a.drivelab, a.repo)
    world = resolve_world(dl, a.world, a.repo, Path(a.drivelab).resolve() / "worlds")

    def new_sim():
        with contextlib.redirect_stdout(io.StringIO()):
            return dl.Sim(smod, str(Path(a.policy).resolve()), world, 0.0, 0.0)

    sim = new_sim()
    pose = np.asarray(sim.c.cmd_pose, np.float32)
    dt = sim.decimation * sim.model.opt.timestep
    total = sum(s[0] for s in DEMO)
    if a.video:
        return record(sim, pose, dt, total, a.video, mujoco)
    with mujoco.viewer.launch_passive(sim.model, sim.data) as v:
        v.cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
        v.cam.trackbodyid = sim.base_id
        v.cam.distance, v.cam.elevation, v.cam.azimuth = 3.2, -18.0, 135.0
        t0, lap = time.perf_counter(), 0
        k = 0
        while v.is_running():
            t = (k * dt) % total                         # the sequence loops; the robot carries on from where it is
            acc, seg = 0.0, DEMO[0]
            for s in DEMO:
                if t < acc + s[0]:
                    seg = s
                    break
                acc += s[0]
            cmd = np.array(seg[1:4], np.float32)
            sim.step(cmd, pose, None)
            pol = sim.policy
            mode = int(pol.mode.item()) if hasattr(pol, "mode") else -1
            w = [round(float(x), 2) for x in pol.weights.tolist()] if hasattr(pol, "weights") else None
            vb = sim.smod.root_link_lin_vel_b(sim.data, sim.base_id, sim.smod._rot_from_quat(sim.data.xquat[sim.base_id]))
            wz = float(sim.data.qvel[sim.base_dof + 5]) if sim.base_dof is not None else 0.0
            try:
                v.set_texts([(mujoco.mjtFontScale.mjFONTSCALE_150, mujoco.mjtGridPos.mjGRID_TOPLEFT,
                              f"{seg[4]}\nexpert: {MODES.get(mode, 'single policy')}" + (f"  w={w}" if w else ""),
                              f"cmd vx {cmd[0]:.1f} vy {cmd[1]:.2f} wz {cmd[2]:.2f}\n"
                              f"got vx {vb[0]:.2f} vy {vb[1]:.2f} wz {wz:.2f}   t {t:.1f}/{total:.0f} s")])
            except Exception:  # older mujoco without set_texts: console only
                if k % 50 == 0:
                    print(f"t {t:5.1f}  {seg[4]:26s} expert {MODES.get(mode, '-')}  vx {vb[0]:.2f} vy {vb[1]:.2f}", flush=True)
            v.sync()
            k += 1
            lag = (k * dt) / a.speed - (time.perf_counter() - t0)
            if lag > 0:
                time.sleep(lag)


if __name__ == "__main__":
    main()
