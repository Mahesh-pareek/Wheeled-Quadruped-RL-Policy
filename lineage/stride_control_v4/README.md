# Selected training ancestry

The selected reserve25 run is2026-11-12_04-03-40, model1200. Its warm-start hash matches warm_start/final_weights.pt. That file is the frozen v3 control actor with its gain8 already folded into the weights; no further gain is added at export. Its source is the model239 control stage retained in ../stride_control_v2/control_training. That stage continues control_warm, then prior_control/control_a, the mixed-command stage and the original it21/it11 checkpoints. Only this control ancestry is included. Original same-run params and source snapshots are retained.
