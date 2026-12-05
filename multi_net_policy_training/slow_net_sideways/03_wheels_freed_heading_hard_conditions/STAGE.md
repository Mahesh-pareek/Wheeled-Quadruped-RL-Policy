# 03_wheels_freed_heading_hard_conditions (run name: it10_sfw + it11_b)

The first two chain stages of `multi_net_policy_training/slow_net/03_wheels_heading_sprint_chain/`: it10_sfw frees the wheels and adds heading features (501 iterations, model_500, then the chain's usual seed step), it11_b adds hard conditions (601 iterations). Sideways tracking plus the hip tuck-in penalty (`XTY_W_HIP=-1.0`) on both.

- **Parent:** 02_legs_only_no_veering/model_2999.pt
- **Code:** the chain tree of `multi_net_policy_training/slow_net/03_*` (`rebuild_tree.sh`), with `gallop_chain/sideways_retrain/side_track.py` copied into its `iterations/` and its two-line hook added at the start of `hard_conditions.apply` (as in `gallop_chain/sideways_retrain/side_track.patch`).
- **Driver stage:** `it10_sfw` 501 iterations (model_500), then `it11_b` 601 iterations, picked `model_600`
- **Run folder:** `2026-11-27_20-56-07_v6w5chain_r3_it11_b`
- **Checkpoint:** `model_600.pt`, sha256 `35d1761b0ad23264943bd6103cfef7078a22d363153653987cfb6c43be5ad8cc`
- **Params:** `params/overrides.yaml`: the run's agent / env / deploy yaml, stored as differences; `python multi_net_policy_training/slow_net_sideways/restore_params.py 03` writes them to `params/`
- **Sideways knobs** (environment, read by `side_track.py`):

```
XTY_W=1.5 XTY_ENVS=0.2 XTY_W_HIP=-1.0
```

- **Exact knobs** (one line per driver stage, as printed; for 01-02 the legs-only trainer's settings):

```
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10
XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01 XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 XTH_MOTOR_MIN=0.85 XTH_LOWGRIP=0.25 XTH_W_SIDECOLL=-5 XTH_W_SIDECLEAR=-1 XTH_HEAVY=0.2 XTC_W=-1.0
```
