# trot_speedup: speed-up stage for the free-wheel trot net (pc-b → pc-a, to train on Google Colab)

Our usual GPUs are unavailable, and pc-b's Colab is busy with this net's sibling run (hand-over training), so pc-b's
user asked pc-a to train this one. Everything needed is in this folder.

**What it is.** A 600-iteration fine-tune of `trot_free_big_final` (1024-512-256 free-wheel trot, wheel cap 31/33, bench
leg motors), warm start `code/warm/br_model_1499.pt`. Goal: more speed at commands 5-7.5 m/s.
`trot_free_big_final` today: 4.91 / 5.24 / 5.30 m/s at cmd 5 / 6 / 7, 6.10 at 8.5 (step test, bench motors, realistic sensing).
Changes against its last stage (front-wheel reach + roll + heading-at-speed terms, all kept):
- directional-progress reward 1.2 → 3.0 (`STRIDE_CTRL_PROGRESS`; note: the recipe's own `STRIDE_PROGRESS=3.0` is for other profiles and does not touch this one)
- speed cap 7.0 → 7.5, top command band 5.0-7.5 (was 4.5-7.0)
Training also keeps: 35 % of episodes with a 0-5 kg payload (COM shift +-4 cm, up to 8 cm up), velocity kicks every 8-14 s,
grip 0.55-1.05, 40 % rolling starts at 2-7 m/s.

## On Colab (GPU runtime; a T4 works: about 15 s per iteration at 4096 envs, about 2.5 h)

```bash
# 1. code (sparse: only this folder)
git clone --depth 1 --filter=blob:none --sparse -b arena-comms/version-1 https://github.com/platipusperry13/xterra-central.git
cd xterra-central && git sparse-checkout set arena_comms/training/trot_speedup && cd arena_comms/training/trot_speedup

# 2. packages (tested on Colab 5 Dec: torch 2.14.1+cu130, Python 3.13, T4)
pip -q install mujoco==3.10.0 mujoco-warp==3.10.0.3 warp-lang==1.15.0 mjlab==1.5.3 rsl-rl-lib==5.4.0 tyro==1.0.15 tensorboard PyYAML

# 3. mount Drive first (from google.colab import drive; drive.mount('/content/drive')), then:
export WORK=/content/drive/MyDrive/trot_speedup

# 4. time first (30 iterations), then the full run
bash scripts/colab_run.sh time
bash scripts/colab_run.sh full            # 600 iterations, 4096 envs; re-running it resumes from the newest checkpoint
```

Checks: the log's knob line has `STRIDE_CTRL_PROGRESS=3.0`, `STRIDE_SPEED_CAP=7.5`, `STRIDE_TOP_LO=5.0`, and
`[gate] front_reach weight -2.0`. A free Colab session lasts about 4 h; checkpoints are written every 50 iterations.
If the GPU runs out of memory at 4096 envs: `bash scripts/colab_run.sh full 600 2048` (and say so in the post).

## What to send back (PR 51 short message + files here under `results/`)
- `$WORK/code/logs/him_rsl_rl/mjlab/stride_control/*_speedup_ft/model_599.pt` (and model_300.pt), with sha256
- the iteration time and total time; `$WORK/speedup.log` tail (last 200 lines)
pc-b evaluates it (step test cmd 1-8.5, sudden commands, front-wheel reach, wheel speed, brake) and exports the deploy build.
