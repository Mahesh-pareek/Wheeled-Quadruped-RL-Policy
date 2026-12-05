# Transitioning from 45 rad/s to 33-35 rad/s wheel speed

How the policy was moved from wheels running up to the motor's 45 rad/s no-load speed to wheels that stay at or below
35 rad/s on the ground: what was tried, in order, what each attempt showed, and where it is in this repository.

## The constraint

- **Rule:** while a wheel touches the ground, its measured speed stays at or below 35 rad/s. The motor model keeps its
  45 rad/s no-load speed; only the policy's use of it changes.
- **How it is held:** wheel velocity targets are clipped 2 rad/s below the limit (+-33 rad/s in version 7), and
  training penalises measured wheel speed near and above the limit.
- **Measured as:** the share of on-ground wheel time above 35 rad/s (contact force above 1 N), pooled and for the worst
  wheel, over forward commands and separately above 6 m/s. Target: under 1 % everywhere.
- **Evaluated with:** mirrored leg braking (braking torque limited like driving torque). Floors with rolling resistance
  make capped builds slower and closer to their limits; results on a plain floor look better.

## Why it is hard

- 35 rad/s on the 0.086 m wheel is **3.0 m/s of pure rolling**. Above that, the legs must supply the rest of the speed.
- Version 6 kept its leg effort low by letting the wheels run fast: about 8.5 % of on-ground wheel time was above
  35 rad/s (12.5 % above 6 m/s).
- Under the cap, speed has to come from a longer stride. In the team's gait analysis, every build steps at about
  3.4-3.8 Hz; builds that reach 6-7 m/s lengthen the stride to about 1.7-1.8 m, and builds that stall hold about 1.0 m.

## What was tried

In the order it was done. Builds marked *comms* were candidates on the team's coordination branch and are not in this
tree; their numbers come from the team's protocol reports (11,799 cases, shoves up to 300 N).

| # | attempt | what changed | result |
|---|---|---|---|
| 1 | Deploy-side clip on version 6 (*comms*) | wheel targets clipped in the tree, no retraining | The wheels obeyed, but the networks were not trained for it: top speed about 5-5.5 m/s and more falls. |
| 2 | Wheel-cap fine-tunes, rounds 1-2 (*comms*) | gallop nets with a heavy overspeed penalty, cap stepped down to 34 | The penalty swamped speed tracking; the gallops collapsed to a slow gait. |
| 3 | Capped sprint nets (*comms*: sG, sI, sH, pA-pD, qA / qB, rA / rB, uP / uPS, wA / wB) | Stride sprint fine-tuned under the cap and driven from 4 m/s | **sG** was the most robust. With a command remap and the heading hold up to 7.25 m/s it became `v8clip_scm_sG_cr_hh`: it tracks 4-7 m/s far better than version 7, but tips more than version 6 (961 vs 878 runs), uses more leg power (thigh +15 %, calf +8 %) and has a worst wheel of 1.41 % above 6 m/s. |
| 4 | **Rounds 3, 4 and 4.1** (`wheel_limit_chain/stages/<network>/round3_first_wheel_limit_clip34`, `round4_wheel_clip33`, `round4_1_self_collision_x1p5`) | all six nets fine-tuned in place; round 4.1 adds x1.5 self-collision and clearance penalties | **Version 7.** Safest capped build: 716 runs tipped (version 6: 878), wheel 0.11 / 0.16 % (0.23 / 0.34 % above 6 m/s), leg power below version 6. **Stalls near 3 m/s for commands of 4-7 m/s.** |
| 4b | **Round 5.1** (`wheel_limit_chain/stages/<network>/round5_1_handover_from_round4_1`) | version 7's four trained networks trained further on hand-overs from their neighbours | **Version 9.** Not yet evaluated as a whole. It targets falls at the switches between networks, not the speed stall. |
| 5 | Light-penalty gallop fine-tunes (*comms*: g4A, g4R, g4P, g4L) | small overspeed and touchdown penalties, the clip doing the hard limit | Top out at 3.7-4.6 m/s in their own training environment, from rest and when started at speed. |
| 6 | Legs-only gallop retrains (*comms*: versions 6-8) | leg-driven gait trained under the cap from the wheels-locked stage | Slower than their parent (2.2-3.7 m/s); started at speed they fall back and many runs fall. |
| 7 | Trot gaits and a three-band build (*comms*: tnh200, tnh800, tn600, a locked-wheel trot, B3h) | free-wheel trot for 3.3-5.75 m/s between the slow net and the sprint | A true diagonal trot at 4.3-5.2 m/s with low hip tuck, but it tips under payloads and shoves; B3h is the least safe of the capped builds. |

## Where things stand

- **Best safety:** version 7, but it cannot hold 4-7 m/s.
- **Best speed under the cap:** the sG sprint from 4 m/s (`v8clip_scm_sG_cr_hh`, *comms*), which breaks the leg-effort
  and worst-wheel targets.
- **Next candidates:** version 7's networks below about 4 m/s with the sG sprint above; a round 4.2 that lowers the
  limit in steps from the uncapped networks is training.
- **Open problems:** no gallop or trot yet lengthens its stride under the cap; the trots need payload and shove training;
  every capped build uses more leg effort than version 6 at 4-7 m/s.
