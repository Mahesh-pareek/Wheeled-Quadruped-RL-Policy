# 14_pushes_2p0_exported_gallop (run name: push16to20)

Pushes raised again to 2.0 m/s (`XT_PUSH_XY=2.0`), nothing else changed. This was the gallop of speed bands v2; this branch's gallop is the sideways retrain's stage 13.

- **Parent:** 13_pushes_1p6/model_2400.pt
- **Code:** chain commit `39e3df1` = this branch's code + `code.patch` (apply with `git apply gallop_chain/stages/14_pushes_2p0_exported_gallop/code.patch` from the repo root, reverse it afterwards). The patch only adds knobs that are off unless set (`XTI_*` IMU knobs, `XTH_VSAG` battery sag, `XTC_W_ST` spike-thigh clearance), but it also carries a bug: the new `motor_supply` function was inserted between `payload_heavy_corner` and its `@requires_model_fields(...)` declaration. Without that declaration mjlab keeps one payload mass and centre of mass for all simulated robots, so during this stage every env shared the same payload draw (redrawn at resets) instead of each env getting its own. The rest of the task matches stages 10-12 apart from the push strength. Stage 13 (commit `281ae5d`) predates the bug. The fix moves the declaration back; it is not in this patch, because the patch reproduces the code this stage actually ran.
- **Driver stage:** `it17_a`, 1201 iterations, picked `model_1200`
- **Run folder:** `2026-11-19_22-00-11_skp16p20_it17_a`
- **Checkpoint:** speed bands v2's `submission/final_weights.pt` (not stored here), sha256 `88b8a65a3ed8440774599a70d00b1379b5489c299a862b47e31859349c1284ab`
- **Params:** `params/` (the run's own agent/env/deploy yaml)
- **Exact knobs** (as printed by `scripts/chain/chain_stage.sh`, last value wins; `XT16_ANCHOR_W=0` makes the anchor checkpoint unused):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/skp16_2400.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=2.0
```
