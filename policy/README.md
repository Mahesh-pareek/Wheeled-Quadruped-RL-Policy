# policy: everything that makes `submission/final.pt`

**Default unchanged.** An optional [Stride stability v1](alternatives/stride_stability_v1/README.md) is available for separate evaluation. Its files do not replace `submission/final.pt`; the tree below still describes the default.

`final.pt` is 14 trained networks (`nets/`) joined by switching rules that hold no trained weights (`blocks.py`). `tree.py` shows the whole tree in one place and holds every number it uses (`SETTINGS`). Each network is stored once; nothing in the repo duplicates it.

```
final.pt
└─ SpeedBands: gallop for 2.5-6.5 m/s (hand-back below 2.2 / 6.0), outer elsewhere and for reverse / pose
   ├─ gallop ................................................ nets/gallop.pt (sideways-tracking gallop)
   └─ outer = BrakeRamp > InputClip > SlowOrStride (slow below 2.5 m/s, Stride above 3.0, reverse, pose)
      ├─ SlowNet
      │  ├─ calm .............................................. nets/slow_calm.pt (sideways-tracking slow net)
      │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove.pt
      └─ StrideRetry > StrideV3
         ├─ PoseControl
         │  ├─ nominal: reverse, and below terrain_low ......... nets/gallop.pt (stride_nominal_net)
         │  └─ pose: crouch / pitch / roll commands ............ nets/stride_pose.pt
         ├─ robust: from terrain_low up ........................ nets/stride_robust.pt
         ├─ sprint: blended in from 7 to 7.5 m/s, gate off ..... nets/stride_sprint.pt (sprint trained from the gallop)
         ├─ recovery: off (threshold -1) ....................... nets/stride_recovery.pt
         ├─ sprint confidence (unused while the gate is off) ... nets/stride_sprint_conf_*.pt
         └─ grip (minimum; low grip caps robust's speed) ....... nets/stride_grip_*.pt
```

No torque clamp by default. `--variant '{"clamp_on": true}'` wraps the tree in `Clamp` (measured actuator curve, braking
side mirrored, wheels at 0.9 of the simulator's law).

## Rebuild
From the repo root, in the project venv:
```bash
python -I policy/build.py /tmp/out --check submission/final.pt
```
It writes `/tmp/out/final.pt` and `deploy.yaml` and prints the largest action difference from the shipped file over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways, turn, pose and gyro-shove segments): 0. `--variant '<json>'` overrides any entry of `SETTINGS`.

## The networks
| file | parameters | what it is | trained in |
|---|---|---|---|
| `gallop.pt` | 357k | transverse gallop on the legs with driven wheels, sideways tracking; `submission/final_weights.pt` exported, hips held to ±25° | `gallop_chain/stages/01-03` + `gallop_chain/sideways_retrain/` |
| `slow_calm.pt` | 357k | spikepush600 retrained with sideways tracking, the low-speed net; hips held to ±25° | `outer_policy_training/slow_net_sideways/` |
| `slow_shove.pt` | 357k | hh400: spikepush600 re-run on the current `dhav1w.xml`, then 400 more iterations with heading-hold -4.0. On its own it falls on wet marble, so it drives only during shoves | `policy/training/slow_shove_01_retrained_current_robot/`, `policy/training/slow_shove_02_final/` |
| `stride_nominal.pt` | 357k | Stride v2's control actor; not used by default (`stride_nominal_net` puts the gallop in its slot) | `outer_policy_training/stride_v3/` |
| `stride_pose.pt` | 357k | Stride's pose expert | same |
| `stride_robust.pt` | 357k | Stride's robust expert | same |
| `stride_sprint.pt` | 357k | Stride v3's sprint recipe from the sideways gallop, calf free; hips held to ±25° | `outer_policy_training/gallop_sprint/` |
| `stride_recovery.pt` | 357k | Stride's recovery expert (switched off in this build) | `outer_policy_training/stride_v3/` |
| `stride_sprint_conf_{0,1,2}.pt` | 17k each | sprint-confidence classifiers | same |
| `stride_grip_{0,1,2}.pt` | 17k each | grip classifiers | same |

The five actors keep a heading filter and have `reset()`; the classifiers are stateless. `nets/SHA256SUMS` lists the checksums.

**Where the Stride files come from.** Stride v3 was released as one TorchScript mixture. `split_stride.py split` cuts it into the 11 files above, and `blocks.StrideV3` re-implements its arbitration with the options it was released with. Joined back, they give the release's actions exactly (4,800 stateful steps, max difference 0); `split_stride.py join` writes that joined file. This build replaces `stride_sprint.pt` with the gallop-trained sprint net, so the join of today's `nets/` is not the release.

**Exports.** Each actor file is an export of a training checkpoint:
```bash
python iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/sideways_retrain/13_pushes_1p6_exported_gallop/params gallop --sym 0 --vx 8.5
python iterations/it10_heading/make_submission.py policy/training/slow_shove_02_final/model_400.pt policy/training/slow_shove_02_final/params hh400 --add_gI 12 --vx 7.0
python iterations/it10_heading/make_submission.py outer_policy_training/slow_net_sideways/07_pushes_1p6_exported_slow_calm/model_600.pt outer_policy_training/slow_net_sideways/07_pushes_1p6_exported_slow_calm/params slow --sym 0 --vx 7.0
# stride_sprint: outer_policy_training/gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/STAGE.md, "Export"
```
Each writes `submissions/final/<name>/policy.pt`. For gallop, slow and stride_sprint, `python policy/hip_clamp.py submissions/final/<name> <out> 25` then gives the file in `nets/`; for hh400, `iterations/it10_heading/strip_debug.py` does (rebuild difference 0.0 for all four).

## Files
| file | what |
|---|---|
| `blocks.py` | the switching blocks; each wraps networks and keeps its own state |
| `tree.py` | the tree above and `SETTINGS` |
| `build.py` | builds and checks `final.pt` |
| `split_stride.py` | splits / joins Stride v3 |
| `hip_clamp.py` | wraps an exported policy so the four hip side-joint targets stay within ±<deg> of the default |
| `clamp_consts.json` | gains, scales and motor law the clamp needs; `clamp_consts.py` regenerates it identically from the simulator |
| `training/` | checkpoints and settings of the two slow nets trained for this policy (`slow_shove_01_retrained_current_robot`, `slow_shove_02_final`) |
