# Stride Control v3

> Stride v3's own release card, kept as written. Several files it names were left out of this repository because
> `final.pt` does not need them: `lineage/stride_control_v3/`, `verification/`, `results/`, `review.json`, `tests/`
> and the release's verification scripts (see `../README.md`, "What was left out"). Commands that use them do not
> run here. The Stride networks `final.pt` uses and their training record are listed in `../README.md`.

This is the frozen candidate 06: a faster sprint actor with a separate rough-ground
recovery actor, retaining v2's lower-speed and pose controllers. It is a local
simulation submission, not an official leaderboard result or hardware validation.

## Measured results

| Protocol / condition | Sustained world-forward speed, final 4 s | Full 100 m result |
|---|---:|---:|
| Fine-step flat, command 8.5, unloaded | **8.5021 m/s** | **13.6244 s**, 7.3398 m/s average |
| Team-derived flat, command 8.5, seeds 43701 / 43703 / 43711 | **8.7088 / 8.7005 / 8.7478 m/s** | 13.4525 / 13.3187 / 13.3496 s; 7.4336 / 7.5083 / 7.4909 m/s average |
| Fine-step flat, 30 s endurance | **8.5317 m/s** | 239.689 m progress, no detected fall/self-contact |

The headline maximum rounds to **8.75 m/s**. It is a four-second sustained mean,
not an instantaneous peak or a start-to-finish course average. All headline runs
are unloaded flat-ground tests. Acceleration is included in the course average.

Fine-step evaluation uses MuJoCo 3.10, RK4, 0.5 ms physics, impedance ratio 100,
and 50 Hz policy calls. The team-derived evaluation uses the locally versioned
backtester, 5 ms physics, impedance ratio 10 and 1% correlated motor disturbance.
It retains the team's evaluation approach but contains local instrumentation,
terrain/contact handling, safety checks and protocol changes. It is not an
unmodified official evaluator; its numbers are reported separately.
Both preserve the reference robot and actuator limits. The 0.5 ms and 5 ms
results should not be treated as interchangeable estimates of hardware speed.

The fixed qualification comprises **113 runs with zero detected falls or
self-contact**, and no lane failures in the lane-constrained cases:

| Suite | Safety passes | Mission result |
|---|---:|---|
| Fine-step regressions and fresh starts | 55/55 | Includes rough ground, friction, payload offsets, noise/delay and endurance |
| Team-derived dashes | 9/9 | All three command-8.5 starts exceed 8.5 m/s sustained; those three fail the full tracking mission gate |
| Lower-speed and matched comparison | 8/8 | Seven commands from 0.5 to 7 m/s exactly reproduce v2's measured motion |
| Terrain suite | 27/27 | **26/27 mission passes** |
| Extended ice/sand/endurance | 14/14 | **5/14 mission passes** |

Some cases were reused during development: these are not 113 independent random
trials. Safety passes do not imply speed-tracking, coverage or progress success.
The three headline team-derived runs fail lateral/yaw tracking: lateral RMSE is
0.2705–0.2946 m/s against a 0.15 m/s tolerance, and yaw-rate RMSE is
0.8242–0.8823 rad/s against 0.2 rad/s. Forward-speed RMSE passes its corresponding
3.175 m/s tolerance. The high sustained speed and completed dash are valid
measurements, but these runs are not full mission passes.
All records, seeds and case definitions are under
`iterations/stride_control/benchmarks/v3/`. Historical policy paths in those
records identify the original campaign layout; use the reproduction commands below.

## Matched collision improvement

Case: `v2_shared_rough_failure_regression_0.12_within_cmd8`. Both policies use
the same 12 cm sphere-bump field, 8.0 m/s external request, zero payload,
friction 0.8, 0.5 s stand, 1 s ramp, steering and strict contact checks at each
physics step. The request lies inside both declared command ranges.

Frozen v2 self-contacts at **16.753 s**, after **77.978 m**, between
`trunk_front_right_collision` and `FR_thigh_collision2`. V3 completes
**100 m in 27.2066 s**, with no detected self-contact or fall. Recovery deliberately
slows the robot; its course average is **3.6756 m/s**. This demonstrates one
specific rough-ground safety improvement, not universal collision freedom or
successful stair climbing. See `review.json`'s `matched_case` and
`results/matched_v2_reference.json` for the paired evidence.

## Policy and inference contract

```
360-value chronological proprioceptive / command history
  -> five frozen PPO actors, each with its own heading state
  -> sprint-confidence ensemble + preserved grip ensemble
  -> pose, noise, disturbance and recovery arbitration
  -> 12 leg-position targets + 4 wheel-velocity targets at 50 Hz
```

The external observation is six frames of 60 values in term-major, oldest-first
order: velocity commands, angular velocity, projected gravity, joint position,
joint velocity, previous action and pose commands. Each actor internally adds
12 heading-state values, giving 372 inputs. The training critic has 416 inputs
and may use privileged information; the deployed actor does not use simulator
ground truth. Call `reset()` at every episode start. This deployment supports a
single robot per policy instance and one chronological call every 0.02 seconds.

Actors are 512/256/128 ELU MLPs. Export uses mirror averaging with weight 0.5.
The control and pose actors retain integral-gain additions 8 and 12 respectively;
the other actors have no added gain. Their separate heading filters and exact
settings are in `deploy.yaml` and `experts/*/export.json`.

The sprint actor is `focus_push10_600` model 400. Its adapter has calf gain 1.06,
thigh gain 0.98 and a bounded external forward-command ceiling of 8.5 m/s.
The piecewise map is `(0,0), (7.5,4.85), (8,6), (8.25,8.5), (8.5,18.05)`.
The second coordinate is the internal sprint request. Some mapped inputs exceed
the raw sprint trainer's 9.5 m/s command range; this is an empirically tested
adapter, not evidence of general robustness outside the tested cases. Actuator
velocity/torque limits and robot geometry are unchanged.

Each confidence ensemble contains three 228/64/32/1 ELU networks using existing
gyro, gravity and joint histories. The new sprint classifier was trained for
160 epochs on 42,441 samples from 197 trajectories, with 31,677 training and
10,764 held-out samples split by trajectory. Seeds are 7611, 7613 and 7619.
The original grip ensemble is preserved independently. Classifiers have false
positives; their confidence is not a safety certificate.

Sprint entry uses the ensemble minimum, filtered as 0.96 previous + 0.04 current,
threshold 0.9, 25-tick confidence dwell and blend rise 0.05. During active sprint,
the disturbance thresholds are tilt 0.4, angular-rate 10.5 and gravity innovation
0.095; lower-speed limits remain intact. Above a 7 m/s external request, ten ticks
of confidence below 0.35 can select the new recovery actor for 150 ticks (3 s),
with a forward request capped at 3 m/s. Disturbance recovery can also select it.
Explicit pose and noisy-observation fallback retain priority. The new recovery
route does not activate at or below 7 m/s.

## Training and ancestry

PPO uses 24 steps/environment, 3 learning epochs, 4 minibatches, clipping 0.1,
fixed learning rate and actor-prior/symmetry regularization. Exact per-stage
learner parameters, environment parameters, environment variables, raw models
and hashed source snapshots are preserved in `lineage/`.
The selected sprint stage uses learning rate 8e-5, entropy 0.0005, anchor 0.02,
symmetry 0.1, 1,024 environments, 2.5 ms physics and eight substeps per control
tick. The recovery stage uses learning rate 8e-5, entropy 0.001, anchor 0.02,
symmetry 0.1, 512 environments, 5 ms physics and four substeps.

Rewards combine directional progress, velocity/yaw tracking, heading error,
orientation, launch progress, stopping stance, joint/action regularization,
joint limits, velocity margin, contact penalties and same-side wheel clearance.
The sprint and recovery directional-progress weights are 10 and 0.75. Recovery
uses stronger contact/orientation emphasis, independently sampled 4–14 cm sphere
bumps, rough heightfields, mixed contact surfaces, action delay and rigid 0–5 kg
payloads with up to ±7 cm horizontal offsets. The stages use explicit command/
terrain distributions; adaptive terrain curriculum is disabled. The retained
`params/env.yaml` and source snapshot for each stage describe its actual setup.

The ancestry is it21 model 1400 and it11 model 600, the v2 sprint/control/terrain
stages, a folded sprint adapter, rigid drive model 599, focus model 550, sprint
model 400, and a separate terrain-recovery smoke model 39 followed by model 200.
Initialization and one-update checkpoints selected between stages are also
included. See `lineage/stride_control_v3/README.md` for the complete chain.
Flying-trot v3 is not a component of this policy.

This is a derived composition, not one PPO checkpoint. Top-level `agent.yaml`
and `deploy.yaml` describe that composition. Every actor has its unchanged
same-run learner `agent.yaml` and raw `training_deploy.yaml` in `experts/`, with
matching originals next to its raw checkpoint in `lineage/`. The raw 372-input
training descriptors differ intentionally from the external 360-input contract.
`final_weights.pt` stores the reconstructible composition; raw PPO checkpoints
are retained separately. The verifier checks the physical deployment parameters,
actor tensors, warm-start hashes, source hashes, classifier tensors and YAML bytes.

## Remaining limitations

- The three command-8.5 team-derived dashes fail lateral/yaw tracking tolerances
  despite completing safely; high-speed control still needs improvement.
- The 10 cm stair case is safe but stalls and fails its progress requirement.
- Fast ice/sand commands do not consistently pass tracking/progress gates.
  Ice is a specified friction stress case; sand is a compliant-contact proxy,
  not granular soil. Do not claim 8.75 m/s on these terrains or with payload.
- At command 8.0, one of three team-derived starts slowed to 4.5830 m/s during
  recovery; the other two achieved 8.1068 and 8.1196. Control is not uniformly
  better in every condition. Seven lower-command regressions match v2 exactly.
- Earlier sprint training used four substeps of contact-force history with
  eight simulation substeps. Later source fixes this; recovery uses full 4/4
  history. Every final evaluator checks contacts at each physics step.
- No hardware test, unmodified official competition evaluation, or independent
  leaderboard ranking is claimed. The tests do not guarantee collision freedom.

## Verification and reproduction

The submitted checkout passes 73 policy/backtester tests. Rebuilding from the
saved composition matches the deployed actions exactly on 1,669 chronological
inputs, including 821 with recovery active. Removing optional TorchScript source
location records also preserves exact outputs on 1,024 random inputs; trained
weight bytes are unchanged. Original qualification used policy hash
`ba65d1ea4f3d32d91d067104b84d0cc0902c6112cc6bb0a28a56b9dd0e49ae85`; the submitted archive has hash `939c7ec4f6dec998ae45d926476f1150945b37c47e66354a8a0a60e831c4e8f3`.
The mapping is recorded in `verification/debug_strip.json`.

Use a fresh output directory for each command:

```bash
python -m pip install -r requirements-eval.txt
python scripts/export_final.py --check submission/final.pt
python scripts/stride_control/verify_package.py submission --out verification.json
python scripts/stride_control/verify_v3.py --out lineage_verification.json
PYTHONPATH=.:scripts python -m pytest tests/stride_control backtester/test_framework.py backtester/test_terrain_suite.py -q
scripts/eval_hs_dhav1w.sh submission/final.pt
OMP_NUM_THREADS=1 python scripts/stride_control/speed_campaign.py --policies submission/final.pt --jobs iterations/stride_control/benchmarks/v3/fine_jobs.json --out analysis/reproduce_v3/fine --workers 4
OMP_NUM_THREADS=1 python scripts/stride_control/qualify_team.py --policy-spec iterations/stride_control/benchmarks/v3/team_policy.json --out analysis/reproduce_v3/team --seeds 43701 43703 43711 --commands 7.5 8.0 8.5
OMP_NUM_THREADS=1 python -m backtester --policy submission/final.pt --suite iterations/stride_control/benchmarks/v3/terrain_suite.json --seed 43801 --out analysis/reproduce_v3/terrain
OMP_NUM_THREADS=1 python -m backtester --policy submission/final.pt --suite iterations/stride_control/benchmarks/v3/surface_suite.json --seed 43811 --out analysis/reproduce_v3/surfaces
OMP_NUM_THREADS=1 python scripts/stride_control/speed_campaign.py --policies submission/final.pt lineage/stride_control_v3/frozen_v2/final.pt --jobs iterations/stride_control/benchmarks/v3/control_jobs.json --out analysis/reproduce_v3/paired --workers 2
python scripts/stride_control/train_traction.py --dataset lineage/stride_control_v3/classifier/dataset.npz --out analysis/reproduce_v3/classifier
```

PPO retraining requires the training dependencies and a suitable GPU. Restore a
stage's saved source snapshot and recorded environment variables before retraining
from its declared warm start. Stochastic PPO retraining is not promised to reproduce
identical weights. The sampled classifier dataset is included; its source-stream
hashes identify the original collection records.

Weights SHA-256: `90abe88764ca774cc54efc55ce0a03cd49a8d5d4656eb053c5f6a08314831e69`.
