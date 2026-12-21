# 04 spike–thigh clearance (slow net)

Fine-tunes the slow net from stage 03 so the front body spike stops hitting the front thighs.
Its checkpoint (600) is the parent of stage 05. The checkpoint is not stored in the repo; its sha256 is in `../README.md`.

| | |
|---|---|
| Parent | `03_wheels_heading_sprint_chain`, checkpoint 1600 |
| Change | one knob, `XTC_SPIKE=1` (`iterations/self_clearance.py`): the 8 front-spike × front-thigh pairs join the 1.5 cm self-clearance penalty (296 → 304 pairs) |
| Everything else | stage 03's recipe unchanged (task it20_cheetah, 7.0 m/s ceiling, hard knobs, anchor to the parent 1.0 → 0.2 over 300 iterations, learning rate 1e-4); `params/` holds this run's settings |
| Training | 600 iterations, 4096 envs |
| Pick | checkpoint 600, of 200 / 400 / 600, compared on testing-arena levels L0a, L0b and L1 (seed 43) |

**Result vs stage 03:** spike–thigh self-contacts 16 → 4 (seed 42) and 12 → 0 (seed 43); unsafe runs 72 → 45 and 73 → 47; falls unchanged.
**Check:** the training clearance is never more than 3.4 mm above the exact box distance over a hip × thigh sweep; all 32 touching poses are penalised.

## Retrain
From the rebuilt tree, where this folder's `chain_stage.sh` is `scripts/chain/chain_stage.sh`:
```
CHAIN_TAG=spike HARD=1 bash scripts/chain/chain_stage.sh spike_a <stage 03 model_1600.pt> 4096 cuda:0
```

## Rebuild the exact training tree
```
bash slow_net/rebuild_tree.sh 04_spike_thigh_clearance /tmp/tree_04   # ends with "all match TREE.sha256"
```
The tree is the repo's code plus this folder's overrides; `TREE.sha256` lists its 150 files. The overrides that matter
for training: `hard_conditions.py`, `it17_fastcap/commands.py`, `self_clearance.py`, `knee_margin.py`, `mjlab_writer.py`
and `chain_stage.sh`.
