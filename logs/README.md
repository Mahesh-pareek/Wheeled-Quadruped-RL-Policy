# Training logs

`training/trot_gallop_chain/<stage>/` holds, for each stage of `trot_gallop_chain/` that ran on the pod (04-11), the run's
TensorBoard event file and its console output (`stdout.log`). The trot (`trot_2p8_to_6_ms.pt`, stage 09a) and the
6-6.5 m/s gallop (`gallop_6_to_6p5_ms.pt`, stage 11) of `final.pt` come from these runs. The folder name inside the event
file's original run directory was `<date>_<run name>`; run names are listed in each stage's `params/agent.yaml`.

```
tensorboard --logdir logs/training
```

Each stage's `training_log.csv` (where stored) is in the stage folder itself.
