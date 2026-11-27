# policy: the networks and switches `submission/final.pt` is made of

`final.pt` is 12 trained networks (`nets/SHA256SUMS` lists them) joined by switching blocks that hold no trained weights. Each network is stored once,
in `nets/`. All switching is in `blocks.py`, and every number the tree uses is in `SETTINGS` in `tree.py`. This layout
follows PR #28's `policy/`; `PoseControl`, `StrideV3`, `StrideRetry`, `SlowOrStride` and `InputClip` are its blocks,
unchanged. `CommandRamp` is PR #27's command ramp, written out from the TorchScript it shipped as (PR #27 had no source
file for it).

```
final.pt
└─ CommandRamp: forward command <= 3 m/s^2 when slowing, 5 m/s^2 when speeding up
   └─ InputClip: every input to its deploy range
      └─ SlowOrStride: slow net below 2.0 m/s, Stride above 2.5 m/s, and Stride for reverse < -0.5 and pose
         ├─ slow net .............................................. nets/slow.pt
         └─ StrideRetry > StrideV3
            ├─ nominal (up to the 7-7.5 m/s hand-off, turns, curbs) . nets/stride_nominal.pt
            ├─ pose (crouch / pitch / roll commands) ............... nets/stride_pose.pt
            ├─ robust (7-7.5 m/s and up while the sprint is off) ... nets/stride_robust.pt
            ├─ sprint (7-7.5 m/s and up, gate open) ................ nets/stride_sprint.pt
            ├─ recovery (above 7 m/s after a tilt / gyro spike) .... nets/stride_recovery.pt
            ├─ sprint confidence, min of 3 (gate open: unused) ..... nets/stride_sprint_conf_{0,1,2}.pt
            └─ grip, min of 3 (low grip caps robust at 5.5 m/s) .... nets/stride_grip_{0,1,2}.pt
```

| network | trained in | run |
|---|---|---|
| `slow.pt` | [`slow_net/05_stronger_pushes/`](../slow_net/README.md) | spikepush600 (byte-identical to `router_build/inputs/spikepush600/policy.pt`) |
| `stride_nominal.pt` | [`risk_fixes/`](../risk_fixes/README.md) | rf4_b6 model 1996 (`submission/final_weights.pt`), from PR #17's nominal actor |
| `stride_sprint.pt` | [`risk_fixes/`](../risk_fixes/README.md) | rf2_s3 model 3996 (`submission/final_weights_sprint.pt`), from PR #27's sprint ([`motor_curve_sprint/`](../motor_curve_sprint/README.md)) |
| the other nine | [`stride_v3/`](../stride_v3/README.md) | Stride v3 as released (PR #14), unchanged |

Rebuild and check:

```bash
python -I policy/split.py submission/final.pt policy/nets        # final.pt -> the 12 networks (already done)
python -I policy/build.py /tmp/out --check submission/final.pt   # nets/ + tree.py -> /tmp/out/final.pt
# max action difference vs submission/final.pt over 3,072 stateful steps: 0
```

`build.py`'s check drives both policies with the same inputs: commands from 0 to 9 m/s and back, then reverse, sideways,
turn, pose and gyro-shove segments. The rebuild was also checked on backfilled episode starts, NaN / inf inputs,
reverse-to-full-stick flips and mid-episode resets, again with difference 0. `submission/final.pt` itself is kept
byte for byte; `swap.py` in `risk_fixes/build/` is how it was made.

A variant changes `SETTINGS` only, for example
`python -I policy/build.py /tmp/v --variant '{"command_ramp": {"step_max": 0.04}}'`.
