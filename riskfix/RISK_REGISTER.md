# Sim-to-real risk register: PR #27 against this PR (riskfix rounds 1–4, 27 Nov 2026)

Every risk we found in PR #27's videos, what we changed in training to address it, and what the shipped
`submission/final.pt` (sprint s3 + baseline b6) measures now.

**How the numbers were made:**
- Films use PR #22's back-tester at the organisers' physics, seed 42, on the 7-case risk suite
  (`eval/suites/risk.json`), driven by the full package (router, ramp, both networks).
- "ideal" means perfect sensing. "real" means Mahony attitude estimation, 5 ms delays and the hardware sensor-noise model.
- Raw tables are in `eval/risk_film/` (`scan.py`, `table.py`). The safety counts come from the 21-case suites in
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
