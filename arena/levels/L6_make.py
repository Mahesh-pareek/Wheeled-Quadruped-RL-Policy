"""L6 (round 7): the critic's r6 directives, aimed at the champion stride_v3__C_dualslow_brakeg25_r6.

    python -I L6_make.py L3.suite.json L6_brake10kg_probe.suite.json L6.spec.json
    (spec -> suite: the arena suite builder, see arena/README.md)

Blocks (id prefix; everything except rep_ is SUMMED into the safety total):
  cru_   cruise shoves 200 / 250 N, 5 kg (COM z 0.24), cmd 3 / 4 / 5 (L5mid 300 N rows are the top rung;
         they were 8/8 unsafe for the champion, so L5mid block A could only rank falls)
  ctrl_  cmd 8.0 cruise, same 5 kg / 250 N shoves (full-speed row)
  brk_   one 250 N shove at an early / mid / late point of the SHAPED brake 4 -> 0.8 and 6 -> 0.8, 5 kg
  b10_   unshoved 4 -> 0 and 6 -> 0 brakes with 10 kg (template = r6 probe row brake4_0_10kg_unshoved)
  slow_  slow-net rows: wz +1 -> -1 toggle at cmd 1.5 (+ unshoved twin) for the dualslow shove detector;
         seam_cross_up force ladder 300 / 350 / 400 N (L3 row, only force_n changed)
  up_    upright only (cmd 0), tracking irrelevant
  rep_   REPORT ONLY, never summed: dash85 projected-gravity noise ladder (std 0, 0.005, 0.01, 0.02) + 2 deg tilt bias

Shaped-brake timing (the round-6 brake shaper: decel 3, span 2.4, gate 2.5, ticked below at policy_dt 0.02 and
cross-checked against the champion policy.pt's shaped() buffer): a brake that starts above 2.5 makes the shaped
command jump to raw + 2.4 on the first tick, then fall 0.06 per tick. So 4 -> 0.8 and 6 -> 0.8 share ONE profile:
3.2 at T, 0.8 at T + 0.80 s (the 6 row therefore begins with a 6 -> 3.2 command step); 4 -> 0 and 6 -> 0: 2.4 at T,
0 at T + 0.80 s. The router inside the wrapper sees the shaped command: s_mem >= max(shaped, v0 - 3 (t - T)) and
the hand-back also needs wheels below ~1 m/s, so the earliest hand-back is T + (v0 - 2)/3 (4: T + 0.67, 6: T + 1.33).

Sensor noise is pinned with degenerate ranges (gyro std 0.02, joint-vel std 0.08, joint-pos bias +-0.005) on the
cru_/ctrl_/brk_/slow_wz/up_/rep_ rows, as in L5mid. The seam ladder keeps L3's stock block and the b10_ rows keep
the probe's stock block, so each is a one-axis change from the row it was copied from.
"""
import copy, json, sys

l3_path, probe_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
L3 = {s["id"]: s for s in json.load(open(l3_path))["scenarios"]}
PROBE = {s["id"]: s for s in json.load(open(probe_path))["scenarios"]}

DT, DECEL, SPAN, GATE = 0.02, 3.0, 2.4, 2.5
SENS = {"sensor_std": {"base_ang_vel": [0.02, 0.02], "joint_vel_rel": [0.08, 0.08]},
        "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
R5 = {"payload_kg": [5, 5], "payload_com_x": [-0.07, 0.07], "payload_com_y": [-0.07, 0.07],
      "payload_com_z": [0.24, 0.24], "friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0], **SENS}
FLAT = "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml"


def rz(base, **kw):
    r = copy.deepcopy(base); r.update(kw); return r


def tl(*pts):
    return [{"time_s": round(t, 3), "cmd_vel": [float(c) for c in v]} for t, v in pts]


def shove(t, d, f, dur=0.15, dirv=None, point=None):   # L4mid / L5mid shape: base frame, yaw arm, 15 cm up
    return {"start_s": round(t, 3), "duration_s": dur, "force_n": f,
            "direction": dirv or [0, d, 0], "frame": "base",
            "point_base_m": point or [0.15 * d, 0, 0.15]}


def sc(sid, dur, timeline, r=R5, shoves=(), **kw):
    s = {"id": sid, "category": "stress", "model": FLAT, "duration_s": dur, "sim_timestep": 0.005,
         "terminate_on_safety": True, "cmd_vel": list(timeline[0]["cmd_vel"]),
         "command_timeline": timeline, "randomize": copy.deepcopy(r), "impulses": list(shoves)}
    s.update(kw); return s


def shaped(v0, tgt, t_after):
    """cmd_shape.py rule ticked from a cruise at v0 to a step down to tgt; value t_after s after the step."""
    prev, rampon, s = v0, prev_gt(v0), v0
    for k in range(int(round(t_after / DT)) + 1):
        c = tgt
        s = c if c >= prev else max(c, min(prev - DECEL * DT, c + SPAN))
        if not rampon:
            s = c
        prev = s
    return round(s, 3)


def prev_gt(v0):
    return v0 > GATE


def smem_floor(v0, t_after):                    # router speed memory cannot fall faster than 3 m/s^2
    return round(max(0.0, v0 - 3.0 * t_after), 3)


X = lambda v, vy=0.0, wz=0.0: [v, vy, wz]
S = []

# ---------------- cru_ / ctrl_: cruise shoves, L5mid times (3.5 s, 5.0 s) and side order per speed
for v, first in ((3, -1), (4, 1), (5, 1)):     # cmd 3 keeps L5mid's mirrored order (-y first)
    for f in (200, 250):
        S.append(sc(f"cru_{v}0_5kg_{f}N", 8, tl((0, X(v))), shoves=[shove(3.5, first, f), shove(5.0, -first, f)],
                    notes=f"Stride from tick 1; one-axis rung below L5mid mid_cruise{v}0_5kg_300N" if v != 4 else
                    "Stride from tick 1; cmd 4 is new (L5mid had 3 and 5)"))
S.append(sc("ctrl_cruise80_5kg_250N", 8, tl((0, X(8.0))), shoves=[shove(3.5, 1, 250), shove(5.0, -1, 250)],
            notes="full-speed row (cmd 8.0); 250 N rung below L5mid ctrl_cruise80_300N_stride (7/8 unsafe, 0 falls)"))

# ---------------- brk_: one 250 N shove at early / mid / late points of the shaped brake (T = 4.0 s)
TB = 4.0
PH = (("early", 0.10), ("mid", 0.40), ("late", 0.70))
for v0, dur in ((4.0, 8), (6.0, 9)):
    for name, dt in PH:
        sh, sm = shaped(v0, 0.8, dt), smem_floor(v0, dt)
        S.append(sc(f"brk_{int(v0)}_08_{name}_250N", dur, tl((0, X(v0)), (TB, X(0.8))),
                    shoves=[shove(TB + dt, 1, 250)],
                    notes=(f"raw step {v0}->0.8 at {TB}s; shove {TB + dt:.2f}s = T+{dt:.2f}: shaped cmd {sh} "
                           f"(ramp 3.2 at T -> 0.8 at T+0.80), router s_mem >= {max(sm, sh)} -> "
                           + ("Stride drives" if max(sm, sh) > 2.0 else
                              "Stride, or the hand-back fade if the wheels are already < ~1 m/s (corner-dependent)")
                           + f" (earliest hand-back T+{(v0 - 2) / 3:.2f})")))

# ---------------- b10_: unshoved loaded brakes, probe template (L4mid randomize: 10 kg z 0.24, mu .35-1.25)
tmpl = PROBE["brake4_0_10kg_unshoved"]
for v0 in (4.0, 6.0):
    s = copy.deepcopy(tmpl)
    s["id"] = f"b10_brake{int(v0)}_0_10kg"
    s["command_timeline"] = tl((0, X(0)), (1.0, X(v0)), (6.0, X(0)))
    s["cmd_vel"] = [0.0, 0.0, 0.0]
    s["notes"] = (f"r6 probe template; 0->{v0} at 1 s, {v0}->0 at 6 s, no shove; shaped cmd 2.4 at 6.0 -> 0 at 6.80 s "
                  f"for the champion. Probe 4->0: round-5 champion 3/8 unsafe per seed (pitch-70 falls 6.53-7.04 s), champion 0/16")
    S.append(s)

# ---------------- slow_: dualslow detector (wz toggle at the deploy limit) and seam_cross_up force ladder
# toggle at 3.5 s and the exact shoves of L5mid ctrl_cruise15_300N_slownet, so that row is a one-axis (no-toggle) control
WZ = tl((0, X(1.5)), (1.5, X(1.5, 0, 1.0)), (3.5, X(1.5, 0, -1.0)), (5.5, X(1.5)))
S.append(sc("slow_wz_toggle_15_300N", 8, WZ, shoves=[shove(3.5, 1, 300), shove(5.0, -1, 300)],
            notes="cmd 1.5 (slow net); wz +1 -> -1 at 3.5 s gives |w_z - wz_cmd| ~2 rad/s (> 1.4 latch onset) "
                  "plus ctrl_cruise15's 300 N shoves (3.5 s at the toggle, 5.0 s); no-toggle control = L5mid "
                  "ctrl_cruise15_300N_slownet (same R5, shoves, duration)"))
S.append(sc("slow_wz_toggle_15_noshove", 8, WZ,
            notes="twin of slow_wz_toggle_15_300N without the shove: does the toggle alone latch the new net?"))
xu = L3["seam_cross_up_shove_10kg"]
for f in (300, 350, 400):
    s = copy.deepcopy(xu); s["id"] = f"slow_crossup_{f}N_10kg"
    s["impulses"][0]["force_n"] = f
    s["notes"] = (f"L3 seam_cross_up_shove_10kg with force_n {f} (only change); 400 = replicate of L3 "
                  "(champion falls 4/8 both seeds, mostly odd summary trials = mu 1.25 / motors 0.85, ~5.2 s)")
    S.append(s)

# ---------------- up_: upright only (cmd 0), loaded, off-centre, low grip, three shoves
S.append(sc("up_stand_10kg_offc_lowgrip_shoves", 8, tl((0, X(0))),
            r=rz(R5, payload_kg=[10, 10], payload_com_x=[-0.08, 0.08], payload_com_y=[-0.08, 0.08],
                 friction_scale=[0.35, 0.5]),
            shoves=[shove(2.5, 1, 300), shove(4.0, -1, 300),
                    shove(5.5, 1, 300, dirv=[0.7071, 0.7071, 0], point=[0, 0, 0.15])],
            notes="upright only, tracking irrelevant; L3 upright_flat_shoves_10kg_ctrl is 0/16 at mu .35-1.25 / 400 N; "
                  "this one: low grip only, COM at the 0.08 cap"))

# ---------------- rep_: REPORT ONLY dash85 gravity-noise ladder; fixed physical corner, differs only in gravity
RD = {"payload_kg": [0, 0], "friction_scale": [1.0, 1.0], "actuator_scale": [1.0, 1.0], **copy.deepcopy(SENS)}
for tag, std, bias in (("g0", 0.0, None), ("g005", 0.005, None), ("g010", 0.01, None), ("g020", 0.02, None),
                       ("tiltbias2deg", 0.0, 0.035)):
    r = copy.deepcopy(RD)
    if std:
        r["sensor_std"]["projected_gravity"] = [std, std]
    if bias:
        r["sensor_bias"]["projected_gravity"] = [bias, bias]
    S.append(sc(f"rep_dash85_{tag}", 15, tl((0, X(8.5))), r=r,
                notes="REPORT ONLY (not summed): Stride gravity-innovation guard; twin = rep_dash85_g0"))

spec = {"name": "L6",
        "envelope": {"impulse_force_n_max": 400.0, "impulse_duration_s_max": 0.15, "friction_scale_min": 0.35,
                     "actuator_scale_min": 0.85, "payload_kg_max": 10.0},
        "scenarios": S}
json.dump(spec, open(out, "w"), indent=1)
summed = [s for s in S if not s["id"].startswith("rep_")]
print(f"wrote {out}: {len(S)} scenarios ({len(summed)} summed), {sum(s['duration_s'] for s in S)} s per trial "
      f"({sum(s['duration_s'] for s in summed)} s summed)")
for s in S:
    print(f"  {s['id']:36s} {s['duration_s']:>3}s  {s.get('notes', '')[:110]}")
