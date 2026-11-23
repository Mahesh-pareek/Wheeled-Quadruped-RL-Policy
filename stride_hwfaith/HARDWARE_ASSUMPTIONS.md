# Hardware assumptions: training vs backtester vs latest organiser info (23 Nov 2026)

Sources: WhatsApp (18, 19, 21, 22 Nov), organisers' 22 Nov session notes, docs/teamwork reports, `dhav1w_constants.py`.

| # | Assumption | Latest info | Training (`iterations/stride_control`) | Backtester (`external/pr22`) | Status |
|---|---|---|---|---|---|
| 1 | Leg motor torque-speed law | Bench P50 (21 Nov): hip/thigh τ = min(38.71, 53.34 − 0.9759ω − 0.04997ω²), 0 at 24.3 rad/s; knee ×2 torque, ÷2 speed. Evaluator sim keeps the linear law 40 / 19.03 (knee 80 / 9.52), which is weaker at speed | `STRIDE_HW_LAW` / `STRIDE_HW_LO`: per-episode blend towards the P50 linear fit (65.32 / 24.3 / 38.71) | `XT_ACT_LAW=p50`: exact quadratic | Updated. Selection gate is now `real_p50` (realistic sensing + P50) **and** `real` (evaluator law) |
| 2 | Braking quadrant | Unmeasured ("no curve for braking") | DC law: full effort while braking | flat at the 38.71 plateau | Assumed; same in both |
| 3 | Joint speed | Organisers 21 Nov: "should not exceed corner speed", ~10 % tolerance → 10.9 rad/s hip/thigh, 5.4 knee (0.57 × sim no-load) | `joint_speed_margin` onset now `STRIDE_SPEED_MARGIN_FRAC` (default 0.9) | `summ.py` column `corn` = peak / corner | Every policy (ours, PR #17, #26) runs 2.4–5× corner. Round 1 arm i (hard) and round 2 arm c (soft) test the limit |
| 4 | Joint position limits | 18 Nov: outputs not clipped, joints at their stops get derated on hardware (not simulated) | targets may exceed range | `joint_limit_violation_max_rad` → `summ.py` column `lim` | Monitored; 0.07–0.19 rad overruns, larger on P50 |
| 5 | Self-collision | Notes: "self-collision distance, no specific min dist" | strict leg↔base contact termination | `self_collision` failure | On P50, thigh↔trunk-corner contact is the main failure |
| 6 | Impact | < 4000 N | — | contact `peak_normal_N` (`Fpk`) | ≤ 2630 N everywhere |
| 7 | Control rate / compute | 50 Hz, RPi 4B, history ≤ 50 | decimation 8 × 2.5 ms = 20 ms; history 6 | 20 ms | Router package 2.24 M params, 0.79 ms/step on Mac (1 thread) → est. 8–16 ms on RPi 4: fits, small margin |
| 8 | Observations | `num_one_step_obs` 60, no privileged info | 60 | checked in every package's deploy.yaml | OK |
| 9 | Sensors | Not characterised (sensors_hardware.json is an engineering guess) | IMU filter τ, gyro bias 0.02, delay ≤ 4 physics steps | Mahony, 5 ms delays, hardware noise json | Assumed |
| 10 | Wheel contact | Backtester floor condim 6, rolling 0.01 | wheels condim 6, friction (0.8, 0.02, 0.01) | same | OK |
| 11 | Wheel motor curve | Not measured | sim law 14 / 45 | sim law | Assumed |
| 12 | Terrain | No stairs; "curvy/rocky ???"; friction testing | mixed surfaces level 0.7 | grass/tussock/marble/wet/roots/curb/slopes | Grass, tussock and curb are where P50 self-collisions remain |
| 13 | Battery sag / heating | Not specified | none | none | Assumed full voltage |

## Read-out columns (`summ.py`)
safe, vx (unsafe = 0), top2s, sat, satW, calf (/ sim no-load), **corn** (/ P50 corner), **lim** (joint stop overrun, rad), hip, zhf, Fpk, cot, tilt, yaw, vy, fails.

## Efficiency
- Training is collection-bound: 1.90 s of 1.99 s per iteration at 1024 envs on an A100-80GB. Measured: 1024 envs 12k samples/s, 2048 20k, **4096 32k** → round 2 uses 4096 (2.6× samples per GPU-hour).
- Kernel compile (~20 min) happens once per iteration folder; later jobs reuse the cache.
- Back-test: 35–60 s per suite on 16 workers; it is not the bottleneck. `summary.csv` is written incrementally, so wait for `[backtester] output:` in the run log.
