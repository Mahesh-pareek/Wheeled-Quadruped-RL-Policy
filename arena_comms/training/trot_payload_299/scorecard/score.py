"""score.py OUT [LABEL]: loop scorecard (5 Dec) for a loop_cheap.json backtest folder. Prints one block + appends a JSON line
to trot47/loop/scores.jsonl. Criteria (user, 5 Dec): robustness, tracking, top speed >= 6 (6.5 target), low pitch at start and
any time, smooth transitions, good acceleration, motor usage under limits."""
import csv, glob, json, os, sys
OUT = sys.argv[1]; LABEL = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(OUT.rstrip("/"))


def mission(case):
    f = glob.glob(os.path.join(OUT, "cases", f"*_{case}_t*", "analysis", "mission.csv"))
    if not f:
        return None
    r = list(csv.DictReader(open(f[0])))
    return {k: [float(x[k]) for x in r] for k in ("time_s", "world_y_m", "vx_body_mps", "vy_body_mps", "yaw_rate_radps",
                                                  "pitch_deg", "tilt_deg")}


def win(m, k, a, b):
    v = [x for t, x in zip(m["time_s"], m[k]) if a <= t < b]
    return v


def mean(v):
    return sum(v) / len(v) if v else float("nan")


def mx(v):
    return max(v) if v else float("nan")


def summ(case):
    for f in glob.glob(os.path.join(OUT, "cases", f"*_{case}_t*", "case_summary.json")):
        return json.load(open(f))
    return {}


def motor(case):
    f = glob.glob(os.path.join(OUT, "cases", f"*_{case}_t*", "analysis", "metrics.json"))
    if not f:
        return None
    pj = json.load(open(f[0])).get("per_joint") or {}
    legs = {k: v for k, v in pj.items() if "wheel" not in k}
    return {"sat": max(v.get("saturated_frac", 0) for v in legs.values()),
            "peak": max(v.get("tau_peak_frac_of_limit", 0) for v in legs.values()),
            "rms": mean([v.get("tau_rms", 0) for v in legs.values()])}


S = {"label": LABEL, "imu": "off"}
fell = []
# steps 1..7 (4 s each from t=1), brake at 33
m = mission("steps_1_7_brake")
if m:
    trk = {}
    for c in (3, 4, 5, 6, 7):
        t0 = 1 + 4 * (c - 1)
        trk[c] = mean(win(m, "vx_body_mps", t0 + 1.5, t0 + 4 if c < 7 else 33))
    S["steps"] = {c: round(v, 2) for c, v in trk.items()}
    S["track_err_3_5"] = round(max(abs(trk[c] - c) for c in (3, 4, 5)), 2)
    S["v7"] = round(trk[7], 2)
    S["pitch_steps"] = round(mx([abs(p) for p in win(m, "pitch_deg", 1, 33)]), 1)
    dips = []
    for c in range(2, 8):
        t0 = 1 + 4 * (c - 1)
        prev = mean(win(m, "vx_body_mps", t0 - 1, t0)); low = min(win(m, "vx_body_mps", t0, t0 + 3) or [prev])
        dips.append(prev - low)
    S["dip_steps"] = round(max(dips), 2)
    S["drift_y"] = round(abs(win(m, "world_y_m", 32.9, 33.0)[-1]) if win(m, "world_y_m", 32.9, 33.0) else float("nan"), 1)
    S["brake_end_v"] = round(abs(mean(win(m, "vx_body_mps", 37, 38))), 2)
    S["pitch_brake"] = round(mx([abs(p) for p in win(m, "pitch_deg", 33, 38)]), 1)
    if summ("steps_1_7_brake").get("fell"):
        fell.append("steps")
# sudden 7 (3 seeds + 12 kg)
sd = []
for k in ("a", "b", "c", "12kg"):
    m = mission(f"sudden7_{k}")
    if not m:
        continue
    v = m["vx_body_mps"]; t = m["time_s"]
    t5 = next((ti for ti, vi in zip(t, v) if vi >= 5.0), float("nan"))
    late = mean(win(m, "vx_body_mps", 8, 15))
    sd.append({"k": k, "pitch": round(mx([abs(p) for p in win(m, "pitch_deg", 0, 16)]), 1), "t5": round(t5 - 1, 1),
               "late": round(late, 2), "peak": round(mx(win(m, "vx_body_mps", 1, 16)), 2)})
    if summ(f"sudden7_{k}").get("fell") or mx(win(m, "tilt_deg", 0, 20)) > 60:
        fell.append(f"sudden7_{k}")
S["sudden"] = sd
S["lock"] = sum(1 for s in sd if s["late"] < 4.5)
S["pitch_start"] = max((s["pitch"] for s in sd), default=float("nan"))
S["t_to_5"] = max((s["t5"] for s in sd), default=float("nan"))
# 7 -> 3 -> 6 transitions
m = mission("down_7_to_3")
if m:
    S["down3"] = round(mean(win(m, "vx_body_mps", 15, 18)), 2); S["back6"] = round(mean(win(m, "vx_body_mps", 21, 24)), 2)
    S["pitch_trans"] = round(mx([abs(p) for p in win(m, "pitch_deg", 11, 24)]), 1)
    if summ("down_7_to_3").get("fell"):
        fell.append("down_7_to_3")
m = mission("turn_5_wz05")
if m:
    S["turn"] = {"wz": round(mean(win(m, "yaw_rate_radps", 11, 17)), 2), "vx": round(mean(win(m, "vx_body_mps", 11, 17)), 2),
                 "tilt": round(mx(win(m, "tilt_deg", 9, 17)), 1)}
    if summ("turn_5_wz05").get("fell") or S["turn"]["tilt"] > 60:
        fell.append("turn")
m = mission("side_3_vy05")
if m:
    S["side"] = {"vy": round(mean(win(m, "vy_body_mps", 9, 15)), 2), "tilt": round(mx(win(m, "tilt_deg", 7, 15)), 1)}
    if summ("side_3_vy05").get("fell") or S["side"]["tilt"] > 60:
        fell.append("side")
S["fell"] = fell
MC = {"steps_1_7_brake": "steps", "sudden7_a": "sudden7_a", "sudden7_12kg": "sudden7_12kg"}
mo = [motor(c) for c, f in MC.items() if f not in fell]  # fallen cases excluded: a fall saturates everything
mo = [x for x in mo if x]
S["motor_sat"] = round(max(x["sat"] for x in mo), 3) if mo else None
S["motor_peak"] = round(max(x["peak"] for x in mo), 2) if mo else None
S["motor_rms"] = round(mean([x["rms"] for x in mo]), 2) if mo else None
# verdicts (bars)
bars = {"robust": not fell, "tracking": S.get("track_err_3_5", 9) <= 0.3, "speed": S.get("v7", 0) >= 6.0,
        "pitch": S.get("pitch_start", 99) <= 10 and S.get("pitch_steps", 99) <= 10,
        "smooth": S["lock"] == 0 and S.get("dip_steps", 9) <= 0.5, "accel": S.get("t_to_5", 99) <= 5.0,
        "motor": (S["motor_sat"] or 0) <= 0.15}  # user 5 Dec: leg saturation under 15 % is good
S["pass"] = bars
print(f"== {LABEL}: " + " ".join(f"{k}:{'OK' if v else 'FAIL'}" for k, v in bars.items()))
print(f"  steps 3-7 {S.get('steps')} err3-5 {S.get('track_err_3_5')} v7 {S.get('v7')} pitch {S.get('pitch_steps')} "
      f"dip {S.get('dip_steps')} drift_y {S.get('drift_y')} brake v {S.get('brake_end_v')} pitch {S.get('pitch_brake')}")
for s in sd:
    print(f"  sudden7 {s['k']}: pitch {s['pitch']} t->5 {s['t5']} s late {s['late']} peak {s['peak']}")
print(f"  7->3->6: {S.get('down3')} / {S.get('back6')} pitch {S.get('pitch_trans')} | turn {S.get('turn')} | side {S.get('side')}")
print(f"  fell {fell} | motor sat {S['motor_sat']} peak {S['motor_peak']} rms {S['motor_rms']}")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scores.jsonl"), "a") as f:
    f.write(json.dumps(S) + "\n")
