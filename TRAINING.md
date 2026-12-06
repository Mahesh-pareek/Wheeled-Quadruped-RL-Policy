# Training from scratch: `train.py`

`train.py` trains every network behind `submission/final.pt` in order, exports each one with the recipe in
`final_policy/README.md`, and builds `final.pt` with `final_policy/build.py`. Each stage warm-starts from the real
output of the stage before it. `training_manifest.yaml` lists every step:

- the stage folder;
- how its code tree is built (the copies, patches and tree scripts the stage's `STAGE.md` names);
- the files put in place (warm starts, banks, teachers);
- the warm-start preparation;
- the command, with its knobs read from the stage's `STAGE.md` code block or the run's printed knob line;
- the checkpoint it picks;
- the stored checkpoint, with its sha256.

## Running it

From the repository root, in the project's training environment (CUDA, mjlab and the packages in `requirements.txt`):

```bash
python train.py --list              # stages, status, warm starts, recorded run times
python -I train.py --dry-run        # check everything below without training (no GPU needed)
python train.py                     # everything, into ./train_out
python train.py --out /data/run1 --device cuda:1 --num-envs 2048
python train.py --only gallop,gallop_sprint          # some networks (also: export, assemble)
python train.py --from gallop/14 --to gallop/18      # a range of steps (id, id prefix or a unique part)
python train.py --steps export,assemble              # exports and the build from the outputs already in --out
python train.py --use-stored-checkpoints             # train nothing; export the stored checkpoints and build
```

Each step writes only to `<out>/<network>/<stage>/`:

- `tree/`: the code tree it ran in;
- `console.log`: the step's full console output;
- `output.pt`: the checkpoint it picked;
- `step.json`: the commands, environment, knob lines and output sha256.

Each step also follows these rules:

- **Skipping:** a step whose `output.pt` exists is skipped. `--force` reruns it.
- **Interruptions:** an interrupted stage reruns in its existing tree, where `chain_stage.sh` and `gate_stage.sh` resume
  their own run.
- **Missing outputs:** a step whose input is not in `--out` (with `--from`, or a gap) uses the stored checkpoint and says so.
- **Repository copies:** `train.py` restores the copies the repository stores once (`scripts/restore_copies.sh`) and
  removes them again when it ends.

## Order

The order is fixed by the dependencies. The Stride recipes start from gallop stage 13, the wheel-limit rounds from
gallop 18/19, the Stride nets and slow 12/13. Round 5.1's hand-over neighbours are the round 4.1 exports. The
trot-gallop chain's sprint teacher is the exported sprint net.

| # | network | steps | stages | starts from |
|---|---|---|---|---|
| 1 | gallop (`gallop_chain/stages`) | 01-19 | 19 | scratch (legs-only trainer), then `chain_stage.sh` |
| 2 | gallop_robust (`multi_net_policy_training/gallop_robust`) | 1 | 1 | gain-12 export of gallop 13 |
| 3 | gallop_sprint (`multi_net_policy_training/gallop_sprint`) | 01-02 | 2 | gain-12 export of gallop 13 |
| 4 | slow_net_sideways | 01-13 | 13 | scratch (legs-only), then `stage_rolling.sh` from 08 |
| 5 | wheel_limit_chain: rounds 3, 4, 4.1 of the six nets | | 14 | gallop 18 / 19, robust, sprint 02, slow 12 / 13 |
| 6 | exports: round 4.1 neighbours, slow calm | | 5 | |
| 7 | wheel_limit_chain: round 5.1 hand-over (gallop, gallop_lo, robust, sprint) | | 4 | round 4.1 |
| 8 | exports: gallop, gallop_lo, shove, robust, sprint | | 5 | |
| 9 | tilt_estimator: rounds 1-3, then its export | | 3 | DAgger data from the back-tester |
| 10 | trot_gallop_chain | 01-14 (09a, 09b) | 15 | scratch (`gate_stage.sh locked`) |
| 11 | export trot-gallop, build `final.pt` | | | |

There are 71 training stages in all (one per stage folder, and the tilt estimator's three checkpoints), 12 exports and
the build.

**Recorded run times** (the trot chain's logs; the other stages kept no wall times):

| trot-gallop stage | run time |
|---|---|
| 04 | 2:17:58 |
| 05 | 1:03:11 (the log stops at iteration 613) |
| 06 | 0:42:01 |
| 07 | 0:54:37 |
| 08 | 0:29:29 |
| 09a | 0:52:42 |
| 09b | 0:53:41 |
| 10 | 1:11:12 |
| 11 | 0:46:30 |
| 12 | 0:16:49 |
| 13 | 0:17:19 |
| 14 | 0:05:43 |

Each step has a status in the manifest: `exact`, `caveat` or `gap`.

**`exact`:** the command, code, knobs and warm start are all recorded in the repository.

**`caveat`:** the step runs as recorded, with one stated difference.
- **Recipe stubs:** the trot-chain and Stride-recipe stages read a recipe file (`warm/<recipe>_experiment.json`) that is
  not stored. They get an empty one, plus the complete printed knob line in the environment. `gate_stage.sh` skips
  recipe keys already set and passes every `STRIDE_`/`GATE_` variable, so the knob set is the same.
- **Recorded banks:** the hand-over and hand-up banks are used as recorded.
- **Slow rolling tree:** stages 08-13 run in the `slow_net/05` tree. `train.py` builds it with the same file lookup and
  `TREE.sha256` check as `slow_net/rebuild_tree.sh`, in Python, so the build does not depend on the shell. Two files
  differ from its `TREE.sha256` at this commit: `iterations/it14_hwlimits/rewards.py` and
  `scripts/sim2sim_mujoco_dhav1w.py`. A file the lookup cannot find stops the build.
- **Round 5.1 neighbours:** the frozen neighbours are this run's round 4.1 exports. Version 7's files are not stored, so
  they cannot be compared. `run_round5p1.sh` always trains on `cuda:0`.
- **Resumed runs:** two wheel runs were cut and resumed. Here they train in one call.
- **Tilt round 3:** the training is unseeded.

**`gap`:** the step cannot be reproduced from the repository. `train.py` uses the stored checkpoint (and says so), and
the next stage trains from it. The manifest keeps the documented command for each.
- **gallop 19:** its `code.patch` does not give a working tree. Applied alone, its hooks import modules it does not
  add. On top of stages 15-18's patches it does not apply.
- **slow_net_sideways 01-07:** the sideways-tracking hook is described in prose only. `side_track.patch` does not apply
  to the slow trees, and the edited files are not stored.
- **tilt_estimator rounds 1-2:** there is no exact training command. Their stored checkpoints drive the DAgger data of
  rounds 2-3.
- **trot_gallop_chain 01-03:**
  - 01 needs Stride's control recipe file, which is not stored.
  - 02 and 03 list their knobs only as "stage 01's / 02's set, plus", and have no recorded environment count or
    widening seed.
- **Stride recovery and grip classifiers:** released with Stride v3, with no training record. They are stored nets
  in the build.

## What `--dry-run` checks

It trains nothing and needs no GPU. It runs one helper process at a time.

1. **Manifest links:** every warm start and input names an earlier step, and every stage has its fields.
2. **Stage counts:** the training steps per network match the stage folders.
3. **Stored checkpoints:** each is present, and its sha256 matches the one recorded in `STAGE.md` and `history.yaml`.
4. **Knob lines:** every knob line parses as `KEY=VALUE`. Every `warm/` or `logs/warm/` file that a knob line or command
   names is put in place, or made by a pre-step.
5. **Code trees:** every distinct tree is built in a temporary folder. This covers the copies, `git apply` of every
   patch, `build_tree.py` and the slow-net tree rebuild. The dry run passes in a fresh clone (it restores the
   stored-once copies itself).
6. **Entry points:** every training, pre-step and export script exists in its tree.
7. **Task registration:** the task module is imported in every tree, with the stage's knobs set, `CUDA_VISIBLE_DEVICES`
   empty and `PYTHONPATH` set to the tree. The task must then be registered with mjlab. `--skip-imports` leaves this
   check out.

## The build

`assemble/final` runs:

```bash
python -I final_policy/build.py <out>/assemble/final --net <name>=<export> ... --check submission/final.pt
```

It builds with the eight trained nets and prints the largest action difference from the shipped file. It then runs
`optimize_pi.py`, the Pi 4B step. That step's bytes depend on the torch version.

`--use-stored-checkpoints` checks the export recipes against the shipped file. `--compare-nets` adds an `eqcheck.py`
of each exported actor against `final_policy/nets`.
