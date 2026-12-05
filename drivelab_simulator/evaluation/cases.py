"""The protocol's case list (v1, section 4 to 7). Same cases and seeds for every policy."""
import itertools
import zlib

import numpy as np

from common import HEADINGS, V1_TERRAINS as TERRAINS   # v1/v2 blocks use the v1 terrains only (ids stay the same)

HOLD, BRAKE = 6.0, 4.0
RAMPS = [t for t in TERRAINS if t.startswith("r")]
VX_A1 = (-1, -0.5, 0, 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5)
CMD_BC = [c for vx in (-1, 0, 1.5, 4, 8.5) for c in ((vx, 0, 0), (vx, 0.5, 0), (vx, 0, 1))]
PAYLOADS = {"P0": dict(type="none")}
for _i, (_m, _x, _y, _z) in enumerate([(5, 0, 0, 0), (10, 0, 0, 0), (10, 0, 0, 14), (10, 7, 7, 0), (10, 7, -7, 0),
                                       (10, -7, 7, 0), (10, -7, -7, 0), (10, 7, 7, 14), (10, 7, -7, 14),
                                       (10, -7, 7, 14), (10, -7, -7, 14), (12, 0, 0, 0)], 1):
    PAYLOADS[f"P{_i}"] = dict(type="rigid", mass=_m, x=_x / 100, y=_y / 100, z=_z / 100)
PAYLOADS.update(P13=dict(type="water", mass=10), P14=dict(type="loose_box", mass=10), P15=dict(type="sandbag", mass=10))
LATENCY = (0, 2.5, 5, 10, 15, 20, 30, 40)
FOUR = ("flat", "grass", "r15_h000", "r25_h000")


def placements():
    """48 push placements on the body box (35.6 x 20 x 11.4 cm). Force direction is where the push goes."""
    heights = {"bottom": -0.057, "centre": 0.0, "top": 0.057, "payload": 0.15}
    out = []
    for side, d, y in (("left", (0, -1), 0.10), ("right", (0, 1), -0.10)):
        for along, x in (("front end", 0.178), ("middle", 0.0), ("rear end", -0.178)):
            out += [dict(side=side, along=along, height=h, point=[x, y, z], dir=list(d)) for h, z in heights.items()]
    for side, d, x in (("front", (-1, 0), 0.178), ("behind", (1, 0), -0.178)):
        for along, y in (("left edge", 0.10), ("middle", 0.0), ("right edge", -0.10)):
            out += [dict(side=side, along=along, height=h, point=[x, y, z], dir=list(d)) for h, z in heights.items()]
    return out


def make():
    out = []

    def add(block, terrain, cmd, rep=0, name=None, **kw):
        c = dict(block=block, terrain=terrain, cmd=[float(v) for v in cmd], after=[0.0, 0.0, 0.0], rep=rep,
                 hold=HOLD, brake=BRAKE, payload="P0", latency=0.0, sensor_delay=0.0, noise=0.0, filt=0, push=None)
        c.update(kw)
        c["name"] = name or f"vx {cmd[0]:g} vy {cmd[1]:g} wz {cmd[2]:g}"
        out.append(c)

    for rep in range(4):
        for c in itertools.product(VX_A1, (-0.5, 0, 0.5), (-1, -0.5, -0.25, 0, 0.25, 0.5, 1)):
            add("A1", "flat", c, rep)
    for t in ("grass", "gravel"):
        for rep in range(2):
            for c in itertools.product((-1, 0, 1, 3, 5, 8.5), (-0.5, 0, 0.5), (-1, -0.5, 0, 0.5, 1)):
                add("A2", t, c, rep)
    a3 = [(vx, 0, wz) for vx in (-1, 0, 1, 3, 5, 8.5) for wz in (-1, 0, 1)] + [(vx, vy, 0) for vx in (0, 3) for vy in (-0.5, 0.5)]
    for t in RAMPS:
        for rep in range(2):
            for c in a3:
                add("A3", t, c, rep)
    for p in PAYLOADS:
        for t in FOUR:
            for c in CMD_BC:
                add("B", t, c, payload=p)
    for lat in LATENCY:
        for t in FOUR:
            for c in CMD_BC:
                add("C", t, c, latency=lat)
    for lat in (5, 10, 20):
        for t in FOUR:
            for c in CMD_BC:
                add("Cs", t, c, sensor_delay=lat)
    # D pushes: when = seconds after the command starts
    when = {"accelerating": 0.5, "cruising": 4.0, "braking": HOLD + 0.3}
    P = placements()
    for phase, t0 in when.items():
        for vx in (-1, 0, 1.5, 4, 8.5):
            for p in P:
                add("D", "flat", (vx, 0, 0), name=f"push 250N {phase} vx {vx:g}", push=dict(p, force=250, t=t0, phase=phase))
    # protocol v7 (5 Dec 2026): pushes at most 300 N (250 N + 20 %). The old 350 N slots hold 200 and 300 N at the
    # 24 centre and top points (12 points x 2 heights), so the push grid is 150 / 200 / 250 / 300 N at the same case count.
    PCT = [p for p in P if p["height"] in ("centre", "top")]
    for vx in (-1, 0, 1.5, 4, 8.5):
        for p in P:
            add("D", "flat", (vx, 0, 0), name=f"push 150N cruising vx {vx:g}", push=dict(p, force=150, t=4.0, phase="cruising"))
    for vx in (-1, 0, 1.5, 4, 8.5):                                              # each old 350 N id keeps its speed
        for f in (200, 300):
            for p in PCT:
                add("D", "flat", (vx, 0, 0), name=f"push {f}N cruising vx {vx:g}", push=dict(p, force=f, t=4.0, phase="cruising"))
    for t in ("grass", "gravel", "r15_h090"):
        for vx in (0, 4):
            for p in P:
                add("D", t, (vx, 0, 0), name=f"push 250N cruising vx {vx:g}", push=dict(p, force=250, t=4.0, phase="cruising"))
    brakes = [(v, 0) for v in (-1, 1, 2, 3, 4, 5, 6, 7, 8.5)] + [(v, -1) for v in (1, 2, 3, 4, 5, 6, 7, 8.5)]
    for t in TERRAINS:
        for rep in range(5 if t == "flat" else 1):
            for v0, v1 in brakes:
                add("E", t, (v0, 0, 0), rep, name=f"brake {v0:g} to {v1:g}", after=[float(v1), 0.0, 0.0])
    for t in ("flat", "grass", "gravel", "r15_h000", "r25_h000"):
        for seed in range(3):
            for noise in (0.0, 1.0):
                add("F", t, (0, 0, 0), seed, name=f"random 30 s seed {seed}" + (" with noise" if noise else ""),
                    noise=noise, hold=30.0, brake=0.0)
    for t in TERRAINS:
        add("G", t, (8.5, 0, 0), name="100 m dash", hold=40.0, brake=4.0, dash=100.0)
    for t in FOUR:
        for c in CMD_BC:
            add("H", t, c, filt=1, name=f"filtered tilt vx {c[0]:g} vy {c[1]:g} wz {c[2]:g}")
    # extra: in 6 s from standstill the robot does not reach the top commands, so brake again after a 14 s run-up
    for t in ("flat", "grass", "gravel"):
        for rep in range(5 if t == "flat" else 1):
            for v0 in (6, 7, 8, 8.5):
                for v1 in (0, -1):
                    add("El", t, (v0, 0, 0), rep, name=f"long run-up brake {v0:g} to {v1:g}", after=[float(v1), 0.0, 0.0], hold=14.0)
    # ---- protocol v3 (added 2 Dec 2026, after every v2 case so the old ids stay the same) ----
    import terrains_v3 as T3
    W = T3.SPECS
    straight4 = [(1, 0, 0), (3, 0, 0), (5, 0, 0), (8.5, 0, 0)]
    for t in [n for n in W if W[n]["kind"] == "potholes" and not W[n].get("big")]:                      # I: holes and bumps up to 10 cm
        for cm in straight4 + [(3, 0, 0.5), (3, 0, -0.5)]:
            add("I", t, cm)
        add("I", t, (5, 0, 0), name="brake 5 to 0")
    for t in [n for n in W if W[n]["kind"] == "transition"]:                    # J: terrain changes within one world
        for vx in (1.5, 3, 5, 8.5):                                              # long enough to cross 20 m and 60 m and settle
            add("J", t, (vx, 0, 0), name=f"cross vx {vx:g}", hold=float(min(max(110.0 / vx, 12.0), 40.0)), brake=3.0)
    for t in [n for n in W if W[n]["kind"] == "runway"]:                        # K: concave / convex runways, straight only
        for cm in straight4:
            add("K", t, cm)
        add("K", t, (5, 0, 0), name="brake 5 to 0")
        add("K", t, (5, 0, 0), name="brake 5 to -1", after=[-1.0, 0.0, 0.0])
    for t in [n for n in W if W[n]["kind"] == "steps" and not W[n].get("big")]:                         # L: continuous step up / step down
        for vx in (1, 3, 5):
            add("L", t, (vx, 0, 0))
        if W[t]["var"] or (abs(W[t]["period"] - 1.5) < 1e-9 and abs(W[t]["duty"] - 0.5) < 1e-9):
            add("L", t, (8.5, 0, 0))
    for t in [n for n in W if W[n]["kind"].startswith("ramp_")]:                # M: features on 15 and 25 degree ramps
        for vx in (1, 3, 5):
            add("M", t, (vx, 0, 0))
    # ---- protocol v4 (added 3 Dec 2026, after every v3 case; total 9,992) ----
    grid = list(itertools.product(VX_A1, (-0.5, 0, 0.5), (-1, -0.5, -0.25, 0, 0.25, 0.5, 1)))   # the 273 flat commands
    for t in ("grass", "gravel"):                                                # N: full command grid on grass and gravel
        for cm in grid:
            add("N", t, cm)
    for t in ("big_pot_down6_sparse", "big_pot_down6_dense", "big_pot_down10_sparse", "big_pot_down10_dense",
              "big_pot_up6_sparse", "big_pot_up6_dense", "big_pot_up10_sparse", "big_pot_up10_dense"):
        for cm in grid:                                                          # O: full command grid on 8 pothole worlds
            add("O", t, cm)
    turns = [(vx, 0, wz) for vx in (1, 3, 5) for wz in (-1, -0.5, 0.5, 1)] + [(vx, vy, 0) for vx in (1, 3, 5) for vy in (-0.5, 0.5)]
    for t in [n for n in W if n.startswith("big_") and (W[n]["kind"] == "steps" or (W[n]["kind"] == "potholes" and W[n]["h"] == 0.03))]:
        for cm in turns:                                                         # P: turns and sideways on rough ground
            add("P", t, cm)
    for t in ("grass", "gravel", "r15_h000", "r15_h180"):                        # Q: pushes on more ground
        for vx in (0, 4):
            for p in P:
                add("Q", t, (vx, 0, 0), name=f"push 250N cruising vx {vx:g}", push=dict(p, force=250, t=4.0, phase="cruising"))
        for vx in (0, 4):                                                        # v7: no push above 300 N; old 350 N ids keep their speed
            for f in (200, 300):
                for p in PCT:
                    add("Q", t, (vx, 0, 0), name=f"push {f}N cruising vx {vx:g}", push=dict(p, force=f, t=4.0, phase="cruising"))
    # ---- protocol v5 (added 3 Dec 2026, after every v4 case): the 4-7 m/s regime, block R. 12 s holds so the
    # robot is really at speed for the settled stretch; pushes at most 300 N; terrain at most 10 cm.
    RS = (4, 4.5, 5, 5.5, 6, 6.5, 7)
    HOLD_R = 12.0
    for t in ("flat", "grass", "gravel"):                                       # driving: straight, turns, sideways
        for rep in range(2):
            for v in RS:
                for cm in ((v, 0, 0), (v, 0, 0.5), (v, 0, -0.5), (v, 0, 1), (v, 0, -1), (v, 0.5, 0), (v, -0.5, 0)):
                    add("R", t, cm, rep, name=f"regime vx {v:g} vy {cm[1]:g} wz {cm[2]:g}", hold=HOLD_R)
    for p in ("P2", "P3", "P4", "P5", "P11", "P13", "P14", "P15"):              # payloads
        for t in ("flat", "grass"):
            for v in RS:
                for cm in ((v, 0, 0), (v, 0, 0.5)):
                    add("R", t, cm, payload=p, name=f"regime payload vx {v:g} wz {cm[2]:g}", hold=HOLD_R)
    PR_ = [p for p in P if p["height"] in ("centre", "top") and p["along"] in ("middle", "front end", "rear end", "middle")][:8]
    for f in (150, 250, 300):                                                    # pushes (<= 300 N) while cruising at speed
        for t in ("flat", "grass"):
            for v in RS:
                for p in PR_:
                    add("R", t, (v, 0, 0), name=f"regime push {f}N vx {v:g}", hold=HOLD_R, push=dict(p, force=f, t=8.0, phase="cruising"))
    for t in ("flat", "grass", "gravel"):                                       # delays
        for v in RS:
            add("R", t, (v, 0, 0), latency=10, name=f"regime motor delay 10 ms vx {v:g}", hold=HOLD_R)
            add("R", t, (v, 0, 0), latency=20, name=f"regime motor delay 20 ms vx {v:g}", hold=HOLD_R)
            add("R", t, (v, 0, 0), sensor_delay=10, name=f"regime sensor delay 10 ms vx {v:g}", hold=HOLD_R)
    for t in ("flat", "grass", "gravel"):                                       # brakes after a 14 s run-up
        for v in RS:
            for to in (0, -1):
                add("R", t, (v, 0, 0), name=f"regime brake {v:g} to {to}", hold=14.0, after=[float(to), 0.0, 0.0])
    for t in [n for n in W if n.startswith("fast_") or n.startswith("obj_")]:   # holes, bumps, step waves, loose objects
        for v in RS:
            for cm in ((v, 0, 0), (v, 0, 0.5), (v, 0, -0.5)):
                add("R", t, cm, name=f"regime vx {v:g} wz {cm[2]:g}", hold=HOLD_R)
    for i, c in enumerate(out):
        c["id"] = i
        c["seed"] = zlib.crc32(f"{c['block']}|{c['terrain']}|{c['name']}|{c['payload']}|{c['latency']}|{c['rep']}".encode())
    return out


def random_parts(seed, total=30.0):
    r, parts, tot = np.random.default_rng(seed + 100), [], 0.0
    while tot < total:
        d = float(r.uniform(0.5, 2.0))
        c = (float(r.choice([0, 8.5, -1, r.uniform(-1, 8.5)])), float(r.choice([-0.5, 0, 0.5, r.uniform(-0.5, 0.5)])),
             float(r.choice([-1, 0, 1, r.uniform(-1, 1)])))
        parts.append((d, c))
        tot += d
    return parts


def order(cases):
    """Shuffled, so that a partial run still covers every block."""
    return [int(i) for i in np.random.default_rng(0).permutation(len(cases))]


if __name__ == "__main__":
    cs = make()
    blocks = {}
    for c in cs:
        blocks[c["block"]] = blocks.get(c["block"], 0) + 1
    print(len(cs), blocks)
