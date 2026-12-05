"""Render a DriveLab clip / recording to video from its recorded 50 Hz telemetry (4 Dec 2026): the robot is posed frame by
frame from the logged base position, roll / pitch / yaw and the 16 joint angles (kinematic replay, no re-simulation), on the
organisers' flat scene, with a following camera and a text overlay (time, command, speed, pitch / roll, wheel speed).
Writes clip_video.mp4 (real time, 50 fps) and clip_video_side.mp4 (side view) in the clip folder.
usage: MUJOCO_GL=egl python clip_video.py <clip folder> [scene.xml]"""
import csv
import json
import math
import os
import sys
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

C = Path(sys.argv[1]).resolve()
SCENE = sys.argv[2] if len(sys.argv) > 2 else str(Path.home() / "xterra-central/xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml")
J = json.loads((C / "clip.json").read_text())
rows = list(csv.DictReader(open(C / "telemetry.csv")))
m = mujoco.MjModel.from_xml_path(SCENE)
d = mujoco.MjData(m)
W, H = 960, 540
m.vis.global_.offwidth = max(m.vis.global_.offwidth, W)
m.vis.global_.offheight = max(m.vis.global_.offheight, H)
ren = mujoco.Renderer(m, H, W)
LEGS, PARTS = ("FL", "FR", "RL", "RR"), ("hip", "thigh", "calf", "wheel")
adr = {f"{l}_{p}": m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"{l}_{p}_joint")] for l in LEGS for p in PARTS}
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 17)
except OSError:
    font = ImageFont.load_default()


def fl(r, k):
    try:
        return float(r[k])
    except (KeyError, TypeError, ValueError):
        return 0.0


def quat_rpy(r, p, y):   # ZYX (yaw, pitch, roll), radians -> w x y z
    cr, sr, cp, sp, cy, sy = math.cos(r / 2), math.sin(r / 2), math.cos(p / 2), math.sin(p / 2), math.cos(y / 2), math.sin(y / 2)
    return [cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy]


pol = Path(J.get("policy") or "")
model_name = pol.parent.parent.name if pol.parent.name == "submission" else pol.stem
head = f"{model_name} · {J.get('world')} · {J.get('motor')} motors · {(J.get('wall_start') or '').replace('T', ' ')}"
outs = {}
for view, (az, el, dist) in {"": (135.0, -18.0, 2.4), "_side": (90.0, -8.0, 2.6)}.items():
    cam = mujoco.MjvCamera(); cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.azimuth, cam.elevation, cam.distance = az, el, dist
    path = C / f"clip_video{view}.mp4"
    wr = imageio.get_writer(str(path), fps=50, codec="libx264", quality=7, macro_block_size=8)
    for r in rows:
        d.qpos[:3] = [fl(r, "x"), fl(r, "y"), fl(r, "z")]
        d.qpos[3:7] = quat_rpy(*(math.radians(fl(r, k)) for k in ("roll_deg", "pitch_deg", "yaw_deg")))
        for k, a in adr.items():
            d.qpos[a] = fl(r, f"q_{k}")
        mujoco.mj_kinematics(m, d)
        cam.lookat[:] = [fl(r, "x"), fl(r, "y"), max(0.25, fl(r, "z"))]
        ren.update_scene(d, cam)
        img = Image.fromarray(ren.render())
        g = ImageDraw.Draw(img)
        wmax = max(abs(fl(r, f"dq_{l}_wheel")) for l in LEGS)
        on = "".join(l[0] + l[1].lower() if fl(r, f"wheel_{l}") > 0.5 else "··" for l in LEGS)
        lines = [head,
                 f"t {fl(r, 't'):7.2f} s   cmd vx {fl(r, 'cmd_vx'):+5.2f}  vy {fl(r, 'cmd_vy'):+4.2f}  wz {fl(r, 'cmd_wz'):+4.2f}",
                 f"speed vx {fl(r, 'vx_b'):+5.2f} m/s   pitch {fl(r, 'pitch_deg'):+6.1f}°  roll {fl(r, 'roll_deg'):+6.1f}°",
                 f"max wheel {wmax:5.1f} rad/s{'  > 33 !' if wmax > 33 else ''}   ground: {on}"]
        g.rectangle([0, 0, W, 24 * len(lines) + 8], fill=(0, 0, 0))
        for i, s in enumerate(lines):
            g.text((10, 6 + 24 * i), s, fill=(255, 80, 80) if ("!" in s) else (255, 255, 255), font=font)
        wr.append_data(np.asarray(img))
    wr.close()
    outs[view or "_follow"] = str(path)
print(json.dumps(outs))
