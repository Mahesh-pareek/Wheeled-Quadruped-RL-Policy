# 10_rolling_up_to_4_exported_slow_calm (run name: r4b_v1)

Stage 09 with the forward cap and the rolling band raised from 3 to 4 m/s and the rolling-tracking weight from -3 to -5,
so that the rolling net, not the gallop, drives a 3 m/s command. Run on its own, cmd 3 gives 2.88 m/s and cmd 4 gives
3.18 m/s, rolling with the legs still and the hips leaning about 10° (stage 09: 2.52 m/s at cmd 3). Earlier checkpoints
of the run were no better: model_200 reached 3.04 m/s at cmd 3 but stepped. Exported as the calm slow net of that time, `slow_calm.pt` (stage 12 trains it on with low action noise).

- **Parent:** 09_hip_tuck_exported_slow_calm/model_400.pt (as `logs/warm/tuck400.pt`)
- **Code:** as stage 09 (`rolling_hooks.patch`, `side_track.py`, `posture_guard.py`)
- **Driver:** `bash stage_rolling.sh roll4 4096 cuda:0` (stage `spike_push`, 601 iterations), picked `model_600`
- **Run folder:** `2026-11-30_06-42-57_r4b_v1_spike_push`
- **Checkpoint:** `model_600.pt`, sha256 `856e97f2a9b8082f0224611b6bc1614039bedd7e6221e183329744bb568f0930`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 10` writes them to `params/`
- **Export:** from the repo root, `python iterations/it10_heading/make_submission.py model_600.pt params rolling_slow --add_gI 12 --vx 7.0`,
  then `python final_policy/hip_clamp.py submissions/final/rolling_slow <out dir> 25` and
  `python iterations/it10_heading/strip_debug.py <out dir>/policy.pt slow_calm.pt`; the result equals
  that net (checked: max action difference 0).
- **Sideways, rolling and posture knobs** (environment):

```
XTY_W=1.5 XTY_ENVS=0.3 XTY_STOCK_STRAIGHT=1 XTP_W_KNEE=-2.0 XTP_W_PITCH=-2.0 XTP_W_HFLOOR=-2.0 XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5
LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2
```

- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/tuck400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2
```
