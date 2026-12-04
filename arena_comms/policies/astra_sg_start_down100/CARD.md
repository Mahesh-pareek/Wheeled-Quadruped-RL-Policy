# Startup wheel-slew review

The review artifact wraps `v8clip_scm_sG_cr_hh` (`029b3f24598968254709a01f3d426a189347e870acc67ad778b3e411cafc8a49`). It keeps the original policy call and filters only its four positive wheel targets during a 2.75–3.20 m/s straight start detected at rest. While the gyro reports rising nose-down pitch, it limits a downward target change to 2 rad/s per 20 ms tick. The limit fades over the final 0.2 s and ends at two seconds. A lower forward command, a turn or a pose request passes through immediately. The original reset and torque-window interfaces are preserved.

## Matched 3 m/s runs

One paired seed with a one-second stand, flat rolling floor, 0.5 ms RK4, 20 ms policy periods, mirrored bench braking, realistic sensing and 5 ms actuation delay. Times are from command onset to the first 100 m crossing along the initial forward axis.

| Build and start control | Peak nose-down in first 2 s | Peak in first 3 s | Time of 3 s peak | 100 m time |
|---|---:|---:|---:|---:|
| sG original | 7.09° | 7.09° | 1.641 s | 38.31 s |
| sG downward 100 rad/s² | 6.94° | 6.94° | 1.641 s | 38.56 s |
| sG downward 45 rad/s² | 6.78° | 6.78° | 1.641 s | 39.86 s |
| B3h original | 6.86° | 6.86° | 1.601 s | 34.26 s |
| B3h upward 110 rad/s² | 5.68° | 7.26° | 2.201 s | 33.02 s |
| B3h downward 100 rad/s² | 6.88° | 6.88° | 1.601 s | 36.33 s |
| PR 52 `c131e36` original | 3.35° | 3.35° | 0.481 s | — |

The 3 s window catches the B3h upward variant's rebound. The 100 rad/s² downward wrapper reduced sG pitch by 0.15° while adding 0.25 s at 100 m. The stronger limit reduced pitch by 0.31° while adding 1.55 s. These measurements support review of the mechanism. The measured pitch gain is too small to recommend deployment, and B3h's original build gives the best three-second peak among its tested variants.

## Exact replay and export

The held-observation replay uses all four recorded commands (0.5, 1, 2 and 3 m/s). It compares unrounded parent and candidate actions in the same policy layout. The sG review artifact has maximum action difference **0** over 540 ticks outside the eligible window and maximum leg-action difference **0** throughout. The 100 m measurements use independent closed-loop simulations.

The archive's non-debug entries match the unstripped export byte for byte. The archive has zero `.debug_pkl` entries and passed the embedded-home-path scan. Artifact SHA-256 is `db2e0229aff662c30575e27d7d3bc0b21061d7d991a01ecedc3ac61c587c44e0`.

Rebuild from the verified parent with `python startup_wheel_limit.py parent.pt unstripped.pt --slew 100 --rate-gate 0`. Remove the TorchScript `.debug_pkl` entries and verify exact replay before sharing the result.
