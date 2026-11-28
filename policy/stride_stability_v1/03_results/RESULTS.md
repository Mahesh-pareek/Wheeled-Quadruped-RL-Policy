# Stride speed and stability review — 28 November

## 01 — Current result

We recovered useful steady speed without going back to the original motor demand. The preferred development candidate is `speed_preserve25`. It is included as an optional alternative; **the default speed bands v2 submission has not been changed**. This is a measurable improvement, but it is not a finished hardware policy or an all-tests-pass submission.

|Matched measurement|speed bands v2|Slower control|Faster candidate|
|---|---:|---:|---:|
|Safety cases passed|52/84|69/84|72/84|
|Full mission success, including tracking|12/84|14/84|15/84|
|Unloaded settled flat speed|4.95–5.69 m/s|4.42–4.49 m/s|5.25–5.30 m/s|
|Loaded settled flat speed|5.83–6.43 m/s|4.89 m/s|5.41–5.51 m/s|
|Unloaded lateral velocity RMS|0.203–0.281 m/s|0.242–0.307 m/s|0.169–0.207 m/s|
|Loaded lateral velocity RMS|0.257–0.260 m/s|0.075–0.077 m/s|0.074–0.089 m/s|
|Unloaded knee request excess exposure|11.1–14.4%|1.9–2.0%|5.9–6.4%|
|Loaded knee request excess exposure|14.2–16.9%|2.6–3.0%|3.1–3.5%|

These flat comparisons use the same 8.5 m/s command, seeds 42/7, measured actuator model and settling interval. The loaded case includes 5 kg, offset payload and lower grip. Relative to the slower control, unloaded speed improved about 17–20%, and loaded speed about 11–13%. We have **not** reached 7.5 m/s. The candidate's best two-second window anywhere in the 84-case set is 6.12 m/s; the slower control's was 6.23 m/s. The clear gain is in sustained flat averages, not that global peak-window statistic. Historical 8.43/8.75 m/s results used different conditions and are not a matched comparison here.

Every safety case passed by speed bands v2 still passes. Against the slower control, four loaded push failures are fixed, but one mirrored-braking sprint-stop case regresses. That remaining regression must stay visible.

## 02 — What changed in code

1. **Retain the stop-trained actor.** Its earlier PPO training included longer episodes so the final braking and stopping phase was actually experienced. The candidate keeps that learned control and the existing specialist structure.
2. **Recover some propulsion from the earlier fast actor.** The robust branch combines 75% of the controlled actor's action with 25% of the earlier fast actor's action. These are action outputs, not averaged neural-network weights. The recovery routing inherited from the stop-trained research parent is preserved.
3. **Predict motor demand over the held action.** Public joint-velocity history over 40 ms estimates joint acceleration. The outer controller checks feasible PD targets now and 25 ms ahead: 20 ms policy hold plus 5 ms action delay. It intersects the two target ranges. If they conflict, current feasibility takes priority. This is an approximation, not a guarantee under contact impulses.
4. **Preserve low-speed behaviour.** Prediction activates after the first forward-command magnitude of at least 6.5 m/s and stays active through subsequent braking until reset. Before that, the original current-state projection is used. This removed the four new loaded gait-transition collisions caused by applying the predictor throughout the preceding low-speed run.

The research parent also permits a delayed release from confidence-triggered recovery after 3 seconds, with a one-second fade when the physical/noise guards are clear. Those physical guards retain authority. This is inherited experimental routing, not a newly learned gating network or a claim that routing is identical to speed bands v2.

The existing learned specialists, observation layout and teammates' repository structure were not reorganized. Gating and motor projection here are explicit control logic; no new learned confidence network was trained for these changes.

## 03 — Independent checks and motor trade-off

On 16 additional stop/transition/push cases using seeds 19/101 and both braking assumptions, speed bands v2 passed 8, the slower control passed 10, and the candidate passed 16. The candidate's maximum tilt across those 16 cases was 17.29 degrees. These are separate from the 84 development cases. A further 16 cases on seeds 33/73 also pass. Across all 32 additional cases, maximum tilt is 17.73 degrees. speed bands v2 and the slower control were compared on the first 16, not all 32.

“Knee request excess exposure” means the fraction of knee-joint samples where the requested torque exceeds the speed-dependent available bound by more than 5 Nm. It does **not** mean torque merely exceeds 5 Nm, and it is not a thermal rating. The simulator still limits delivered motor torque.

The faster candidate uses more motor effort than the slower control. In the matched seed 42 unloaded run, mean positive leg mechanical power rose from about 215 W to 494 W; the loaded run rose from 249 W to 398 W. Knee samples at at least 95% of the available delivered-torque limit rose from 2.36% to 10.59% unloaded and 3.53% to 5.55% loaded. These data rule out describing the policy as low-load or hardware-qualified. Continuous current and thermal limits remain unknown.

## 04 — What is still wrong

- One sprint-stop collision under mirrored braking: front-left hip against calf at 12.364 s, 0.364 s after the stop command. The recorded knee angle passed the −2.8 rad joint limit while moving inward. This is the single new safety regression against the slower control.
- Sand and stairs remain unreliable: four sand cases, four unloaded-stair cases and three loaded-stair cases fail. The one passing loaded-stair case still reaches 56.1 degrees of tilt. Upright stalling is not counted as a terrain solution.
- Many full-mission failures are tracking failures: commanding 8.5 m/s does not make the achieved speed 8.5 m/s.
- The unloaded motor-excess exposure remains above our provisional 5% research screening target. That target is not a hardware specification.

An earlier stop handover passes 73/84 development cases and removes the stop collision, but it reaches 60.1 degrees of tilt in a fresh-seed side-push/stop test. We did not choose it just because its binary pass count is higher. A 50% fast-action blend offers little extra speed and materially worsens motor exposure and loaded drift. The faster PPO rehabilitation checkpoint reached 7.15 m/s in one flat run but passed only 6/16 focused safety cases; it is rejected.

## 05 — Next engineering step

Keep this candidate frozen as the improved reference. The next learning task should target braking from varied leg phases and after pushes, using the same deployed motor projection in training. The failure is not solved by one earlier switching threshold: the controller needs to account for the current leg motion while preserving body balance. Terrain training and validation remain a separate unresolved requirement.

The final intermediate stop-handover setting still had the targeted stop collision and was rejected. The longer-running results are appended below. The default speed bands v2 submission remains unchanged.

## 06 — Longer-running validation

All four candidate runs completed 60 seconds safely, with recorded samples through 59.98 seconds. Speeds below are averages after the first two seconds, over the remaining run; these are not instantaneous peaks.

|60-second tests, seeds 19/101|Slower control|Faster candidate|
|---|---:|---:|
|Unloaded forward speed|4.127–4.132 m/s|5.577–5.680 m/s|
|Loaded forward speed|5.106–5.159 m/s|5.883–5.939 m/s|
|Unloaded lateral RMS|0.300–0.307 m/s|0.165–0.166 m/s|
|Loaded lateral RMS|0.069–0.081 m/s|0.174–0.232 m/s|
|Unloaded knee request excess exposure|1.01–1.06%|7.48–8.05%|
|Loaded knee request excess exposure|2.02–2.17%|3.91–4.14%|

speed bands v2 completed both unloaded runs at higher speed (6.43–6.66 m/s), but both loaded runs ended in self-collision, after approximately 13.2 and 54.9 seconds. The slower control also passed all four. The new candidate gains speed and improves unloaded drift against the slower control, but worsens loaded drift and motor demand. These longer-run results are an additional trade-off, not evidence that all control or motor issues are fixed.

## MISC

See [the evidence index](README.md), [candidate provenance](../02_source/provenance.json)
and [training history](../04_training/README.md) for source records and hashes.
The model is an optional alternative. All original default submission files remain unchanged.
