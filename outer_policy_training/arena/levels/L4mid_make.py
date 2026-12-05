"""L4mid: router seams at 4-6 m/s (for routers that hand over near 4.5 / 5.5 instead of 0.65).

    python -I L4mid_make.py L3.suite.json L4mid.suite.json

Built 2026-11-13 after L3 showed Stride v3 falling 8/16 to a 300 N lateral shove with 10 kg at a
steady cmd 2 (no switch involved) while spike600 stayed up. Every case copies the randomisation of
L3's handover_up_300N_10kg_noswitch_ctrl (10 kg at COM z 0.24, friction 0.35-1.25, motors 0.85-1.0,
sensor noise) so the numbers line up with L3. Two control cases (cruise at 3.0 and 7.0) sit outside
both switch bands.
"""
import copy, json, sys

src, out = sys.argv[1], sys.argv[2]
L3 = {s["id"]: s for s in json.load(open(src))["scenarios"]}
base = L3["handover_up_300N_10kg_noswitch_ctrl"]
FLAT = base["model"]
HARD = L3["hard0_full8"]["model"]
# The hard scene's rubble covers x, y in [-14.8, 14.8] m and the ground plane continues beyond it. The mid_hard runs
# travel 20-40 m, so they carry the rubble's extent as coverage bounds: leaving it is reported as a
# terrain_coverage_exit mission failure (falls and self-collisions are scored as before, also after the exit).
HARD_BOUNDS = [-14.8, 14.8, -14.8, 14.8]


def sc(id_, timeline, dur, shoves=(), model=FLAT, bounds=None):
    s = copy.deepcopy(base)
    s["id"], s["model"], s["duration_s"] = id_, model, dur
    if bounds:
        s["coverage_bounds_m"] = list(bounds)
    s["cmd_vel"] = list(timeline[0][1])
    s["command_timeline"] = [{"time_s": t, "cmd_vel": list(c)} for t, c in timeline]
    s["impulses"] = [{"duration_s": 0.15, "force_n": f, "direction": [0, d, 0], "frame": "base",
                      "point_base_m": [0.15 * d, 0, 0.15], "start_s": t} for t, f, d in shoves]
    return s


v = lambda x: [x, 0, 0.0]
S = []
# steady cruise inside / outside the bands, 300 N shove both ways
for c in (3.0, 4.2, 5.0, 5.8, 7.0):
    tag = "ctrl" if c in (3.0, 7.0) else "band"
    S.append(sc(f"mid_cruise{int(c * 10)}_300N_{tag}", [(0, v(c))], 8, [(3.5, 300, 1), (5.0, 300, -1)]))
# step up across both bands, shove right after the step (the fade window)
S.append(sc("mid_up3_7_shove", [(0, v(3.0)), (3.0, v(7.0))], 8, [(3.1, 300, 1)]))
S.append(sc("mid_up35_6_shove", [(0, v(3.5)), (3.0, v(6.0))], 8, [(3.1, 300, 1)]))
# brake across the bands; the down-switch lands 0.7-1.3 s after the step (speed memory decays 3 m/s^2)
S.append(sc("mid_brake7_3_shoves", [(0, v(7.0)), (4.0, v(3.0))], 9, [(4.7, 300, 1), (5.2, 300, -1)]))
S.append(sc("mid_brake85_2_shoves", [(0, v(8.5)), (4.0, v(2.0))], 9, [(5.6, 300, 1), (6.4, 300, -1)]))
# hover: command toggles across the band every second (worst case for hysteresis + fade)
tog = [(0, v(3.5))] + [(1.0 + i, v(6.0 if i % 2 == 0 else 3.8)) for i in range(7)]
S.append(sc("mid_toggle_band", tog, 9))
S.append(sc("mid_toggle_band_shoves", tog, 9, [(3.1, 300, 1), (6.1, 300, -1)]))
# slow ramp 3 -> 7 -> 3 through the band
ramp = [(0.5 * i, v(min(7.0, 3.0 + 0.25 * i) if i <= 16 else max(3.0, 7.0 - 0.25 * (i - 16)))) for i in range(33)]
S.append(sc("mid_ramp_3_7_3", ramp, 17))
# the same on the hard terrain scene
S.append(sc("mid_hard_up3_7", [(0, v(3.0)), (3.0, v(7.0))], 8, model=HARD, bounds=HARD_BOUNDS))
S.append(sc("mid_hard_brake7_3", [(0, v(7.0)), (4.0, v(3.0))], 9, model=HARD, bounds=HARD_BOUNDS))
S.append(sc("mid_hard_cruise50", [(0, v(5.0))], 8, model=HARD, bounds=HARD_BOUNDS))

json.dump({"name": "L4mid", "schema_version": 2, "split": "arena",
           "notes": "router seams at 4-6 m/s, 10 kg, 300 N shoves; see L4mid_make.py", "scenarios": S},
          open(out, "w"), indent=1)
print(f"wrote {out}: {len(S)} scenarios")
