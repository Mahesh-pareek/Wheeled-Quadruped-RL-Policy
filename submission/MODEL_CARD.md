# Stride Control v4

**Maximum measured sustained forward speed: 4.10 m/s.** Flat ground, 5 kg payload, 5.5 m/s command, seed 55301; mean over the final 4 seconds of a 20-second rollout at 5 ms physics. This run exceeded the calf speed limit by 4.83%; it is not a motor-compliant speed result.

## Policy

Single PPO control actor, fine-tuned from the v3 control checkpoint. The 512/256/128 ELU network receives 372 values: 360 external history values plus 12 internal heading-state values. Mirror averaging uses weight 0.5. Output is 12 leg-position and four wheel-velocity targets at 50 Hz. Call `reset()` at each episode start. No sprint command boost is used.

## Training

Selected checkpoint: `2026-11-12_04-03-40_stable_reserve25/model_1200.pt` from a 1,500-update run with 1,024 environments and learning rate 0.00015. PPO uses pre-clip torque-demand, motor-speed, joint-limit, lateral and yaw penalties, with anchoring and symmetry regularization.

Training uses friction-randomized flat ground, 0–5 kg payloads, ±7 cm payload offsets and random pushes. Forward commands range from −0.5 to 6.5 m/s. There is no adaptive terrain curriculum; ice/sand proxies and stairs are evaluation cases. Physical motor limits are unchanged: wheel operating limit 40 rad/s, motor-curve intercept 45 rad/s; hip/thigh and calf intercepts 19.0315 and 9.51575 rad/s.

## Evaluation and limitations

The selected checkpoint passes 19/28 complete development cases; 27/28 have no detected safety failure. Remaining failures include calf overspeed under pushes, front-right/rear-right wheel contact on 10 cm stairs, and turning/lateral tracking. The separate 41-case flat battery reports two falls at ±1.5 m/s lateral commands, outside the trained ±0.5 m/s lateral range. No complete 100 m qualification or hardware/thermal validation is claimed.

[Detailed results and reproduction command](../iterations/stride_control/benchmarks/v4/REPORT.md).

## Artifacts

`final_weights.pt` is the exact selected raw checkpoint; `agent.yaml` is its original learner configuration. `deploy.yaml` describes the evaluated 360-input wrapper. The original 372-input training descriptor and export checks are retained under [lineage/stride_control_v4/export](../lineage/stride_control_v4/export/). Raw-checkpoint reconstruction and export sanitization each match exactly on 1,024 test inputs.

SHA256:
- `final.pt`: `ffd635d53e378d7cd3079a3ba45b9a15101522327df2ef62a5f92f534ce37274`
- `final_weights.pt`: `80970dd6c5f6e520ac9c1cbe06e126a04fd67a4b09070000a35d001100a55c13`
