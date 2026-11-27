"""Wheel-under-hip read-out: where each wheel meets the ground relative to its hip, from backtester time series.
  python -I wheel_under_hip.py <run_dir> [...]   (run dirs must keep timeseries_sim.csv + timeseries_policy.csv)
FK on the organisers' model with yaw zeroed: base at (0, 0, base_z), roll/pitch from the policy log, joints from the sim log.
dx = wheel contact point minus thigh (hip-pitch) joint, + = wheel ahead of hip; dy = minus the same joint, + = outward.
Default "stand" pose for reference: front dx -1.2, rear dx -9.3, dy +8.3 cm, hip +5.7 deg.
Stance = wheel normal force > 20 N when the contact log has it, else all samples."""
import csv, glob, os, sys
import numpy as np
import mujoco

ROOT = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(os.environ.get("PR22", f"{ROOT}/../../../external/pr22"), "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml")  # PR22 = PR #22 checkout
LEGS = ["FL", "FR", "RL", "RR"]


def load(path):
    with open(path) as f:
        head = f.readline().strip().split(",")
    return head, np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)


def case(d, m, data):
    sh, S = load(glob.glob(f"{d}/**/timeseries_sim.csv", recursive=True)[0])
    ph, P = load(glob.glob(f"{d}/**/timeseries_policy.csv", recursive=True)[0])
    col = lambda h, n: h.index(n)
    ts = S[:, 0]
    idx = np.clip(np.searchsorted(ts, P[:, col(ph, "t")]), 0, len(ts) - 1)
    jq = {m.joint(j).name: m.jnt_qposadr[j] for j in range(m.njnt) if m.jnt_type[j] == 3}
    qcols = {n: col(sh, f"q_{n}") for n in jq if f"q_{n}" in sh}
    cn = {L: next((col(sh, c) for c in sh if c.startswith("cn_") and L in c and "wheel" in c.lower()), None) for L in LEGS}
    r = m.geom_size[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "FL_wheel_collision"), 0]
    out = {L: {"dx": [], "dy": [], "hip": []} for L in LEGS}
    vx = P[:, col(ph, "v_x")]
    for k, i in enumerate(idx):
        data.qpos[:] = m.qpos0
        data.qpos[2] = P[k, col(ph, "base_z")]
        q = np.zeros(4)
        mujoco.mju_euler2Quat(q, np.array([P[k, col(ph, "roll")], P[k, col(ph, "pitch")], 0.0]), "XYZ")
        data.qpos[3:7] = q
        for n, c in qcols.items():
            data.qpos[jq[n]] = S[i, c]
        mujoco.mj_kinematics(m, data)
        for L in LEGS:
            if cn[L] is not None and S[i, cn[L]] < 20:
                continue
            w = data.xpos[m.body(f"{L}_wheel").id] - np.array([0, 0, r])
            th = data.xanchor[m.joint(f"{L}_thigh_joint").id]
            side = 1 if L[1] == "L" else -1
            out[L]["dx"].append(w[0] - th[0]); out[L]["dy"].append(side * (w[1] - th[1]))
            out[L]["hip"].append(side * S[i, qcols[f"{L}_hip_joint"]])
    return out, float(np.mean(vx)), cn["FL"] is not None


def main():
    m = mujoco.MjModel.from_xml_path(XML); data = mujoco.MjData(m)
    for run in sys.argv[1:]:
        print(f"== {os.path.basename(run.rstrip('/'))}   dx/dy in cm (+ = wheel ahead / outward), hip = abduction deg (+ = out)")
        for d in sorted(glob.glob(f"{run}/cases/*/")):
            try:
                o, vx, stance = case(d, m, data)
            except IndexError:
                continue
            name = os.path.basename(d.rstrip("/"))[5:-5]
            cells = []
            for g in (("FL", "FR"), ("RL", "RR")):
                dx = 100 * np.concatenate([o[L]["dx"] for L in g]); dy = 100 * np.concatenate([o[L]["dy"] for L in g])
                hp = np.degrees(np.concatenate([o[L]["hip"] for L in g]))
                cells.append(f"{g[0][0]} dx {dx.mean():+5.1f} p95|{np.percentile(abs(dx), 95):4.1f}| dy {dy.mean():+4.1f} "
                             f"hip {hp.mean():+5.1f} p95|{np.percentile(abs(hp), 95):4.1f}|")
            print(f"  {name[:30]:30s} vx {vx:4.1f}{'' if stance else ' (all samples)'}  " + "   ".join(cells))


if __name__ == "__main__":
    main()
