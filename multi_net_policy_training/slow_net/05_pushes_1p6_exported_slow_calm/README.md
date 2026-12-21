# 05 pushes ±1.6 m/s (slow net)

Fine-tunes the slow net from stage 04 with stronger training pushes. The checkpoint (600) is not stored in the repo; its
sha256 is in `../README.md`. `params/` is from the resumed run (its `env.yaml` shows the ±1.6 push range). The slow net
in `submission/final.pt` (`final_policy/nets/slow_rolling_below_3_ms.pt`) is not this checkpoint but the sideways re-run of
this stage, `../../slow_net_sideways/07_pushes_1p6_exported_slow_calm/`.

| | |
|---|---|
| Parent | `04_spike_thigh_clearance`, checkpoint 600 |
| Change | one knob, `XT_PUSH_XY=1.6`: the random push velocity range in x and y goes from ±1.1 to ±1.6 m/s (the testing arena's 300 N × 0.15 s shove on the ~33 kg robot is about 1.4 m/s) |
| Everything else | stage 04's recipe unchanged |
| Training | stage `spike_push`, 4096 envs, trained 0-400, then resumed to 800 |
| Pick | checkpoint 600, of 200 / 400 / 600 / 800, each paired with Stride v3 (hard switch between 2.0 and 2.5 m/s) and run on the whole testing arena (L0a-L4mid, seeds 42 and 43) |

**Falls (L0a-L3, seed 42 / 43):** 200: 36 / 44, 400: 29 / 35, 600: 25 / 26, 800: 36 / 33; stage 04: 36 / 39.

## Retrain (exact sequence)
From the rebuilt tree, where this folder's `chain_stage.sh` (the one that ran: `spike_push` with PICK=400) is
`scripts/chain/chain_stage.sh`:
```
CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push <stage 04 model_600.pt> 4096 cuda:0       # 0-400
CHAIN_TAG=spike_push HARD=1 bash scripts/chain/chain_stage.sh spike_push <stage 04 model_600.pt> 4096 cuda:0 801   # resumes 400-800
```
The second call finds the stage's own run at model_400 and resumes it to 800. Its stage output is model_800; the pick
is `model_600.pt` in the same run folder. On resume rsl_rl restores the iteration counter, so the anchor weight
(`iterations/it16_sprint/rl.py`: 1 - it/300, floor 0.2) is computed from 400 on; it sits at its floor from iteration 240
either way. The repo's `scripts/chain/chain_stage.sh` instead trains 601 iterations in one call: same recipe and anchor,
but the random-number streams and environment states do not restart at 400, so the result is close, not identical.

## Export (this stage's own net, not the one in `final.pt`)
```
python iterations/it10_heading/make_submission.py model_600.pt params slow_05 --add_gI 12 --vx 7.0
python iterations/it10_heading/strip_debug.py submissions/final/slow_05/policy.pt slow_05_policy.pt
```
deploy.yaml: vx -0.5..7.0, the rest identical to Stride v3's contract.

## Rebuild the exact training tree
```
bash slow_net/rebuild_tree.sh 05_pushes_1p6_exported_slow_calm /tmp/tree_05   # ends with "all match TREE.sha256"
```
The tree is the repo's code plus this folder's overrides; `TREE.sha256` lists its 151 files. The overrides that matter
for training: `hard_conditions.py`, `it17_fastcap/commands.py`, `self_clearance.py`, `knee_margin.py`, `mjlab_writer.py`
and `chain_stage.sh` as run.
