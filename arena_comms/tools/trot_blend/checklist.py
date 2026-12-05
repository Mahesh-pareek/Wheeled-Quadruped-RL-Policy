"""checklist.py: the user's 6-item checklist for a trot build (and, optionally, its blend with the r51 tree).

    python checklist.py BUILD_DIR OUT_DIR --bt REALISM_BACKTEST --cases CASES.json [--workers 4] [--label L]
                        [--blend-dir BLEND_BUILD_DIR --blend-cases BLEND_CASES.json] [--knee-bar 0.10]

1. Runs the back-tester exactly as pc-b's scorecard/card.sh (bench leg curve with mirrored braking, organisers' physics,
   Mahony kp 0.5, IMU noise off / encoder noise on, 5 ms action delays, seed 42, either-axis fall rule).
2. Scores it with pc-b's own score.py (unchanged copy, run in OUT_DIR), so the 7 rows match pc-b's numbers.
3. Adds what score.py does not measure: knee height (forward kinematics from the logged joint angles, roll and pitch,
   anchored on the logged wheel height), self-collision steps, wheel speed above 35 rad/s while the wheel is loaded,
   and the nose-down pitch (positive = nose down) in the first 3 s of each start.
4. Writes OUT_DIR/checklist.json: the 6 items with pass/fail and a margin (>= 0 passes; used to rank checkpoints).

Items (user, 5 Dec) and their bars:
  1 tracking   |v - cmd| <= 0.3 at 3 / 4 / 5 m/s (step test)                         [pc-b row: tracking]
  2 speed7     mean speed at command 7 >= 6.0 m/s and 5 m/s within 5 s of a sudden 7 [pc-b rows: speed, accel]
               (with --blend-dir: the blend also reaches >= 6.5 at command 7 with no fall and no dip > 0.5 m/s)
  3 nose       |pitch| <= 10 deg at the starts and in the step test                   [pc-b row: pitch]
  4 motor      leg saturation <= 15 % of steps, and wheel |speed| > 35 rad/s in < 1 % of loaded wheel-steps [pc-b: motor]
  5 robust     no falls; no rolling lock (8-15 s mean >= 4.5 on every sudden 7); dips <= 0.5   [pc-b: robust, smooth]
  6 knee       lowest knee height >= KNEE_BAR m in every case that stays up, and no self-collision
"""
import argparse, csv, glob, json, math, os, shutil, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEGS = ("FL", "FR", "RL", "RR")


def run_bt(policy, deploy, cases, out, bt, workers, py, reuse=False):
    if reuse and os.path.exists(os.path.join(out, "summary.csv")):
        return
    if os.path.exists(out):
        shutil.rmtree(out)
    cmd = [py, "-m", "backtester", "--policy", policy, "--deploy-cfg", deploy, "--suite", cases, "--seed", "42",
           "--out", out, "--physics", "organisers", "--leg-curve", "bench", "--fall-rule", "either", "--workers", str(workers),
           "--attitude-estimator", "mahony", "--mahony-kp", "0.5", "--sensor-noise-json", os.path.join(HERE, "sensors_noimu.json"),
           "--action-delay-s", "0.005", "--wheel-action-delay-s", "0.005"]
    env = dict(os.environ, OMP_NUM_THREADS="1", PYTHONPATH=os.pathsep.join([".", ".."]))
    with open(out + ".log", "w") as log:
        r = subprocess.run(cmd, cwd=bt, env=env, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode != 0 and not os.path.exists(os.path.join(out, "summary.csv")):   # exit 1 = a case failed safety: still scored
        raise RuntimeError(f"back-tester failed ({r.returncode}), see {out}.log")


def read_csv(path):
    with open(path) as f:
        rows = list(csv.reader(f))
    head = rows[0]
    data = np.array([[float(x) if x not in ("", "nan") else np.nan for x in r] for r in rows[1:] if len(r) == len(head)])
    return {h: data[:, i] for i, h in enumerate(head)}


_FK = {}


def knee_offsets(xml):
    """function(q[16 joints FL..RR hip,thigh,calf,wheel], roll, pitch) -> knee z minus wheel z, per leg (4,)"""
    if xml in _FK:
        return _FK[xml]
    import mujoco
    m = mujoco.MjModel.from_xml_path(xml)
    d = mujoco.MjData(m)
    calf = [m.body(f"{l}_calf_link").id for l in LEGS]
    wheel = [m.body(f"{l}_wheel").id for l in LEGS]
    jadr = [m.jnt_qposadr[m.joint(f"{l}_{j}_joint").id] for l in LEGS for j in ("hip", "thigh", "calf", "wheel")]

    def f(q, roll, pitch):
        d.qpos[:] = m.qpos0
        d.qpos[0:3] = (0, 0, 1.0)
        cr, sr, cp, sp = math.cos(roll / 2), math.sin(roll / 2), math.cos(pitch / 2), math.sin(pitch / 2)
        d.qpos[3:7] = (cr * cp, sr * cp, cr * sp, -sr * sp)   # q = q_pitch(y) * q_roll(x), yaw 0
        for a, v in zip(jadr, q):
            d.qpos[a] = v
        mujoco.mj_kinematics(m, d)
        return np.array([d.xpos[c][2] - d.xpos[w][2] for c, w in zip(calf, wheel)])
    _FK[xml] = f
    return f


def extras(out, xml, fell_cases):
    """knee height, wheel over-speed under load, self-collision, nose-down pitch at the starts"""
    f = knee_offsets(xml)
    res = {"knee_min_m": None, "knee_case": None, "wheel_over35_frac": 0.0, "selfcoll_steps": 0.0, "nose_down_start_deg": None}
    over, loaded = 0, 0
    knee_min, nose = math.inf, -math.inf
    for cdir in sorted(glob.glob(os.path.join(out, "cases", "*"))):
        case = os.path.basename(cdir).split("_", 1)[1].rsplit("_t", 1)[0]
        ts, ms = os.path.join(cdir, "analysis", "timeseries_sim.csv"), os.path.join(cdir, "analysis", "mission.csv")
        met = os.path.join(cdir, "analysis", "metrics.json")
        if os.path.exists(met) and case not in fell_cases:   # a fall makes contacts of its own: counted under robust
            sc = json.load(open(met)).get("self_collision") or {}
            res["selfcoll_steps"] = max(res["selfcoll_steps"], float(sc.get("steps_frac") or 0.0))
        if not (os.path.exists(ts) and os.path.exists(ms)):
            continue
        s, mi = read_csv(ts), read_csv(ms)
        roll = np.interp(s["t"], mi["time_s"], np.radians(mi["roll_deg"]))
        pitch = np.interp(s["t"], mi["time_s"], np.radians(mi["pitch_deg"]))
        for leg in LEGS:
            w = np.abs(s[f"dq_{leg}_wheel_joint"]); c = s.get(f"cn_{leg}_wheel_collision")
            on = (c > 0) if c is not None else np.ones_like(w, bool)
            over += int(np.sum((w > 35.0) & on)); loaded += int(np.sum(on))
        if case not in fell_cases:
            qcols = [s[f"q_{l}_{j}_joint"] for l in LEGS for j in ("hip", "thigh", "calf", "wheel")]
            step = max(1, len(s["t"]) // 400)
            for i in range(0, len(s["t"]), step):
                off = f([qc[i] for qc in qcols], roll[i], pitch[i])
                kz = min(s[f"foot_z_{l}_wheel_collision"][i] + off[k] for k, l in enumerate(LEGS))
                if kz < knee_min:
                    knee_min, res["knee_case"] = float(kz), case
        # starts: command rises from ~0 to >= 3; nose-down pitch over the next 3 s
        cmd, t = mi["cmd_vx_mps"], mi["time_s"]
        for i in range(1, len(cmd)):
            if cmd[i - 1] < 0.5 <= cmd[i] and cmd[i] >= 0.5:
                win = (t >= t[i]) & (t < t[i] + 3.0)
                if win.any():
                    nose = max(nose, float(np.max(mi["pitch_deg"][win])))
    res["knee_min_m"] = None if knee_min == math.inf else round(knee_min, 3)
    res["wheel_over35_frac"] = round(over / loaded, 4) if loaded else 0.0
    res["nose_down_start_deg"] = None if nose == -math.inf else round(nose, 1)
    return res


def blend_score(out):
    """hand-over cases on the blend build: falls, dip at the switches, speed at command 7"""
    r = {"fell": [], "v7": None, "dip": 0.0}
    for cdir in sorted(glob.glob(os.path.join(out, "cases", "*"))):
        case = os.path.basename(cdir).split("_", 1)[1].rsplit("_t", 1)[0]
        cs = os.path.join(cdir, "case_summary.json"); ms = os.path.join(cdir, "analysis", "mission.csv")
        if os.path.exists(cs) and json.load(open(cs)).get("fell"):
            r["fell"].append(case)
        if not os.path.exists(ms):
            continue
        mi = read_csv(ms); t, v, c = mi["time_s"], mi["vx_body_mps"], mi["cmd_vx_mps"]
        hold7 = (c >= 6.99)
        if hold7.sum() > 150:
            late = t >= t[hold7][0] + 6.0
            if (late & hold7).any():
                v7 = float(np.mean(v[late & hold7]))
                r["v7"] = v7 if r["v7"] is None else min(r["v7"], v7)
        # dip: before the first command drop (the start and the up-switches 3.3 and 6.0), the largest fall of the
        # 0.5 s mean speed below its running maximum
        vs = np.convolve(v, np.ones(25) / 25, mode="same")
        drop = np.nonzero(np.diff(c) < -1e-6)[0]
        end = int(drop[0]) if len(drop) else len(t)
        peak, dip = -math.inf, 0.0
        for i in range(12, max(12, end - 12)):
            peak = max(peak, vs[i]); dip = max(dip, peak - vs[i])
        r["dip"] = max(r["dip"], round(dip, 2))
    return r


def items(S, X, B, knee_bar):
    sd = S.get("sudden", [])
    it = {}
    err = S.get("track_err_3_5", 9.0)
    it["tracking"] = {"pass": err <= 0.3, "margin": round(0.3 - err, 3), "err_3_5": err, "steps": S.get("steps")}
    v7, t5 = S.get("v7", 0.0) or 0.0, S.get("t_to_5", 99.0)
    t5 = 99.0 if t5 != t5 else t5
    m = min(v7 - 6.0, (5.0 - t5) / 5.0)
    p = v7 >= 6.0 and t5 <= 5.0
    if B is not None:
        bv = B["v7"] if B["v7"] is not None else 0.0
        m = min(m, bv - 6.5, 0.5 - B["dip"], -1.0 * len(B["fell"]))
        p = p and bv >= 6.5 and B["dip"] <= 0.5 and not B["fell"]
    it["speed7"] = {"pass": p, "margin": round(m, 3), "v7": v7, "t_to_5": t5, "blend": B}
    ps, pst = S.get("pitch_start", 99.0), S.get("pitch_steps", 99.0)
    it["nose"] = {"pass": ps <= 10 and pst <= 10, "margin": round(10 - max(ps, pst), 2), "pitch_start": ps,
                  "pitch_steps": pst, "nose_down_start_deg": X["nose_down_start_deg"]}
    sat = S.get("motor_sat") or 0.0
    it["motor"] = {"pass": sat <= 0.15 and X["wheel_over35_frac"] < 0.01,
                   "margin": round(min((0.15 - sat) / 0.15, (0.01 - X["wheel_over35_frac"]) / 0.01), 3),
                   "leg_sat": sat, "wheel_over35_frac": X["wheel_over35_frac"]}
    fell, lock, dip = S.get("fell", []), S.get("lock", 9), S.get("dip_steps", 9.0)
    it["robust"] = {"pass": not fell and lock == 0 and dip <= 0.5,
                    "margin": round(min(-len(fell), -lock, 0.5 - dip) if (fell or lock) else 0.5 - dip, 3),
                    "fell": fell, "lock": lock, "dip_steps": dip, "late": [s["late"] for s in sd]}
    km = X["knee_min_m"] if X["knee_min_m"] is not None else 0.0
    it["knee"] = {"pass": km >= knee_bar and X["selfcoll_steps"] == 0.0,
                  "margin": round(km - knee_bar if X["selfcoll_steps"] == 0.0 else -X["selfcoll_steps"] * 100, 3), "knee_min_m": X["knee_min_m"],
                  "knee_case": X["knee_case"], "selfcoll_steps": X["selfcoll_steps"]}
    return it


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("build"); ap.add_argument("out")
    ap.add_argument("--bt", required=True); ap.add_argument("--cases", default=os.path.join(HERE, "cases_trot.json"))
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--label")
    ap.add_argument("--blend-dir"); ap.add_argument("--blend-cases", default=os.path.join(HERE, "cases_blend.json"))
    ap.add_argument("--knee-bar", type=float, default=0.10)
    ap.add_argument("--keep-timeseries", action="store_true")
    ap.add_argument("--reuse", action="store_true", help="score an existing back-test output instead of re-running it")
    a = ap.parse_args()
    py = sys.executable
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True)
    label = a.label or os.path.basename(out)
    bt_out = os.path.join(out, "bt")
    run_bt(os.path.abspath(os.path.join(a.build, "policy.pt")), os.path.abspath(os.path.join(a.build, "deploy.yaml")),
           os.path.abspath(a.cases), bt_out, a.bt, a.workers, py, a.reuse)
    shutil.copy(os.path.join(HERE, "pcb_score.py"), os.path.join(out, "score.py"))   # pc-b's score.py, unchanged
    sc = subprocess.run([py, os.path.join(out, "score.py"), bt_out, label], capture_output=True, text=True)
    open(os.path.join(out, "score.txt"), "w").write(sc.stdout + sc.stderr)
    S = json.loads(open(os.path.join(out, "scores.jsonl")).read().strip().splitlines()[-1])
    xml = os.path.join(os.path.abspath(a.bt), "..", "xterra_loco", "mjlab", "assets", "dhav1w", "xmls", "dhav1w.xml")
    fell_cases = {"steps": "steps_1_7_brake", "down_7_to_3": "down_7_to_3", "turn": "turn_5_wz05", "side": "side_3_vy05"}
    fc = {fell_cases.get(x, x) for x in S.get("fell", [])}
    X = extras(bt_out, xml, fc)
    B = None
    if a.blend_dir:
        b_out = os.path.join(out, "bt_blend")
        run_bt(os.path.abspath(os.path.join(a.blend_dir, "policy.pt")), os.path.abspath(os.path.join(a.blend_dir, "deploy.yaml")),
               os.path.abspath(a.blend_cases), b_out, a.bt, a.workers, py, a.reuse)
        B = blend_score(b_out)
    it = items(S, X, B, a.knee_bar)
    res = {"label": label, "items": it, "all_pass": all(v["pass"] for v in it.values()), "pcb": S, "extras": X}
    json.dump(res, open(os.path.join(out, "checklist.json"), "w"), indent=1)
    if not a.keep_timeseries:
        for d in (bt_out, os.path.join(out, "bt_blend")):
            for p in glob.glob(os.path.join(d, "cases", "*", "analysis", "timeseries_*.csv")) + \
                     glob.glob(os.path.join(d, "cases", "*", "analysis", "action_judgements.csv")):
                os.remove(p)
            for p in glob.glob(os.path.join(d, "cases", "*", "streams")):
                shutil.rmtree(p, ignore_errors=True)
    print(f"== {label}: " + " ".join(f"{k}:{'OK' if v['pass'] else 'FAIL'}({v['margin']})" for k, v in it.items()))
    print(sc.stdout.strip())
    print("extras", json.dumps(X))


if __name__ == "__main__":
    main()
