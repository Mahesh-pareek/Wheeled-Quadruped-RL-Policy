# Stop-training history

## 01 — What was trained

The corridor control checkpoint was continued for 300 PPO updates. Episodes were
extended to 26 seconds, including zero-command stopping from 22–26 seconds.
Loaded transition lanes used 5 kg and payload-centre offsets up to ±7 cm in x/y,
with the height offset set to 17 cm. The run recorded 186,846 loaded stop steps.
Motor, joint-limit, orientation and control penalties were retained; this was not
a speed-only continuation. The candidate's later action blend and motor forecast
are inference changes, not additional learned confidence networks.

## 02 — Files

| Path | Purpose |
|---|---|
| `stop_training_checkpoint.pt` | Raw selected PPO checkpoint, iteration 299 |
| `iterations/motion_control/` | Historical curriculum, commands, rewards, events and runner code |
| `scripts/motion/` | Historical launch and export scripts |

## 03 — Reconstruction scope

The inference package is fully rebuildable with `../02_source/build.py`.
This training snapshot is provenance, **not a standalone retraining environment**:
it depends on the original parent checkpoint, aligned actor and inherited training
runtime. Do not run the historical launcher in the default checkout or assume it
will recreate the complete policy by itself. The exported candidate actors are
the supported reconstruction inputs.

## Notes

- Parent research stage: `v57_corridor299`; SHA256 `6f47d267444dd3ecf2df81ad63a44009b4308bcc01f399814e41627d3e2df7b6`.
- Selected checkpoint SHA256: `f83979082e70d7fe2160b35ee2142b69864c7c54d7bd74dfa9f8b7fb7a46551c`.
- Run settings: corridor arm, severity motor objective, `STOP_TRAINING=1`, seed 57155, 2,048 environments, 300 updates, 2.5 ms training physics and 20 ms policy interval.
- `export_stop.py` describes the historical pinned-template export. It is not the portable candidate builder.
