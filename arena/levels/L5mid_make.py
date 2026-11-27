"""L5mid (round 6): stability at mid speeds 2-6 m/s, plus the user's start/brake tilt and IMU-noise blocks.

    python -I L5mid_make.py L4mid.suite.json L5mid.spec.json
    (spec -> suite: the arena suite builder, see arena/README.md)

Three blocks, told apart by the id prefix (score them separately):
  mid_*   mid-speed pressure, 5 kg (L4mid's 10 kg + 300 N saturates: 8/8 unsafe even on its 3.0 and 7.0 controls)
  tilt_*  14 Nov request "very high tilt at the time of braking and starting": start steps and brakes, no shoves,
          judged on max_pitch_abs_deg / max_tilt_deg / fell, not tracking
  imu_*   14 Nov request "add some noise to imu data": copies of five mid_/tilt_ twins with only the gyro /
          projected-gravity noise changed
ctrl_*   controls outside the 2.0/2.5 band (slow net at 1.5, Stride at 8.0).

Router facts used for timing (the low-speed router's forward(), switch 2.0/2.5, fade 0.2 s):
  s_mem = max(cmd, min(s_prev, max(v_w, s_prev - 3*0.02))), v_w = wg * obs_wheel_dq with wg = 3.44 read
  from the champion policy.pt (= 2.0 * 0.086 m / 0.05 obs scale) -> v_w ~ 2 x wheel ground speed.
  So s_mem >= cmd and s_mem >= ~2 v: the hand-back (s_mem <= 2.0) needs cmd <= 2.0 AND v < ~1.0 m/s.
  A brake to 2.2, 1.8 or 1.5 never hands back (Stride drives below its band); only targets <= ~0.8 do,
  at the moment the wheels pass ~1 m/s, which depends on the stress corner (L3 brake30 champion:
  3.1 -> 0.45 m/s in 0.5 s on mu 1.25, still ~2 m/s 1 s later on mu 0.35). Down-switch shoves are
  therefore a bracket of two shoves 0.4 s apart, timing unverified. A start at 2.0 < cmd < 2.5 keeps the slow
  net; the up-switch fires on the tick the command reaches >= 2.5 (exact).

Every scenario pins its sensor noise with degenerate ranges (gyro std 0.02 rad/s, joint-vel std 0.08,
joint-pos bias +-0.005) so that stress-mode parity does not switch channels on/off between twins; the imu_
copies differ from their twins only in base_ang_vel / projected_gravity.
"""
import copy, json, os, sys

src, out = sys.argv[1], sys.argv[2]
L4 = {s["id"]: s for s in json.load(open(src))["scenarios"]}
SC = "xterra_loco/mjlab/assets/dhav1w/xmls"   # repo-relative, as in the other suites
HARD0 = os.path.join(SC, "arena_L0b_hard_hard0.xml")   # same file L3 / L4mid use; --hard --seed 0 --size 30
HARD3 = os.path.join(SC, "arena_L1_hard3.xml")         # same file L1 uses;      --hard --seed 3 --size 30
RUBBLE_BOUNDS = [-15.0, 15.0, -15.0, 15.0]              # feature centres span -16.5..15.0 / -15.8..15.5 (size 30)

SENS = {"sensor_std": {"base_ang_vel": [0.02, 0.02], "joint_vel_rel": [0.08, 0.08]},
        "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}}
R5 = {"payload_kg": [5, 5], "payload_com_x": [-0.07, 0.07], "payload_com_y": [-0.07, 0.07],
      "payload_com_z": [0.24, 0.24], "friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0], **SENS}
R0 = {"payload_kg": [0, 5], "payload_com_x": [-0.07, 0.07], "payload_com_y": [-0.07, 0.07],
      "payload_com_z": [0.1, 0.24], "friction_scale": [1.0, 1.25], "actuator_scale": [0.85, 1.0], **SENS}


def rz(base, **kw):
    r = copy.deepcopy(base); r.update(kw); return r


def tl(*pts):
    return [{"time_s": round(t, 3), "cmd_vel": [float(c) for c in v]} for t, v in pts]


def shove(t, d, f=300, dur=0.15):            # L4mid's shove shape: base frame, off-centre (yaw arm), 15 cm up
    return {"start_s": round(t, 3), "duration_s": dur, "force_n": f, "direction": [0, d, 0], "frame": "base",
            "point_base_m": [0.15 * d, 0, 0.15]}


def sc(sid, dur, timeline, r=R5, shoves=(), **kw):
    s = {"id": sid, "category": "stress", "duration_s": dur, "cmd_vel": list(timeline[0]["cmd_vel"]),
         "command_timeline": timeline, "randomize": copy.deepcopy(r), "impulses": list(shoves)}
    s.update(kw); return s


X = lambda v, vy=0.0, wz=0.0: [v, vy, wz]
S = []

# ---------------- block A: mid-speed pressure (5 kg at COM z 0.24, L4mid shove shape)
# (critic r6: the L4mid byte-copy anchor was cut; L4mid mid_cruise50_300N_band is the top of the dose ladder)
S.append(sc("mid_cruise30_5kg_300N", 8, tl((0, X(3.0))), shoves=[shove(3.5, -1), shove(5.0, 1)]))   # mirrored order
S.append(sc("mid_cruise50_5kg_300N", 8, tl((0, X(5.0))), shoves=[shove(3.5, 1), shove(5.0, -1)]))
S.append(sc("mid_cruise50_5kg_400N", 8, tl((0, X(5.0))), shoves=[shove(3.5, 1, 400), shove(5.0, -1, 400)]))
# same speed, which net: 2.4 from t=0 keeps the slow net (never reaches 2.5), 2.6 from t=0 is Stride
S.append(sc("mid_slownet24_300N", 8, tl((0, X(2.4))), shoves=[shove(3.5, 1), shove(5.0, -1)]))
S.append(sc("mid_stride26_300N", 8, tl((0, X(2.6))), shoves=[shove(3.5, 1), shove(5.0, -1)]))
# up-switch fade from a rolling start (L3 handover_up is from rest with 10 kg); twin keeps the slow net
S.append(sc("mid_up15_30_fade_shove", 8, tl((0, X(1.5)), (3.0, X(3.0))), shoves=[shove(3.1, 1)]))
S.append(sc("mid_up15_24_noswitch_shove", 8, tl((0, X(1.5)), (3.0, X(2.4))), shoves=[shove(3.1, 1)]))
# joystick pumping across the seam: 0.6 <-> 2.6 every 1.5 s. Each 0.6 phase slows the wheels below ~1 m/s
# (hand-back), each 2.6 step is an exact up-switch; shoves 0.1 s into two up-fades
hov = [(0, X(0.6))] + [(1.5 * k, X(2.6 if k % 2 else 0.6)) for k in range(1, 7)]
S.append(sc("mid_pump06_26_shoves", 10.5, tl(*hov), shoves=[shove(1.5 * 3 + 0.1, 1), shove(1.5 * 5 + 0.1, -1)]))
# brakes through the down-switch (target 0.8 so the wheels cross ~1 m/s); shove bracket 0.4 s apart
S.append(sc("mid_brake4_08_shoves_bracket", 9, tl((0, X(4.0)), (4.0, X(0.8))),
            shoves=[shove(4.7, 1), shove(5.1, -1)]))
S.append(sc("mid_brake6_08_shoves_bracket", 10, tl((0, X(6.0)), (4.0, X(0.8))),
            shoves=[shove(5.1, 1), shove(5.5, -1)]))
# Stride below its band: brake 6 -> 1.8 never hands back (v_w ~ 3.6), shove after it settles
S.append(sc("mid_brake6_18_stride_below_band", 10, tl((0, X(6.0)), (4.0, X(1.8))),
            shoves=[shove(5.1, 1), shove(5.5, -1)]))   # critic r6: same shoves as its 0.8 twin
# turns: shove toward the outside of a left turn (centrifugal side), then back
S.append(sc("mid_turn35_wz06_shove", 9, tl((0, X(3.5)), (2.0, X(3.5, 0, 0.6))), shoves=[shove(4.0, -1), shove(5.5, 1)]))
S.append(sc("mid_turn50_wz04_10kg_offc", 9, tl((0, X(5.0)), (2.0, X(5.0, 0, 0.4))),
            r=rz(R5, payload_kg=[10, 10], payload_com_x=[-0.08, 0.08], payload_com_y=[-0.08, 0.08])))
S.append(sc("mid_vy03_cruise30_shove", 8, tl((0, X(3.0, 0.3))), shoves=[shove(3.5, 1), shove(5.0, -1)]))
S.append(sc("mid_weak085_up15_45_shove", 9, tl((0, X(1.5)), (3.0, X(4.5))), r=rz(R5, actuator_scale=[0.85, 0.85]),
            shoves=[shove(4.5, 1)]))
# rubble (arena hard scenes, 10 cm); the run ends when the base leaves the field, so events are timed by distance
S.append(sc("mid_hard0_turn35_wz05", 10, tl((0, X(3.5)), (1.0, X(3.5, 0, 0.5))), scene=HARD0,
            coverage_bounds_m=RUBBLE_BOUNDS))          # ~7 m radius circle, stays on the 30 m field
S.append(sc("mid_hard3_lowgrip_brake4_08", 8, tl((0, X(4.0)), (2.5, X(0.8))), scene=HARD3,
            coverage_bounds_m=RUBBLE_BOUNDS, r=rz(R5, friction_scale=[0.35, 0.5])))   # brake at x ~8 m, on rubble
# controls outside the band
S.append(sc("ctrl_cruise15_300N_slownet", 8, tl((0, X(1.5))), shoves=[shove(3.5, 1), shove(5.0, -1)]))
S.append(sc("ctrl_cruise80_300N_stride", 8, tl((0, X(8.0))), shoves=[shove(3.5, 1), shove(5.0, -1)]))

# ---------------- block B: start / brake tilt, no shoves (stock 0-5 kg); judged on pitch / tilt / falls
def ramp(v, t0=0.5, rate=1.5, dt=0.25):        # gentle 1.5 m/s^2 ramp so the brake peak is not the start peak
    pts, t, c = [(0, X(0))], t0, 0.0
    while c < v - 1e-9:
        c = min(v, c + rate * dt); pts.append((t, X(round(c, 3)))); t += dt
    return pts


TB = 6.0                                        # every brake at 6.0 s
for v in (2, 4, 6):
    S.append(sc(f"tilt_start0_{v}", 7, tl((0, X(0)), (1.0, X(v))), r=R0))
for v, tgt, extra in ((2, 0, ""), (4, 0, ""), (6, 0, ""), (6, 2.2, "_nohandback"), (6, 0.8, "_handback")):
    tid = f"tilt_brake{v}_{str(tgt).replace('.', '')}{extra}"
    S.append(sc(tid, 10 if tgt else 9, tl(*ramp(v), (TB, X(tgt))), r=R0))
S.append(sc("tilt_brake6_0_10kg", 9, tl(*ramp(6), (TB, X(0))), r=rz(R0, payload_kg=[10, 10], payload_com_z=[0.24, 0.24])))
LOW = rz(R0, friction_scale=[0.35, 0.45])
S.append(sc("tilt_lowgrip_start0_6", 7, tl((0, X(0)), (1.0, X(6))), r=LOW))
S.append(sc("tilt_lowgrip_brake4_0", 9, tl(*ramp(4), (TB, X(0))), r=LOW))
S.append(sc("tilt_lowgrip_brake6_0", 9, tl(*ramp(6), (TB, X(0))), r=LOW))

# ---------------- block C: IMU noise, copies of five twins with only base_ang_vel / projected_gravity changed
# training (deploy.yaml): gyro uniform +-0.2 rad/s (std 0.115), gravity uniform +-0.05 (std 0.029)
NOISE = {"n4": {"sensor_std": {"base_ang_vel": [0.08, 0.08], "projected_gravity": [0.02, 0.02]}},     # 4x stock gyro
         "n2": {"sensor_std": {"base_ang_vel": [0.04, 0.04], "projected_gravity": [0.01, 0.01]}},     # 2x stock gyro
         "nT": {"sensor_std": {"base_ang_vel": [0.15, 0.15], "projected_gravity": [0.04, 0.04]}},     # > training std
         "gbias": {"sensor_bias": {"base_ang_vel": [0.03, 0.03]}},                                    # +1.7 deg/s all axes
         "tiltbias": {"sensor_bias": {"projected_gravity": [0.035, 0.035]}}}                          # ~2 deg mount tilt
TWINS = {"cruise30": "mid_cruise30_5kg_300N", "cruise50": "mid_cruise50_5kg_300N", "start0_4": "tilt_start0_4",
         "brake4_0": "tilt_brake4_0", "up15_30": "mid_up15_30_fade_shove", "slownet24": "mid_slownet24_300N"}
# critic r6 cuts: n2_cruise50 and n4 on cruise30 / start0_4 / brake4_0 / up15_30 (inside training noise);
# one ladder kept on cruise50 (n4, nT, gbias); nT added on the slow-net row
PLAN = [("cruise30", "nT"), ("cruise50", "n4"), ("cruise50", "nT"), ("cruise50", "gbias"),
        ("start0_4", "nT"), ("start0_4", "tiltbias"), ("brake4_0", "nT"), ("brake4_0", "tiltbias"),
        ("up15_30", "nT"), ("up15_30", "gbias"), ("slownet24", "nT")]
byid = {s["id"]: s for s in S}
for base, lvl in PLAN:
    s = copy.deepcopy(byid[TWINS[base]]); s["id"] = f"imu_{lvl}_{base}"
    for k, chans in NOISE[lvl].items():
        s["randomize"].setdefault(k, {}).update(chans)
    s["notes"] = f"twin of {TWINS[base]}; IMU noise level {lvl}"
    S.append(s)

spec = {"name": "L5mid",
        "envelope": {"impulse_force_n_max": 400.0, "impulse_duration_s_max": 0.15, "friction_scale_min": 0.35,
                     "actuator_scale_min": 0.85, "payload_kg_max": 10.0},
        "scenarios": S}
json.dump(spec, open(out, "w"), indent=1)
print(f"wrote {out}: {len(S)} scenarios, {sum(s['duration_s'] for s in S)} s per trial")
