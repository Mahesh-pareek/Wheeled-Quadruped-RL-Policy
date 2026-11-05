# legs_v6w5: stage-1 legs-only policy with locked wheels

**This is a training stage, not a competition submission.** It is meant to be a warm-start base for a later stage that uses the wheels. Don't copy it to the root `submission/`.

The policy was trained with the wheels physically locked, using a wheel armature of 20 instead of the stock 0.01 and a wheel action scale of 0. `deploy.yaml` doesn't record armature, so the standard evaluator rebuilds the stock wheel and, according to the note in `wheel_lock.py`, reports about 0 m/s for this kind of policy, with no error. The speeds below don't transfer to the real robot.

## Algorithm

PPO through rsl-rl, with an MLP actor (360 -> 512 -> 256 -> 128 -> 16, ELU). The observation is 60 values over 6 history frames. The action stays 16-D so a later stage can warm-start from these weights, but the 4 wheel outputs have no physical effect here.

The task starts from the shared high-speed recipe (`dhav1w_phase1_highspeed_env_cfg`) and `register.py` changes it as follows:

- **Locked wheels:** a zero velocity target alone acts as a viscous brake, so the armature is raised instead.
- **Terrain:** mixed flat and uneven.
- **Speed curriculum:** forward command starts at 3.0 m/s and can rise to 6.0 m/s, driven by tracking quality.
- **Joint-limit penalties:** position -5.0, velocity -0.3, torque -0.15.
- **Yaw terms:** yaw rate -0.5, yaw hold -1.5, hip mirror -0.5. The yaw terms are measured relative to the command, which `register.py` switches on when the run name is in `_YAW_REL_RUNS`.

## How it was built

```
v5lim, 4000 iterations, locked wheels, no yaw terms
   | model_3999.pt (actor and critic only, fresh optimizer and curriculum)
   v
v6w5, 3000 iterations, adds yaw terms, X_MIN=3.0
   | model_2999.pt
   v
export_final.py --> final.pt
```

To reproduce v6w5, use the run name `legs_v6w5` with these settings:

```
LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5.0 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15
LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 LEGS_X_MIN=3.0
WARM_START=<v5lim model_3999.pt>
```

v5lim used `LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5.0 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15`. It crashed four times and was resumed each time by the supervisor script.

| Folder | Contents |
|---|---|
| `iterations/legs_v6w5/` | v6w5 task code, `run/` (checkpoint and params), `submission/`, `eval/` |
| `iterations/legs_v5lim/` | warm-start donor: training code and `run/` (`model_3999.pt` and params) |

The v6w5 job log confirms the warm start: it loaded the final v5lim launch's `model_3999.pt`, transferred the actor and critic, and started the optimizer, iteration counter and curriculum fresh.

## Results

These come from the grading battery that was run when the policy was trained, in sim2sim with the armature reproduced through `scripts/python-locked`. They weren't re-run for this PR. Each number is one rollout.

| Test | Command | Result |
|---|---|---|
| Flat, forward | 1 / 2 / 3 / 4 / 5 / 6 m/s | 1.43 / 2.54 / 3.65 / 4.54 / 4.91 / 4.99 m/s mean |
| Uneven, forward | 0.5 / 1.0 / 1.5 / 2.0 / 2.5 m/s | 0.77 / 1.39 / 1.98 / 2.55 / 3.03 m/s mean |
| Payload, flat | 2 / 4 m/s | 2.43 / 3.70 m/s mean |
| Yaw error RMS | 5 and 6 m/s | 0.142 |
| Cost of transport | 6 m/s | 0.83 |
| 250 N side push at 3 m/s | 0.1 s | max roll 7.5 deg, no fall |

All rollouts in the flat, uneven, payload and turn batteries stayed alive for the whole run.

## Known limitations

- **It doesn't transfer:** locked wheels are a physics deviation.
- **4.99 m/s is outside the policy's stated range:** it was measured at a 6 m/s command, and `deploy.yaml` allows forward commands only up to 3.0 m/s.
- **It overshoots at low commands:** a 1 m/s command gives 1.43 m/s.
- **The hardware checks fail:** the 4 m/s analysis and the 3 m/s push run are both marked `Overall: FAIL` in `eval/`. `RR_calf_joint` sits on the torque-speed bound for 56.5% and 41.9% of those runs, and at 4 m/s it reaches 103% of its no-load speed.
- **Turning tracks poorly:** yaw error RMS reaches 0.80 at a 1 rad/s turn command.
- **The code is reconstructed:** the training launcher didn't save snapshots at this version, so the task files were rebuilt from file-history backups and checked against the run's logs and files. Function bodies, `train_legs_only.sh` and the job file are not covered by the config check.

## What changed from the run's original files

- Names, cluster paths and site settings were removed. The run names became `legs_v6w5` and `legs_v5lim`, in `register.py` and in both `agent.yaml` files, whose only changes are those name fields. The job files now read their site settings from environment variables and haven't been run in this form.
- Raw time series, PDFs and per-joint plots were left out of `eval/`. They total about 150 MB.

## Verification

`iterations/legs_v6w5/verify_cfg.py` rebuilds the task on this branch's shared code and compares it with `run/params/env.yaml`: 34 of 34 reward terms match, with wheel armature, wheel scale and curriculum also matching. A wrong run name produces 2 mismatches, as it should.

The same check on `iterations/legs_v5lim/` gives 31 of 31 reward terms matching. `env.yaml` is written once per launch, so this covers v5lim's final launch only.

## Checksums (SHA-256)

```
aaf251d99d1c41c81784c6d9364a68736e5decf385ab41bf6f61b5a9eb1ecd38  submission/final.pt
610d6636bc728b06e12ce491e213ff18391f7854438db40217d5d0ddca74cca4  submission/final_weights.pt
610d6636bc728b06e12ce491e213ff18391f7854438db40217d5d0ddca74cca4  run/model_2999.pt
e54baa5808e3b910e4a45d550014e62ca90dc8220342170b049bbb2ae1c91715  ../legs_v5lim/run/model_3999.pt
```
