# policy: everything that makes `submission/final.pt`

**Default unchanged.** An optional [Stride stability v1](alternatives/stride_stability_v1/README.md) is available for separate evaluation. Its files do not replace `submission/final.pt`; the tree below still describes the default.

`final.pt` is 14 trained networks (`nets/`) joined by switching rules that hold no trained weights (`blocks.py`). `tree.py` shows the whole tree in one place and holds every number it uses (`SETTINGS`). Each network is stored once; nothing in the repo duplicates it.

```
final.pt
└─ Clamp: leg PD targets held inside the measured actuator curve
   └─ SpeedBands: gallop for 1.5-6.5 m/s (hand-back below 1.2 / 6.0), outer elsewhere and for reverse / pose
      ├─ gallop ................................................ nets/gallop.pt
      └─ outer = BrakeRamp > InputClip > SlowOrStride (slow below 2.0 m/s, Stride above 2.5, reverse, pose)
         ├─ SlowNet
         │  ├─ calm .............................................. nets/slow_calm.pt
         │  └─ shove, only while the gyro reports a shove ......... nets/slow_shove.pt
         └─ StrideRetry > StrideV3
            ├─ PoseControl
            │  ├─ nominal: reverse, and below terrain_low ......... nets/stride_nominal.pt
            │  └─ pose: crouch / pitch / roll commands ............ nets/stride_pose.pt
            ├─ robust: from terrain_low up ........................ nets/stride_robust.pt
            ├─ sprint: 7-7.5 m/s and up, confidence-gated ......... nets/stride_sprint.pt
            ├─ recovery: above 7 m/s after a tilt / gyro spike .... nets/stride_recovery.pt
            ├─ sprint confidence (minimum) ........................ nets/stride_sprint_conf_*.pt
            └─ grip (minimum; low grip caps robust's speed) ....... nets/stride_grip_*.pt
```

## Rebuild
From the repo root, in the project venv:
```bash
python -I policy/build.py /tmp/out --check submission/final.pt
```
It writes `/tmp/out/final.pt` and `deploy.yaml` and prints the largest action difference from the shipped file over 3,072 stateful steps (commands 0-9 m/s with reverse, sideways, turn, pose and gyro-shove segments): 0. `--variant '<json>'` overrides any entry of `SETTINGS`.

## The networks
| file | parameters | what it is | trained in |
|---|---|---|---|
| `gallop.pt` | 357k | transverse gallop on the legs with driven wheels; `submission/final_weights.pt` exported | `gallop_chain/` (14 stages) |
| `slow_calm.pt` | 357k | spikepush600, the low-speed net | `outer_policy_training/slow_net/`, `outer_policy_training/slow_net/` |
| `slow_shove.pt` | 357k | hh400: spikepush600 re-run on the current `dhav1w.xml`, then 400 more iterations with heading-hold -4.0. On its own it falls on wet marble, so it drives only during shoves | `policy/training/slow_shove_01_retrained_current_robot/`, `policy/training/slow_shove_02_final/` |
| `stride_nominal.pt` | 357k | Stride v2's control actor | `outer_policy_training/stride_v3/` |
| `stride_pose.pt` | 357k | Stride's pose expert | same |
| `stride_robust.pt` | 357k | Stride's robust expert | same |
| `stride_sprint.pt` | 357k | Stride's sprint expert with its command calibration | same |
| `stride_recovery.pt` | 357k | Stride's recovery expert | same |
| `stride_sprint_conf_{0,1,2}.pt` | 17k each | sprint-confidence classifiers | same |
| `stride_grip_{0,1,2}.pt` | 17k each | grip classifiers | same |

The five actors keep a heading filter and have `reset()`; the classifiers are stateless. `nets/SHA256SUMS` lists the checksums.

**Where the Stride files come from.** Stride v3 was released as one TorchScript mixture. `split_stride.py split` cuts it into the 11 files above, and `blocks.StrideV3` re-implements its arbitration with the options it was released with. Joined back, they give the release's actions exactly (4,800 stateful steps, max difference 0); `split_stride.py join` writes that joined file.

**Exports.** Each actor file is an export of a training checkpoint:
```bash
python iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/stages/14_pushes_2p0_exported_gallop/params gallop --sym 0 --vx 8.5
python iterations/it10_heading/make_submission.py policy/training/slow_shove_02_final/model_400.pt policy/training/slow_shove_02_final/params hh400 --add_gI 12 --vx 7.0
# spikepush600: outer_policy_training/slow_net/05_pushes_1p6_exported_slow_calm/README.md, "Export"
```
Each writes `submissions/final/<name>/policy.pt`; `iterations/it10_heading/strip_debug.py` then gives the file in `nets/` (rebuild difference 0.0).

## Files
| file | what |
|---|---|
| `blocks.py` | the switching blocks; each wraps networks and keeps its own state |
| `tree.py` | the tree above and `SETTINGS` |
| `build.py` | builds and checks `final.pt` |
| `split_stride.py` | splits / joins Stride v3 |
| `clamp_consts.json` | gains, scales and motor law the clamp needs; `clamp_consts.py` regenerates it identically from the simulator |
| `training/` | checkpoints and settings of the two slow nets trained for this policy (`slow_shove_01_retrained_current_robot`, `slow_shove_02_final`) |
