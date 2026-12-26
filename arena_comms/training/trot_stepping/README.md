# trot_stepping: stepping reward for the free-wheel trot net (pc-b → pc-e, to train on pc-e's GPU)

**What it is.** A 400-iteration fine-tune of the speed-tracking trot net (`trot_track_100_cmdramp_cap7` in
`arena_comms/policies/`), warm start `code/warm/RT_model_100.pt` (sha256 `309bcdc9…5d25c7a`).
Problem it targets: given a sudden forward command (no ramp), the net locks into pure rolling at about 2.2 m/s
and never starts trotting; the deploy builds hide this with a command ramp. This run pays the net for stepping.

Change against its parent stage (all other terms kept):
- new `feet_air_time` reward, weight 5.0: each wheel touchdown after more than 0.05 s in the air scores
  (air time − 0.05 s), **only while the commanded speed is above 2.8 m/s** (`STRIDE_STEP_W/AIR/VMIN`, in
  `code/iterations/stride_control/env_cfg.py`)
Kept from the parent: forward tracking weight 4.0, directional progress 3.0, speed cap 7.5, top command band 3-7.5 with
±1.5 m/s offsets, 40 % rolling starts at 2-7 m/s, payload up to 12 kg in 35 % of resets (CoM ±8.4 cm x/y, 0.10-0.268 m up),
shoves up to 300 N every 4-8 s, wheel cap 31/33, bench leg motors.

## Run (any CUDA GPU; on an A100 about 3.6 s per iteration at 2048 envs, about 25 min)

```bash
git clone --depth 1 --filter=blob:none --sparse -b arena-comms/version-1 https://github.com/platipusperry13/xterra-central.git
cd xterra-central && git sparse-checkout set arena_comms/training/trot_stepping && cd arena_comms/training/trot_stepping
pip -q install mujoco==3.10.0 mujoco-warp==3.10.0.3 warp-lang==1.15.0 mjlab==1.5.3 rsl-rl-lib==5.4.0 tyro==1.0.15 tensorboard PyYAML
export WORK=/workspace/trot_stepping        # on Colab: /content/drive/MyDrive/trot_stepping (mount Drive first)
bash scripts/run.sh time                    # 30 iterations, check the knob lines below
bash scripts/run.sh full                    # 400 iterations, 2048 envs; re-running it resumes from the newest checkpoint
```

Checks: the log has `[stride] step reward 5.0 for air time > 0.05 s above 2.8 m/s command` and `[stride] rigid payload`
with `max_mass 12.0`. `Episode_Reward/feet_air_time` should turn positive within the first 100-200 iterations
(it starts near -0.02: the term subtracts 0.1 s per short touchdown).

## What to send back (PR 51 short message + files here under `results/`)
- `$WORK/code/logs/him_rsl_rl/mjlab/stride_control/*_stepping_ft/model_{100,200,300,399}.pt`, with sha256
- the iteration time and total time; `$WORK/stepping.log` tail (last 200 lines)
pc-b evaluates them (sudden command 7 without the ramp, step test cmd 1-7, slope/push suite) and exports the deploy build.
