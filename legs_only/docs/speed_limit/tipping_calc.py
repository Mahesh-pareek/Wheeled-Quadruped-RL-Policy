"""Toppling numbers for the speed-limit note (Section 10).

Loads the robot model, puts it in its default standing pose, and computes the centre of
mass, the wheel rectangle and the tipping limits, empty and with a 10 kg payload.
Writes geom.npz and tip.json into $SPEEDLIMIT_OUT (default: current folder), which
figs.py and build_pdf.py read.

    SPEEDLIMIT_OUT=/tmp/sl python docs/speed_limit/tipping_calc.py     (run from the repo root)
"""
import json, math, os
import mujoco, numpy as np

OUT = os.environ.get("SPEEDLIMIT_OUT", ".")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
g, mu, R = 9.81, 0.6, 0.086

m = mujoco.MjModel.from_xml_path(os.path.join(REPO, "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"))
d = mujoco.MjData(m)
stance = {"FL_thigh": 0.65, "FR_thigh": 0.65, "RL_thigh": 0.87, "RR_thigh": 0.87,
          "FL_calf": -1.44, "FR_calf": -1.44, "RL_calf": -1.37528, "RR_calf": -1.37528}
for j in range(m.njnt):
    name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)
    if name is None: continue
    adr = m.jnt_qposadr[j]
    if "hip" in name: d.qpos[adr] = 0.0
    for k, v in stance.items():
        if name == k + "_joint": d.qpos[adr] = v
free = [j for j in range(m.njnt) if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE][0]
a = m.jnt_qposadr[free]; d.qpos[a:a + 3] = [0, 0, 0.44049]; d.qpos[a + 3:a + 7] = [1, 0, 0, 0]
mujoco.mj_forward(m, d)

mass = float(m.body_subtreemass[1]); com = d.subtree_com[1].copy()
wheels = {}
for b in range(m.nbody):
    n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b)
    if n and n.endswith("_wheel"): wheels[n[:2]] = d.xpos[b].copy()
xf = np.mean([wheels["FL"][0], wheels["FR"][0]]); xr = np.mean([wheels["RL"][0], wheels["RR"][0]])
yl = np.mean([wheels["FL"][1], wheels["RL"][1]]); yr = np.mean([wheels["FR"][1], wheels["RR"][1]])
zg = np.mean([p[2] - R for p in wheels.values()])
h = float(com[2] - zg); half = float((yl - yr) / 2)
d_front, d_rear = float(xf - com[0]), float(com[0] - xr)
np.savez(os.path.join(OUT, "geom.npz"), mass=mass, h=h, d_front=d_front, d_rear=d_rear, half=half,
         xf=float(xf), xr=float(xr), t=2 * half)

def case(mass_, hh, dfront, drear, half_):
    r = math.sqrt(hh ** 2 + half_ ** 2); rise = r - hh; Etip = mass_ * g * rise
    J = 250 * 0.1                                   # 250 N for 0.1 s
    Emax = (J * hh) ** 2 / (2 * mass_ * r ** 2)     # push at COM height, least possible inertia
    hp = math.sqrt(2 * mass_ * r ** 2 * Etip) / J   # push height above which tipping is possible
    return dict(mass=mass_, h=hh, d_front=dfront, d_rear=drear, half=half_,
                r_brake=dfront / hh, r_accel=drear / hh, r_roll=half_ / hh,
                a_brake=g * dfront / hh, a_accel=g * drear / hh, a_roll=g * half_ / hh,
                yaw={str(V): g * half_ / hh / V for V in (2.0, 3.44, 5.0, 6.88)},
                static_push=mass_ * g * half_ / hh, r=r, rise=rise, Etip=Etip, Emax=Emax, hp=hp, dv=J / mass_)

base = case(mass, h, d_front, d_rear, half)
mp, zp = 10.0, 0.54                                 # payload: 10 kg, 0.10 m above the 0.44 m base
M = mass + mp; hh = (mass * h + mp * zp) / M; cx = (mass * float(com[0])) / M
pay = case(M, hh, float(xf) - cx, cx - float(xr), half)
json.dump(dict(base=base, pay=pay, mu=mu), open(os.path.join(OUT, "tip.json"), "w"), indent=1)
print(f"empty : mass {mass:.1f} kg  COM height {h:.3f} m  d_front {d_front:.3f}  d_rear {d_rear:.3f}  half-track {half:.3f}")
print(f"payload: mass {M:.1f} kg  COM height {hh:.3f} m   d/h brake {pay['r_brake']:.3f}  roll {pay['r_roll']:.3f}")
