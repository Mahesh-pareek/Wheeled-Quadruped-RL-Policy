# 04_sprint_tilt_calf_limits_stock_rewards (run name: it16_c)

The chain's it16_c stage (sprint, tilt penalty, calf limits), run with the stock rewards: no sideways or hip knobs. Every run that kept a hip penalty from here on learned to roll on its wheels at 2-3 m/s commands instead of stepping; this one did not.

- **Parent:** 03_wheels_freed_heading_hard_conditions/model_600.pt
- **Code:** the chain tree of `multi_net_policy_training/slow_net/03_*`, unchanged (side_track.py present but off: no XTY_* knob set).
- **Driver stage:** `it16_c`, 1501 iterations, picked `model_1500`
- **Run folder:** `2026-11-28_11-43-53_v6w5chain_r3_it16_c`
- **Checkpoint:** `model_1500.pt`, sha256 `de0d75d3cb0a9ef547ce36061363a64b513dd92ab6eee326e4f1db1d5fd6bc9e`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 04` writes them to `params/`
- **Sideways knobs** (environment, read by `side_track.py`):

```
(none)
```

- **Exact knobs** (one line per driver stage, as printed; for 01-02 the legs-only trainer's settings):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT10_X_MAX=6.5 XT16_SPRINT=0.3 XT16_SPRINT_BAND=1.0 XT16_EPISODE_S=20 XT16_W_SPIN=-0.1 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/chain/v6w5chain_r3/it11_b.pt XT16_ANCHOR_W=1.0 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0
```
