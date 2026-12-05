# 08_wheel_rolling_up_to_3 (run name: roll_v1)

Stage 07's slow net taught to roll on its wheels up to 3 m/s instead of stepping: forward commands capped at 3 m/s, a
penalty on any wheel leaving the ground and on forward-speed error in the roll band (forward command up to 3 m/s, fading
out by 3.5), sideways commands on 30 % of moving envs (a sideways command frees the wheels to step), and the posture
guard (knees at least 0.15 m above their wheel's bottom, pitch within 10°, body at least 0.34 m up).

- **Parent:** 07_pushes_1p6_exported_slow_calm/model_600.pt (sha256 `1f26f086…`)
- **Code:** the tree of `multi_net_policy_training/slow_net/05_*` with `side_track.py` and `posture_guard.py` added and `rolling_hooks.patch` applied (README, "Code")
- **Driver:** `bash stage_rolling.sh roll 4096 cuda:0` (stage `spike_push`, 801 iterations), picked `model_800`
- **Run folder:** `2026-11-29_14-13-42_roll_v1_spike_push`
- **Checkpoint:** `model_800.pt`, sha256 `71e78c805fd9934bc1eeec615dc26d5bc579f7be1e45bee8ab7281aaa921fcb8`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 08` writes them to `params/`
- **Sideways, rolling and posture knobs** (environment, read by `side_track.py` and `posture_guard.py`):

```
XTY_W=1.5 XTY_ENVS=0.3 XTY_STOCK_STRAIGHT=1 XTP_W_KNEE=-2.0 XTP_W_PITCH=-2.0 XTP_W_HFLOOR=-2.0
```

- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/slowcalm_model_600.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 LEGS_X_CEIL=3.0 XT10_X_MAX=3.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-3.0 XTY_ROLL_VX=3.0 XTY_ROLL_VY_FREE=0.2
```
