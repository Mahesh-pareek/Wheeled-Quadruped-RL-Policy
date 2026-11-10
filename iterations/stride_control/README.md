# Stride control v2

The selected `traction5` controller reaches 7.6353 m/s sustained world-forward speed over the final four seconds of a nominal 100 m dash. It completes 100 m in 14.7333 s, averaging 6.7873 m/s including acceleration. This is local simulation evidence, not an official competition score.

The [model card](../../submission/MODEL_CARD.md) contains the comparison, validation scope, architecture, training stages and limitations. The selected deployment artifact is [submission/final.pt](../../submission/final.pt), with a reconstructible weight bundle and per-expert descriptors beside it. [Training lineage](../../lineage/stride_control_v2/) preserves the selected raw checkpoints, original learner parameters, source snapshots, warm starts and traction-classifier dataset. [Measurements](benchmarks/v2/) retain individual selected-policy cases and reference comparisons.

The controller combines an it21-derived sprint actor, two newly terrain-trained actors and an it11-derived pose actor. A sensor-only traction ensemble controls sprint activation and conservative recovery. V3 is a comparison reference; its weights are not part of this final bundle. Training now covers all 28 leg collision shapes rather than missing the 20 numbered thigh/calf shapes.

Across 201 executed validation cases, the selected controller has no detected falls or modeled self-collisions. This does not imply complete task success: 10 cm stairs remain incomplete, high-speed ice and long sand cases miss tracking criteria, and fast pose accuracy is limited. The fixed-command technical proxy is 92.90/100, compared with v3's 88.38 and it11's 91.82; the previous selected v1 retains a small advantage at 93.10.

Robot XML/URDF files match central main and the shared reference assets byte-for-byte. This PR changes no robot or actuator limits. All comparisons use identical robot and actuator physics. The bundled backtester and fine-step scorecard retain their separately documented evaluation protocols; see [provenance](benchmarks/v2/robot_provenance.json).

Run reconstruction and unit checks from the repository root:

```bash
python scripts/stride_control/verify_package.py submission
python scripts/stride_control/verify_lineage.py
python -m pytest tests/stride_control -q
```

`campaign.pbs` runs training through the main queue from an isolated iteration directory. GPU computation, Python, evaluation and packaging belong on a compute node. Keep all writes inside the iteration's own directory, preserve earlier checkpoints, and leave shared environments unchanged. Exact training variables are recorded in each stage's `experiment.json`.

The package is prepared for team review with the limitations recorded in the model card.
