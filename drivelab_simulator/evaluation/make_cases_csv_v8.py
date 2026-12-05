"""Write protocol_cases.csv for protocol v8 (official from 6 Dec 2026): Protocol 2, 15,625 cases.
usage: python drivelab_simulator/evaluation/make_cases_csv_v8.py [OUT.csv]

Commands: vx -1, 0, 1, ..., 8, max (the policy's own top speed from deploy.yaml) x vy -0.5, 0, 0.5 x wz -1, -0.5, 0, 0.5, 1 = 165.
Blocks B1, C1, D1, D2 and F use the half set: every other command in that order (83). A, G, H, I and J are complete.
Every run: settle 1 s, hold the command (10 s, 12 s at 6 m/s and above), then a recorded 4 s stop to zero; that stop is the
braking test (block E), so braking has no separate cases. 0 ms delay and payload P0 are the A1-A4 runs (compare on the same
commands). Every feature is at most 10 cm; pushes at most 300 N; payloads at most 12 kg. Ramps (A5) are left out."""
import csv
import sys
import zlib
from pathlib import Path

VX = [-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, "max"]
VY = [-0.5, 0, 0.5]
WZ = [-1, -0.5, 0, 0.5, 1]
CMDS = [(vx, vy, wz) for vx in VX for vy in VY for wz in WZ]
HALF = [c for i, c in enumerate(CMDS) if i % 2 == 0]
STRAIGHT = [(vx, 0, 0) for vx in VX]
GROUND = ["flat", "grass", "gravel", "cobblestone"]
SIZE = "140 x 80 m, start 20 m from the -x end"
GROUND_DESC = {"flat": "organisers' flat floor (scene_flat contact), enlarged", "grass": "DriveLab grass, enlarged",
               "gravel": "DriveLab gravel, enlarged", "cobblestone": "DriveLab w08_cobblestone (stones up to 8 cm), enlarged"}
PAYLOADS = {"P0": ("none", 0, 0, 0, 0)}
for _i, _p in enumerate([(5, 0, 0, 0), (10, 0, 0, 0), (10, 0, 0, 14), (10, 7, 7, 0), (10, 7, -7, 0), (10, -7, 7, 0), (10, -7, -7, 0),
                         (10, 7, 7, 14), (10, 7, -7, 14), (10, -7, 7, 14), (10, -7, -7, 14), (12, 0, 0, 0)], 1):
    PAYLOADS[f"P{_i}"] = ("rigid",) + _p
PAYLOADS.update(P13=("water", 10, 0, 0, 0), P14=("loose_box", 10, 0, 0, 0), P15=("sandbag", 10, 0, 0, 0))
PUSH = {"front": ([0.178, 0.0, 0.0], [-1, 0]), "behind": ([-0.178, 0.0, 0.0], [1, 0]),
        "left": ([0.0, 0.10, 0.0], [0, -1]), "right": ([0.0, -0.10, 0.0], [0, 1])}
BLOCK_DESC = {"A1": "all commands, flat", "A2": "all commands, grass", "A3": "all commands, gravel", "A4": "all commands, cobblestone",
              "B1": "payloads P1-P15 (P0 = A1-A4), half command set", "C1": "pushes 150-300 N x 4 sides, cruising, half command set",
              "D1": "motor command delay 5-40 ms (0 ms = A1-A4), half command set", "D2": "sensor delay 5-20 ms (0 ms = A1-A4), half command set",
              "F": "filtered tilt, half command set", "G1": "holes, all 10 cm deep", "G2": "bumps, all 10 cm high",
              "G3": "holes and bumps mixed, 1-10 cm", "H1": "convex arc runways, straight commands", "H2": "concave arc runways, straight commands",
              "I1": "square steps 10 cm, 50 % raised", "I2": "sine waves 10 cm peak to peak", "J": "each ground type into each other, straight commands"}
F = ["id", "protocol", "block", "block_description", "terrain", "terrain_kind", "terrain_description", "world_size", "feature_height_cm",
     "step_period_m", "step_duty", "runway_radius_m", "surface_changes", "name", "cmd_vx_mps", "cmd_vy_mps", "cmd_wz_radps", "hold_s",
     "brake_s", "rep", "seed", "payload", "payload_type", "payload_mass_kg", "payload_x_cm", "payload_y_cm", "payload_z_cm",
     "motor_delay_ms", "sensor_delay_ms", "filtered_tilt", "push_force_N", "push_phase", "push_time_s", "push_duration_s", "push_side",
     "push_along", "push_height", "push_point_m", "push_dir"]


def g(v):
    return v if isinstance(v, str) else f"{v:g}"


def hold(vx):
    return 12.0 if vx == "max" or vx >= 6 else 10.0


def j_hold(vx):
    v = 8.5 if vx == "max" else vx
    return 10.0 if v == 0 else (14.0 if v < 0 else float(min(max(10.0, 55.0 / v + 4.0), 40.0)))


rows = []


def add(block, terrain, kind, tdesc, cmd, size=SIZE, extra="", **kw):
    name = f"vx {g(cmd[0])} vy {g(cmd[1])} wz {g(cmd[2])}" + (f" {extra}" if extra else "")
    p = kw.pop("payload", "P0")
    pt, pm, px, py, pz = PAYLOADS[p]
    r = dict(id=len(rows), protocol="v8", block=block, block_description=BLOCK_DESC[block], terrain=terrain, terrain_kind=kind,
             terrain_description=tdesc, world_size=size, name=name, cmd_vx_mps=g(cmd[0]), cmd_vy_mps=g(cmd[1]), cmd_wz_radps=g(cmd[2]),
             hold_s=hold(cmd[0]), brake_s=4.0, rep=0, seed=zlib.crc32(f"v8|{block}|{terrain}|{name}".encode()), payload=p,
             payload_type=pt, payload_mass_kg=pm, payload_x_cm=px, payload_y_cm=py, payload_z_cm=pz, motor_delay_ms=0,
             sensor_delay_ms=0, filtered_tilt=0)
    r.update(kw)
    rows.append(r)


for b, t in zip(("A1", "A2", "A3", "A4"), GROUND):
    for c in CMDS:
        add(b, t, t, GROUND_DESC[t], c)
for t in GROUND:
    for p in PAYLOADS:
        for c in HALF:
            add("B1", t, t, GROUND_DESC[t], c, extra=f"payload {p}", payload=p)
for t in GROUND:
    for f in (150, 200, 250, 300):
        for s, (pt, d) in PUSH.items():
            for c in HALF:
                add("C1", t, t, GROUND_DESC[t], c, extra=f"push {f} N {s}", push_force_N=f, push_phase="cruising", push_time_s=6.0,
                    push_duration_s=0.1, push_side=s, push_along="middle", push_height="centre", push_point_m=pt, push_dir=d)
for t in GROUND:
    for m in (5, 10, 15, 30, 40):
        for c in HALF:
            add("D1", t, t, GROUND_DESC[t], c, extra=f"motor delay {m} ms", motor_delay_ms=m)
for t in GROUND:
    for s in (5, 10, 20):
        for c in HALF:
            add("D2", t, t, GROUND_DESC[t], c, extra=f"sensor delay {s} ms", sensor_delay_ms=s)
for t in GROUND:
    for c in HALF:
        add("F", t, t, GROUND_DESC[t], c, extra="filtered tilt", filtered_tilt=1)
LAYOUT = "radius 0.15-0.40 m, clusters of 2-4 touching features, one layout shared by G1-G3"
for b, w, d in (("G1", "g1_holes_10", "every hole 10 cm deep"), ("G2", "g2_bumps_10", "every bump 10 cm high"),
                ("G3", "g3_mixed_10", "holes or bumps, 1-10 cm, random")):
    for c in CMDS:
        add(b, w, "holes", f"{d}; {LAYOUT}", c, feature_height_cm=10)
for b, kind in (("H1", "convex"), ("H2", "concave")):
    for rad in (8, 12, 20):
        for c in STRAIGHT:
            add(b, f"h{b[1]}_{kind}_r{rad}", "runway", f"{kind} arc cross-section, radius {rad} m, 2.4 m wide, edge at most 10 cm",
                c, size="140 m long runway on flat", runway_radius_m=rad)
for p in (0.6, 1.5):
    for c in CMDS:
        add("I1", f"i1_square_10_p{p:g}", "steps", f"square steps 10 cm, 50 % raised, every {p:g} m", c, feature_height_cm=10,
            step_period_m=p, step_duty=0.5)
for p in (0.6, 1.5):
    for c in CMDS:
        add("I2", f"i2_sine_10_p{p:g}", "sine", f"sine waves 10 cm peak to peak, every {p:g} m", c, feature_height_cm=10, step_period_m=p)
for a in GROUND:
    for b in GROUND:
        if a != b:
            for c in STRAIGHT:
                add("J", f"j_{a}_to_{b}", "transition", f"{a} from 4 m behind the start to 40 m ahead, then {b}; {b} behind the start",
                    c, size="140 x 20 m", surface_changes=f"{a}->{b} at x = 40 m (reverse: at x = -4 m)", hold_s=j_hold(c[0]))

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("protocol_cases.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=F, restval="")
    w.writeheader()
    w.writerows(rows)
print(out, len(rows), "cases")
