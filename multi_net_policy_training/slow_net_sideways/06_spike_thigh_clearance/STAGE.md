# 06_spike_thigh_clearance (run name: spike600)

`multi_net_policy_training/slow_net/04_spike_thigh_clearance/` with sideways tracking: self-clearance between the trunk's front spikes and the front thighs.

- **Parent:** 05_fast_cap_and_cheetah_stages/model_1600.pt
- **Code:** the tree of `multi_net_policy_training/slow_net/04_*`, with `gallop_chain/sideways_retrain/side_track.py` copied into its `iterations/` and its two-line hook added at the start of `hard_conditions.apply` (as in `gallop_chain/sideways_retrain/side_track.patch`).
- **Driver stage:** `spike_a`, 601 iterations, picked `model_600`
- **Run folder:** `2026-11-28_15-59-46_spike_spike_a`
- **Checkpoint:** `model_600.pt`, sha256 `3155fc2b6572b90a25ad4cbed4e7a8178a09147602fc0109aeb7bbc8d859f278`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 06` writes them to `params/`
- **Sideways knobs** (environment, read by `side_track.py`):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_VSCALE=1.0:7.0:0.1 XTY_STOCK_STRAIGHT=1
```

- **Exact knobs** (one line per driver stage, as printed; for 01-02 the legs-only trainer's settings):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT_ENTROPY=0.002 XT_STD_MAX=0.9 XT14_W_STANCE=-2 XT16_SPRINT=0.9 XT16_EPISODE_S=20 XT16_W_SPIN=0 XT16_LR=1e-4 XT16_ANCHOR_CKPT=logs/warm/it21b_model_1600.pt XT16_ANCHOR_W=1.0 XT16_ANCHOR_FLOOR=0.2 XT17_FAST_CMD=6.0 XT17_PROG_MARGIN=0.1 XT17_BOUNCE_SCALE=0.5 XT17_SPRINT_FLAT=0.9 XT17_FLAT_PROP=0.5 XT16_ANCHOR_ITERS=300 XT15_ENABLED=0 LEGS_X_CEIL=7.0 XT10_X_MAX=7.0 XT16_W_SPIN=-0.1 XT18_RIM_CAP=3.3 XT18_W_LAUNCH=0.5 XT18_LAUNCH_S=1.5 XT20_ROLL=0.01:0.01 XTC_SPIKE=1 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0
```
