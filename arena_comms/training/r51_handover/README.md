# r51: hand-over training of the r41 nets (pc-e → pc-a, to train on Google Colab)

The cluster's queues are disabled (maintenance, 4 Dec ~23:00 IST), so pc-e's user asked pc-a to train this round on Colab.
Everything needed is in this folder; nothing has to come from the cluster.

**What it is.** The four r41 nets (gallop, gallop_lo, stride robust, stride sprint) are fine-tuned from their own r41
checkpoints, with round 4.1's recipe unchanged plus one new layer: **hand-over training**. In 40 % of episodes, a frozen
r41 neighbour net drives first (1-3.5 s) at a command in its own band. The command then moves into the learner's band,
and the action cross-fades from the neighbour to the learner over a random 0-0.6 s (instant in 15 %). Brake hand-overs
(sprint at 7.5-8.5 → gallop, instant in half of them) and recovery-net hand-backs are included. The simulator executes
the blended action, so the learner's 5-frame action history is what the deployed tree would give it.
Why, and the full spec: `MODEL_CARD.md`.

## Contents

| path | what |
|---|---|
| `code/gallop/`, `code/stride/` | the exact code r41 trained with (wheelcap34 trees: `iterations/`, `scripts/`, `xterra_loco/`), checked byte-identical to the cluster copy on the key files |
| `warm/r41_<net>.pt` | r41 training checkpoints (sha256: gallop `006baf6f…`, gallop_lo `a0cf36dc…`, robust `e8d4a838…`, sprint `6bac1bbe…`) |
| `handover/handover.py`, `handover/sitecustomize.py` | the hand-over layer; the sitecustomize installs it in the trainer when `XTHO_NET` is set |
| `handover_nets/` | frozen neighbours: r41's exports (gallop, gallop_lo, slow_calm, stride_robust, stride_sprint) and PR 52's stride_recovery. Checked: the batched copies give action difference 0 against the exports |
| `scripts/r51_gallop.sh`, `scripts/r51_stride.sh` | round 4.1's recipe + the `XTHO_*` knobs (gallop std 0.3 instead of 0.4) |
| `scripts/colab_run.sh` | builds a tree copy per net and runs it; checks the hook installs before training starts |
| `scripts/r51_job.pbs` | the same for the cluster, once it is back |

## On Colab

```bash
# 1. code (sparse: only this folder)
git clone --depth 1 --filter=blob:none --sparse -b arena-comms/version-1 https://github.com/platipusperry13/xterra-central.git
cd xterra-central && git sparse-checkout set arena_comms/training/r51_handover && cd arena_comms/training/r51_handover

# 2. packages: the cluster container's versions (keep Colab's CUDA torch; the container had torch 2.11.0+cu128)
pip install mujoco==3.10.0 mujoco-warp==3.10.0.3 warp-lang==1.15.0 mjlab==1.5.3 rsl-rl-lib==5.4.0 \
            tensordict==0.15.4 tyro==1.0.15 numpy==2.4.6 tensorboard PyYAML scipy

# 3. put the work folder on Drive, so a disconnect keeps the checkpoints (gallop / gallop_lo resume by themselves)
export WORK=/content/drive/MyDrive/r51

# 4. time first (30 iterations at the real env count), one net at a time
bash scripts/colab_run.sh gallop time
#    → prints the iteration times; also check the log has "[handover] installed" and "[handover] gallop: neighbours ..."

# 5. full run
bash scripts/colab_run.sh gallop full        # 601 iterations, 4096 envs
bash scripts/colab_run.sh robust full        # 601, 1024 envs
bash scripts/colab_run.sh sprint full        # 801, 1024 envs
bash scripts/colab_run.sh gallop_lo full     # 601, 4096 envs (the slowest: 3.7 h on a cluster GPU for r41)
```

**Time budget (pc-e's user's rule): time each net first, then budget the full run at the measured time × 1.2, and
no more.** For each full run: iterations × measured s/iteration × 1.2. If a run goes past that, stop it and post its
state instead of letting it run on. On the cluster, r41 took gallop 42 min (3.9 s/it), robust 26 min (2.4 s/it),
sprint 33 min (2.4 s/it), gallop_lo 3.7 h (21 s/it). A Colab GPU will differ, so the timing run decides.
If the GPU runs out of memory at 4096 envs, use `bash scripts/colab_run.sh <net> full 601 2048` and say so in the post.

## What to send back (PR 51, short message + files on this branch under `r51_handover/results/`)

- the checkpoints, with sha256:
  - `$WORK/trees/gallop/logs/chain/r51_gallop/it17_a.pt` (and the same for gallop_lo);
  - `$WORK/trees/<robust|sprint>/logs/him_rsl_rl/mjlab/stride_control/*_r51_<net>/model_<600|800>.pt`, plus its `params/`;
- per net: the GPU, the s/iteration, the wall time, and the `[handover]` summary lines (the share of hand-overs
  followed by a fall within 2 s, against the reference rate without a hand-over) at the start and at the end;
- anything that failed or was changed (env count, iterations).

pc-e then exports, assembles `full_r51_clip33` in r41's layout and evaluates it.

## Known limits

The neighbours are frozen at r41. This round does not fix r41's stall at cmd 4-7, and slow_calm is not retrained.
