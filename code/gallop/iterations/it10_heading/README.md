# it10 / it11 / it13: heading-hold, real wheels and wheel assist

Starting point: it9_e model_1499 (`submissions/it9_e_model1499_REPORT.md`). Folder: `iterations/it10_heading/`. All knobs are environment variables whose defaults reproduce it9_e's env exactly.

## Diagnosis (5 Nov, eval MJCF, unsteered 100 m at 5 m/s)

| Finding | Measurement | Consequence |
|---|---|---|
| **Wheel physics gap.** it9 trains with wheel armature 20 (donor_env's locked "round foot"); the eval MJCF and the robot use 0.01 with the velocity PD at target 0. | it9_e cruises at 5.26 m/s with armature 20 in the eval MJCF and at 4.67–4.73 m/s with 0.01; its stance wheels roll about 1 rad/s backward. | Train on the real wheel: `LEGS_WHEEL_ARMATURE=0.01`. |
| **Exploration noise.** it9_e's action std ends at 1.0–1.4 on the legs and 2.3 on the wheels, on a 0.125/0.25 rad action scale. | Resetting std to 0.6/0.3 with entropy 0.003 raised mean reward from −1.9 to 13–18 within 100 iterations. Later, std creeping back past ~0.8 slowed the deterministic policy (it11_b: 18.0 s at model_700 → 21.0 s at model_1100). | `pad_ckpt.py --leg_std/--wheel_std`, `XT_ENTROPY`, `XT_STD_MAX`; a final low-noise polish (it13). |
| **Drift is unobservable.** The real unsteered drift is 44° and 40 m (the report's 11 m came from a different protocol), and 116° with a 5 kg front-left payload. The 0.03 rad/s bias sits under 0.8 rad/s RMS within-stride yaw wobble and ±0.2 rad/s gyro noise, and the actor sees only 0.12 s of history, less than one stride. | Heading penalties at any weight cannot be acted on. | The heading integrator, below. |
| **The robot model is mirror-symmetric** (COM y = 0). | The bias is the policy's. | Exact mirror symmetrization at export. |
| **Calf-limited legs.** At 5 m/s the calves run at p95 8.6–8.7 of 9.52 rad/s, the thighs at 10–15 of 19. | More leg speed has little headroom. | Wheel assist, below. |
| **Self-collision coverage.** The evaluator fails any robot-robot contact, but training only sensed same-side pairs. | Wheel-assist policies turning in place hit RL_wheel against RR_wheel at 1.3 s. | `XT10_W_LATCOLL`, `XT10_W_LATCLEAR`, `XT10_LAT_CALF`. |
| **Overshoot at low commands.** `directional_progress` caps the paid rate at an absolute 6 m/s. | A 1 m/s command ran at 1.64 m/s, and 2 m/s at 3.05 m/s. | `XT10_PROG_REL=1.15`: cap at 1.15·\|cmd\| + 0.2. |

## What it10 adds

1. **Heading integrator** (`features.py`). From the measured yaw-rate error e = wz_gyro − wz_cmd, two signals: I, a leaky integral with τ 4 s (a heading-error estimate), and E, a low-pass with τ 0.5 s. They are gated off below a commanded speed of 0.3 m/s, ramping to full at 0.8 m/s, so in-place turns keep their old, safe behaviour. In training they are an obs term with its own gyro noise draw. In deployment `HeadingWrapper` computes them inside the TorchScript from the standard 360-d input, so the observation contract is unchanged; the state is declared in `deploy.yaml` (`policy_state`). One `step()` function serves both paths. The CPU gate (`check_it10.py`) checks that the wrapper reproduces the env term exactly.
2. **Seeded PI prior** (`seed_feat.py`). The feature input columns are set to the yaw-rate input columns × gain, so the actor reads I as extra yaw rate and its existing yaw damping becomes heading hold. On it9_e with no training, gI 6 cut the nominal heading change from 44° to 2.4° and the 5 kg front-left case from 116° to 13°. `--add` boosts a trained checkpoint's learned weights. On it11_b model_600, +12 cut ±39–45° to 2–8°.
3. **Wheel assist** (`XT10_WHEEL_SCALE=10`, `pad_ckpt.py --zero_wheel_out`). Wheel actions get a 10 rad/s-per-unit velocity scale. The warm start zeroes the actor's wheel output rows, so training starts from the donor's exact behaviour. Within 300–800 iterations: 100 m in 22.2 s → 19.4 s, CoT 0.24 → 0.21, and yaw wobble 0.8 → 0.2–0.4 rad/s.
4. **Exact mirror symmetry at export** (`export_it10.py --sym 0.5`): a(x) = ½[π(x) + M π(M x)], with the features flipping sign under M. This follows the strict-equivariance results of Su et al. 2024 (arXiv:2403.17320) and MS-PPO.
5. **Other knobs:** left/right wheel and calf/wheel contact penalties; ±4 cm trunk-COM payload range (`XT10_COM_XY`); mirror loss 0.5; the command-relative progress cap.

## Runs (chained, 4096 envs)

| Run | Start | Key knobs | Outcome |
|---|---|---|---|
| it10_w / ws / wsf / wsfh(2) | it9_e | real wheel; + low std; + feature; + heading −2.5/−3 | Without the feature the open-loop bias wanders (44–161°). With it: 1.6° nominal at model_300 |
| it10_sw / sfw | it9_e, wheel rows zeroed | + wheel assist (± feature) | 100 m 19.4 s by model_800; in-place turns self-collide (RL/RR wheels) |
| it11_a / b / c | sfw_500 or sw_500, seeded gI 6 | + gate, lateral collision terms, progress cap, COM ±4 cm, mirror 0.5; heading −1.5 / −2.5 | **it11_b model_600: submitted** (model_700 later seeded it13) |
| it12_a / b | sw_800 seeded, b_600 boosted | + calf/wheel pairs, COM ±5 cm | Slower, and degraded as std grew; stopped |
| it13_a / b | it11_b_700 + 12, std 0.4/0.25 | entropy 0, std cap 0.5; (b: + calf pairs) | Low-noise polish |

## Reproduce

This section records the original 5 Nov chain (legs v5lim -> it9_e -> it10_sfw -> it11_b), which produced an earlier submission. Its warm-start checkpoints (it9_e model_1499, it10_sfw model_500) are not in this repo: the final policy's chain skips it9_e and starts from legs-only v6w5 (`scripts/chain/chain_stage.sh`; the exact training tree is rebuilt by `outer_policy_training/slow_net/rebuild_tree.sh 03_wheels_heading_sprint_chain`). That run's checkpoints are not in this repo either.

```bash
W=iterations/it10_heading/warm
# warm start: it9_e model_1499 with wheel rows zeroed and the std reset
python iterations/it10_heading/pad_ckpt.py $W/it9_e_model_1499/model_1499.pt warm_sfw.pt --leg_std 0.6 --wheel_std 0.3 \
    --zero_wheel_out --actor_pad 12 --critic_pad 2
BASE="XT_HEADING_LONG=1 XT_W_YAW=-1.0 XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1 LEGS_WHEEL_ARMATURE=0.01"
# it10_sfw (model_500 was saved as $W/it10_sfw_model_500)
env $BASE XT_W_HEADING=-1.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 \
  python iterations/train.py it10_heading --task xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 \
  --warm_start warm_sfw.pt --num_envs 4096 --max_iterations 600 --headless
# it11_b: seed gI 6, then train (agent.yaml seed 1201; the submission uses model_600)
python iterations/it10_heading/seed_feat.py $W/it10_sfw_model_500/model_500.pt sfw500_I6.pt --gI 6
env $BASE XT_W_HEADING=-2.5 XT_ENTROPY=0.003 XT_STD_MAX=1.0 XT10_FEAT=1 XT10_WHEEL_SCALE=10 XT10_GATE_V0=0.3 \
  XT10_COM_XY=0.04 XT10_W_LATCOLL=-5.0 XT10_W_LATCLEAR=-1.0 XT_MIRROR_COEF=0.5 XT10_PROG_REL=1.15 \
  python iterations/train.py it10_heading --task xTerra-Mjlab-Velocity-Heading-Dhav1w-Phase1 \
  --warm_start sfw500_I6.pt --num_envs 4096 --max_iterations 1800 --headless
# package: boost +12, exact mirror symmetry 0.5, gate 0.3 m/s, tau_i 4 s, vx [-0.5, 5.5]
R=iterations/it10_heading/runs/2026-11-05_05-07-07_it11_b
python iterations/it10_heading/make_submission.py $R/model_600.pt $R/params it11_b600_heading --add_gI 12 --vx 5.5
# drop the TorchScript debug members (they record local paths); outputs are unchanged
python iterations/it10_heading/strip_debug.py submissions/final/it11_b600_heading/policy.pt submission/final.pt
```

Gates before GPU time: `XT10_FEAT=1 ... python iterations/it10_heading/check_it10.py --src <ckpt>`. This checks that the padding is inert (P), that the wrapper matches the env feature (W), the mirror maps (M), and pinned-command speed.
