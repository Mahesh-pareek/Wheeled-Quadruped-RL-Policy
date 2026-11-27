# stride-locked: training code of the sideways and spin experts

The `lateral` and `spin` experts of stride-ensemble/version-1 come from two team iterations trained on 26-27 Nov 2026
with the same code tree (local commit `b8e72e3`, file list and hashes in `code/TREE.sha256`):

| expert | iteration | difference |
|---|---|---|
| lateral | `stride-locked-gate_v2_2209_26nov` | evaluator (linear DC) motor model |
| spin | `stride-locked-bench_v2_2211_26nov` | + `STRIDE_BENCH_MOTOR=1` (measured o40 leg curve, mirrored for braking) and `STRIDE_W_TRQ90=-1.0` (penalty above 90 % of it) |

`code/` holds what those runs used: `gate_stage.sh` (the stage driver), `warm/control_experiment.json` (the recipe it
reads), `iterations/stride_control` + `iterations/gate.py` + `iterations/self_clearance.py`, `scripts/stride_control/train.py`
and `export.py`, `scripts/mjlab/train.py` and that tree's `xterra_loco/`.

## Recipe (both)

PR #14's Stride stack retrained **from random weights** in two stages, 4096 envs, 2.5 ms physics x 8 (50 Hz policy):

1. **locked** (`bash gate_stage.sh locked 3000 4096 cuda`): wheels locked for training only (wheel armature 20, wheel
   target 0), speed cap 5 m/s, adaptive command scheduling (`STRIDE_ACS=1`), sideways lanes, and the gate terms:
   `GATE_W_VY=4.0` (sideways tracking), `GATE_W_HEADING=-3.0` (heading drift, 20 s integral), `GATE_W_GAP=-1.0`
   (4 cm self-gap), `GATE_W_HIP=-0.5`, `GATE_W_HIPACC=-5e-6`, `GATE_W_HIPVEL=-0.025` (hip side joint).
2. **free** (`bash gate_stage.sh free 3000 4096 cuda`): wheels free, warm start from the newest locked checkpoint,
   plus `GATE_W_ACC=-1e-6` (leg joint acceleration).

Every stage's exact variables are in `runs/<expert>/<run>/experiment.json` (`campaign_variables`) and
`params/`. Command ranges: forward -1 to 5 m/s, sideways +-0.5 m/s, yaw +-1 rad/s.

## Checkpoint chains (all included under `runs/`)

| expert | chain |
|---|---|
| lateral | `2026-11-26_22-11-57_lk_locked` model_2950 -> resumed `2026-11-27_01-43-49_lk_locked` model_2999 -> warm start `2026-11-27_01-48-22_lk_free` model_750 -> resumed `02-43-04_lk_free` model_1750 -> resumed `03-54-41_lk_free` **model_2950** |
| spin | `2026-11-26_22-13-55_bk_locked` model_2850 -> resumed `2026-11-27_01-44-14_bk_locked` model_2999 -> warm start `2026-11-27_01-55-51_bk_free` model_2200 -> resumed `04-30-22_bk_free` model_2400 -> resumed `04-47-58_bk_free` **model_2850** |

Packaged with `code/scripts/stride_control/export.py <checkpoint> <params> <dest> --tau-i 20 --yaw-rate-blend 1.0`
(the runs' heading filter), then the TorchScript debug members were removed (`scripts/stride_cpg/strip_debug.py`;
identical actions over 1024 stateful steps). Results: `experts/packages/`.
