"""Dump the per-joint constants the clamp needs (gains, scales, motor law, observation layout) from the simulator context.

  python -I final_policy/clamp_consts.py <repo root> submission/final.pt submission/deploy.yaml final_policy/clamp_consts.json
"""
import json, sys, time
from pathlib import Path

sim_root, pol, dy, out = sys.argv[1:5]
sys.path[:0] = [str(Path(sim_root) / "scripts"), sim_root]
import os; os.chdir(sim_root)
import numpy as np
import sim2sim_mujoco_dhav1w as S

t0 = time.time()
args = S._build_parser().parse_args(["--model", "xterra_loco/mjlab/assets/dhav1w/xmls/scene_flat.xml",
                                     "--policy", pol, "--deploy-cfg", dy])
ctx = S.build_context(args)
print("build_context", round(time.time() - t0, 2), "s")
act = ctx.actuator
c = dict(
    joint_names=list(S.POLICY_JOINT_NAMES), wheel_cols=[int(j) for j in S.WHEEL_COLUMN_IDX],
    kp=ctx.kp_arr.tolist(), kd=ctx.kd_arr.tolist(), default=ctx.default_joint_pos.tolist(),
    scale=[float(x) for x in ctx.per_joint_scale], kind=list(ctx.per_joint_kind),
    action_to_joint=[int(x) for x in ctx.action_to_joint],
    target_lo=[float(x) for x in ctx.target_lo], target_hi=[float(x) for x in ctx.target_hi],
    raw_action_clip=None if ctx.raw_action_clip is None else float(ctx.raw_action_clip),
    joint_vel_scale=float(ctx.joint_vel_scale), ang_vel_scale=float(ctx.ang_vel_scale),
    term_clips={k: [float(v[0]), float(v[1])] for k, v in ctx.term_clips.items() if v is not None},
    history_layout=ctx.history_layout, num_one_step_obs=int(ctx.num_one_step_obs),
    num_obs_history=int(ctx.num_obs_history), decimation=int(ctx.decimation),
    sim_dt=float(ctx.model.opt.timestep), integrator=int(ctx.model.opt.integrator),
    sat=act.sat.tolist(), v_nl=act.v_nl.tolist(), effort=act.effort.tolist(),
    active=act.active.tolist(), overspeed=getattr(act, "overspeed", "brake"), legacy_jvel_perm=ctx.legacy_jvel_perm is not None,
    # (overspeed: this repo's actuator model has only the braking law, i.e. "brake")
    has_pose_cmd=bool(ctx.has_pose_cmd), backfill_history=bool(ctx.backfill_history),
)
json.dump(c, open(out, "w"), indent=1)
for k in ("kp", "kd", "scale", "kind", "action_to_joint", "sat", "v_nl", "effort", "raw_action_clip", "term_clips", "history_layout"):
    print(k, c[k])
