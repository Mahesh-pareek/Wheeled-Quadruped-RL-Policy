"""L3: speed-change / sprint-lock / switch-seam level.
    python -I L3_make_spec.py L1.spec.json L2.spec.json L3.spec.json
Blocks are copied from L1/L2 so control cases stay byte-identical to the earlier levels.
Reproduces the checked-in L3.spec.json exactly, whatever the output location."""
import copy, json, os, sys
L1 = {s["id"]: s for s in json.load(open(sys.argv[1]))["scenarios"]}
L2 = {s["id"]: s for s in json.load(open(sys.argv[2]))["scenarios"]}
SC = "../../xterra_loco/mjlab/assets/dhav1w/xmls"   # relative to testers/backtester/, where the back-tester resolves scene paths
STOCK = copy.deepcopy(L1["full8_double_shove"]["randomize"])          # template block: 0-5 kg, mu .35/1.25, motors .85/1
R10 = copy.deepcopy(L1["upright_flat_shoves_10kg"]["randomize"])      # 10 kg, COM z .24
SH = {"duration_s": 0.15, "force_n": 400, "direction": [0, 1, 0], "frame": "base", "point_base_m": [0.15, 0, 0.15]}

def tl(*pts):
    return [{"time_s": round(t, 3), "cmd_vel": list(v)} for t, v in pts]

def flat(sid, dur, timeline, rz=None, **kw):
    s = {"id": sid, "category": "stress", "cmd_vel": list(timeline[0]["cmd_vel"]), "duration_s": dur,
         "randomize": copy.deepcopy(rz or STOCK), "command_timeline": timeline}
    s.update(kw); return s

X = lambda v, wz=0.0: [v, 0, wz]
sc = []
# --- 1. speed change / sprint lock, flat, stock randomisation (one axis each)
sc.append(flat("sprint_stand5_85", 20, tl((0, X(0)), (5, X(8.5)))))
sc.append(flat("sprint_cruise62_85", 20, tl((0, X(6.2)), (6, X(8.5)))))
sc.append(flat("sprint_stair_0_7_85", 20, tl((0, X(0)), (2, X(7.0)), (9, X(8.5)))))
sc.append(flat("sprint_85_2_85", 22, tl((0, X(0)), (2, X(8.5)), (9, X(2.0)), (12, X(8.5)))))
sc.append(flat("sprint_stop2_resprint", 22, tl((0, X(0)), (1, X(8.5)), (9, X(0)), (11, X(8.5)))))
sc.append(flat("sprint_yaw029_straight", 20, tl((0, X(0)), (1, X(8.5)), (4, X(8.5, -0.29)), (9, X(8.5)))))
sc.append(flat("launch85_t0", 15, tl((0, X(8.5)))))
# --- 2. F2 switch seam (0.45 / 0.65, 0.2 s fade), 10 kg block, vy = wz = 0 so planar/rev routes never fire
# 0.05..0.60 then 0.70 / 0.75 / 0.80: float32(0.65) < 0.65 never trips the >= 0.65 test (checked on policy.pt),
# so the up-switch is the 0.60 -> 0.70 step at 4.60 s
up = [(0, X(0))] + [(1.0 + 0.3 * (k - 1), X(round(0.05 * k, 2) if k != 13 else 0.70)) for k in range(1, 17) if k != 14]
sc.append(flat("seam_cross_up_shove_10kg", 10, tl(*up), rz=R10, impulses=[dict(SH, start_s=4.65)]))
T_DN = 4.0
dn = [(0, X(0.8))] + [(T_DN + 0.3 * k, X(round(0.75 - 0.05 * k, 2))) for k in range(16)]  # 0.75..0 ; 0.45 at 5.8 s
SHOVE_DN = float(os.environ.get("L3_SHOVE_DN", "7.40"))   # replayed router: down-switch at 7.36 s (cmd 0.20), shove inside the fade
sc.append(flat("seam_cross_down_shove_10kg", 12, tl(*dn), rz=R10, impulses=[dict(SH, start_s=SHOVE_DN)]))
hb = L2["seam_handover_brake_shove_10kg"]
for v in (1.5, 2.0, 3.0):
    s = copy.deepcopy(hb); s["id"] = f"handover_brake{int(v * 10):02d}_shove_10kg"
    s["cmd_vel"] = X(v); s["command_timeline"][0]["cmd_vel"] = X(v); sc.append(s)
hu = L2["seam_handover_up_shove_10kg"]
s = copy.deepcopy(hu); s["id"] = "handover_up_300N_10kg"; s["impulses"][0]["force_n"] = 300; sc.append(s)
s = copy.deepcopy(hu); s["id"] = "handover_up_300N_10kg_noswitch_ctrl"; s["impulses"][0]["force_n"] = 300
s["cmd_vel"] = X(2.0); s["command_timeline"] = tl((0, X(2.0))); sc.append(s)
# --- 3. rubble controls (exact L0b / L1 scenes) + 25 m flat run-in into very hard rubble at 8.5
for sid, scene, src in (("hard0_full8", "hard0.xml", None), ("dense5_full8", "dense5.xml", L1)):
    base = copy.deepcopy(L1["dense5_full8"]); base["id"] = sid; base["scene"] = os.path.join("../../multi_net_policy_training/testing_arena/scenes", scene)
    base["duration_s"] = 10 if sid == "hard0_full8" else 8; base["cmd_vel"] = X(8.0); sc.append(base)
sc.append(flat("vhard10_run25_85", 11, tl((0, X(0)), (2, X(8.5))), scene="vhard10run25",
               coverage_bounds_m=[-34, 34, -34, 34]))
sc[-1]["category"] = "terrain"
# --- 4. upright-only control
u = copy.deepcopy(L1["upright_flat_shoves_10kg"]); u["id"] = "upright_flat_shoves_10kg_ctrl"; sc.append(u)
spec = {"name": "L3",
        "terrain": [{"key": "vhard10run25", "args": ["--hard", "--density", "14", "--rocks", "2.5", "--seed", "1",
                                                     "--size", "70", "--pad", "25"]}],
        "scenarios": sc}
json.dump(spec, open(sys.argv[3], "w"), indent=1)
print(len(sc), [s["id"] for s in sc])
