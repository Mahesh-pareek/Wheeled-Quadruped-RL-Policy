# Reconstruction procedure: PR #28 (speed bands v2) and its optional stability alternative

Source: `speed-bands/version-2` @ `ce57ef09833138d0d3e7a1aa7b2d8925baeb2b78`, extracted in `tree/`. The head commit adds
the optional Stride stability alternative under `policy/alternatives/stride_stability_v1/` (research name
`speed_preserve25`). Its author is a team member, not the speed-bands owner. Sources:
- the alternative's READMEs and `02_source/provenance.json`;
- the two answer sets of 29 Nov (`docs/final_submission/author_answers/PR28_Questions_Answered_2026-11-29 copy.pdf`
  from the alternative's author, `answers_speed_bands_v2_v3.md` from the speed-bands owner);
- the checks run on 29 Nov in parts A and B.

## The default submission is unchanged

`git diff --name-only 894a4f8 ce57ef0` (the alternative's baseline commit → head) touches only
`policy/alternatives/stride_stability_v1/**` and four documentation files (`NAVIGATING_ACROSS_REPOSITORY.md`,
`README.md`, `outer_policy_training/stride_v3/README.md`, `policy/README.md`). `submission/`, `policy/nets/`,
`policy/{tree,blocks,build}.py` are untouched. `provenance.json` records `"default_submission_changed": false`. Checked
29 Nov.

## 0. Prerequisites

| Item | Value |
|---|---|
| Inference rebuild | Python venv with torch 2.13.0, PyYAML. Verified on macOS arm64, torch 2.13.0, MuJoCo 3.10.0 |
| Alternative's evaluation | PR #22 back-tester @ `4cca37f2af62af951bae3a9d9590dd941a06e661`, team suites / scenes @ `72c60b2dc742cdf9e3abd6c0fd61d5db6f5723b8`, 0.5 ms RK4, impratio 100, plus four measured-motor override files (`03_results/reproduction/`) |
| Default's evaluation | the speed-bands arena, MuJoCo RK4 at 5 ms, impratio 100; evaluator commit not recorded |
| Alternative's stop training | 2,048 envs, 300 PPO updates, seed 57155, 2.5 ms physics, 20 ms policy step |

## A. Default submission: rebuild and verify (verified 29 Nov)

```bash
cd tree
bash scripts/restore_copies.sh                 # restore stored-once gallop records (read COPIES.tsv first)
python -I policy/build.py <out> --check submission/final.pt
# built <out>/final.pt: 2,958,726 parameters, variant {}
# max action difference vs submission/final.pt over 3,072 stateful steps: 0
```

| File | sha256 |
|---|---|
| `submission/final.pt` | `11b37a799a5ca75397038eb6f5d21e2289b1e1b2ce532fa9f18a46bb8273a662` |
| `submission/final_weights.pt` (gallop stage 14 model_1200) | `88b8a65a3ed8440774599a70d00b1379b5489c299a862b47e31859349c1284ab` |
| `submission/deploy.yaml` | `f230fa8fa4c1ccf98a14efca31ac3cb682fdfbd1e680569513e2ac5be6dbe894` |

Default network training (summary; full stage records in `gallop_chain/` and `outer_policy_training/`):
- **Gallop**: `gallop_chain/stages/01–14` with `scripts/chain/chain_stage.sh`, as PR #37 but without the sideways
  knobs. Stage 14 (pushes 1.6 → 2.0 m/s, parent `13_pushes_1p6/model_2400.pt`, 1,201 it) trained with a payload bug:
  inserting `motor_supply` separated `payload_heavy_corner` from its `@requires_model_fields(...)` declaration, so all
  envs shared one payload mass and CoM. No corrected stage 14 exists. Export `make_submission.py … gallop --sym 0 --vx 8.5`.
- **Slow nets**: `slow_calm.pt` = spikepush600 (`outer_policy_training/slow_net/01–05`, export
  `--add_gI 12 --vx 7.0`, mirror weight 0.5); `slow_shove.pt` = hh400 (`policy/training/slow_shove_01/02`).
- **Stride v3 nets**: split of the release (`policy/split_stride.py`).
- **Clamp constants**: `python -I policy/clamp_consts.py`.

## B. Optional stability alternative: rebuild and verify (verified 29 Nov)

The supported route rebuilds from the exported actors. The training snapshot (part C) is provenance, not a standalone
retraining environment.

```bash
cd tree
python -I policy/alternatives/stride_stability_v1/02_source/build.py <out>
# writes <out>/final.pt, <out>/deploy.yaml, <out>/rebuild_check.json
# rebuild_check.json: stateful_replay_steps 3072, max_action_difference 0.0, shared_network_hashes_checked 13,
#   reference_sha256 a4a5828e…ff82, rebuilt_sha256 8780b6c8…728b (archive bytes differ; actions match)
```

`build.py` first checks every input against `02_source/provenance.json`. The 3,072-step sweep is 6 episodes × 512 steps:
- forward commands ramping 0 → 9 and 9 → 0 m/s;
- a sideways 0.4 episode and a yaw 0.5 episode;
- reverse −0.8 from step 400 in episode 4;
- small random observation noise.

Inputs (all hashes match `provenance.json`, re-checked 29 Nov):

| Input | Path | sha256 |
|---|---|---|
| moving actor | `02_source/actors/moving_control.pt` | `6469b1ba5ee2e9212f1d750d296cb582e698dbb8e9e14b7209d6925cc50e2c9b` |
| stop actor | `02_source/actors/stop_control.pt` | `952a92dbd7d43b6970277efe40f15ece60dae5817a5930a474a8a7a3abb3bd76` |
| 13 shared networks | `policy/nets/` (all except `stride_nominal.pt`, which the alternative does not use) | as `policy/nets/SHA256SUMS` |
| clamp constants | `02_source/clamp_consts.json` | byte-identical to `policy/clamp_consts.json` |
| tested model | `01_policy/final.pt` | `a4a5828e3f5fa54f6e9a9895ab30f3c107a2983aa1b51c698197f9f8982aff82` |
| contract | `01_policy/deploy.yaml` | byte-identical to `submission/deploy.yaml` |

## C. Alternative's actors: provenance

| Actor | What it is |
|---|---|
| `moving_control.pt` | the earlier fine-tuned nominal control actor carried into the transition research branch (not the default's `stride_nominal.pt`) |
| `stop_control.pt` | the corridor control checkpoint `v57_corridor299` (`6f47d267444dd3ecf2df81ad63a44009b4308bcc01f399814e41627d3e2df7b6`) continued for 300 PPO updates, exported |

Stop training (`04_training/README.md`):
- Corridor arm, severity motor objective, `STOP_TRAINING=1`, seed 57155, 2,048 envs, 300 updates.
- Episodes extended to 26 s, with zero-command stopping from 22 to 26 s.
- Loaded transition lanes: 5 kg, payload centre offsets up to ±7 cm in x / y, height offset 17 cm; 186,846 loaded stop
  steps recorded.
- Motor, joint-limit, orientation and control penalties kept.
- Selected checkpoint iteration 299: `04_training/stop_training_checkpoint.pt`
  (`f83979082e70d7fe2160b35ee2142b69864c7c54d7bd74dfa9f8b7fb7a46551c`).
- Code: `04_training/iterations/motion_control/` (curriculum, commands, rewards, events, runner) and
  `04_training/scripts/motion/` (launch and export).

Do not run the historical launcher in the default checkout. It needs the original parent checkpoint, the aligned actor
and the inherited training runtime, none of which are in the PR. `export_stop.py` describes the historical
pinned-template export; it is not the portable builder. A retrain would reproduce statistically at best.

## D. Re-evaluate the alternative

Replay `03_results/reproduction/matched_case_manifest.json` with local paths substituted, each policy's own
`deploy.yaml`, and the four measured-motor overrides. Do not assume every case has identical settings. The realistic
cases include a 5 ms action delay; both plateau and mirrored braking were checked. The author's recorded results:
- 72/84 safety passes against 52/84 for the default (baseline `894a4f8`); every default-passing case still passed.
- Full mission success 15/84 against 12/84.
- Four 60 s runs: 5.58–5.68 m/s unloaded, 5.88–5.94 loaded.
- Remaining: one sprint-stop collision, sand / stair failures, tracking error, motor excess.

These are development cases, not the 4,640-run arena and not independent statistical trials.
