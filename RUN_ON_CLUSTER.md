# PR #14 + RMA / ID Head: running on the cluster

Four jobs, one per variant (K = PR #14 re-run as the control, RMA, IDH, BOTH).
Each job replays PR #14's whole training chain for its variant, tests and picks
a checkpoint after every stage, composes the final policy and evaluates it.
What and why: `iterations/stride_rmaid/README.md`.

Login-node rules: only `qsub`, `qstat`, `tail`, `grep`, `bash launch.sh ...`.
No python, torch or tar there.

## 1. Upload

Unzip on your laptop, then copy the folder (not the zip):

```bash
rsync -a stride_rmaid/ <user>@<cluster-login>:~/flash/rmaid/repo/
```

## 2. Container

The same bundle the team's it21 and xt22 runs use (`isaac-go2w.sif` or
`xterra.sif`, `env/`, `tools/`). It needs mjlab 1.5.3 and rsl-rl, like PR #14.

```bash
cd ~/flash/rmaid/repo
export XT_BUNDLE=/path/to/that/bundle
```

## 3. Debug smoke (free queue, 30 min each)

```bash
bash scripts/stride_rmaid/launch.sh smoke
bash scripts/stride_rmaid/launch.sh status
```

Each job runs all 24 steps of its variant's chain with 2 training rounds per
stage and short tests. It must end with `chain complete`
(`analysis/rmaid/<variant>_smoke/chain.log`). The step durations it prints
give the time per training round on the cluster's GPU.

## 4. Full runs

```bash
WALLTIME=96:00:00 bash scripts/stride_rmaid/launch.sh run
```

About 4,440 training rounds per variant plus tests, adapter search and RMA
phase 2. Once the first stages finish, `chain.log` shows each step's
duration: set `WALLTIME` to 1.5 x the measured total for any re-submission.
A job stopped by its walltime continues where it stopped when submitted again.

## 5. Progress and results

```bash
bash scripts/stride_rmaid/launch.sh status
tail -20 analysis/rmaid/RMA/chain.log
```

Per variant, in `analysis/rmaid/<variant>/`:
* `state.json`: every step's picked checkpoint, test scores, whether PR #14's
  hand-over was used as a fallback.
* `final/final.pt`: the composed policy (same 360-in / 16-out contract as PR #14;
  runs in the backtester and DriveLab).
* `evaluation/`: PR #14's qualification (fine-step dashes, team dashes, terrain
  and surface suites).

Please send back `analysis/rmaid/*/state.json`, `chain.log`, `evaluation/` and
`final/`.
