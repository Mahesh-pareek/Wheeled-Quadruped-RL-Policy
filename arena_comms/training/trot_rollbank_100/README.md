# trot_rollbank_100: raw checkpoint of the trot net in `policies/trot_rollbank_100_cmdramp_cap7`

`model_100.pt` (actor, critic, optimizer, frozen Stride teacher; sha256 starts `bcdaf3cd420cc22d`) and its `params/`.
Parent: `trot_track_100` (`../trot_stepping/code/warm/RT_model_100.pt`), 100 iterations, 2048 envs.
Recipe = `../trot_payload_299/scripts/run.sh`'s, except `STRIDE_NOMINAL_FRACTION=0.65` (not 0.4), plus
`STRIDE_ROLL_BANK=warm/bank_handover_v1.pt STRIDE_ROLL_BANK_FRAC=0.3 STRIDE_ROLL_HICMD=4.5:7.0` (bank in `../trot_payload_299/overlay/warm/`).
To fine-tune from it with that script: copy `model_100.pt` over `warm/trot_payload_299.pt` in the work tree and pass
`EXTRA="STRIDE_NOMINAL_FRACTION=0.65 STRIDE_ROLL_BANK=warm/bank_handover_v1.pt STRIDE_ROLL_BANK_FRAC=0.3 STRIDE_ROLL_HICMD=4.5:7.0"`.
Wrap and score it with `../trot_payload_299/scorecard/` (`wrap.sh`, `card.sh`). Note: continuing this run to 200 brought the
12 kg sudden-start lock back (2.34 m/s); check every 100.
