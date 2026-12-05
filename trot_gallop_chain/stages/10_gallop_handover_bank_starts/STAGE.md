# 10: gallop hand-over bank starts

Fine-tune of stage 09b `model_299`, stage 09b's knobs plus: 30 % of resets start from recorded states of the initial trot
at 5.4-6.4 m/s (`bank/bank_trot_handover.pt`, 1,759 states; `STRIDE_ROLL_BANK`, `STRIDE_ROLL_BANK_FRAC` 0.3), with
forward commands 6.2-7.0 m/s on those starts (`STRIDE_ROLL_HICMD`).

- Checkpoint: `model_200` (warm start of stage 11; warm start sha256 in `experiment.json` = stage 09b `model_299`).
- Knobs: `knobs.txt`, `experiment.json`; parameters in `params/`; code `../../code/` (this stage ran it unchanged). To rerun,
  copy the bank to `../../code/warm/bank_trot_handover.pt` and `final_policy/nets/stride_sprint_above_6p25_ms.pt` (the teacher) to the path in `knobs.txt`.
