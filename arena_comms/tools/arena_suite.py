#!/usr/bin/env python3
"""Build and check adversary test suites for the policy arena.

    python -I arena_suite.py build <spec.json> <out_suite.json>
    python -I arena_suite.py check <suite.json>            # envelope check only

A spec is a small JSON file the adversary writes:

{
  "name": "L3_shoves_on_rough",
  "envelope": {},                       # optional overrides of ENVELOPE below (only the user may raise caps)
  "scenarios": [
    {"id": "push_at_6", "template": "flat", "cmd_vel": [6.0, 0, 0], "duration_s": 10,
     "impulses": [{"start_s": 4, "duration_s": 0.1, "force_n": 350, "direction": [0, 1, 0],
                   "frame": "world", "point_base_m": [0.1, 0, 0.12]}],
     "payload_kg": 8, "payload_com_x": 0.06, "payload_com_y": -0.06, "payload_com_z": 0.2},
    {"id": "curb_dash", "scene": "scene_adv_curb_10cm.xml", "scene_hmax_m": 0.10, "cmd_vel": [5, 0, 0], "duration_s": 15}
  ]
}

"template" picks the base scenario fields (flat ground, 5 ms physics, the stock randomisation block
used by every holdout suite). "scene" is a scene file staged by stage_scenes.sh; give its obstacle height as "scene_hmax_m".
Any backtester scenario field may be given (cmd_vel, command_timeline, impulses, push_*, payload_*,
friction_scale, friction_timeline, actuator_scale, spring_mass, coverage_bounds_m, ...).
"""
import copy
import json
import os
import subprocess
import sys

# Repo root: $ARENA_REPO, else the git checkout this file lives in (a PR #44/#50 checkout,
# which has realism_backtest/). Scenes are staged by stage_scenes.sh into arena_comms/work/scenes/xmls.
ROOT = os.environ.get("ARENA_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
WORK = os.path.join(ROOT, "arena_comms/work")
SCENES = os.path.join(WORK, "scenes/xmls")
TERRAIN = None   # no terrain generator in this repo: use "scene" with an existing scene file
PY = os.environ.get("ARENA_PY", sys.executable)

# Physical-plausibility caps. The critic enforces them; only the user may raise them.
ENVELOPE = {
    "terrain_hmax_m": 0.10,        # obstacle / step / bump height (user: "around 10 cm")
    "payload_kg_max": 10.0,
    "payload_com_xy_max_m": 0.08,
    "impulse_force_n_max": 300.0,  # user directive (3 Dec): shoves capped at 300 N, training and testing
    "impulse_duration_s_max": 0.2,
    "push_force_n_max": 300.0,     # sustained pushes (same 300 N cap)
    "friction_scale_min": 0.30,
    "actuator_scale_min": 0.80,
    "cmd_vx_max": 9.0,
    "sim_timestep_s": 0.005,       # every arena suite uses the backtester's 5 ms physics
}
TEMPLATE = {
    "flat": {
        "category": "arena",
        "model": os.path.join(SCENES, "scene_flat.xml"),
        "cmd_vel": [2.0, 0, 0], "duration_s": 10, "sim_timestep": 0.005, "terminate_on_safety": True,
        "randomize": {"payload_kg": [0, 5], "payload_com_x": [-0.07, 0.07], "payload_com_y": [-0.07, 0.07],
                      "payload_com_z": [0.1, 0.24], "friction_scale": [0.35, 1.25], "actuator_scale": [0.85, 1.0],
                      "sensor_std": {"base_ang_vel": [0, 0.02], "joint_vel_rel": [0, 0.08]},
                      "sensor_bias": {"joint_pos_rel": [-0.005, 0.005]}},
    }
}


def check(suite, env):
    bad = []
    for s in suite["scenarios"]:
        sid = s.get("id", "?")
        if abs(float(s.get("sim_timestep", env["sim_timestep_s"])) - env["sim_timestep_s"]) > 1e-9:
            bad.append(f"{sid}: sim_timestep must be {env['sim_timestep_s']}")
        cmds = [s.get("cmd_vel", [0, 0, 0])] + [c["cmd_vel"] for c in s.get("command_timeline", [])]
        if any(abs(c[0]) > env["cmd_vx_max"] for c in cmds):
            bad.append(f"{sid}: |cmd vx| > {env['cmd_vx_max']}")
        if float(s.get("payload_kg", 0)) > env["payload_kg_max"]:
            bad.append(f"{sid}: payload {s['payload_kg']} kg > {env['payload_kg_max']}")
        for k in ("payload_com_x", "payload_com_y"):
            if abs(float(s.get(k, 0))) > env["payload_com_xy_max_m"]:
                bad.append(f"{sid}: {k} {s[k]} > {env['payload_com_xy_max_m']}")
        for im in s.get("impulses", []):
            if float(im["force_n"]) > env["impulse_force_n_max"] or float(im["duration_s"]) > env["impulse_duration_s_max"]:
                bad.append(f"{sid}: impulse {im['force_n']} N x {im['duration_s']} s over the cap")
        if float(s.get("push_force_n", 0)) > env["push_force_n_max"]:
            bad.append(f"{sid}: push {s['push_force_n']} N > {env['push_force_n_max']}")
        fr = [s.get("friction_scale", 1.0)] + [f["scale"] for f in s.get("friction_timeline", [])]
        if min(float(x) for x in fr) < env["friction_scale_min"]:
            bad.append(f"{sid}: friction below {env['friction_scale_min']}")
        if float(s.get("actuator_scale", 1.0)) < env["actuator_scale_min"]:
            bad.append(f"{sid}: actuator_scale below {env['actuator_scale_min']}")
        rz = s.get("randomize", {})                       # stress mode lands on these range ends
        if "payload_kg" in rz and max(rz["payload_kg"]) > env["payload_kg_max"]:
            bad.append(f"{sid}: randomize payload_kg up to {max(rz['payload_kg'])}")
        for k in ("payload_com_x", "payload_com_y"):
            if k in rz and max(abs(float(v)) for v in rz[k]) > env["payload_com_xy_max_m"]:
                bad.append(f"{sid}: randomize {k} beyond {env['payload_com_xy_max_m']}")
        if "friction_scale" in rz and min(rz["friction_scale"]) < env["friction_scale_min"]:
            bad.append(f"{sid}: randomize friction below {env['friction_scale_min']}")
        if "actuator_scale" in rz and min(rz["actuator_scale"]) < env["actuator_scale_min"]:
            bad.append(f"{sid}: randomize actuator_scale below {env['actuator_scale_min']}")
        hmax = s.get("_terrain_hmax_m")
        if hmax is not None and hmax > env["terrain_hmax_m"] + 1e-9:
            bad.append(f"{sid}: terrain hmax {hmax} > {env['terrain_hmax_m']}")
    return bad


STEP = 0.01


def ramp_impulse(im):
    """Expand {"ramp_s": r} into back-to-back 0.01 s sub-impulses (the backtester has no ramp field).
    Trapezoid: rise and fall of min(r, duration/2) each, peak force_n in between; duration, start, direction,
    frame and point unchanged. Each step uses the trapezoid's value at the step midpoint, so the peak and the
    jerk drop as r grows (and so does the total impulse, N*s). r = 0 or missing: unchanged step.
    With "equal_impulse": true the trapezoid keeps the step's impulse instead: rise r, hold d - r, fall r,
    lasting d + r (0.1 s step with r = 0.08: 0.18 s, 30 N*s at 300 N)."""
    r = float(im.get("ramp_s", 0) or 0)
    base = {k: v for k, v in im.items() if k not in ("ramp_s", "equal_impulse")}
    if r <= 0:
        return [base]
    t0, d, F = float(im["start_s"]), float(im["duration_s"]), float(im["force_n"])
    edge = min(r, d / 2)
    if im.get("equal_impulse"):
        # equal-impulse control: rise r, hold d - r, fall r (total d + r), so the area equals the F x d step
        edge, d = r, d + r
    n = max(1, int(round(d / STEP)))
    out = []
    for i in range(n):
        tm = (i + 0.5) * d / n
        f = F * min(1.0, tm / edge, (d - tm) / edge)
        out.append(dict(base, start_s=round(t0 + i * d / n, 6), duration_s=round(d / n, 6), force_n=round(f, 3)))
    return out


def build(spec_path, out_path):
    spec = json.load(open(spec_path))
    env = dict(ENVELOPE, **spec.get("envelope", {}))
    scenes = {}
    if spec.get("terrain"):
        sys.exit("terrain generation is not available here; use \"scene\": <file in arena_comms/work/scenes/xmls>")
    for t in spec.get("terrain", []):
        args = list(t["args"])
        if "--hmax" not in args:
            args += ["--hmax", str(env["terrain_hmax_m"])]
        hmax = float(args[args.index("--hmax") + 1])
        name = f"arena_{spec['name']}_{t['key']}"
        subprocess.run([PY, "-I", TERRAIN, *args, "--out", name], check=True)
        scenes[t["key"]] = (os.path.join(SCENES, name + ".xml"), hmax)
    out = {"name": spec["name"], "schema_version": 2, "split": "arena", "scenarios": [],
           "notes": f"policy-arena adversary level built from {os.path.basename(spec_path)}"}
    for sc in spec["scenarios"]:
        s = copy.deepcopy(TEMPLATE[sc.get("template", "flat")])
        for k, v in sc.items():
            if k not in ("template", "scene", "scene_hmax_m"):
                s[k] = v
        if "scene" in sc:
            path, hmax = scenes.get(sc["scene"], (os.path.join(SCENES, sc["scene"]), sc.get("scene_hmax_m")))
            s["model"] = path
            if hmax is not None:
                s["_terrain_hmax_m"] = hmax
            s.setdefault("coverage_bounds_m", [-19.0, 19.0, -19.0, 19.0])
        if "impulses" in s:
            for im in s["impulses"]:
                dur = float(im["duration_s"]) + (float(im.get("ramp_s", 0) or 0) if im.get("equal_impulse") else 0)
                if dur > env["impulse_duration_s_max"] + 1e-9:
                    sys.exit(f"{s.get('id')}: ramped impulse lasts {dur} s > {env['impulse_duration_s_max']}")
            s["impulses"] = [x for im in s["impulses"] for x in ramp_impulse(im)]
            s.setdefault("notes", "")
            s["notes"] = (s["notes"] + " " if s["notes"] else "") + "impulse_Ns=" + ",".join(
                str(round(sum(x["force_n"] * x["duration_s"] for x in s["impulses"]), 2)) for _ in [0])
        out["scenarios"].append(s)
    bad = check(out, env)
    if bad:
        sys.exit("envelope violations:\n  " + "\n  ".join(bad))
    for s in out["scenarios"]:
        s.pop("_terrain_hmax_m", None)
    json.dump(out, open(out_path, "w"), indent=1)
    print(f"wrote {out_path}: {len(out['scenarios'])} scenarios, envelope ok")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        b = check(json.load(open(sys.argv[2])), ENVELOPE)
        print("envelope ok" if not b else "\n".join(b)); sys.exit(1 if b else 0)
    else:
        sys.exit(__doc__)
