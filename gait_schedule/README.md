# Gait schedule: trot below 6 m/s, bound above (version 1, 5 Dec 2026)

**Policy:** `policy/policy.pt` + `policy/deploy.yaml`.
- It is checkpoint `stages/10_trot_teacher_below_6/checkpoints/model_50.pt`, wrapped in a forward-command rise limiter (1.2 m/s²) and a 7 m/s command cap.
- The wheel target clip is ±33 rad/s.
- See `policy/CARD.md` for the scores and the honest status.

This folder holds the whole lineage of that policy:
- **Start:** a net trained from random initialisation with the wheels locked (legs only).
- **Then:** each fine-tune stage, with its key checkpoints, its training code and its parameters.
- **Verification:** for stages 03-10, each stage's recorded warm-start sha256 equals the previous stage's checkpoint file.

## Lineage

| stage | parent (warm start) | change | checkpoints | result |
|---|---|---|---|---|
| 01 locked legs from scratch | random init | Stride control recipe with the wheels locked (wheel armature 20, wheel target 0); measured bench leg-motor curve with mirrored braking; penalty above 90 % of the curve; ACS command scheduling, heading drift, hip/gap penalties | `model_650` (early), `model_2999` (final) | trots at 4.1 m/s (4.75 on the bench curve) with locked wheels |
| 02 free wheels, leg anchor | 01 `model_2999` | wheels freed; legs anchored to the locked-stage net (weight 0.5, legs only, forward commands >= 2.8 m/s); wheel-speed cap terms (target 33 rad/s) | `model_250`, plus `model_250_widened_1024x512x256` (Net2Wider copy for stage 03) | trot with free wheels, 4.3-4.7 m/s at commands 5-6 |
| 03 wide net, rolling starts | 02 widened `model_250` | 1024-512-256 actor; 40 % of resets start rolling at 2-3.2 m/s | `model_1499` | 3.6-5.3 m/s at commands 3-7, wheels <= 33 rad/s |
| 04 payload + shoves | 03 `model_1499` | rigid payload 0-12 kg (CoM ±8.4 cm, 0.10-0.268 m up) and force shoves 0-300 N | `model_600` | robust, but 0.4-0.9 m/s slower at commands 6-8.5 |
| 05 speed | 04 `model_600` | speed-up recipe: progress weight 3.0, cap 7.5, top command band 5-7.5 | `model_350` | faster; overshoots at commands 3-5 |
| 06 tracking 3-5 | 05 `model_350` | top command band 3-7.5 (was 5-7.5) | `model_100` | trot-loop parent (tracking at 3-5) |
| 07 payload more often | 06 `model_100` | payload on 60 % of resets (was 35 %) | `model_299` | 12 kg sudden starts drive instead of locking |
| 08 surfaces | 07 `model_299` | grass / gravel / ice / sand surface mix | `model_299` | **the initial trot**: 5.9-6.0 m/s at commands 6-7, all trot-loop rows pass (with a command map) |
| 09 gait schedule + sprint teacher | 08 `model_299` | gait-phase rewards from touchdown events (trot -> bound -> gallop over 6.0-6.6 m/s, flight reward); action anchor to the speed-bands/version-9 sprint net at commands >= 6.5 | `model_100` (first bound with flight), `model_150` | bounds with flight from 6 m/s, but only ~4 m/s, and the trot below 6 drifts |
| 10 trot teacher below 6 | 09 `model_150` | the initial trot (08 `model_299`) held as action teacher below 6 m/s (weight 3, legs + wheels); no gait reward below 6; sprint anchor 0.5 | `model_50` (**shipped**) | trot below 6 back to the initial trot's speeds; see CARD |

Per stage, the folder holds:
- `checkpoints/`;
- `params/` (`agent.yaml`, `env.yaml`, `deploy.yaml`) and `experiment.json`, with the knobs and the source sha256s. These are for stages 04-10;
- `source_snapshot/`: the training package as it ran, for stages 04-08;
- `code/` (for stages 01-03) or `STAGE.md`.

**Stages 01-03:**
- Trained before the run folders kept `params/`. Their knobs are written out in each `STAGE.md`.
- Their `code/` is the training package at the commit that trained them.

**Stages 04-10:** these use `code/` at the top of this folder. It is a superset: the gait-schedule and low-teacher terms are off unless their knobs are set.

**Comment edits:** two comment lines in `runner.py` were reworded after training. As a result, the `runner.py` sha256 in `experiment.json` differs from the file here. No code changed.

## Training

Fine-tune stages (04-10) run with:
```
cd code
env <knobs from experiment.json campaign_variables> SG_TAG=<tag> SG_WARM=<previous checkpoint> \
    bash gate_stage.sh ft <iterations> <envs> cuda:0
```
`run_gait.sh` lists the knob sets of stages 09 and 10 (cases `GT` and `S1b`).

The sprint teacher of stages 09-10 is in `stages/09_gait_schedule_sprint_teacher/teacher/`:
- it is the speed-bands/version-9 sprint net;
- point `STRIDE_TEACHER_TS` at it.

## Evaluation

- `eval/gaitread.py`: trot / bound / gallop label per command segment. It works from wheel touchdowns: the lateral and diagonal phase, the flight share and the rolling share.
- `eval/score.py`: compares a run to the two references. Below 6 m/s the reference is the initial trot (stage 08 `model_299`); above 6 m/s it is the sprint net alone. Its gates:
  - leg motor saturation <= 15 %;
  - on-ground wheel time above 35 rad/s <= 1 %;
  - hip tuck-in p95 <= 0.20 rad.
- `eval/view_gait_suite.json`:
  - command steps 3, 5, 6, 6.25, 6.5, 6.75, 7, then 6, 5;
  - a sudden 0 -> 7 start.
- Settings: organisers physics, bench leg curve with mirrored braking, Mahony attitude, 5 ms delays, IMU noise off.
