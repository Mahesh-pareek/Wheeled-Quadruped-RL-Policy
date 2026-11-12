# Stride Control v4: experimental motor-constrained control

12 November 2026. **Experimental submission: not hardware-ready; known motor and collision failures remain.**
The three scheduled jobs completed successfully. This experimental follow-up preserves PR #14 for comparison.
This report evaluates the motor/stability repair requested after the v3 review.

## Completed work

- Pilot: 500 updates, 16m26s total job time.
- Reserve10: 1500 updates, 39m24s total job time, exit0.
- Reserve25: 1500 updates, 37m42s total job time, exit0.
- Downloaded selected raw checkpoints, original parameters, exact training source snapshots and logs. Remote hashes, warm-start hash and recorded source hashes match.
- Evaluated 16 long-run checkpoints at three commands:48 cases.14 pass both development constraints and mission checks, mostly at the3.5m/s command; these are individual cases, not qualified policies.
- Ran36 additional diagnostic/validation cases across three candidate actors, plus one corrected lateral-coverage rerun. The strongest candidate has19/28 full-case passes and27/28 safety passes after replacing the invalid lateral-coverage case.
- All measured speeds are simulation results. No official score or hardware readiness is claimed. No complete100m qualification was attempted after the blocking failures were established.

Selected diagnostic candidate: **reserve25, model1200**.
Evaluated pre-sanitization policy SHA256: `4fe0f97a6a3d57156d9ebd234c34c7b09a285ff9f250eb2c8791884a13484131`.
Raw checkpoint SHA256: `80970dd6c5f6e520ac9c1cbe06e126a04fd67a4b09070000a35d001100a55c13`.
It is a single retrained control actor exported with the recorded heading filters and symmetry, not a newly qualified five-expert deployment bundle.

## What improved

| Measured condition | Result |
|---|---|
| Flat,3.5m/s command,0kg,5ms physics | 3.534m/s sustained; lateral RMS 0.0317m/s; yaw RMS 0.0566rad/s; worst-joint requested-torque saturation 6.53% |
| Same command,5kg | 3.355m/s; lateral RMS 0.0130m/s; saturation 6.05% |
| Finer0.5ms physics at3.5m/s command | Both0/5kg cases pass the motor/tracking checks |
| 5kg payload with four±7cm horizontal offsets,3.5m/s command | Four of four tested corners pass |
| Low-speed sand proxy, wet-marble proxy, uneven ground, ice proxy | All four tested cruise cases pass |
| Standing | Tested stand case passes |
| Same review push, coarse physics | Tilt falls from frozen v3's49.738° to 19.479°; motor overspeed remains |

At the matched5.5m/s command and seed53101, frozen v3 reaches6.376m/s but has46.67% worst-joint saturation, lateral0.1072m/s and yaw0.2136rad/s. The selected candidate reaches3.781m/s with11.45% saturation, lateral0.0581m/s and yaw0.0780rad/s. This is improved control at a substantial speed cost, not preservation of the old8.75m/s result.

## The “200% overshoot” question

The review records189Nm **unmet** calf torque versus an80Nm peak rating. Unmet torque is requested minus deliverable torque; it is not identical to requested torque, and neither is the same metric as joint-speed overshoot.

We separately audited actual recorded **pre-clip requested torque** at every recorded physics sample. Across28 selected-candidate cases, the largest request divided by that motor's stall/peak rating was **0.8687**. The maximum calf request was **67.22Nm**, versus80Nm peak. The huge greater-than-twice-peak requests are absent in this tested set.

This does **not** establish full motor compliance: available torque falls with speed, so requests below the stall rating can still saturate. Joint overspeed also remains. The audit does not establish behaviour at the old8.5m/s sprint command or thermal/current endurance.

## Blocking failures

1. **Calf overspeed:** unloaded review push reaches1.1912× no-load speed at5ms physics (19.12% over), and1.0262× at0.5ms physics. These are measured dynamics, not merely excessive requested targets.
2. **Recovery is not uniformly improved:** finer-physics push tilt is26.901° versus frozen v3's18.426°. Both timestep and solver impratio differ between the coarse and fine protocols.
3. **Self-contact:** front-right and rear-right wheels contact on the10cm stairs at3.190s. This case fails safety.
4. **Turning:** yaw-rate tracking RMS is0.4121rad/s against the local0.2rad/s tolerance.
5. **Lateral movement:** the initial15s test exceeded an incorrectly narrow coverage region. The corrected wider-region rerun passes its mission, but still has1.0146× joint no-load speed. The original coverage failure is not counted as a policy failure.
6. **Other speed settings:** unloaded4.0m/s command narrowly overspeeds at5ms (1.0028×), and5.5m/s with5kg reaches1.0483×. Higher-speed checkpoints still violate constraints. The reserve10 final checkpoint can reach5.54m/s but is rejected for overspeed/saturation; it also stalls at a lower command. More training did not monotonically improve every command.

Forced-push RMS includes the imposed disturbance; it is not steady-cruise drift. Safety passes mean no detected fall/contact in that case, not full motor or mission compliance.

## Remaining engineering work

This is an experimental follow-up to PR #14, preserving that submission for comparison. Packaging checks do not imply performance qualification.

Next work should target actual calf-speed excursions, same-side wheel clearance during stairs, and restoration of turning/lateral competence. Reward averages alone have reduced large demands but have not eliminated the dynamics violations. A candidate must then repeat the matched payload, terrain and perturbation checks before speed is extended.

## Evidence

- `lineage/stride_control_v4/selected_run/`: selected raw checkpoint, original parameters, source snapshot and experiment configuration.
- `iterations/stride_control/benchmarks/v4/stable_long_triage01/summary.json`: 48 checkpoint screens.
- `iterations/stride_control/benchmarks/v4/stable_long_validation01/summary.json`: 36 broader cases.
- `iterations/stride_control/benchmarks/v4/stable_long_lateral01/summary.json`: corrected lateral rerun.
- `iterations/stride_control/benchmarks/v4/stable_long_torque_audit_expanded.json`: physics-sample pre-clip torque audit.
- `lineage/stride_control_v4/export/verification/package.json`: reconstruction, parameter and provenance checks.

Full time-series logs remain in the local campaign; this PR includes compact results and reproduction jobs.

Motor current ratings, continuous torque and thermal limits remain unavailable. Lower mechanical demand is encouraging, but does not certify real-robot endurance.

## Deployment and training contract

This is one 372-input PPO actor (512/256/128 ELU), with a chronological heading-state wrapper accepting360values and mirror averaging0.5. It outputs16targets at50Hz. It is not the five-expert v3 bundle and contains no sprint command boost or new recovery gate. Heading tau=4s, error filter0.5s, yaw blend1; reset at episode start. Training critic416inputs is not deployed.

The learner agent.yaml is byte-identical to selected_run/params/agent.yaml. The original372-input training deploy.yaml is retained byte-identically as lineage/stride_control_v4/export/training_deploy.yaml and in selected_run/params. The external360-input deploy.yaml documents the wrapper actually evaluated, as in the v3 packaging convention; physical motor limits, actions and policy period are unchanged. final_weights.pt is the exact model1200 raw checkpoint, not the earlier export with optimizer fields removed.

Training used1024environments,24steps/rollout,3epochs,4minibatches,LR0.00015,clip0.1,entropy0.002,anchor0.005,symmetry0.1;1500updates,selected1200. Flat friction-randomized training,80%nominal payload resets,0–5kg rigid payloads with±7cm offsets,random pushes. No adaptive terrain curriculum. The selected stage does not train stairs or mixed ice/sand; prior control ancestry contains mixed-surface training. Command range is−0.5to6.5m/s; this is not a qualified speed range.

Run the selected28cases with:
```bash
python scripts/stride_control/constraint_qualification.py --policy submission/final.pt --jobs iterations/stride_control/benchmarks/v4/selected_jobs.json --out analysis/v4_reproduce --workers 4
```
Source snapshots and explicit warm starts are preserved under lineage/. Earlier v3 sprint, recovery and classifier stages are not ancestors of this selected control actor and are not included.

Submitted TorchScript SHA256: `ffd635d53e378d7cd3079a3ba45b9a15101522327df2ef62a5f92f534ce37274`. Optional source-location records were removed;1024random chronological inputs across16resets match exactly. Rebuilding from the raw checkpoint also matches exactly on1024inputs.

The wheel velocity_limit of 45 rad/s is the torque-speed law no-load intercept. The development operating-speed check uses 40 rad/s for wheels; leg no-load intercepts are 19.0315 rad/s (hip/thigh) and 9.51575 rad/s (calf). These values were not increased.

The repository legacy flat battery also completed all 41 forward/lateral/yaw/pose rollouts; 2 reported falls. This is separate from the 28 development constraint cases and is not a qualification pass. Exact commands and outcomes are in `iterations/stride_control/benchmarks/v4/legacy_flat/runs.csv`.
