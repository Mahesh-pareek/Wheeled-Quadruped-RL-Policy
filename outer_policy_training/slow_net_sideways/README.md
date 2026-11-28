# slow_net_sideways: how the slow net in `submission/final.pt` was trained

`policy/nets/slow_calm.pt` drives below 2.5 m/s. It is the lineage of `outer_policy_training/slow_net/` re-run with
sideways tracking, each stage warm-started from the one before. Folders are numbered in training order; the run name
is in brackets.

| folder | run name | what the stage did |
|---|---|---|
| `01_legs_only_mixed_terrain_joint_limits/` | v5lim | `slow_net/01` with sideways tracking; from scratch, legs only, 4000 iterations |
| `02_legs_only_no_veering/` | v6w5 | `slow_net/02` with sideways tracking; 3000 iterations |
| `03_wheels_freed_heading_hard_conditions/` | it10_sfw, it11_b | the first two chain stages of `slow_net/03`, with sideways tracking and the hip tuck-in penalty |
| `04_sprint_tilt_calf_limits_stock_rewards/` | it16_c | the chain's it16_c with the stock rewards (no sideways or hip knobs) |
| `05_fast_cap_and_cheetah_stages/` | it17_a, it18_f, it21_b | the rest of the chain, sideways tracking with the weight falling with speed, no hip knob |
| `06_spike_thigh_clearance/` | spike600 | `slow_net/04` with sideways tracking |
| `07_pushes_1p6_exported_slow_calm/` | spikepush600 | `slow_net/05` with sideways tracking; exported with the ±25° hip clamp as `policy/nets/slow_calm.pt` |

Why stage 04 has no sideways or hip knobs: it was a control run, to see whether the knobs caused the earlier runs to
roll on their wheels at 2-3 m/s commands instead of stepping. Stage 05 continues from it with the sideways knobs back
and no hip knob; the hips are held at deployment by the export clamp instead. The exported net rolls at 1-2 m/s
commands (1.12 and 1.81 m/s, body height 0.46 m) and sidesteps from a standstill.

## Code
Each stage ran the code of its `slow_net/` counterpart (`slow_net/rebuild_tree.sh` rebuilds those trees) with
`gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` (for 01-02, into the legs-only iteration folder)
and called once:
- chain stages (03-07): two lines at the start of `hard_conditions.apply`, as in `gallop_chain/sideways_retrain/side_track.patch`;
- legs-only stages (01-02): `import side_track; side_track.apply(cfg, play)` as the last step of the task's env-cfg function in `register.py`.

The knobs (`XTY_*`, table in `gallop_chain/sideways_retrain/README.md`) are in each `STAGE.md`. The `side_track.py`
in the repo is the newest version; the earlier stages ran versions without the knobs they did not set, so their code
paths are the same.
