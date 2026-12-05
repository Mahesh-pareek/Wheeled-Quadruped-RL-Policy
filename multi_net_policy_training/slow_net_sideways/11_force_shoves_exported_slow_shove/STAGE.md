# 11_force_shoves_exported_slow_shove (run name: ssA_v1)

Stage 10 trained further with force shoves on the trunk, like the arena's: every 2-4 s a horizontal force of 100-300 N
(random heading, two thirds of them sideways ±30°) held for 0.1-0.2 s. With the slow band raised to 3 m/s, the arena
showed 160-230 more self-collisions (thigh contacts) under 250-300 N shoves while cruising at 1.5-3 m/s, because the
earlier shove net (`final_policy/training/slow_shove_02_final/`) steps instead of rolling there. Exported as the shove net of that time, `slow_shove.pt` (stage 13 trains it on with low action noise), which the tree runs while the gyro reports a
shove and in the hole escape (Unstick). In the arena, using it as the shove net brought the unsafe count back down
(simulator motors 718 -> 513-532 across the three tree settings tried, hardware-strength motors 695 -> 478-506).

- **Parent:** 10_rolling_up_to_4_exported_slow_calm/model_600.pt (as `logs/warm/r4b600.pt`)
- **Code:** as stage 10 plus `shove_hooks.patch` (the `XTH_SHOVE` force-shove event in `iterations/hard_conditions.py`;
  off unless set). Apply it after `rolling_hooks.patch` on the tree rebuilt as in the README.
- **Driver:** `bash stage_rolling.sh shoves 4096 cuda:0` (stage `spike_push`, 601 iterations), picked `model_600`
- **Run folder:** `2026-11-30_15-08-50_ssA_v1_spike_push`
- **Checkpoint:** `model_600.pt`, sha256 `5efc994184a22a2941bf18f31996910787782292cdee94c1f8dd4390374ddfd7`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 11` writes them to `params/`
- **Export:** as stage 10 with `model_600.pt params` of this folder, written to `slow_shove.pt`; the result equals that
  net (checked: max action difference 0).
- **Exact knobs** (as printed by the driver stage, last value wins):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/r4b600.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XT_PUSH_XY=1.6 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 LEGS_X_CEIL=4.0 XT10_X_MAX=4.0 XTY_W_ROLL=-2.0 XTY_W_ROLLTRK=-5.0 XTY_ROLL_VX=4.0 XTY_ROLL_VY_FREE=0.2 XTH_SHOVE=100:300
```
