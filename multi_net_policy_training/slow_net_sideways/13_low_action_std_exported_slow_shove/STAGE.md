# 13_low_action_std_exported_slow_shove (run name: lsS_v1)

Stage 11's net trained on with its action noise held below 0.3, as gallop stage 18 did for the gallop
(`gallop_chain/stages/18_low_action_std_exported_gallop/STAGE.md` explains the number): same rewards and conditions,
std capped at 0.28, entropy bonus 0.0005 (was 0.002), fixed learning rate 1e-7. The training log reads 0.28 at every
iteration (`training_log.csv`); the largest change of any weight in the exported net is 0.00015. Exported as the shove net `slow_shove.pt` of the builds before the wheel-speed cap; `wheel_limit_chain/` retrains this checkpoint into `final_policy/nets/slow_shove_recovery_below_3_ms.pt`.

- **Parent:** 11_force_shoves_exported_slow_shove/model_600.pt, through `python gallop_chain/stages/18_low_action_std_exported_gallop/make_warm.py <it> logs/warm/ssA600_lr7.pt 0.28 1e-7`
- **Code:** as stage 11 plus `gallop_chain/stages/18_low_action_std_exported_gallop/code.patch` (the `XT_LR` knob)
- **Driver:** `bash stage_rolling.sh lowstd_shove 4096 cuda:0` (stage `spike_push`, 201 iterations), picked `model_200`
- **Run folder:** `2026-12-02_03-45-42_lsS_v1_spike_push`
- **Checkpoint:** `model_200.pt`, sha256 `4741fe40bc69643dd04114c98c7607b23047b9cfb7bba0f40acde32c96753466`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 13` writes them to `params/`
- **Export:** as stage 10 with `model_200.pt params` of this folder, written to `slow_shove.pt`; the same commands on the parent
  checkpoint give stage 11's export exactly (max action difference 0).
- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/ssA600_lr7.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2 XTH_SHOVE=100:300 XT_STD_MAX=0.28 XT_ENTROPY=0.0005 XT_LR=1e-7 XT16_LR=1e-7
```
