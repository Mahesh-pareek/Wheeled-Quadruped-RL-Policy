# Training logs

`training/trot_gallop_chain/<stage>/` holds, for each stage of `trot_gallop_chain/` from 04 to 14, the run's
TensorBoard event file and its console output (`stdout.log`). The middle-band net of `final.pt`
(`trot_gallop_2p8_to_6p5_ms.pt`, stage 14) comes from these runs. The folder name inside the event
file's original run directory was `<date>_<run name>`; run names are listed in each stage's `params/agent.yaml`.

```
tensorboard --logdir logs/training
```

Each stage's `training_log.csv` (where stored) is in the stage folder itself.
