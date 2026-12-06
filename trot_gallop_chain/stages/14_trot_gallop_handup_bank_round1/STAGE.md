# 14: trot-gallop hand-up bank, round 1

**The middle-band network of version 10** (`final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt`, both middle slots of the
tree; the checkpoint is stored as `submission/final_weights.pt`). Fine-tune of stage 13 `model_100`, stage 13's knobs plus:
30 % of resets start from recorded hand-up states (`bank/bank_handup_round1.pt`, `STRIDE_ROLL_BANK`,
`STRIDE_ROLL_BANK_FRAC` 0.3), with forward commands 6.3-7.0 m/s on those starts (`STRIDE_ROLL_HICMD`). 100 iterations.

- Bank: 2,664 states at 5.8-6.9 m/s with forward command >= 6.3, recorded from the tree with stage 13 `model_100` in both
  middle slots on the hand-up suite (`bank/handup_suite.json`, 66 cases: ramps, holds and steps through 5.5-7 m/s, 0-12 kg);
  `changed_code/scripts/stride_control/make_roll_bank.py` (`--vmin 5.8 --vmax 6.9 --cmdmin 6.3`), log in `bank/bank.log`.
- Checkpoint: `model_99` (stored as `../../../submission/final_weights.pt`; warm start sha256 in `experiment.json` = stage 13 `model_100`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code as stage 12, plus `changed_code/iterations/stride_control/regularizer.py`
  (reads the MLP of an actor without a reflection wrapper) and the bank script above (robot model path from `BANK_XML`, default the
  repository's `dhav1w.xml`). To rerun, set up `code/warm/` as for stage 13 and put `bank/bank_handup_round1.pt` there.
- Hand-up suite, tree with this net in both middle slots vs stage 13 `model_100`: falls 9 / 66 (was 12), lateral drift at
  the sprint hand-up 0.14 / 0.57 m mean / p90 (was 0.17 / 0.62). This net alone holds 6.41 m/s at command 6.5, 6.60 at 7,
  6.76 at 8 (peak 7.40), but only 4.44 at command 6.0. Logged action std about 0.48 (above the organisers' 0.3).
