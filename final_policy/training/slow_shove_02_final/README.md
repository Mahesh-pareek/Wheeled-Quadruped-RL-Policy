# hh400: the shove net

The shove net of speed bands v3-v4 (`final_policy/nets/slow_shove.pt` until v5, which replaced it with
`multi_net_policy_training/slow_net_sideways/11_force_shoves_exported_slow_shove/`). It is the new-XML spikepush600 net (`../slow_shove_01_retrained_current_robot/model_600.pt`) trained for 400 more iterations with **one** change: the `heading_hold` reward weight goes from -2.5 to -4.0.

**Why.** The new-XML net survives shoves better than the original spikepush600, but after a hard shove at low speed it keeps yawing and then rolls over. A stronger heading-hold term targets that roll-over directly.

**Recipe.** `chain_stage.sh` stage `spike_push`, exactly as the new-XML spikepush600 was trained (hard terrain on, `CLEAR_KNOBS=XTC_W=-1.0`, 4,096 environments, random pushes up to ±1.6 m/s, current `dhav1w.xml`), warm-started from and anchored to the parent `model_600.pt`. `heading_w.patch` makes two numbers in that script settable, with the old values as defaults: the heading weight (`CHAIN_W_HEADING`) and the stage length (`CHAIN_PICK`).

```bash
# in a spikepush600 training tree (multi_net_policy_training/README.md, "Rebuilding a slow-net training tree")
patch -p1 < final_policy/training/slow_shove_02_final/heading_w.patch      # path relative to this repo
cp final_policy/training/slow_shove_01_retrained_current_robot/model_600.pt logs/warm/spikepush600_model_600.pt
HARD=1 CHAIN_TAG=headhold_v1 CLEAR_KNOBS=XTC_W=-1.0 CHAIN_W_HEADING=-4.0 CHAIN_PICK=400 \
  bash scripts/chain/chain_stage.sh spike_push logs/warm/spikepush600_model_600.pt 4096 cuda:0
```
401 iterations, about 17 minutes on one GPU. The checkpoints were saved every 100 iterations; `model_400.pt` was picked. `params/` holds that run's `env.yaml`, `agent.yaml` and `deploy.yaml`. Against the parent's `env.yaml` the only difference is the `heading_hold` weight.

**Export** (the same command as the parent's; rebuild difference 0.0 on 1,024 random inputs):
```bash
python initial_iterations/it10_heading/make_submission.py final_policy/training/slow_shove_02_final/model_400.pt final_policy/training/slow_shove_02_final/params hh400 --add_gI 12 --vx 7.0
python initial_iterations/it10_heading/strip_debug.py submissions/final/hh400/policy.pt final_policy/nets/slow_shove.pt
```

**How it was picked.** Checks on the slow pair, 8 trials at each of two seeds, against the same pair with the new-XML net as the shove net:
- 400 N shove while crossing a seam with 10 kg: 0 / 0 falls (was 4 / 4);
- 350 N cross shove at low speed with 10 kg: 0 / 0 falls (was 4 / 4);
- 300 N shove during the hand-over to the fast net: 0 falls (unchanged);
- calm running on wet marble: per-trial progress identical, so the shove detector does not latch on low grip.

The 300-iteration checkpoint still fell on the seam shove, so it was not used.

**Not a standalone policy.** On its own hh400 falls on wet marble (8 of 8 trials). It drives only while the gyro reports a shove; the original spikepush600 drives the rest of the time.

Checksums (sha256):
```
dc13263a26487b416ba4878354640d899f8ddb6c605dca41554d042bceded357  model_400.pt
ec12c0023cc26b089de6c3a81d6ae676cad1190d37f4e0d91227e34d3685a767  ../../nets/slow_shove.pt (as shipped in v3-v4)
```
