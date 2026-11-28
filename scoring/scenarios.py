"""Scenario suites for the scoring platform.

A scenario = world + sensing realism + payload + an optional side push + a command schedule + an end rule.
Schedule segments switch on time since the command start (`at_s`) or distance along the spawn heading (`at_x`);
"max" means the policy's declared top speed (deploy.yaml twist_command.lin_vel_x[1]).
All runs start with a 1 s standing settle at zero command (the challenge dash starts from standing).
"""

REALISM = {
    "ideal": {},
    "realistic": {"profile": "realistic"},                  # 5 ms delay, IMU tau 1 s, 0.01 rad/s yaw-gyro bias
    "delay10": {"action_delay_s": 0.010},
    "imu1": {"imu_tau_s": 1.0},
}


def dash(name, world="flat", realism="ideal", payload=0.0, push=None, finish=100.0, timeout=45.0, tags=()):
    return {"name": name, "world": world, "realism": realism, "payload": payload, "push": push,
            "schedule": [{"at_s": 0.0, "vx": "max", "vy": 0.0, "wz": 0.0}],
            "end": {"finish_x": finish, "timeout_s": timeout}, "kind": "dash", "tags": list(tags)}


SCENARIOS = {
    # straight 100 m dashes
    "dash_flat_ideal": dash("dash_flat_ideal", tags=("speed",)),
    "dash_flat_realistic": dash("dash_flat_realistic", realism="realistic", tags=("speed", "robust")),
    "dash_delay10": dash("dash_delay10", realism="delay10", tags=("robust",)),
    "dash_imu1": dash("dash_imu1", realism="imu1", tags=("robust",)),
    "dash_push250": dash("dash_push250", push={"force_N": 250.0, "at_x": 50.0, "duration_s": 0.1, "side": "left"},
                         tags=("robust",)),
    "dash_payload5": dash("dash_payload5", payload=5.0, tags=("robust",)),
    "dash_grass": dash("dash_grass", world="w19", timeout=60.0, tags=("terrain",)),
    # manoeuvres (the evaluator's flat floor)
    "brake_from_max": {"name": "brake_from_max", "world": "flat", "realism": "ideal", "payload": 0.0, "push": None,
                       "schedule": [{"at_s": 0.0, "vx": "max", "vy": 0.0, "wz": 0.0},
                                    {"at_x": 60.0, "vx": 0.0, "vy": 0.0, "wz": 0.0}],
                       "end": {"timeout_s": 30.0, "after_stop_s": 4.0}, "kind": "brake", "tags": ["control"]},
    "turn_5mps": {"name": "turn_5mps", "world": "flat", "realism": "ideal", "payload": 0.0, "push": None,
                  "schedule": [{"at_s": 0.0, "vx": 5.0, "vy": 0.0, "wz": 0.0},
                               {"at_s": 3.0, "vx": 5.0, "vy": 0.0, "wz": 1.0}],
                  "end": {"timeout_s": 11.0}, "kind": "turn", "tags": ["control"]},
    "slalom_5mps": {"name": "slalom_5mps", "world": "flat", "realism": "ideal", "payload": 0.0, "push": None,
                    "schedule": [{"at_s": 0.0, "vx": 5.0, "vy": 0.0, "wz": 0.0}] +
                                [{"at_s": 3.0 + 1.5 * i, "vx": 5.0, "vy": 0.0, "wz": (1.0 if i % 2 == 0 else -1.0)}
                                 for i in range(6)],
                    "end": {"timeout_s": 12.0}, "kind": "turn", "tags": ["control"]},
    "stand_still": {"name": "stand_still", "world": "flat", "realism": "realistic", "payload": 0.0, "push": None,
                    "schedule": [{"at_s": 0.0, "vx": 0.0, "vy": 0.0, "wz": 0.0}],
                    "end": {"timeout_s": 6.0}, "kind": "stand", "tags": ["control"]},
}


# manoeuvres at (near) zero forward speed: sideways motion and spinning in place
def _seq(name, kind, segs, realism="realistic"):
    sched, t = [], 0.0
    for dur, vx, vy, wz in segs:
        sched.append({"at_s": t, "vx": vx, "vy": vy, "wz": wz})
        t += dur
    return {"name": name, "world": "flat", "realism": realism, "payload": 0.0, "push": None, "schedule": sched,
            "end": {"timeout_s": t}, "kind": kind, "tags": ["maneuver"]}


SCENARIOS["lateral_0.3"] = _seq("lateral_0.3", "lateral", [(5.0, 0.0, 0.3, 0.0), (5.0, 0.0, -0.3, 0.0)])
SCENARIOS["lateral_0.5"] = _seq("lateral_0.5", "lateral", [(5.0, 0.0, 0.5, 0.0), (5.0, 0.0, -0.5, 0.0)])
SCENARIOS["spin_0.5"] = _seq("spin_0.5", "spin", [(4.0, 0.0, 0.0, 0.5), (4.0, 0.0, 0.0, -0.5)])
SCENARIOS["spin_1.0"] = _seq("spin_1.0", "spin", [(4.0, 0.0, 0.0, 1.0), (4.0, 0.0, 0.0, -1.0)])
SCENARIOS["maneuver_seq"] = _seq("maneuver_seq", "maneuver", [(1.0, 0, 0, 0), (3.0, 0, 0.4, 0), (3.0, 0, 0, 0.8),
                                                             (3.0, 0, -0.4, 0), (3.0, 0, 0, -0.8), (2.0, 0, 0, 0)])
# every handover: stand -> sprint -> stop -> sideways -> spin -> sideways back -> forward -> stop
SCENARIOS["handover_seq"] = _seq("handover_seq", "maneuver", [(1.0, 0, 0, 0), (5.0, 6.0, 0, 0), (2.5, 0, 0, 0),
                                                             (3.0, 0, 0.4, 0), (3.0, 0, 0, 0.8), (3.0, 0, -0.4, 0),
                                                             (4.0, 4.0, 0, 0), (2.5, 0, 0, 0)])
SCENARIOS["lateral_push"] = dict(_seq("lateral_push", "lateral", [(6.0, 0.0, 0.4, 0.0)]),
                                 push={"force_N": 150.0, "at_s": 3.0, "duration_s": 0.1, "side": "left"})

# terrain tour (DriveLab worlds), dash at the declared top speed
for w, label in (("w08", "cobblestone"), ("w10", "gravel"), ("w12", "mud"), ("w14", "black_ice"), ("w15", "snow"),
                 ("w17", "surface_gauntlet")):
    SCENARIOS[f"dash_{label}"] = dash(f"dash_{label}", world=w, timeout=60.0, tags=("terrain",))

SUITES = {
    "smoke": ["dash_flat_ideal"],
    "quick": ["dash_flat_ideal", "dash_flat_realistic", "dash_push250", "dash_grass", "brake_from_max", "turn_5mps"],
    "standard": ["dash_flat_ideal", "dash_flat_realistic", "dash_delay10", "dash_imu1", "dash_push250",
                 "dash_payload5", "dash_grass", "brake_from_max", "turn_5mps", "slalom_5mps", "stand_still"],
}
SUITES["full"] = SUITES["standard"] + [k for k in SCENARIOS if k.startswith("dash_") and k not in SUITES["standard"]]
SUITES["maneuver"] = ["lateral_0.3", "lateral_0.5", "spin_0.5", "spin_1.0", "maneuver_seq", "lateral_push", "stand_still"]
SUITES["ensemble"] = SUITES["quick"] + SUITES["maneuver"] + ["handover_seq"]
