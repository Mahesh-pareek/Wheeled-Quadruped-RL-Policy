# Sim-to-real risk register: PR #27 against this PR (riskfix rounds 1–4, 27 Nov 2026)

Every risk we found in PR #27's videos, what we changed in training to address it, and what the shipped
`submission/final.pt` (sprint s3 + baseline b6) measures now.

**How the numbers were made:**
- Films use PR #22's back-tester at the organisers' physics, seed 42, on the 7-case risk suite
  (`eval/suites/risk.json`), driven by the full package (router, ramp, both networks).
- "ideal" means perfect sensing. "real" means Mahony attitude estimation, 5 ms delays and the hardware sensor-noise model.
- Raw read-outs are in `eval/risk_film/` (`eval/risk_report.py`; `--table` gives the one-line-per-case table). The safety counts come from the 21-case suites in
  `eval/results/`.

**Units:**
- Pitch + is nose down.
- "1 wheel" is the share of time after 2 s with at most one wheel carrying more than 20 N.
- Knee speed is a multiple of the measured-curve corner speed (4.95 rad/s).
- "clip" is the share of leg-motor samples where the motor could not deliver the requested torque.
- Hip p95 is the 95th percentile of hip abduction; the stand pose is +5.7°.

**Which network matters:** the sprint actor drives above about 6–7 m/s (the dash, the start of braking). PR #17's
baseline actor drives everything below that, which is every turn, curb and the end of every stop. PR #27 never
retrained the baseline. riskfix retrains both.

## See and re-create each risk

Each risk below is a case in a committed suite. `risk_fixes/eval/reproduce.sh` re-runs it from a fresh checkout, using PR #22's
back-tester (branch `backtester/version-3`, commit `4cca37f`) and the terrains in `eval/scenes/`. The frame strips in
`eval/evidence/pr27/` show PR #27 at t − 0.2 s, t and t + 0.2 s, with the motor-load HUD.

```bash
git clone -b backtester/version-3 https://github.com/platipusperry13/xterra-central pr22 && git -C pr22 checkout 4cca37f
bash risk_fixes/eval/reproduce.sh pr22 out risk risk_real               # this PR's final.pt: 7 videos + risk table per sensing
mkdir pr27 && git show ffae78d:submission/final.pt > pr27/policy.pt && cp submission/deploy.yaml pr27/
PKG=pr27 bash risk_fixes/eval/reproduce.sh pr22 out_pr27 risk risk_real   # the same cases on PR #27
SEED=7 VIDEO=1 bash risk_fixes/eval/reproduce.sh pr22 out_s7 hard        # the one failure left (R11)
```

**How exactly it reproduces:**
- **On the same machine it is deterministic.** A fresh clone on the Mac (arm64, MuJoCo 3.10.0) gave every number in the
  risk table below and wrote the 7 videos.
- **Across machines it is close but not bit-identical.** The 21-case numbers came from the cluster's container.
  - Mac against cluster, same package and seed: the risk suite has the same safety in every case, and speed and
    tilt within a few percent.
  - On `hard`, seed 7, 20 of 21 cases agree on safety.
  - **The exception is R11's 3 m/s curb case, which fails on the cluster and passes on the Mac.**
- So a teammate will see the same risks, but a single borderline case can flip between machines, like a seed change.
  Judge R11 over seeds and machines, not one run.

| ID | Suite → case | Sensing | Look at | PR #27 frames |
|---|---|---|---|---|
| R1 | `risk` → `turn_5mps_wz1`, `turn_6mps_wz0-8`, `slalom_5mps_wz1` | ideal | 2.84 s, 3.12 s: rear leg in the air, turning-side motors at their limit | `turn5_onewheel.jpg`, `turn6_onewheel.jpg` |
| R1r | `risk_real` → `turn_5mps_wz1` | real | 7.90 s: roll about 15°, yaw rate overshoot to 1.7 rad/s | `turn5_real_roll.jpg` |
| R2 | `risk` → `dash_brake_0kg` (8.5 m/s, release at 9 s) | ideal | 9.4–9.8 s: front leg flung forward, nose down | `brake_legfling.jpg`, `pr27_brake_sheet.jpg` |
| R3 | `risk` → `dash_brake_0kg` | ideal | 5.0–6.2 s: bounding on few wheels | `dash_onewheel.jpg`, `pr27_dash_sheet.jpg` |
| R4 | every case (scan columns `hip95`, `FLdx`, `RLdx`) | both | hip abduction, wheel behind the hip | – |
| R5 | `risk` → `dash_brake_5kg_offset` | ideal | 3.24 s: 22° roll, front leg high | `payload_roll.jpg` |
| R6 | `risk` → `holdout_adv_tussock_dash_0kg` | ideal / real | 10.28 s / 5.66 s | `tussock_pitch.jpg` |
| R7 | every case (scan columns `calf`, `clip%`) | both | knee speed as a multiple of the corner speed | – |
| R8 | `risk_real` → `dash_brake_0kg` | real | 9–12 s: sideways drift after the stop command (`drift`) | – |
| R9 | `risk_real` → `holdout_adv_curb_10cm_5mps` | real | 2.56 s: roll and nose-down at the curb | `curb_real_roll.jpg` |
| R10 | only in the rf1_b0 arm (not shipped) | real | – | – |
| R11 | `hard` → `holdout_adv_curb_10cm_3mps`, seed 7 | hard | front-left wheel against rear-left wheel (`failure_reasons` self_collision). **Seen on the cluster only: the same run on the Mac is safe** | – (the video comes from `VIDEO=1`) |

## Register

Values are PR #27 → this PR, as ideal / real.

| ID | Risk | Case | PR #27 | This PR | What addresses it | Status |
|---|---|---|---|---|---|---|
| R1 | **Turns on one or two wheels.** A rear leg swings out in the air and the robot slides outward. | turn 5 m/s, 1 rad/s | 1 wheel 27.8 / 29.2 % | **21.1 / 19.6 %** | baseline: carving lanes (30 % of episodes turn at speed), four-wheel support penalty, flat orientation | **Improved, open.** Still 13–26 % of each turn. |
| | | turn 6 m/s, 0.8 rad/s | 33.9 / 18.3 % | **25.7 / 12.9 %** | | |
| | | slalom 5 m/s | 26.7 / 26.9 % | **18.4 / 21.6 %** | | |
| R1r | **The same turn rolls twice as far with realistic sensing.** | turns, real | roll 14.8 / 13.9 / 14.3° | **9.9 / 10.3 / 11.2°** | as R1 | **Fixed.** Roll is back near the ideal-sensing level. |
| R2 | **Leg fling while braking from 8.5 m/s.** A front leg swings forward in the air and the nose pitches down. | dash + brake | pitch+ 12.2 / 12.2° | **11.1 / 9.3°** | sprint: brake lanes (25 % of episodes ramp down at 3 m/s², like the deploy ramp) | **Partly fixed.** Legs still leave the ground during the stop. |
| R3 | **Gallops on few wheels at full speed instead of rolling.** | dash + brake | 1 wheel 17.4 / 21.8 % | **9.2 / 14.1 %** | sprint: four-wheel support penalty at 10× (`STRIDE_AIR_DWELL=5`) | **Partly fixed.** Now a compact bound, not a roll. |
| R4 | **Wheels behind the hip and hips tucked.** | dash | hip p95 38.0 / 38.5°; rear wheel −8.5 / −8.0 cm | **25.1 / 26.0°; −7.7 / −5.5 cm** | sprint: wheel-under-hip 100, hip deviation −2 | **Partly fixed.** It is better on the dash but worse in turns: hip p95 27.5 → 34.2° (ideal). The baseline's wheel-under-hip term was removed because it caused R11. |
| R5 | **5 kg off-centre payload rolls about 22° at 6 m/s** and drifts when braking. | payload dash + brake | roll 22.5 / 22.9°; drift 1.28 / 1.71 m | roll 19.3 / 22.4°; drift 2.45 / **0.38 m** | nothing aimed at it | **Open.** Roll is unchanged, and drift is better with realistic sensing but worse with ideal. |
| R6 | **Large roll and nose-down pitch on tussock at 8 m/s.** | tussock dash | tilt 27.1 / 27.3°; roll 24.1 / 23.1° | **22.0 / 18.8°; 19.5 / 16.1°** | sprint: flat orientation −10, posture terms | **Improved** |
| R7 | **Motors beyond the measured corner speed, and the torque clip hit often.** | dash + brake | knee 2.05 / 2.05×; clip 31.9 / 32.2 % | knee 2.07 / 2.08×; clip **23.8 / 24.4 %** | sprint: joint speed margin from 0.6 × no-load (corner + 10 %), weight −2 | **Open.** Clip time is down by a quarter, but peak knee speed did not move. Tussock clip is no better (34 %). |
| R8 | **Drifts sideways while braking with realistic sensing.** Most of the drift comes after the hand-off to the baseline. | dash + brake, real | 2.70 m | **1.84 m** | sprint brake lanes (the baseline has none) | **Partly fixed** |
| R9 | **A 10 cm curb at 5 m/s throws the body sideways and nose-down.** | curb 5 m/s, real | tilt 23.6°, roll 19.2°, pitch 14.1° | tilt **19.6°**, roll **12.1°**, pitch 18.9° | baseline: curb-like terrain (30 % of tiles are 2–10 cm box grids), flat orientation | **Mixed.** Roll is down by a third, but nose-down pitch is up 5°. |
| R10 | **Nose dive at the curb** (regression seen when the baseline is retrained without risk terms: 40° pitch, base at 0.27 m). | curb 5 m/s, real | 14.1° | 18.9° | curb terrain in every baseline link | **Fixed.** No nose dive in the shipped baseline. |
| R11 | **On a curb, a front wheel strikes the same-side rear wheel.** This regression came from the wheel-under-hip fix: real contact, 57–423 N. | curb 3 and 5 m/s, hard | none (PR #27 failed the curb differently, below) | **hard 21/21 (seed 42), 20/21 (seed 7)**; the baseline arms before the fix were 19–20/21 | baseline: same-side clearance `XTC_W_SS=-2`, a graded penalty on the 32 front/rear calf and wheel pairs, starting 5 cm before contact | **Mostly fixed.** The 3 m/s curb still fails once on seed 7 (FL wheel against RL wheel). |
| — | **Self-collision under the hard preset** (10 ms delays) on tussock and on the 5 m/s curb. | hard suite | 19/21 | **21/21 / 20/21** (seeds 42 / 7) | the sprint arms, then R11's fix | **Fixed on seed 42.** The seed-7 failure is R11's. |

## Speed cost

| policy | real | hard | flat 100 m | best 2 s |
|---|---|---|---|---|
| PR #27 | 6.09, 21/21 | 4.64, 19/21 | 13.76 s | 8.48 m/s |
| this PR | 6.09, 21/21 | 6.01, 21/21 | 14.64 s | 7.81 m/s |

Mean speed over the realistic suite is unchanged, and the hard-preset score is up 1.37 m/s because no case fails. Top
speed is lower: +0.88 s over flat 100 m. This comes from the sprint's risk terms. Each sprint link (PR #27 → rf1_s1 → rf2_s3)
traded 0.3–0.5 s per 100 m for fewer one-wheel frames, less hip tuck and less clipping.

## What we tried that did not work

- **Wheel-under-hip on the baseline (weights 20–50).** It made turns safer (one wheel down to 18–21 %), but it pulls
  the front wheel back towards the rear wheel, and they strike on the curb (R11).
- **A wider axle-distance target** (0.30 m at weight 1000, rf3_b4) did not prevent R11, and it cost a realistic case
  (19/21).
- **A 4× stronger same-side clearance** (rf4_b7) was no better than −2 on hard and lost the 5 kg grass dash.
- **Training the sprint longer** (rf3_s7) only made it slower. Stronger brake and speed-margin terms (rf3_s6) lost a
  hard case.
- **Risk terms at their first weights** (round 1) were about 3 % of the sprint's reward and barely moved its gait.
  They only mattered at about 10×.
