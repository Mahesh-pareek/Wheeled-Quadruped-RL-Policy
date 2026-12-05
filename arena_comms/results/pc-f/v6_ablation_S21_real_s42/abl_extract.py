"""Extract per-case ablation metrics from one realism back-tester run (21-case suite, S21) into a small JSON.

  python -I abl_extract.py <result_dir> <out.json> [variant_json]

Per case, from summary.csv (written by realism_backtest/backtester): safety_pass, fell, failure_reasons
(self_collision), cot_abs, cot_signed, mean_vx_body_mps, max_sustained_forward_2s_mps, finish_100m_s,
max_pitch_abs_deg, max_roll_abs_deg, terrain_exit_s.
  cot_abs (back-tester, telemetry.py) = sum_t sum_j |tau_j * qdot_j| dt / (m g d), tau = qfrc_actuator of the 16 joints,
  m = total model mass (robot + payload), d = command-aligned progress; None for unsafe runs.
From cases/<id>/analysis/timeseries_sim.csv (every 10 physics steps = 5 ms): wheel_t_over35_s = time with any wheel
|qdot| > 35 rad/s, wheel_frac_over35 = that time / logged duration, wheel_max_radps = max |qdot| over the 4 wheels.
From cases/<id>/analysis/mission.csv (every 20 ms): brake_nose_down_deg = max pitch_deg (positive = nose down, checked
against v_x in the full-stop cases) from the first tick the forward command drops by > 0.5 m/s until the case ends;
brake_window_s = length of that window (cases can end early on a terrain-coverage exit); prebrake_nose_down_deg =
the same maximum over the 2 s before the brake (the gallop's own pitch swing); brake_stop_s / brake_stop_m = time and
progress from the brake until body vx < 0.5 m/s (None if not reached before the case ends).
"""
import csv, json, math, sys
from pathlib import Path

import numpy as np


def load(path):
    with open(path) as f:
        r = csv.reader(f)
        head = next(r)
        rows = [row for row in r if row]
    a = np.array([[float(x) if x not in ("", "nan", "None") else np.nan for x in row] for row in rows])
    return {k: a[:, i] for i, k in enumerate(head)}


def fnum(x):
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def main():
    res, out = Path(sys.argv[1]), Path(sys.argv[2])
    variant = sys.argv[3] if len(sys.argv) > 3 else None
    rows = list(csv.DictReader(open(res / "summary.csv")))
    cases = []
    for r in rows:
        c = {"case_id": r["case_id"], "status": r["status"], "safety_pass": r["safety_pass"] == "True",
             "fell": r["fell"] == "True", "failure_reasons": r["failure_reasons"],
             "self_collision": "self_collision" in r["failure_reasons"],
             "mission_success": r["mission_success"] == "True"}
        for k in ("cot_abs", "cot_signed", "cot_positive", "mean_vx_body_mps", "max_sustained_forward_2s_mps",
                  "achieved_vx_mean", "finish_100m_s", "max_pitch_abs_deg", "max_roll_abs_deg", "max_tilt_deg",
                  "terrain_exit_s", "mechanical_energy_abs_J", "progress_fraction", "cmd_vx", "energy_J"):
            c[k] = fnum(r.get(k))
        d = res / "cases" / r["case_id"] / "analysis"
        try:
            s = load(d / "timeseries_sim.csv")
            t = s["t"]
            dt = np.diff(t, append=t[-1] + (t[-1] - t[-2]))
            w = np.abs(np.stack([s[f"dq_{l}_wheel_joint"] for l in ("FL", "FR", "RL", "RR")], 1))
            over = w.max(1) > 35.0
            c["wheel_t_over35_s"] = float((dt * over).sum())
            c["wheel_frac_over35"] = float((dt * over).sum() / dt.sum())
            c["wheel_max_radps"] = float(w.max())
            c["sim_log_s"] = float(dt.sum())
        except Exception as e:  # noqa: BLE001
            c["timeseries_error"] = repr(e)
        try:
            m = load(d / "mission.csv")
            cmd = m["cmd_vx_mps"]
            run_max = np.maximum.accumulate(cmd)
            idx = np.nonzero(cmd < run_max - 0.5)[0]
            if len(idx):
                i0 = idx[0]
                c["brake_t0_s"] = float(m["time_s"][i0])
                c["brake_v0_mps"] = float(m["vx_body_mps"][i0])
                c["brake_nose_down_deg"] = float(np.nanmax(m["pitch_deg"][i0:]))
                c["brake_nose_up_deg"] = float(-np.nanmin(m["pitch_deg"][i0:]))
                c["brake_window_s"] = float(m["time_s"][-1] - m["time_s"][i0])
                c["brake_v_end_mps"] = float(m["vx_body_mps"][-1])
                pre = (m["time_s"] >= m["time_s"][i0] - 2.0) & (m["time_s"] < m["time_s"][i0])
                c["prebrake_nose_down_deg"] = float(np.nanmax(m["pitch_deg"][pre])) if pre.any() else None
                slow = np.nonzero(m["vx_body_mps"][i0:] < 0.5)[0]
                c["brake_stop_s"] = float(m["time_s"][i0 + slow[0]] - m["time_s"][i0]) if len(slow) else None
                c["brake_stop_m"] = float(m["progress_m"][i0 + slow[0]] - m["progress_m"][i0]) if len(slow) else None
            c["energy_abs_J_mission"] = float(np.sum(m["power_abs_W"][1:] * np.diff(m["time_s"])))
        except Exception as e:  # noqa: BLE001
            c["mission_error"] = repr(e)
        cases.append(c)
    man = json.load(open(res / "manifest.json")) if (res / "manifest.json").exists() else {}
    out.write_text(json.dumps({"result_dir": str(res), "variant": variant,
                               "code_revision": man.get("code_revision"), "base_seed": man.get("base_seed"),
                               "execution_options": man.get("execution_options"), "cases": cases}, indent=1))
    print(f"wrote {out}: {len(cases)} cases")


if __name__ == "__main__":
    main()
