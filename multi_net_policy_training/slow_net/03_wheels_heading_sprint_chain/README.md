# 03 wheels, heading and sprint chain (slow net)

The chain that frees the wheels and adds heading, hard conditions and sprint stages, started from the legs-only net of
stage 02. Its end, checkpoint 1600 of the last stage (it21_b), is the parent of stage 04. The checkpoint is not stored
in the repo; its sha256 is in `../README.md`. `params/` is that run's.

## Lineage
02 model_2999 → it10_sfw (model_500) → it11_b (600) → it16_c (1500) → it17_a (2400) → it18_f (300) → it21_b (1600).
All of these trained on the current `dhav1w.xml` (lighter wheels). it11_b to it21_b ran on exactly the rebuilt tree.
it10_sfw ran earlier the same day, before two edits (`iterations/hard_conditions.py` and the hard-condition hook in
`iterations/it10_heading/register.py`); both are inactive for it10_sfw, which gets no hard knobs.

## Retrain
From the rebuilt tree (`../README.md`, "Code and rebuild"), one stage at a time, each from the previous stage's
checkpoint. In the tree, this folder's `chain_stage.sh` is `scripts/chain/chain_stage.sh`:
```
CHAIN_TAG=v6w5chain_r3 HARD=1 bash scripts/chain/chain_stage.sh it10_sfw <stage 02 model_2999.pt> 4096 cuda:0
CHAIN_TAG=v6w5chain_r3 HARD=1 bash scripts/chain/chain_stage.sh it11_b logs/chain/v6w5chain_r3/it10_sfw.pt 4096 cuda:0
# then it16_c, it17_a, it18_f, it21_b the same way
```

## Rebuild the exact training tree
```
bash slow_net/rebuild_tree.sh 03_wheels_heading_sprint_chain /tmp/tree_03   # ends with "all match TREE.sha256"
```
`code_overrides/iterations/it10_heading/README.md` explains the warm-start params kept there.
