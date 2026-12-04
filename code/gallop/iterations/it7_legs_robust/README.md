# it7: a straight, soft-landing leg gait from legs_v5lim

Donor: `legs_v5lim` (model_3999). On the vxmax suite it holds 3.7–4.6 m/s on its legs, against baseline_v2's 3.0–3.3 m/s rolling. It has three problems that it7 targets:

- **It circles.** Heading changes by 7–18 rad per straight dash. Its hind pair runs 0.42 of a cycle apart instead of 0.50 (the front pair is at 0.50), so left and right pushes are unequal every stride.
- **It lands hard.** The duty factor is 0.15 and peak wheel force reaches 3.5 body weights. The RL calf sits on its torque-speed bound 62% of the run, and the RR calf reaches 108% of its no-load speed.
- **It never rolls.** It bounds even at 2 m/s, so it pays leg-gait CoT (0.47–0.62, against 0.32–0.46 for baseline_v2) everywhere.

## Donor conversion (`convert_donor.py`)

The donor trained with wheel action scale **0.0**, so its wheels were always braked and its wheel outputs were never trained (raw values of 5–8). Our env scales wheel actions by 5, so loading the donor unchanged spins the wheels at 25–40 rad/s; in mjlab only 5/32 robots survive at 2 m/s. The converter:

- zeroes the four wheel output rows, so the wheel target is exactly 0 at step 0, as in the donor's training;
- sets wheel exploration σ to 0.3;
- adds an identity critic observation normaliser.

## Changes vs it5_robust_efficient

| Change | Biomechanics / reason |
|---|---|
| All speed gates on Fr 2.0–3.5, i.e. 2.80–3.71 m/s at 0.40 m hip height | Quadrupeds switch trot→gallop at Fr ≈ 2–3 (Alexander and Jayes 1983; Heglund and Taylor 1988). That band coincides with the wheel limit of 3.44 m/s. |
| Wheels unlocked again; it5's positive-power CoT and below-band anti-stepping penalties stay | Animals choose the gait with the lowest cost of transport at each speed (Hoyt and Taylor 1981), so rolling should win below the band. |
| `peak_wheel_force`: −0.5 × Σ(\|F\|/BW − 2.0)²₊ | Peak limb force ∝ 1/duty factor (Alexander 1984). The penalty pushes toward longer stance, not lower speed. |
| Mirror loss, coefficient 0.5 (it3) | Bilateral symmetry of Hildebrand's symmetrical gaits. |
| `yaw_rate_error` −0.5 (linear), `heading_hold` −1.0 (integrated heading error, reset on command change) | Removes net turning that symmetry alone cannot: an equivariant policy can still settle into a lead-leg cycle. The exponential yaw kernel (std 0.1) goes flat beyond about 0.3 rad/s. |
| Yaw commands ±1.5 rad/s, yaw kernel std_max 0.5, weight 1.5 (it3) | The pilot steers the real dash, so the policy has to follow turn commands. |
| Yaw and lateral tracking, and `yaw_rate_error`, scored on stride-averaged velocity (EMA, τ = 0.3 s ≈ one stride at 3.3 Hz) | Trunk yaw and sway oscillate within every stride of a legged gait. Mean drift is still punished; the oscillation is not. |
| `action_rate` / `smoothness` keep 10% in the leg band (it1: 50%) | The donor trained at −0.01 / −0.005, 8× below ours. |
| `excess_speed` +2.0 × (min(v, cmd) − 3.3)₊, gated on the leg band (it6) | Pays for speed that only legs deliver; post-mortem fix #2. |
| Non-negative `stride_air` (it6) replaces it1's `stride_air_time` | it1's version scored lifts under 0.1 s as negative. |
| Speed cap starts at 4.5 m/s (`XT_SPEED_X_START`); stall guard on | Keeps the donor at speeds only legs can reach. |

## Gates (`check_gates.py`), CPU, real it7 env, before any GPU time

- **A:** the converted donor survives in the it7 env and keeps its speed at cmd 2.0 and 4.5.
- **B:** per reward term, the it7 objective scores the donor's leg gait above baseline_v2's rolling at cmd 4.5.

Results are in `results/feasibility/it7_gates.json`.

First run (4 Nov), with instantaneous tracking and it5's 50% floors:
- **Gate A passed.** The donor survived 32/32 at cmd 2.0 and 4.5, running 4.82 m/s at cmd 4.5. baseline_v2 survived 26/32 at 3.33 m/s.
- **Gate B failed.** At cmd 4.5 the leg gait scored 2.86 per step against rolling's 5.37, so PPO would have been pulled back to rolling (last night's failure). The gait gained about 1.3 from speed and lost about 3.8, mostly to action rate (−1.19), instantaneous yaw (−0.80) and lateral (−0.55) tracking, and smoothness (−0.49). The three rows above are the fix. At cmd 2.0, rolling winning (5.74 vs 0.59) is intended.

Then: a 300-iteration smoke run, then 2-hour runs. A candidate must reach `goes_straight` (vxmax yaw ≤ 0.02 rad/s, `iterations/eval/compare.py`) and match or beat the donor's piloted 100 m time of 23.3 s, while lowering CoT and peak force.

Second run, after stride-averaged tracking, 10% floors and `excess_speed`:

| Reward per step (it7) | Donor (leg gait) | baseline_v2 (rolling) |
|---|---|---|
| cmd 4.5 | **6.82** | 5.26 |
| cmd 2.0 | 1.04 | **5.87** |

**Gate B passed.** Legs win at high speed, and rolling wins at low speed, the energy-optimal choice. The margin depends on `excess_speed` (+2.24 vs +0.17); without it legs would lose narrowly (4.75 vs 5.09). The donor still loses on lateral tracking (−0.60), off-direction (−0.18) and leg clearance (−0.35). Those are its real drift and calf-to-trunk clearance flaws, the behaviours training should remove.

Smoke run: 300 iterations. It passes if:
- the speed cap holds at ≥ 4.5;
- the fall rate stays below 15%;
- there is no stall or NaN;
- symmetry loss falls;
- `track_ang_vel_z` and `track_lin_vel_y` rise.

## Smoke run 1: failed

300 iterations at 4096 envs. Reward fell from −1.3 at iteration 0 to −33.6 at iteration 20. The fall rate rose to 0.82 by iteration 100 and 0.9998 by iteration 299, mostly `unsafe_tilt`. The speed cap was demoted from 4.5 to 3.2. Value loss was 39 at iteration 20.

At iteration 20 the largest losses were `smoothness` (−1.06) and `action_rate` (−0.90), followed by `joint_pos_penalty` (−0.27), against `directional_progress` of +0.26. Below the leg band the it1 penalties still ran at full strength, deliberately, to make the policy roll at low speed. But the donor has never rolled, so with its only gait penalised it destabilised.

Gate B could not catch this: it pinned two straight commands, and at cmd 2.0 rolling winning was read as intended without checking that the donor could reach rolling.

## it7 v2

- `action_rate` / `smoothness` set to the donor's training weights (−0.01 / −0.005) at all speeds, with no speed gating.
- `wheel_air_dwell` and `wheel_contact_cycles` set to 0; the donor never trained with them.
- `CriticWarmupRunner`: actor gradients are zeroed for the first 50 iterations (`XT_CRITIC_WARMUP`) while the critic learns it7's reward scale. This is safe with the fixed LR schedule.
- Gate C (`check_gates.py --training-mix`): per-term reward and terminations in the unmodified training env, covering the full command mix, terrain, pushes and curriculum.
- Rolling at low speed moves to it8: rolling and running experts initialised from baseline_v2 and the donor.
