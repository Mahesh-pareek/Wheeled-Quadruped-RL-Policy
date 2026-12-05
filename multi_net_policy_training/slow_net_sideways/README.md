# slow_net_sideways: how the slow nets in `submission/final.pt` were trained

The lineage of `multi_net_policy_training/slow_net/` re-run with sideways tracking, each stage warm-started from the one
before. Stage 12 is the calm net and stage 13 the shove net; `wheel_limit_chain/` retrains them under the wheel-speed
cap into `final_policy/nets/slow_rolling_below_3_ms.pt` (below 3 m/s) and `final_policy/nets/slow_shove_recovery_below_3_ms.pt`
(during shoves and in the hole escape). Stages 07, 09, 10 and 11 were exported as the slow nets of earlier builds.
Folders are numbered in training order; the run name is the name the saved configs and logs use.

| folder | run name | what the stage did |
|---|---|---|
| `01_legs_only_mixed_terrain_joint_limits/` | v5lim | `slow_net/01` with sideways tracking; from scratch, legs only, 4000 iterations |
| `02_legs_only_no_veering/` | v6w5 | `slow_net/02` with sideways tracking; 3000 iterations |
| `03_wheels_freed_heading_hard_conditions/` | it10_sfw, it11_b | the first two chain stages of `slow_net/03`, with sideways tracking and the hip tuck-in penalty |
| `04_sprint_tilt_calf_limits_stock_rewards/` | it16_c | the chain's it16_c with the stock rewards (no sideways or hip knobs) |
| `05_fast_cap_and_cheetah_stages/` | it17_a, it18_f, it21_b | the rest of the chain, sideways tracking with the weight falling with speed, no hip knob |
| `06_spike_thigh_clearance/` | spike600 | `slow_net/04` with sideways tracking |
| `07_pushes_1p6_exported_slow_calm/` | spikepush600 | `slow_net/05` with sideways tracking; an earlier build's calm net |
| `08_wheel_rolling_up_to_3/` | roll_v1 | 07 taught to roll on its wheels up to 3 m/s (no wheel off the ground, track the forward command), with the posture guard (knees, pitch, body height); 800 iterations |
| `09_hip_tuck_exported_slow_calm/` | tuckB_v1 | 08 plus a hip tuck-in penalty; 400 iterations; exported with the ±25° hip clamp as an earlier build's calm net |
| `10_rolling_up_to_4_exported_slow_calm/` | r4b_v1 | 09 with the forward cap and rolling band raised to 4 m/s and rolling tracking -5, so it rolls at a 3 m/s command (2.88 m/s); 600 iterations |
| `11_force_shoves_exported_slow_shove/` | ssA_v1 | 10 with 100-300 N force shoves on the trunk; 600 iterations |
| `12_low_action_std_exported_slow_calm/` | lsC_v1 | 10 with the training action std capped at 0.28, entropy 0.0005, fixed learning rate 1e-7; 200 iterations; parent of `final_policy/nets/slow_rolling_below_3_ms.pt` |
| `13_low_action_std_exported_slow_shove/` | lsS_v1 | 11 with the same low-noise settings; 200 iterations; parent of `final_policy/nets/slow_shove_recovery_below_3_ms.pt` |

Why stage 04 has no sideways or hip knobs: it was a control run, to see whether the knobs caused the earlier runs to
roll on their wheels at 2-3 m/s commands instead of stepping. Stage 05 continues from it with the sideways knobs back
and no hip knob; the hips are held at deployment by the export clamp instead. The exported net rolls at 1-2 m/s
commands (1.12 and 1.81 m/s, body height 0.46 m) and sidesteps from a standstill.

## Settings: `params/overrides.yaml`
Each stage's `params/overrides.yaml` stores its `agent.yaml`, `env.yaml` and `deploy.yaml` as differences from a
`slow_net/` params file or an earlier stage's file (same format as `gallop_chain/`), with the sha256 of each result.
```bash
python multi_net_policy_training/slow_net_sideways/restore_params.py           # write every stage's params/*.yaml, check each sha256
python multi_net_policy_training/slow_net_sideways/restore_params.py 12        # one stage
python multi_net_policy_training/slow_net_sideways/restore_params.py --check   # check only, write nothing
python multi_net_policy_training/slow_net_sideways/restore_params.py --clean   # remove the written files
```
The rebuilt files are byte-identical to the ones each run wrote; git ignores them.

## Shared files
`posture_guard.py`, `stage_rolling.sh`, `rolling_hooks.patch` and `shove_hooks.patch` are used by stages 08-13 (below)
and by `wheel_limit_chain/`, whose slow-net retrains run the same tree.

## Code
Each stage ran the code of its `slow_net/` counterpart (`slow_net/rebuild_tree.sh` rebuilds those trees) with
`gallop_chain/sideways_retrain/side_track.py` copied into `iterations/` (for 01-02, into the legs-only iteration folder)
and called once:
- chain stages (03-07): two lines at the start of `hard_conditions.apply`, as in `gallop_chain/sideways_retrain/side_track.patch`;
- legs-only stages (01-02): `import side_track; side_track.apply(cfg, play)` as the last step of the task's env-cfg function in `register.py`.

The knobs (`XTY_*`, table in `gallop_chain/sideways_retrain/README.md`) are in each `STAGE.md`. The `side_track.py`
in the repo is the newest version; the earlier stages ran versions without the knobs they did not set, so their code
paths are the same.

**Stages 08-13** ran the tree of `slow_net/05_*` with two files added to `iterations/` and two hooks:
- `iterations/side_track.py` = `gallop_chain/sideways_retrain/side_track.py` (this version adds the roll-band terms
  `XTY_W_ROLL`, `XTY_W_ROLLTRK`, `XTY_ROLL_VX`, `XTY_ROLL_VY_FREE` and `XTY_W_HIPBAND`; all are off unless set, so the
  earlier stages' code paths are unchanged);
- `iterations/posture_guard.py` = `slow_net_sideways/posture_guard.py` (`XTP_*`: knee floor, pitch dive, body floor,
  hip tuck-in; all off unless set);
- `rolling_hooks.patch`: the two `side_track` lines and two `posture_guard` lines in `hard_conditions.apply`, and
  `CHAIN_EXTRA` / `CHAIN_W_HEADING` in `scripts/chain/chain_stage.sh` (extra knobs placed last, so they override the stage's).

```bash
bash slow_net/rebuild_tree.sh 05_pushes_1p6_exported_slow_calm /tmp/tree     # from multi_net_policy_training/
cp ../gallop_chain/sideways_retrain/side_track.py slow_net_sideways/posture_guard.py /tmp/tree/iterations/
cp slow_net_sideways/stage_rolling.sh /tmp/tree/
(cd /tmp/tree && git apply "$OLDPWD/slow_net_sideways/rolling_hooks.patch")
# parents into /tmp/tree/logs/warm/: 07's model_600.pt as slowcalm_model_600.pt, 08's model_800.pt as roll800.pt
cd /tmp/tree && bash stage_rolling.sh roll 4096 cuda:0 && bash stage_rolling.sh tuck 4096 cuda:0
# stage 10: 09's model_400.pt as logs/warm/tuck400.pt
bash stage_rolling.sh roll4 4096 cuda:0
# stage 11: the force-shove event, then 10's model_600.pt as logs/warm/r4b600.pt
git apply "$OLDPWD/slow_net_sideways/shove_hooks.patch"
bash stage_rolling.sh shoves 4096 cuda:0
# stages 12-13: gallop_chain/stages/18_*/code.patch applied (the XT_LR knob), parents made with its make_warm.py
# (see each STAGE.md) as logs/warm/r4b600_lr7.pt and logs/warm/ssA600_lr7.pt
bash stage_rolling.sh lowstd_calm 4096 cuda:0 && bash stage_rolling.sh lowstd_shove 4096 cuda:0
```

`shove_hooks.patch` adds the `XTH_SHOVE` force-shove event (knobs `XTH_SHOVE`, `XTH_SHOVE_DUR`, `XTH_SHOVE_EVERY`) to
`iterations/hard_conditions.py`; it is off unless `XTH_SHOVE` is set, so stages 08-10 run the same code path with it applied.
