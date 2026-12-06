# Training logs

TensorBoard event files and console output of the training runs behind the networks in `submission/final.pt`:
the last stage of each lineage and the wheel-speed-limit rounds after it.

```
tensorboard --logdir logs/training
```

The test report of the final build (full v8 Protocol 2 evaluation) is described in
[`test_reports/README.md`](test_reports/README.md).

| folder in `training/` | network in `final_policy/nets/` | run |
|---|---|---|
| `trot_gallop_chain/04_…` to `14_…` | `trot_gallop_2p8_to_6p5_ms.pt` | stages 04-14 of `trot_gallop_chain/` |
| `gallop_chain/18_low_action_std_exported_gallop/` | `gallop_3_to_6p5_ms.pt` (before the wheel-limit rounds) | gallop chain stage 18, `model_200` |
| `gallop_robust/` | `stride_robust_6_to_6p25_ms.pt` (before the wheel-limit rounds) | `multi_net_policy_training/gallop_robust/`, `model_599` |
| `gallop_sprint/02_sprint_longer_calf_free_exported_stride_sprint/` | `stride_sprint_above_6p25_ms.pt` (before the wheel-limit rounds) | `multi_net_policy_training/gallop_sprint/` stage 02, `model_1999` |
| `wheel_limit_chain/<network>/<round>/` | the gallop, robust, sprint and both slow nets | `wheel_limit_chain/stages/<network>/<round>/` |

Each folder holds the run's event file (`events.out.tfevents.*`) and its console output (`stdout.log`). The run's settings
(`agent.yaml`, `deploy.yaml`, `env.yaml`) are in its stage folder's own `params/`.
Each run's last checkpoint was checked against the stored one (sha256 in the stage's `STAGE.md` or `history.yaml`);
the checkpoints themselves are not repeated here. Where a run's `training_log.csv` is stored, it is in the stage folder.

- Wheel-limit round 3 of the gallop ran twice: `run1_stopped_at_173/` was stopped at iteration 173, and
  `run2_resumed_from_model_100/` resumed from its `model_100` and gave `model_800`.
- Some console files were shared by runs that trained at the same time. Each `stdout.log` holds only its own run's lines
  (every iteration block names its run).
- Machine names and paths in the console output are replaced by `node`, `<repo>` and `<path>`.

Not stored, because those runs' logs are not available:

- slow-net sideways stages 12 and 13 (the parents of both slow nets);
- wheel-limit round 5.1 (`4_round5p1_handover`), whose `training_log.csv` files are in `wheel_limit_chain/stages/*/4_round5p1_handover/`;
- the tilt estimator, whose logs are `multi_net_policy_training/tilt_estimator/checkpoints/round*_e*.log`;
- trot-gallop stages 01-03;
- Stride v3's recovery and grip networks, which ship as released.
