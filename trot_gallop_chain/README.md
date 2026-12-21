# Trot and gallop chain: the middle-band network of version 10

Version 10 drives the speed-bands tree's middle band (2.8-6.5 m/s) with one network from this chain (see
`../submission/MODEL_CARD.md`):

- `final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt`: stage 14's checkpoint 99, stored as `../submission/final_weights.pt`;
  it trots at low speed and gallops from about 6 m/s.

The previous version 10 build used two networks from the same chain: the trot of stage 09a (`model_50`) below a 5.9 m/s
command and the gallop of stage 11 (`model_100`) from 6.0 m/s. All of them come from one lineage that starts from a net
trained from random initialisation with the wheels locked. This folder holds every stage of it: checkpoints, training
code and parameters. For stages 03-14 the recorded warm-start sha256 in each `experiment.json` equals the previous
stage's checkpoint file.

## Lineage

```mermaid
flowchart TB
  S01["01_locked_legs_from_scratch<br/>model_2999"] --> S02["02_free_wheels_leg_anchor<br/>model_250"]
  S02 --> S03["03_wide_net_rolling_starts"] --> S04["04_payload_shoves"] --> S05["05_speed"]
  S05 --> S06["06_tracking_3_to_5"] --> S07["07_payload_more_often"]
  S07 --> S08["08_surfaces<br/>model_299, the initial trot"]
  S08 --> S09A["09a_trot_roll_lock_step_reward<br/>model_50: previous build's trot,<br/>low teacher of 12-14"]
  S08 --> S09B["09b_gait_schedule_sprint_teacher<br/>model_299"]
  S09B --> S10["10_gallop_handover_bank_starts<br/>model_200"]
  S10 --> S11["11_gallop_hip_band<br/>model_100: previous build's gallop"]
  S11 --> S12["12_gallop_forward_tracking_low_teacher<br/>model_150"]
  S12 --> S13["13_gallop_tracking_low_band_5p5<br/>model_100"]
  S13 --> S14["14_trot_gallop_handup_bank_round1<br/>model_99"]
  S09A -.->|"low teacher"| S12
  S14 -->|"export"| NET["final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt<br/>(also submission/final_weights.pt)"]

  classDef ppo fill:#dbe8f7,stroke:#1f3b5c,color:#000000
  classDef sup fill:#fbe0d0,stroke:#7a3b12,color:#000000
  classDef rule fill:#ffffff,stroke:#000000,color:#000000
  classDef unused fill:#eeeeee,stroke:#999999,stroke-dasharray:3 3,color:#666666
  classDef io fill:#ffffff,stroke:#999999,stroke-dasharray:3 3,color:#000000
  class S01,S02,S03,S04,S05,S06,S07,S08,S09A,S09B,S10,S11,S12,S13,S14 ppo
  class NET io
```

Blue: training stages (09a and 11 were the previous build's trot and gallop); dashed arrow: 09a's net is the low-speed
teacher of stages 12-14.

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
| 09a step reward (trot) | 08 `model_299` | stepping reward at forward commands >= 2.8 m/s (`STRIDE_STEP_W` 2.0, `STRIDE_STEP_AIR` 0.05, `STRIDE_STEP_VMIN` 2.8), against the rolling lock (wheels near their 33 rad/s cap, no stepping) at about 2.4 m/s | `model_50` (the previous build's trot) | standstill starts (net with the trot command map and a 7 m/s cap): 12 kg with a slow stick to 7 m/s now trots (5.74 m/s); one lock left (12 kg, sudden jump to 7) |
| 09b gait schedule + sprint teacher | 08 `model_299` | gait-phase rewards from touchdown events (trot -> bound -> gallop over 6.0-6.6 m/s, flight reward); action anchor to version 9's sprint net at commands >= 6.5 (`final_policy/nets/stride_sprint_above_6p25_ms.pt`) | `model_100`, `model_150`, `model_299` (parent of 10) | bounds with flight from 6 m/s; `model_299`: 5.6-5.8 m/s at commands 6-6.75 |
| 10 hand-over bank starts (gallop) | 09b `model_299` | 30 % of resets start from recorded states of the initial trot at 5.4-6.4 m/s (`bank/bank_trot_handover.pt`: 1,759 states of stage 08 `model_299` recorded on the gait suite, in the format of `code/scripts/stride_control/make_roll_bank.py`), with commands 6.2-7.0 | `model_200` (parent of 11) | gallop from a trot hand-over: 6.2-6.4 m/s at commands 6.25-7 |
| 11 hip band (gallop) | 10 `model_200` | hip-angle band penalty (`GATE_W_HIPBAND` -10, band 9°) against hip tuck-in | `model_100` (the previous build's gallop) | 5.82 m/s at command 6, 6.26-6.63 at 6.25-7; hip tuck-in p95 0.294 rad |
| 12 forward tracking, low teacher | 11 `model_100` | forward-tracking weight 8 (was 4); action anchor to stage 09a `model_50` below the gallop band (`STRIDE_LOW_TEACHER`) | `model_150` | tracking loop: falls 1 / 31 (was 3), leg saturation 0.157 / 0.228, hip tuck-in p95 0.291 rad (was 0.701); 4.64 m/s at command 6.5, 6.25 at 7 |
| 13 low teacher to 5.5 m/s | 12 `model_150` | low-teacher anchor only up to 5.5 m/s (`STRIDE_LOW_VMAX` 5.5) | `model_100` | tracking loop: falls 2 / 31; 5.53 m/s at command 6.5, 6.53 at 6.75, 6.60 at 7; hip tuck-in p95 0.329 rad |
| 14 hand-up bank starts | 13 `model_100` | 100 iterations; 30 % of resets from 2,664 recorded hand-up states of the tree with stage 13's net (5.8-6.9 m/s, `bank/bank_handup_round1.pt`), commands 6.3-7.0 | `model_99` (**middle-band net in this build**) | hand-up suite (66 cases, tree): falls 9 (was 12); alone 6.41 m/s at command 6.5, 6.60 at 7, 4.44 at 6.0; action std 0.48 |

Results in the last column are from the gait loop (`eval/`): each net alone, built with a 1.2 m/s² command rise limiter,
a 7 m/s cap and the ±33 rad/s wheel clip; organisers physics, bench leg curve with mirrored braking, Mahony attitude,
5 ms delays, IMU noise off. The 09a row is from the roll-lock suite (`eval/suites/rolllock_suite.json`). Rows 12-13 are
from the tracking loop (gait steps plus the 31-case robustness suite `eval/suites/robust_suite.json`: curbs, pushes,
payloads) and row 14 from the hand-up suite (`stages/14_…/bank/handup_suite.json`).

Each stage folder holds:
- `STAGE.md`: what the stage changed, its knobs (stages 01-03) and checkpoints;
- `checkpoints/`;
- `params/` (`agent.yaml`, `env.yaml`, `deploy.yaml`) and `experiment.json`, with the knobs and the source sha256s (stages 04-14);
- `knobs.txt` (stages 09a-14): the launch line and the full knob line of the run;
- `changed_code/`: the files the stage ran that differ from `code/` (same layout as `code/`); everything else it ran is
  `code/`. Stages 09a and 10 ran exactly `code/`; stages 13 and 14 ran stage 12's `changed_code/` (14 adds its own). In every stage, comments naming internal machines, review threads or agents
  were reworded, so files can differ from the sha256 in `experiment.json` in comment lines only.

`code/` is this chain's own code: `iterations/` (`stride_control/`, `gate.py`, `wheel_cap.py`), `gate_stage.sh`,
`run_gait.sh`, `gallop_stage.sh`, `build_candidate.py`, `build_gallop.py`, `scripts/stride_control/` and `tests/`. The
rest of the tree it ran with is the repository's own code (`xterra_loco/`, `scripts/`, `testers/backtester/`).
Stages 01-03 trained before the run folders kept `params/`; their knobs are in each `STAGE.md`. The gait-schedule,
hand-over-bank and hip-band terms are off unless their knobs are set.

## Training

Fine-tune stages (04-14) run with:
```
cd code
env <knobs from the stage's knobs.txt or experiment.json campaign_variables> SG_TAG=<tag> SG_WARM=<previous checkpoint> \
    bash gate_stage.sh ft <iterations> <envs> cuda:0
```
Every fine-tune stage from 09 on ran 300 iterations (stage 14: 100) with 2048 environments, physics step 2.5 ms, decimation 8.
`code/run_gait.sh` holds stage 09b's knob set (case `GT`); stages 09a, 10 and 11 were launched with the knob lines
in their `knobs.txt` (stage 10 = stage 09b's knobs plus the bank knobs, stage 11 = stage 10's plus the hip band,
12 = 11's plus tracking weight and low teacher, 13 = 12's plus `STRIDE_LOW_VMAX`, 14 = 13's plus its bank).
`gate_stage.sh` reads warm-start files from `code/warm/`, which is not stored: create it and put stage 10's bank there
as `bank_trot_handover.pt` (stages 12-14 also need stage 09a's `model_50` there as `RLa_50.pt`, the low teacher, and
stage 14 its own bank as `bank_handup_round1.pt`). The sprint teacher of stages 09b-14 is `final_policy/nets/stride_sprint_above_6p25_ms.pt` (point
`STRIDE_TEACHER_TS` at it).

## Evaluation

- `eval/gait_labeler.py`: trot / bound / gallop / rolling label per command segment, from wheel touchdowns (lateral and
  diagonal phase, flight share, rolling share).
- `eval/score.py`: the gait loop's score against two references: below 6 m/s the initial trot (stage 08 `model_299`),
  above 6 m/s version 9's sprint net alone. Tracking above 6 is |v - 6.5|. Gates:
  - leg motor saturation <= 0.15 at commands <= 6 and <= 0.21 above 6;
  - on-ground wheel time above 35 rad/s <= 1 %;
  - hip tuck-in p95 <= 0.20 rad.
- `eval/gait_steps_suite.json`: command steps 3, 5, 6, 6.25, 6.5, 6.75, 7, then 6, 5; and a sudden 0 -> 7 start.
- `eval/suites/`: the build tests: `rolllock_suite.json` (12 standstill starts at 0 / 6 / 12 kg on the realistic floor;
  with the floor argument `scene_flat.xml` in `run_tests.sh`, the same on the organisers' flat floor), `load_suite.json` (constant commands
  3-7 m/s at 0 / 6 / 12 kg), `dash_0_to_8p5_ms.json` (0 -> 8.5 m/s dash), `sensors_noimu.json`.
- `eval/run_tests.sh` and `eval/score_tests.sh` run and score them (`eval/score_rolllock_suite.py` for the roll-lock suite).
- Settings for all of these: organisers physics, bench leg curve with mirrored braking, Mahony attitude (kp 0.5), 5 ms
  delays, IMU noise off, seed 42.

## How to rebuild

- **Exporting a net for the tree:** `python -I build_candidate.py <out_dir> --control <checkpoint>` in `code/`. It reads
  Stride v3's release from `code/submission/`, which is not stored: create it from
  `../multi_net_policy_training/stride_v3/stride_v3_release/` (restored). It writes the actor into the nominal slot of
  Stride v3's composition; `final_policy/nets/trot_gallop_2p8_to_6p5_ms.pt` is that export of stage 14 `model_99` with its
  TorchScript debug records removed.
- **Stored once:** files that are byte-identical copies of another tracked file are kept once; `../COPIES.tsv` lists each
  with its sha256 and the kept file (for example stage 14's `checkpoints/model_99.pt` = `../submission/final_weights.pt`
  and stage 09b's `teacher/` = `final_policy/nets/stride_sprint_above_6p25_ms.pt`). `bash ../scripts/restore_copies.sh
  trot_gallop_chain/` puts them back.
