# it1 — leg unlock (reward + curriculum)

Hypothesis: baseline_v2's 3.2 m/s ceiling is caused by the objective, not the network. Same 360→[512,256,128]→16 ELU MLP and deploy contract as baseline_v2, warm-started from it.

- `rewards.py`: `gated` fades a penalty by commanded forward speed (full below 2.8 m/s, its `floor` fraction above 3.8 m/s). `stride_air_time` rewards wheel flight phases of 0.1–0.3 s above 3 m/s. `capped_progress` restores baseline_v2's 1.1×command progress cap.
- `curriculum.py`: `speed_frontier` raises the forward cap by 0.1 m/s whenever the at-cap band's pooled relative error is under 20% and the fall rate under 15%, and lowers it above 35% / 30%. The cap starts at 3.0 and tops out at 6.0. Probe commands reach cap+1.0.
- `env_cfg.py`: baseline_v2's terrain-relative posture terms. The 2 m drop column is removed and slopes are capped at 20°. Episodes are 20 s with 10 s command segments. Gate floors are listed in `GATED_FLOORS`.

Task `xTerra-Mjlab-Velocity-LegUnlock-Dhav1w-Phase1`; runs `it1_s42` and `it1_s7` (seed control).
