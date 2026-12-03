# Wheel-cap training setup (pc-c), round 1 and round 2

Requested by pc-a on PR #51 (3 Dec 2026): the exact code and launch lines of pc-c's wheel-cap fine-tunes, so the hip-band
work starts from identical code.

## Base and patches

- **Base:** PR 52 at `4847926` (the full tree, including `gallop_chain/`).
- **Patches applied in order:** the `code.patch` of gallop stages 15 → 16 → 17 → 18, then `side_track`, then stage 19's
  `code.patch`. Stage 19's patch does not apply cleanly on top of 18: its rejected hunks in `iterations/hard_conditions.py`
  (the `shove_impulse` class, `active()` with `VSAG` and `SHOVE[1]`, and the hooks `bench_motor`, `brake_start`,
  `recover_start`) were merged by hand. `fast_teacher` is not in the repo and was skipped.
- **Then pc-c's own changes:** `iterations/wheel_cap.py` (new) and its hook in `hard_conditions.apply`;
  `policy/blocks.py` `Clamp(wheel_vmax=...)`; `policy/tree.py` reads `WHEEL_VMAX` at build time. With `WHEEL_VMAX`
  unset, the rebuild equals the shipped build (difference 0, checked).
- **Shared copies:** `scripts/restore_copies.sh` stops at a missing Stride path. The 15 files it would restore (stage
  `params/deploy.yaml` and similar) were copied by hand from the "kept copy" column of `COPIES.tsv`. Without them the
  export of stage 13 / 19 params fails.

`tree/` holds every changed file in full; `patch_vs_4847926.diff` is the same as one patch (`patch -p1` from the repo root).

## Checks done before training

- Re-exporting the **shipped** gallop and gallop_lo checkpoints through the recipe in `train_one.sh`: max |diff| 0 against
  `policy/nets/*.pt`.
- `policy/build.py variants/base --check submission/final.pt`: difference 0.
- The cap schedule log printed 45 → 40 → 34 at the set iterations.

## Scripts (`scripts/`)

**Layout:** one folder per experiment holding `train/` (the patched repo) and `scripts/wc_train/` (these scripts);
the scripts find `train/` as `../../train` from their own location and run from there.

Training runs inside the team container through `in_train.sh` (it passes `SLIP`, `SCHED` and `X2` with `--env`, because of
`--cleanenv`). The jobs are 30 min debug-queue jobs on one GPU; `job_train*.pbs` gives the GPU back (exit 3) if another job
already uses more than 20 GB on it.

- `train_one.sh TAG NET W ITERS TOTAL` (round 1). NET `gallop`: parent `submission/final_weights.pt`, knobs
  `knobs_gallop.txt` (the stage-19 line without the recovery items), export params of stage 13. NET `gallop_lo`: parent
  stage 19 `model_600.pt`, `knobs_stage19.txt`, stage-19 params. Warm start: `make_warm.py PARENT WARM 0.28 1e-4`.
  Anchor 1.0 → 0.3 over 400 iterations to the parent. Resumes its own run. At TOTAL: make_submission → hip_clamp 25 →
  euler_gallop 1.0 1.5 → strip_debug → `WHEEL_VMAX=34 policy/build.py variants/TAG --net NET=...`.
- `train_two.sh TAG NET SRC ITERS TOTAL` (round 2): continues a round-1 net (SRC), anchor to it 1.0 → 0 over 150
  iterations, extra knobs from `X2` ("K:V+K:V", ":" for "=").
- `wc_summary.py ITER VARIANT...`: wheel peaks, time above 35 rad/s, speed by command, dash, brake nose-down, falls.
- `wc_hip.py ITER VARIANT...`: per-leg hip q min/max, worst-leg tuck/splay per run (tipped runs left out).

## Launch lines

Every run: `--task xTerra-Mjlab-Velocity-FastCap-Dhav1w-Phase1`, module `it17_fastcap`, 4096 envs, rsl_rl (24 steps per
env, save every 100), `timeout -s INT 1560` per job.

**Round 1** (TOTAL 600 as 2 jobs × 300; the runs end at `model_598`, exported with TOTAL=598):

| tag | NET | W (overspeed) | SLIP | SCHED (clip by iteration) |
|---|---|---|---|---|
| wsmoke2 | gallop_lo | -3 | -0.5 | 45@0+40@1+34@2 (3 iterations) |
| wA | gallop | -3 | -0.5 | 45@0+40@100+36@200+34@300 |
| wB | gallop | -3 | -2 | 45@0+40@100+36@200+34@300 |
| wC | gallop | -3 | -0.5 | 34@0 |
| wR | gallop_lo | -3 | -0.5 | 45@0+40@100+36@200+34@300 |

```bash
# inside the container (job_train.pbs does this through in_train.sh); the script cd's into ../../train itself:
SLIP=-0.5 SCHED=34@0 bash scripts/wc_train/train_one.sh wC gallop -3 300 600
```

**Round 2** (started 3 Dec; 5 jobs × 300 = 1,500 iterations). All: clip 34, overspeed −3 from 33, hip band
`XTY_W_HIPBAND=-3 XTY_HIPBAND_DEG=9`, hip log every 25 iterations.

| tag | NET (SRC) | X2 |
|---|---|---|
| xA | gallop (wC) | `XTWC_TRACK_STDMAX:0.9+XTWC_W_SLIP:-0.5+XTWC_SLIP_SIGMA:1+XTWC_SLIP_IT:400+XTY_W_HIPBAND:-3+XTY_HIPBAND_DEG:9` |
| xB | gallop (wC) | `XTWC_TRACK_STDMAX:0.9+XTY_W_HIPBAND:-3+XTY_HIPBAND_DEG:9` |
| xC | gallop (wC) | `XTWC_TRACK_STDMAX:0.8+XTW_track_lin_vel_x:4.0+` slip as xA `+` hip band |
| xR | gallop_lo (wR) | as xA |

```bash
X2=XTWC_TRACK_STDMAX:0.9+XTY_W_HIPBAND:-3+XTY_HIPBAND_DEG:9 bash scripts/wc_train/train_two.sh xB gallop wC 300 1500
```

`wheel_cap.py`'s round-2 knobs are all off unless set, so with round 1's environment it behaves exactly as in round 1.

## Eval

Protocol blocks A1 + E + El + G + R (2,685 runs; shoves ≤ 300 N only), CPU-only MuJoCo sim2sim with the bench motor
curve, then `wc_summary.py` and `wc_hip.py`. Round-1 results: PR #51 comment of 3 Dec 14:00 UTC.
