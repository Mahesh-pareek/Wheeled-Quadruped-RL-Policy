# OmniSwitch: standing lateral and yaw specialist

This folder preserves the it23 c model's training lineage and the original PR #35 evaluation records. The current PR #35 stack ports that specialist onto PR #37: `OmniSwitch` wraps the outer policy's calm/shove `SlowNet`, selecting `slow_omni.pt` only for standing lateral/yaw commands. `StandCalib` maps commands in that outer branch. Results below compare the original PR #35 build with PR #31; they do not evaluate the PR #37 stack.

## Why PR #31 could not strafe

Below 2.5 m/s the slow net drives (`slow.pt`, spikepush600, from the it21_b line). No block touches vy or yaw, and
that net never learned a sideways gait: standing still, PR #31's response is 0.00 m/s for vy 0.5, 0.8 and 1.0 (0.40
at 1.2, tilting 13.5 deg), and 0.07 rad/s for a 0.5 rad/s turn. At speed both axes already track.

## The omni net

`slow_omni.pt` is it23 c model 2499 (research-loop campaign 01, 11-12 Nov): the it21_b line warm-started from
it21_b model 1600, with a graded lateral/yaw tracking reward (weight 2.0) and 25% of non-sprint envs given vx = 0
sideways / turn commands. Same 360-input / 16-action contract as `slow_calm.pt`. Its recipe is `omni_net/it23_code/` and
`omni_net/{agent,env}.yaml`; its card is `omni_net/it23_code/MODEL_CARD_it23.md`. Source package policy.pt sha256
`d1f8658a...8e42` (`slow_omni.pt` is that file with its debug members removed).

Standing inside this tree (no calibration, widened clips) it strafes and turns above a dead zone:

| standing command | vy 0.6 | 0.8 | 1.0 | 1.2 | wz 0.5 | 0.75 | 1.0 | 1.25 |
|---|---|---|---|---|---|---|---|---|
| PR #31 slow net | 0.00 | 0.00 | 0.00 | 0.40 | 0.07 | 0.44 | 0.82 | 1.10 |
| omni net | 0.38 | 0.79 | 1.10 | 1.27 | 0.20 | 0.51 | 0.87 | 1.15 |

## Why this was a switch in the original PR #35

On the PR #31 base, replacing its entire slow branch with the omni net worsened the 8 m/s cruise plus 250 N shove
case: safe on 0 of 4 seeds against PR #31's 2 of 4 (`eval/results/shove2_*`). The original switch kept the shove-trained
net as the default. In this PR #37 stack, the switch wraps the existing `SlowNet(slow_calm, slow_shove)` so its calm
and shove behavior remains available when OmniSwitch is inactive. While OmniSwitch is active, the Omni expert takes
over; shoves while strafing remain untested. `StandCalib` applies its full measured map through |vx| <= 0.2 m/s and
fades to identity by 0.5 m/s.

## Original PR #35 checks (source commit `f9b2a87`)

- With both new blocks disabled, `build.py --check` against PR #31's `final.pt`: 0 action difference.
- Rebuild and split/rebuild against the original PR #35 package: 0 action difference.
- Against PR #31 with the feature enabled: action difference 2.83 in the low-speed sideways/turn sweep.

## Original PR #35 results (PR #32 back-tester, realistic sensing, flat, seed 42)

Steady response, mean over 2.5-7 s (5-7 s for turns at speed); `eval/track.py <run dir>` prints it.

| command | PR #31 | this PR |
|---|---|---|
| standing vy +0.5 / -0.5 | 0.00 / 0.00 | **0.53 / -0.45** |
| standing wz +1.0 / -1.0 | 0.82 / -0.83 | **1.01 / -0.99** |
| standing wz +0.5 | 0.07 | **0.50** |
| vy 0.5 at vx 2 | 0.53 | 0.53 |
| wz 1.0 at 3 m/s, 0.5 / 1.0 at 6 m/s | 0.99 / 0.49 / 0.99 | same |
| strafe, strafe + turn, then 6 m/s | - | safe |

All recorded cases were safe, tilt stayed under 15 deg. These are measurements of the original PR #35 build; they do not establish parity or performance against PR #37's speed-band policy.

## Known limits

- Combined standing strafe + turn: 0.35 m/s and 1.18 rad/s for (0.5, 1.0); the knots were measured per axis.
- Turning at 1.0 rad/s at 6 m/s slows to ~4 m/s and slips 0.56 m/s sideways (as PR #31).
- Not tested: strafing on rough ground or low grip, shoves while strafing (the omni net lacks spikepush600's shove
  training), seeds other than 42 for the tracking cases.
