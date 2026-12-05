# 09_hip_tuck_exported_slow_calm (run name: tuckB_v1)

Stage 08 with the hip tuck-in penalty added: both earlier slow nets held their hips 14-16° inward at 3 m/s. The penalty is
sum over the four hips of clamp((inward angle - 5°) / 5°, 0, 3)², weight -1.5, only in envs without a sideways command
(sidestepping needs the hips). At 3 m/s the hips go from 14.9° to 6.0° inward (2 m/s: 12.6° to 3.8°); cmd 3 gives
2.52 m/s, still rolling, pitch within 1.6°, knees at least 0.22 m up. Exported as the calm slow net of that time (`slow_calm.pt`; stage 10 later replaced it).

- **Parent:** 08_wheel_rolling_up_to_3/model_800.pt
- **Code:** as stage 08 (the `hip_tuck` term is in `posture_guard.py`; stage 08 ran a copy without it, and with `XTP_W_TUCK` unset the code path is the same)
- **Driver:** `bash stage_rolling.sh tuck 4096 cuda:0` (stage `spike_push`, 401 iterations), picked `model_400`
- **Run folder:** `2026-11-29_15-17-22_tuckB_v1_spike_push`
- **Checkpoint:** `model_400.pt`, sha256 `469940ac48adf5eee32230668e5ba4293ec2df83dd5dc5e62f6982ff90eb208c`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 09` writes them to `params/`
- **Export:** from the repo root, `python iterations/it10_heading/make_submission.py model_400.pt params rolling_slow --add_gI 12 --vx 7.0` (writes `submissions/final/rolling_slow/`), then `python final_policy/hip_clamp.py submissions/final/rolling_slow <out dir> 25`; the result equals that net (checked: max action difference 0). Stage 07's export used `--sym 0` without a gain; this one adds the heading gain 12, as the shove net's export does.
- **Sideways, rolling and posture knobs** (environment):

```
XTY_W=1.5 XTY_ENVS=0.3 XTY_STOCK_STRAIGHT=1 XTP_W_KNEE=-2.0 XTP_W_PITCH=-2.0 XTP_W_HFLOOR=-2.0 XTP_W_TUCK=-1.5 XTP_TUCK_DEG=5
```

- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/roll800.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 LEGS_X_CEIL=3.0 XT10_X_MAX=3.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-3.0 XTY_ROLL_VX=3.0 XTY_ROLL_VY_FREE=0.2
```
