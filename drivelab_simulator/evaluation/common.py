"""Shared set-up for the policy test protocol (v1). Everything is resolved relative to the root folder:
on the cluster <iter>/scripts/protocol_test/common.py, in DriveLab <repo>/drivelab_simulator/evaluation/common.py; the root holds
drivelab_simulator/, scripts/ (organisers' evaluator) and the robot model. Environment overrides (all optional):
EVAL_ROOT root folder, POLICY_FILE the policy .pt, POLICY_JSON the settings file, RESDIR the results folder
(relative to the root, or absolute), EVAL_IDS a JSON list of case ids to run."""
import contextlib
import inspect
import io
import json
import math
import os
import sys
import textwrap
import warnings
from pathlib import Path

import numpy as np

import figaxes  # noqa: F401  (axis check on every saved figure)

HERE = Path(__file__).resolve().parent
ITER = Path(os.environ["EVAL_ROOT"]) if os.environ.get("EVAL_ROOT") else HERE.parents[1]
DRIVELAB = Path(os.environ["DRIVELAB_DIR"]) if os.environ.get("DRIVELAB_DIR") else (ITER / "drivelab_simulator" if (ITER / "drivelab_simulator").is_dir() else ITER / "drivelab")
sys.path.insert(0, str(DRIVELAB))
sys.path.insert(0, str(ITER / "scripts"))
sys.path.insert(0, str(ITER))

XMLS = ITER / "xterra_loco/mjlab/assets/dhav1w/xmls"
POLICY = Path(os.environ["POLICY_FILE"]) if os.environ.get("POLICY_FILE") else ITER / "policy_under_test/submission/final.pt"
RES = ITER / os.environ.get("RESDIR", "results")
DT = 0.02
LIM = dict(low=0.30, tip=70.0, roll=17.0, pitch=17.0)
CLEAR_S = 0.10                       # quiet time that closes an event
PROTOCOL = "v4 (v2 cases unchanged; v3 blocks I-M on 16 m wide worlds; v4 blocks N full grid grass/gravel, O full grid on potholes, P turns on rough ground, Q pushes on more ground; v5 block R the 4-7 m/s regime)"
_CFG_FILE = Path(os.environ.get("POLICY_JSON") or ITER / "policy.json")             # {"pr": 44, "commit": "e168844", "bands": [...]}
CFG = json.loads(_CFG_FILE.read_text()) if _CFG_FILE.is_file() else {"pr": "local", "commit": "-", "bands": []}
LABEL = CFG.get("label") or f"PR #{CFG['pr']}"
COMMIT = CFG["commit"]
TITLE = f"{LABEL} ({COMMIT})"
LEGS = ("FL", "FR", "RL", "RR")
HEADINGS = tuple(range(0, 360, 45))

TERRAINS = {"flat": dict(xml="scene_flat.xml", slope=0, heading=0),
            "grass": dict(xml="scene_grass_flat.xml", slope=0, heading=0),
            "gravel": dict(xml="scene_gravel_flat.xml", slope=0, heading=0)}
for _s in (15, 25):
    for _h in HEADINGS:
        TERRAINS[f"r{_s}_h{_h:03d}"] = dict(xml=f"scene_ramp{_s}.xml", slope=_s, heading=_h)
V1_TERRAINS = list(TERRAINS)                      # protocol v1/v2 terrains (every report has these)
import terrains_v3 as T3                           # noqa: E402  protocol v3 worlds, generated from code
for _n, _t in T3.SPECS.items():
    TERRAINS[_n] = dict(xml=f"scene_v3_{_n}.xml", slope=_t["slope"], heading=_t["heading"], v3=True)


def scene_path(name):
    if name.startswith("scene_v3_"):              # generated world, written next to the robot model once
        dst = XMLS / name
        if not dst.exists():
            src = HERE / "worlds" / "scene_flat.xml"
            src = src if src.exists() else XMLS / "scene_flat.xml"
            head = src.read_text()
            head = head[:head.index("</asset>")]
            for fn, content in sorted(T3.scene_files(name[len("scene_v3_"):-4], head).items(), key=lambda kv: kv[0].endswith(".xml")):
                tmp = (XMLS / fn).with_suffix(f".{os.getpid()}.tmp")                   # height-map PNGs first, the XML last
                (tmp.write_bytes if isinstance(content, bytes) else tmp.write_text)(content)
                os.replace(tmp, XMLS / fn)
        return dst
    return _scene_path_v1(name)


def _scene_path_v1(name):
    """the test scene file: next to the robot model (cluster: copied there by deploy.sh; DriveLab: written there from
    evaluation/worlds as scene_evaltest_*.xml, a name git ignores, because the scenes include the robot model by a relative path)"""
    src = HERE / "worlds" / name
    if not src.exists():
        return XMLS / name
    dst = XMLS / name.replace("scene_", "scene_evaltest_", 1)
    text = src.read_text()
    if not dst.exists() or dst.read_text() != text:
        tmp = dst.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(text)
        os.replace(tmp, dst)
    return dst


def selected_ids():
    """case ids chosen for this run (EVAL_IDS, or <results>/selection.json), or None for the whole protocol"""
    src = os.environ.get("EVAL_IDS") or (RES / "selection.json" if (RES / "selection.json").exists() else None)
    return set(json.loads(Path(src).read_text())) if src else None


def slope_quat(deg):
    a = math.radians(-deg) / 2                       # about y: +x is uphill
    return np.array([math.cos(a), 0.0, math.sin(a), 0.0])


def ground_rot(deg):
    a = math.radians(-deg)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def band(vx_cmd):
    """Which network drives, by commanded forward speed, from policy.json "bands" (read off the model card).
    Each entry has a name and either "below" (exclusive) or "upto" (inclusive); the last has neither."""
    for b in CFG.get("bands") or []:
        if ("below" in b and vx_cmd < b["below"]) or ("upto" in b and vx_cmd <= b["upto"]) or ("below" not in b and "upto" not in b):
            return b["name"]
    return "not known"


_patched = False


def load_drivelab():
    """Import the evaluator and DriveLab, and add two hooks to Sim.step without editing DriveLab:
    pre_substep(k) before each physics substep (latency, pushes) and sensor(...) on the readings (delay, filter)."""
    global _patched
    import torch
    torch.set_num_threads(1)
    # Some exported policies (seen on PR #44) stall for tens of seconds on its first two calls after every load while TorchScript optimises
    # it. With the optimiser off the actions are the same (checked on the laptop, torch 2.13; stage "check" here).
    if os.environ.get("JITOPT", "0") == "0":
        torch._C._set_graph_executor_optimize(False)
    warnings.filterwarnings("ignore", message=".*torch.load.*")
    import sim2sim_mujoco_dhav1w as smod
    import drivelab
    import payload as plmod
    if not _patched:
        # DriveLab sets joint stiffness and damping as single numbers; this MuJoCo wants [linear, 0, 0]
        orig_joint = plmod._joint

        def _joint(body, name, kind, axis, rng, **kw):
            poly = {k: kw.pop(k) for k in ("stiffness", "damping") if k in kw}
            j = orig_joint(body, name, kind, axis, rng, **kw)
            for k, v in poly.items():
                try:
                    setattr(j, k, v)
                except TypeError:
                    setattr(j, k, np.array([v, 0.0, 0.0]))
            return j
        plmod._joint = _joint
        src = textwrap.dedent(inspect.getsource(drivelab.Sim.step))
        edits = [("for _ in range(self.decimation):", "for _k in range(self.decimation):"),
                 ("q, dq = d.qpos[self.qpos_idx], d.qvel[self.dof_idx]\n",
                  "if self.pre_substep is not None:\n            self.pre_substep(_k)\n        "
                  "q, dq = d.qpos[self.qpos_idx], d.qvel[self.dof_idx]\n"),
                 ("jpr = jpos - self.default_q\n",
                  "if self.sensor is not None:\n        proj_grav, ang_vel, jpos, jvel = self.sensor(proj_grav, "
                  "ang_vel, jpos, jvel)\n    jpr = jpos - self.default_q\n")]
        for old, new in edits:
            assert src.count(old) == 1, f"DriveLab Sim.step changed, anchor not unique: {old!r}"
            src = src.replace(old, new)
        ns = dict(drivelab.__dict__)
        exec(compile(src, "drivelab_step_hooked", "exec"), ns)
        drivelab.Sim.step = ns["step"]
        drivelab.Sim.pre_substep = None
        drivelab.Sim.sensor = None
        # the protocol places payloads at +-7 cm in x (DriveLab limits x to +-5 cm)
        orig = plmod.clean

        def clean(cfg):
            c = orig(cfg)
            if cfg and "x" in cfg and abs(float(cfg["x"])) <= 0.0701:
                c["x"] = float(cfg["x"])
            return c
        plmod.clean = clean
        _patched = True
    return smod, drivelab


def make_sim(terrain, payload=None):
    smod, drivelab = load_drivelab()
    import mujoco
    t = TERRAINS[terrain]
    with contextlib.redirect_stdout(io.StringIO()):
        sim = drivelab.Sim(smod, str(POLICY), str(scene_path(t["xml"])), payload or {"type": "none"}, 0.0)
    d = sim.data
    if t["slope"]:
        adr = sim.model.jnt_qposadr[mujoco.mj_name2id(sim.model, mujoco.mjtObj.mjOBJ_JOINT, "floating_base")]
        h = math.radians(t["heading"]) / 2
        qy = np.array([math.cos(h), 0.0, 0.0, math.sin(h)])
        qs = slope_quat(t["slope"])
        pos, quat, p, tmp, out = d.qpos[adr:adr + 3].copy(), d.qpos[adr + 3:adr + 7].copy(), np.zeros(3), np.zeros(4), np.zeros(4)
        mujoco.mju_rotVecQuat(p, pos, qy)
        mujoco.mju_mulQuat(tmp, qy, quat)
        pos2 = np.zeros(3)
        mujoco.mju_rotVecQuat(pos2, p, qs)
        mujoco.mju_mulQuat(out, qs, tmp)
        d.qpos[adr:adr + 3], d.qpos[adr + 3:adr + 7] = pos2, out
        mujoco.mj_forward(sim.model, d)
    return sim
