# Legs-only stage 0: the runs that led to v5lim and v6w5

Every run here is stage 0: **the wheels are locked** (armature 20 on the wheel DOFs, wheel action scale 0). That is a
deliberate physics deviation: a stage-0 policy's speed does not transfer to the real robot, and the shared evaluator
must run it through the wheel-lock shim (`code/scripts/python-locked`).

## What changed between versions

| Version | Change |
|---|---|
| v1 | Wheel action scale 0 with the stock wheel actuator (a viscous brake, kd 0.5); flat terrain; Adaptive Command Scheduling; tracking-based speed curriculum |
| v2 | **Wheel armature 20** (the real fix for v1: the brake drag grew with speed); paper smoothness weights (action_rate −0.01, smoothness −0.005); tracking `std_min` 0.5; `feet_air_time` reward; reverse command −0.5, lateral ±0.5; yaw tracking 0.5, lateral tracking 0.3 |
| v3 | Speed-curriculum promote threshold 0.20 to **0.28** |
| v4 | **Self-collision ON** (`conaffinity=1`), four wheel-pair contact sensors, penalty −1.0 |
| v5 | `LEGS_TERRAIN=mixed` (flat + uneven to 10 cm, terrain curriculum); `LEGS_LIMIT_PEN=1` (joint-stop, joint-speed and torque-reserve penalties) |
| v6 | `LEGS_YAW_FIX=1`: yaw tracking back to 1.0, `yaw_rate` (w_z squared), `yaw_hold` (gated abs), `abad_mirror` |

## Runs on the path

| run | parent | knobs | result (flat, shared evaluator) |
|---|---|---|---|
| `legs_v4` | scratch | defaults (v4) | 5.85 m/s peak, no self-contact, but 3 of 4 knees past the hard stop and weaving yaw |
| `legs_v5lim` | scratch | `LEGS_TERRAIN=mixed LEGS_LIMIT_PEN=1 LEGS_W_POS=-5 LEGS_W_VEL=-0.3 LEGS_W_TRQ=-0.15`, 4000 it | 4.89 m/s, no self-contact, **no knee past its stop**, calves at the torque bound 25-61% (v4: 72-76%); steady yaw bias +14 to +42° per 5.5 s |
| `legs_v6w5` | v5lim model_3999 | v5lim + `LEGS_YAW_FIX=1 LEGS_W_YAWRATE=-0.5 LEGS_W_YAWHOLD=-1.5 LEGS_W_ABAD=-0.5 LEGS_X_MIN=3.0`, 3000 it | start of the chain (not separately evaluated; the chain's stages were) |

Tried alongside and not used further: v1-v3 (wheel brake drag, no self-collision), v4hi (stronger self-collision
weight), v5mix (terrain only), v6scratch (yaw terms from scratch: does not turn or sidestep on the spot), v6w4 (warm
start from v4), v7 (yaw measured from the commanded yaw), and the stage-2 free-wheel runs (v8-v10).

## Lessons learned
- **Lock the wheels with armature, not a brake.** The stock wheel actuator with action scale 0 is a viscous brake whose
  drag grows with speed (v1 never moved); armature 20 holds the wheels without fighting the gait.
- **Self-collision has to be on from the start** (v3: 9.6% of steps in self-contact). With it on, contact went to 0%.
- **Joint-limit penalties traded speed for hardware margin:** v5lim lost ~1 m/s against v4 but stopped driving the knees
  past their stops and cut calf torque saturation (72-76% -> 25-61% of steps). That is why the chain starts from it.
- **The chain starts from v6w5** (warm-started from v5lim), not v6w4 (warm-started from v4).
- **The run name is an input:** `register.py` turns on the command-relative yaw terms for some run names
  (`_YAW_REL_RUNS`), so a renamed run trains a different reward.
- **Save the code with every run.** These runs predate the launcher's code snapshot, so their code had to be
  reconstructed and can only be config-checked; every later stage keeps its exact code.
- **Physics changed under the chain:** v5lim and v6w5 trained on the earlier `dhav1w.xml` (heavier wheel inertia);
  the chain's later stages re-adapted to the 4 Nov model.
