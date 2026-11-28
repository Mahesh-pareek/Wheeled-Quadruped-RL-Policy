"""Side-by-side comparison of policies from scored runs (markdown to stdout).

    python -m scoring.compare_table [--motor dc] label1 label2 ...
"""
import argparse
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"


def run(label, motor, scn):
    f = glob.glob(str(ROOT / f"{label}__*" / motor / scn / "score.json"))
    if not f:
        return None
    s = json.loads(Path(f[0]).read_text())
    met = json.loads(Path(f[0]).with_name("metrics.json").read_text())
    return s, met


def fmt(v, d=2):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "yes" if v else "no"
    return f"{v:.{d}f}"


ROWS = [
    # (section, label, scenario, getter, decimals)
    ("Speed", "100 m flat, ideal [s]", "dash_flat_ideal", lambda s, m: s["measures"]["t100_s"], 1),
    ("Speed", "100 m flat, realistic [s]", "dash_flat_realistic", lambda s, m: s["measures"]["t100_s"], 1),
    ("Speed", "top speed, ideal [m/s]", "dash_flat_ideal", lambda s, m: s["measures"]["v_max"], 2),
    ("Speed", "100 m with 250 N push [s]", "dash_push250", lambda s, m: s["measures"]["t100_s"] if m["end_reason"] != "fall" else "FALL", 1),
    ("Speed", "grass 100 m [s]", "dash_grass", lambda s, m: s["measures"]["t100_s"] if m["end_reason"] != "fall" else "FALL", 1),
    ("Stability", "max tilt, flat ideal [deg]", "dash_flat_ideal", lambda s, m: s["measures"]["tilt_max_deg"], 1),
    ("Stability", "launch pitch [deg]", "dash_flat_ideal", lambda s, m: s["measures"]["launch_pitch_deg"], 1),
    ("Stability", "drift per 100 m, realistic [m]", "dash_flat_realistic", lambda s, m: s["measures"]["drift_per_100m"], 1),
    ("Stability", "time on <=1 loaded wheel, flat [%]", "dash_flat_ideal", lambda s, m: s["measures"]["one_wheel_pct"], 1),
    ("Stability", "braking pitch [deg]", "brake_from_max", lambda s, m: s["measures"].get("brake_pitch_max_deg"), 1),
    ("Stability", "stop distance from top speed [m]", "brake_from_max", lambda s, m: s["measures"].get("stop_distance_m"), 1),
    ("Manoeuvre", "sideways 0.5 m/s: error [m/s]", "lateral_0.5", lambda s, m: s["measures"].get("lateral_track_rmse"), 3),
    ("Manoeuvre", "sideways 0.5 m/s: achieved [x cmd]", "lateral_0.5", lambda s, m: s["measures"].get("lateral_speed_ratio"), 2),
    ("Manoeuvre", "spin 1.0 rad/s: error [rad/s]", "spin_1.0", lambda s, m: s["measures"].get("yaw_track_rmse"), 3),
    ("Manoeuvre", "spin 1.0 rad/s: achieved [x cmd]", "spin_1.0", lambda s, m: s["measures"].get("spin_rate_ratio"), 2),
    ("Manoeuvre", "spin: position drift [m]", "spin_1.0", lambda s, m: s["measures"].get("spin_pos_drift_m"), 2),
    ("Manoeuvre", "turn 5 m/s at 1 rad/s: yaw error [rad/s]", "turn_5mps", lambda s, m: s["measures"].get("yaw_rate_track_err"), 2),
    ("Manoeuvre", "handover sequence: score", "handover_seq", lambda s, m: s["overall_gated"], 0),
    ("Manoeuvre", "handover sequence: end", "handover_seq", lambda s, m: m["end_reason"], 0),
    ("Motors (flat dash)", "thigh peak torque [x 40 N m]", "dash_flat_ideal", lambda s, m: s["measures"]["thigh_tau_peak_frac"], 2),
    ("Motors (flat dash)", "knee peak torque [x 80 N m]", "dash_flat_ideal", lambda s, m: s["measures"]["knee_tau_peak_frac"], 2),
    ("Motors (flat dash)", "worst leg 10 s RMS torque [x limit]", "dash_flat_ideal", lambda s, m: s["measures"]["leg_rms10s_peak_frac"], 2),
    ("Motors (flat dash)", "leg time at torque limit [%]", "dash_flat_ideal", lambda s, m: s["measures"]["leg_at_limit_pct"], 1),
    ("Motors (flat dash)", "above measured motor curve [%]", "dash_flat_ideal", lambda s, m: s["measures"]["over_measured_pct"], 2),
    ("Motors (flat dash)", "knee peak speed [x 12.15 rad/s]", "dash_flat_ideal", lambda s, m: s["measures"]["knee_speed_frac_zero"], 2),
    ("Motors (flat dash)", "thigh peak speed [rad/s]", "dash_flat_ideal",
     lambda s, m: max(v["speed_peak"] for k, v in m["monitor"]["joints"].items() if v["kind"] == "thigh"), 1),
    ("Motors (flat dash)", "wheel peak speed [rad/s]", "dash_flat_ideal", lambda s, m: s["measures"]["wheel_speed_peak"], 1),
    ("Motors (flat dash)", "wheel above 40 rad/s [%]", "dash_flat_ideal", lambda s, m: s["measures"]["wheel_over_rated_pct"], 1),
    ("Motors (flat dash)", "torque reversals [per s]", "dash_flat_ideal", lambda s, m: s["measures"]["sign_flips_per_s"], 1),
    ("Motors (flat dash)", "peak motor power [W]", "dash_flat_ideal", lambda s, m: s["measures"]["peak_power_W"], 0),
    ("Motors (flat dash)", "energy per 100 m [kJ]", "dash_flat_ideal", lambda s, m: s["measures"]["energy_per_100m_J"] / 1000, 1),
    ("Joints & safety", "hard-stop margin, worst over suite [rad]", "*", lambda s, m: s["measures"]["hard_stop_margin_rad"], 3),
    ("Joints & safety", "hard-stop impact speed, worst [rad/s]", "*", lambda s, m: s["measures"]["stop_hit_speed"], 1),
    ("Joints & safety", "hip abduction, worst [rad]", "*", lambda s, m: s["measures"]["hip_abd_max_rad"], 2),
    ("Joints & safety", "self-contact, total over suite [ms]", "*", lambda s, m: s["measures"]["self_contact_ms"], 1),
    ("Joints & safety", "min self clearance, worst [mm]", "*", lambda s, m: s["measures"]["min_clearance_mm"], 1),
    ("Joints & safety", "falls over suite", "*", lambda s, m: 1 if m["end_reason"] == "fall" else 0, 0),
]
WORST = {"hard-stop margin": min, "hard-stop impact": max, "hip abduction": max, "self-contact": sum,
         "min self clearance": min, "falls": sum}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="+")
    ap.add_argument("--motor", default="dc")
    a = ap.parse_args()
    print("| | " + " | ".join(a.labels) + " |")
    print("|---|" + "---|" * len(a.labels))
    for lab in a.labels:
        pass
    pol = {}
    for lab in a.labels:
        f = glob.glob(str(ROOT / f"{lab}__*" / "policy_score.json"))
        pol[lab] = json.loads(Path(f[0]).read_text()).get(a.motor) if f else None
    print("| **Overall score** | " + " | ".join(fmt(pol[l] and pol[l]["overall"], 1) for l in a.labels) + " |")
    print("| **Gates passed** | " + " | ".join(f"{pol[l]['passed']}/{pol[l]['runs']}" if pol[l] else "–" for l in a.labels) + " |")
    section = None
    for sec, name, scn, get, d in ROWS:
        if sec != section:
            print(f"| **{sec}** |" + " |" * len(a.labels))
            section = sec
        cells = []
        for lab in a.labels:
            if scn == "*":
                vals = []
                for f in glob.glob(str(ROOT / f"{lab}__*" / a.motor / "*" / "score.json")):
                    s = json.loads(Path(f).read_text())
                    m = json.loads(Path(f).with_name("metrics.json").read_text())
                    v = get(s, m)
                    if v is not None:
                        vals.append(v)
                fn = next((fn for k, fn in WORST.items() if name.startswith(k)), max)
                cells.append(fmt(fn(vals), d) if vals else "–")
            else:
                r = run(lab, a.motor, scn)
                if r is None:
                    cells.append("–")
                    continue
                v = get(*r)
                cells.append(v if isinstance(v, str) else fmt(v, d))
        print(f"| {name} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
