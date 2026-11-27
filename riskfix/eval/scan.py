"""Risk read-out per case of a riskfix risk-suite run (needs timeseries; reuses ../pr22 stability + wheel_under_hip).
  python -I scan.py <run_dir> [...]
lift = share of moving time (t > 2 s) with <= 3 wheels carrying > 20 N; LTRp99 = lateral load transfer (1 = tipping);
hip95 = 95th pct |hip abduction| deg; thigh/calf = 99th pct |joint speed| over the measured-curve corner (9.9 / 4.95 rad/s);
clip = share of leg-joint samples where the motor could not deliver the requested torque (|des - applied| > 1 N m);
z = base height mean / min (m), zbob = high-pass rms (mm)."""
import csv, glob, importlib.util, io, os, sys
from contextlib import redirect_stdout

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
def mod(name):
    spec = importlib.util.spec_from_file_location(name, f"{H}/../pr22/{name}.py")
    m = importlib.util.module_from_spec(spec); argv, sys.argv = sys.argv, [name]
    with redirect_stdout(io.StringIO()):
        spec.loader.exec_module(m)
    sys.argv = argv; return m
stab, wuh = mod("stability"), mod("wheel_under_hip")
LEGS = ("FL", "FR", "RL", "RR")


def row(d, s):
    h, S = stab.load(glob.glob(f"{d}/**/timeseries_sim.csv", recursive=True)[0])
    ph, P = stab.load(glob.glob(f"{d}/**/timeseries_policy.csv", recursive=True)[0])
    c = lambda n: S[:, h.index(n)]
    t = S[:, 0]; k = max(1, int(round(0.1 / np.median(np.diff(t)))))
    F = np.stack([np.convolve(c(f"cn_{L}_wheel_collision"), np.ones(k) / k, "same") for L in LEGS])
    mov = (t > 2) & (F.sum(0) > 50)
    lift = 100 * np.mean((F[:, mov] > 20).sum(0) <= 3)
    ltr = np.abs((F[0] + F[2] - F[1] - F[3]) / (F.sum(0) + 1e-9))[mov]
    hip = np.degrees(np.abs(np.stack([c(f"q_{L}_hip_joint") for L in LEGS])))[:, t > 1]
    sp = lambda j, corner: np.percentile(np.abs(np.stack([c(f"dq_{L}_{j}_joint") for L in LEGS])), 99) / corner
    legs = [f"{L}_{j}_joint" for L in LEGS for j in ("hip", "thigh", "calf")]
    clip = 100 * np.mean(np.abs(np.stack([c(f"tau_des_{n}") - c(f"tau_app_{n}") for n in legs])) > 1.0)
    z = P[:, ph.index("base_z")]; zt = P[:, 0] > 2
    zh = z - np.convolve(z, np.ones(25) / 25, "same")
    return (f"{'SAFE' if s['safety_pass'] == 'True' else 'FAIL ' + s['failure_reasons']:5s} v2s {float(s['max_sustained_forward_2s_mps']):4.2f} "
            f"tilt {float(s['max_tilt_deg']):4.1f}  lift {lift:4.1f}%  LTRp99 {np.percentile(ltr, 99) if len(ltr) else 0:.2f}  "
            f"hip95 {np.percentile(hip, 95):4.1f}  thigh {sp('thigh', 9.9):.2f}x calf {sp('calf', 4.95):.2f}x  clip {clip:4.1f}%  "
            f"z {z[zt].mean():.3f}/{z[zt].min():.3f} zbob {1000 * zh[zt][12:-12].std():.1f}")


for run in sys.argv[1:]:
    print("==", os.path.basename(run.rstrip("/")))
    summ = {r["scenario_id"]: r for r in csv.DictReader(open(f"{run}/summary.csv"))}
    m = wuh.mujoco.MjModel.from_xml_path(wuh.XML); data = wuh.mujoco.MjData(m)
    for d in sorted(glob.glob(f"{run}/cases/*/")):
        name = os.path.basename(d.rstrip("/"))[5:-5]
        s = next((v for kk, v in summ.items() if kk == name or name.startswith(kk.replace(".", "-"))), None)
        if s is None:
            s = next(v for v in summ.values() if v["case_id"] == os.path.basename(d.rstrip("/")))
        print(f"  {name[:28]:28s} {row(d, s)}")
        print("      " + stab.case(d).replace("\n      ", "\n      "))
        o, _, _ = wuh.case(d, m, data)
        print("      wheel-hip dx cm: " + "  ".join(f"{L} {100 * np.mean(o[L]['dx']):+5.1f}" for L in LEGS if o[L]["dx"]))
