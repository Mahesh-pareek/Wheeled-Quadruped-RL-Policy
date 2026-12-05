# Trot and gallop chain: the two networks version 10 adds to the speed-bands tree

Version 10 puts two new networks into the speed-bands tree's middle band (see `../submission/MODEL_CARD.md`):

- `policy/nets/trot_2p8_to_6_ms.pt`: the trot, `stages/09t_trot_roll_lock_step_reward/checkpoints/model_50.pt`;
- `policy/nets/gallop_6_to_6p5_ms.pt`: the gallop, `stages/11_gallop_hip_band/checkpoints/model_100.pt`
  (also `submission/final_weights.pt`).

Both come from one lineage that starts from a net trained from random initialisation with the wheels locked. This folder
holds every stage of it: checkpoints, training code and parameters. For stages 03-11 the recorded warm-start sha256 in
each `experiment.json` equals the previous stage's checkpoint file.

## Lineage

```
01 locked legs (scratch) -> 02 free wheels -> 03 wide net -> 04 payload + shoves -> 05 speed -> 06 tracking 3-5
  -> 07 payload more often -> 08 surfaces (model_299, "the initial trot")
       |-> 09t step reward (model_50) ............................... trot_2p8_to_6_ms.pt
       '-> 09 gait schedule + sprint teacher (model_299)
             -> 10 hand-over bank starts (model_200) -> 11 hip band (model_100) ... gallop_6_to_6p5_ms.pt
```

| stage | parent (warm start) | change | checkpoints | result |
|---|---|---|---|---|
| 01 locked legs from scratch | random init | Stride control recipe with the wheels locked (wheel armature 20, wheel target 0); measured bench leg-motor curve with mirrored braking; penalty above 90 % of the curve; ACS command scheduling, heading drift, hip/gap penalties | `model_650` (early), `model_2999` (final) | trots at 4.1 m/s (4.75 on the bench curve) with locked wheels |
| 02 free wheels, leg anchor | 01 `model_2999` | wheels freed; legs anchored to the locked-stage net (weight 0.5, legs only, forward commands >= 2.8 m/s); wheel-speed cap terms (target 33 rad/s) | `model_250`, plus `model_250_widened_1024x512x256` (Net2Wider copy for stage 03) | trot with free wheels, 4.3-4.7 m/s at commands 5-6 |
| 03 wide net, rolling starts | 02 widened `model_250` | 1024-512-256 actor; 40 % of resets start rolling at 2-3.2 m/s | `model_1499` | 3.6-5.3 m/s at commands 3-7, wheels <= 33 rad/s |
| 04 payload + shoves | 03 `model_1499` | rigid payload 0-12 kg (CoM ±8.4 cm, 0.10-0.268 m up) and force shoves 0-300 N | `model_600` | robust, but 0.4-0.9 m/s slower at commands 6-8.5 |
| 05 speed | 04 `model_600` | speed-up recipe: progress weight 3.0, cap 7.5, top command band 5-7.5 | `model_350` | faster; overshoots at commands 3-5 |
| 06 tracking 3-5 | 05 `model_350` | top command band 3-7.5 (was 5-7.5) | `model_100` | better tracking at 3-5 |
| 07 payload more often | 06 `model_100` | payload on 60 % of resets (was 35 %) | `model_299` | 12 kg sudden starts drive instead of locking |
| 08 surfaces | 07 `model_299` | grass / gravel / ice / sand surface mix | `model_299` | **the initial trot**: 5.9-6.0 m/s at commands 6-7 |
| 09t step reward (trot) | 08 `model_299` | stepping reward at forward commands >= 2.8 m/s (`STRIDE_STEP_W` 2.0, `STRIDE_STEP_AIR` 0.05, `STRIDE_STEP_VMIN` 2.8), against the rolling lock (wheels near their 33 rad/s cap, no stepping) at about 2.4 m/s | `model_50` (**trot in this build**) | standstill starts (net with the trot command map and a 7 m/s cap): 12 kg with a slow stick to 7 m/s now trots (5.74 m/s); one lock left (12 kg, sudden jump to 7) |
| 09 gait schedule + sprint teacher | 08 `model_299` | gait-phase rewards from touchdown events (trot -> bound -> gallop over 6.0-6.6 m/s, flight reward); action anchor to version 9's sprint net at commands >= 6.5 (`teacher/`) | `model_100`, `model_150`, `model_299` (parent of 10) | bounds with flight from 6 m/s; `model_299`: 5.6-5.8 m/s at commands 6-6.75 |
| 10 hand-over bank starts (gallop) | 09 `model_299` | 30 % of resets start from recorded states of the initial trot at 5.4-6.4 m/s (`bank/bank_trot_handover.pt`: 1,759 states of stage 08 `model_299` recorded on the gait suite, in the format of `code/scripts/stride_control/make_roll_bank.py`), with commands 6.2-7.0 | `model_200` (parent of 11) | gallop from a trot hand-over: 6.2-6.4 m/s at commands 6.25-7 |
| 11 hip band (gallop) | 10 `model_200` | hip-angle band penalty (`GATE_W_HIPBAND` -10, band 9°) against hip tuck-in | `model_100` (**gallop in this build**) | 5.82 m/s at command 6, 6.26-6.63 at 6.25-7; hip tuck-in p95 0.294 rad |

Results in the last column are from the gait loop (`eval/`): each net alone, built with a 1.2 m/s² command rise limiter,
a 7 m/s cap and the ±33 rad/s wheel clip; organisers physics, bench leg curve with mirrored braking, Mahony attitude,
5 ms delays, IMU noise off. The 09t row is from the roll-lock suite (`eval/suites/rolllock_suite.json`).

Per stage, the folder holds:
- `checkpoints/`;
- `params/` (`agent.yaml`, `env.yaml`, `deploy.yaml`) and `experiment.json`, with the knobs and the source sha256s (stages 04-11, 09t);
- `knobs.txt` (stages 09-11, 09t): the launch line and the full knob line of the run;
- `source_snapshot/`: the `stride_control` package as the run saved it (stages 04-11, 09t). In the snapshots of stages
  09-11 and 09t, comments naming internal machines or review threads were reworded, so those files can differ from the
  sha256 in `experiment.json` in comment lines only;
- `code/` (stages 01-03) or `STAGE.md`.

**Stages 01-03:** trained before the run folders kept `params/`. Their knobs are written out in each `STAGE.md`. Their
`code/` is the training package at the commit that trained them.

**Stages 04-11, 09t:** use `code/` at the top of this folder, with each stage's `source_snapshot/` for the exact
`stride_control` files the run used. The gait-schedule, hand-over-bank and hip-band terms are off unless their knobs
are set. Stage 09 ran an earlier `gait_sched.py` and `regularizer.py` (in its snapshot); later stages added only
knob-gated terms.

**Exporting a net for the tree:** `python -I build_candidate.py <out_dir> --control <checkpoint>` in `code/`, with
`code/submission/` holding Stride v3's submission (`../multi_net_policy_training/stride_v3/stride_v3_release/`). It writes the actor
into the nominal slot of Stride v3's composition; `policy/nets/trot_2p8_to_6_ms.pt` and `gallop_6_to_6p5_ms.pt` are
those exports with their TorchScript debug records removed.

**Stored once:** files that were byte-identical copies of another tracked file are kept once; `../COPIES.tsv` lists
each removed copy with its sha256 and the kept file. `bash ../scripts/restore_copies.sh trot_gallop_chain/` puts them back.

## Training

Fine-tune stages (04-11, 09t) run with:
```
cd code
env <knobs from the stage's knobs.txt or experiment.json campaign_variables> SG_TAG=<tag> SG_WARM=<previous checkpoint> \
    bash gate_stage.sh ft <iterations> <envs> cuda:0
```
Every fine-tune stage from 09 on ran 300 iterations with 2048 environments, physics step 2.5 ms, decimation 8.
`code/run_gait.sh` holds stage 09's knob set (case `GT`); stages 10, 11 and 09t were launched with the knob lines
in their `knobs.txt` (stage 10 = stage 09's knobs plus the bank knobs, stage 11 = stage 10's plus the hip band). Stage 10's bank
goes in `code/warm/bank_trot_handover.pt`; the sprint teacher of stages 09-11 is
`stages/09_gait_schedule_sprint_teacher/teacher/stride_sprint_above_6p25_ms.pt` (point `STRIDE_TEACHER_TS` at it).

## Evaluation

- `eval/gaitread.py`: trot / bound / gallop / rolling label per command segment, from wheel touchdowns (lateral and
  diagonal phase, flight share, rolling share).
- `eval/score.py`: the gait loop's score against two references: below 6 m/s the initial trot (stage 08 `model_299`),
  above 6 m/s version 9's sprint net alone. Tracking above 6 is |v - 6.5|. Gates:
  - leg motor saturation <= 0.15 at commands <= 6 and <= 0.21 above 6;
  - on-ground wheel time above 35 rad/s <= 1 %;
  - hip tuck-in p95 <= 0.20 rad.
- `eval/view_gait_suite.json`: command steps 3, 5, 6, 6.25, 6.5, 6.75, 7, then 6, 5; and a sudden 0 -> 7 start.
- `eval/suites/`: the build tests: `rolllock_suite.json` (12 standstill starts at 0 / 6 / 12 kg on the realistic floor)
  and `rolllock_suite_orgflat.json` (the same on the organisers' flat floor), `load_suite.json` (constant commands
  3-7 m/s at 0 / 6 / 12 kg), `j85.json` (0 -> 8.5 m/s dash), `sensors_noimu.json`.
- `eval/run_tests.sh` and `eval/score_tests.sh` run and score them (`eval/rollscore.py` for the roll-lock suites).
- Settings for all of these: organisers physics, bench leg curve with mirrored braking, Mahony attitude (kp 0.5), 5 ms
  delays, IMU noise off, seed 42.
