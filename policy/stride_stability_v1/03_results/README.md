# Stability comparison results

## 01 — Read the conclusion

[RESULTS.md](RESULTS.md) compares this candidate with the unchanged speed bands v2 default
and the slower control. The candidate improves measured safety coverage but is
not universally faster, collision-free or hardware-ready.

## 02 — Evidence

| File | What it answers |
|---|---|
| `matched_84_cases.json` | Every matched case and its baseline/control/candidate outcome |
| `fresh_seed_summary.json` and `additional_cases_*.json` | Additional stop, transition and push outcomes |
| `endurance_comparison.json` | Four 60-second candidate runs and matched references |
| `motor_load_comparison.json` | Delivered motor load trade-off, separate from request clipping |
| `speed_stability_comparison.png` | Matched 12-second flat speed, drift and motor-request comparison |
| `remaining_stop_collision.png` | Joint motion around the remaining stop collision |
| `integration_verification.json` | Default-file hashes, raw checkpoint consistency, recorded replay and rebuild checks |
| `tested_package_verification.json` | Exact tested archive and local reconstruction parity |
| `reproduction/` | Evaluator provenance, suites, settings and measured-motor overrides |

## 03 — Compare under the same conditions

Use the team realism evaluator, not an ideal-only simulation. Match the motor and
braking laws, sensing/noise, 5 ms action delay, 0.5 ms RK4 evaluation physics,
commands, payload and seeds. Both plateau and mirrored braking assumptions were
checked; measured braking data is still unavailable. Training used a different
2.5 ms physics step; do not mix that up with evaluation.

The 84-case manifest records the selected scenarios and argument lists. It is a
reproduction record, not a command that should be pasted without replacing paths.
Run each policy with its own explicit `--policy` and `--deploy-cfg`, and write
outputs outside the source checkout. The full default 4,640-run arena was not
repeated. Aggregate pass counts from different test sets must not be compared.

## Notes

The raw research identifier is `speed_preserve25`. Source paths in historical
JSON reports identify the original runs; they are not portable executable paths.
The separate training guide states the retraining limitations.
