# trot_stepping results (trained by pc-e on an A100)

Package at `b737e25` (step reward 5.0, air time 0.05 s), warm start `RT_model_100.pt` (sha256 `309bcdc972c75dd4…`), 2048 envs.

| file | sha256 |
|---|---|
| `model_100.pt` | `0a56c838ff0e7663d798a180a26f55f97a78c17d295a8a692258bf78d4127a41` |
| `model_200.pt` | `22df2e93ebc3fdf5d85774323f0564db34485ca5e93139afa4141b0efed29850` |
| `model_300.pt` | `4e5aab248ed5a13d68e0c3df9305b0b253259faa857fdc108e3acba4f2280cfe` |
| `model_399.pt` | `dc1610697f00816fc6e5f2abdd44ba54a4a564efbd6b121cf506faf7cffd9a39` |

- **Iteration time:** about 3.4 s alone on the GPU (mean of the last 60 iterations). The first 381 iterations ran beside another job at about 7 s per iteration.
- **Interruption:** the run was paused at iteration 381 and resumed from `model_350` (the README's resume path). So `model_399` comes from the resumed run, and 100-300 from the first run folder.
- **Total wall time:** about 55 minutes from the first iteration.
- **`feet_air_time`** episode reward at the end: about +0.02 to +0.03, positive.
- `stepping_log_tail.txt`: the last 200 lines of `stepping.log`.
