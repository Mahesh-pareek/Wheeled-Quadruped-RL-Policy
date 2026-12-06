"""make_roll_bank.py OUT.pt --vmin 2.0 --vmax 3.4 --cmdmin 2.0 CASE_DIR [CASE_DIR ...]

4 Dec: bank of recorded robot states for STRIDE_ROLL_BANK (iterations/stride_control/rolling_start.bank_start), from
backtester case folders run with raw logs kept (streams/policy.csv + analysis/mission.csv). Keeps policy ticks whose body
forward speed is in [vmin, vmax] and forward command >= cmdmin: the states a trot net receives at the slow-net hand-over,
or the rolling lock (wheels ~30 rad/s, no stepping) it has to break out of.

Per state: joint pos / vel (16, policy joint order, names saved), body-frame linear velocity (mission vx, vy; vz 0), body
angular velocity (gyro), roll and pitch (from the base quaternion), base height = height that puts the lowest wheel centre
one wheel radius above flat ground (forward kinematics on the robot model at that roll / pitch / joint pose).
"""
import argparse
import glob
import os

import mujoco
import numpy as np
import torch

# robot model for the forward kinematics: the repo's dhav1w.xml (the run used zz_view_roll.xml, a local copy of the model not kept here);
# BANK_XML overrides it
XML = os.environ.get("BANK_XML", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                              "../../../../xterra_loco/mjlab/assets/dhav1w/xmls/dhav1w.xml"))
NAMES = [f"{l}_{j}_joint" for l in ("FL", "FR", "RL", "RR") for j in ("hip", "thigh", "calf", "wheel")]
WHEEL_R = 0.086


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--vmin", type=float, default=2.0)
    ap.add_argument("--vmax", type=float, default=3.4)
    ap.add_argument("--cmdmin", type=float, default=2.0)
    a = ap.parse_args()
    m = mujoco.MjModel.from_xml_path(XML)
    d = mujoco.MjData(m)
    qa = [m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in NAMES]
    wb = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"{l}_wheel") for l in ("FL", "FR", "RL", "RR")]
    out = {k: [] for k in ("q", "dq", "vlin_b", "vang_b", "roll", "pitch", "h")}
    per = {}
    for c in a.cases:
        for case in sorted(glob.glob(os.path.join(c, "cases", "*"))) or [c]:
            mf = os.path.join(case, "analysis", "mission.csv")
            if not os.path.isfile(mf) or os.path.getsize(mf) < 200:
                print(f"  skip {case} (incomplete)"); continue
            p = np.genfromtxt(os.path.join(case, "streams", "policy.csv"), delimiter=",", names=True)
            mi = np.genfromtxt(os.path.join(case, "analysis", "mission.csv"), delimiter=",", names=True)
            t = p["step"] * 0.02
            vx = np.interp(t, mi["time_s"], mi["vx_body_mps"])
            vy = np.interp(t, mi["time_s"], mi["vy_body_mps"])
            keep = (vx >= a.vmin) & (vx <= a.vmax) & (p["cmd_vx"] >= a.cmdmin)
            per[case] = int(keep.sum())
            for i in np.nonzero(keep)[0]:
                w, x, y, z = (p[f"quat_{k}"][i] for k in "wxyz")
                roll = np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
                pitch = np.arcsin(np.clip(2 * (w * y - z * x), -1, 1))
                q = np.array([p[f"q_{j}"][i] for j in range(16)])
                dq = np.array([p[f"dq_{j}"][i] for j in range(16)])
                d.qpos[:] = m.qpos0
                d.qpos[:3] = 0.0
                cr, sr, cp, sp = np.cos(roll / 2), np.sin(roll / 2), np.cos(pitch / 2), np.sin(pitch / 2)
                d.qpos[3:7] = [cr * cp, sr * cp, cr * sp, -sr * sp]
                for adr, v in zip(qa, q):
                    d.qpos[adr] = v
                mujoco.mj_kinematics(m, d)
                h = WHEEL_R - min(d.xpos[b][2] for b in wb)
                out["q"].append(q); out["dq"].append(dq)
                out["vlin_b"].append([vx[i], vy[i], 0.0])
                out["vang_b"].append([p["gyro_x"][i], p["gyro_y"][i], p["gyro_z"][i]])
                out["roll"].append(roll); out["pitch"].append(pitch); out["h"].append(h)
    bank = {k: torch.tensor(np.array(v), dtype=torch.float32) for k, v in out.items()}
    bank["joint_names"] = NAMES
    torch.save(bank, a.out)
    n = bank["q"].shape[0]
    print(f"{a.out}: {n} states from {len(per)} cases " + " ".join(f"{os.path.basename(k)}:{v}" for k, v in per.items()))
    if n:
        w = bank["dq"][:, [3, 7, 11, 15]].abs().mean(1)
        print(f"  vx {bank['vlin_b'][:, 0].min():.2f}-{bank['vlin_b'][:, 0].max():.2f}  wheel |dq| mean {w.mean():.1f} "
              f"(p10 {w.quantile(0.1):.1f} p90 {w.quantile(0.9):.1f})  pitch deg {np.degrees(bank['pitch']).mean():.1f}  "
              f"h {bank['h'].mean():.3f} ({bank['h'].min():.3f}-{bank['h'].max():.3f})")


if __name__ == "__main__":
    main()
