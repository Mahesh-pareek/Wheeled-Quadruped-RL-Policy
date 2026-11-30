# 17_tracking_knee_floor_exported_gallop (run name: ST_a)

Stage 16 was fast again under the realistic sensors but overshot (cmd 4 gave 5.3 m/s), drifted 1-9 m over 100 m and
brought its knees to 0.08 m above the ground. This stage tracks the command from both sides up to 9 m/s
(`XT17_FAST_CMD=9.0`, so there is no "as fast as possible" regime; the tree hands commands from 6.5 m/s to the outer
policy), with stronger forward tracking (`XTW_track_lin_vel_x=3.0`, `XTW_track_lin_vel_x_lin=1.0`), a penalty on the
accumulated heading (`GATE_W_HEADDRIFT=-3.0`: the squared leaky integral of the yaw-rate error) and a knee floor
(`XTP_W_KNEE=-2.0`, `XTP_KNEE_MIN=0.13` m). It started from stage 16's knob line without stage 15's speed terms
(`XTW_directional_progress` and `LEGS_X_CEIL=7.5` are not set; see the knob line). Exported as `policy/nets/gallop.pt`.

- **Parent:** 16_mahony_tilt/model_600.pt
- **Code:** chain commit `ea3f864` = stage 16's code + `code.patch` (`iterations/gate.py` for `GATE_W_HEADDRIFT`, `iterations/posture_guard.py` for the knee floor, both off unless set, and their hooks in `hard_conditions.apply`). Apply the patches of stages 15 and 16 first.
- **Driver stage:** `it17_a`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-30_16-24-47_ST_a_it17_a`
- **Checkpoint:** `model_600.pt`, stored once as `submission/final_weights.pt` (`bash scripts/restore_copies.sh gallop_chain/` puts it back here), sha256 `1070071e46c63f32ad1e22ffa9ffe1f9bf6f30057c349ac72193b83221713d17`
- **Params:** `params/` (`deploy.yaml` equals stage 16's and `agent.yaml` equals `submission/agent.yaml`; each is stored once, `bash scripts/restore_copies.sh gallop_chain/` puts them back)
- **Export** (`policy/nets/gallop.pt`), from the repo root with this stage's checkpoint and stage 13's params restored (`bash scripts/restore_copies.sh gallop_chain/stages/`):

```bash
python iterations/it10_heading/make_submission.py gallop_chain/stages/17_tracking_knee_floor_exported_gallop/model_600.pt \
  gallop_chain/stages/13_pushes_1p6_exported_gallop/params gallop --sym 0 --vx 8.5          # writes submissions/final/gallop/
python policy/hip_clamp.py submissions/final/gallop <hc dir> 25               # hip side-joint targets held to +-25 deg
python policy/euler_gallop.py <hc dir> <eu dir> 1.0 1.5                      # heading feature on the Euler yaw rate, as trained
python iterations/it10_heading/strip_debug.py <eu dir>/policy.pt policy/nets/gallop.pt
```
  The result equals `policy/nets/gallop.pt` (checked: max action difference 0 over 1,200 stateful steps).
- **Exact knobs:**

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/SM_a_600.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_ANCHOR_ITERS=1500 XT15_ENABLED=0 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0 XTG_GALLOP=1 XTG_YAW=1 XT_MIRROR_COEF=0.001 XTG_TILT=1 XTM=1 XTM_CALF=1 XTM_W_TRQ=-2.0 XTM_W_CALFV=-2.0 XTM_W_SAT=-0.3 XTS=1 XTS_W_BAND=0 XTG_LAT=1 XT_W_HEADING=-4.0 XT10_X_MAX=8.5 XT_SPEED_X_START=8.5 XTM_W_CALFV=0 XTM_W_SAT=0 XT16_ANCHOR_W=0 XT_DT=0.0025 XT_PUSH_XY=1.6 XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1 XT10_YAW_RATE=1.0 XTI_MAHONY_KP=0.5 XTI_GBIAS=0.01 XT17_FAST_CMD=9.0 XTW_track_lin_vel_x=3.0 GATE_W_HEADDRIFT=-3.0 XTP_W_KNEE=-2.0 XTP_KNEE_MIN=0.13 XTW_track_lin_vel_x_lin=1.0
```
