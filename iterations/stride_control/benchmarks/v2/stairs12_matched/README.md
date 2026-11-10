# Matched 12 cm stair safety comparison

The actual PR #12 submission (`it21_b model_1600`) makes front-right / rear-right
wheel contact at **1.805 s**. Frozen Stride control v2 has no detected self-contact
or fall over **16 s** in the same case. **V2 still stalls and fails the mission**:
its command-aligned progress is 1.02251 m, or 12.78% of the requested progress.
This is a specific observed safety improvement, not successful stair climbing or
proof that self-collisions have been eliminated in other conditions.

| Measurement | PR #12 model 1600 | Frozen v2 |
| --- | ---: | ---: |
| Executed duration | 1.805 s, stopped on contact | 16.000 s |
| Modeled self-contact | `FR_wheel_collision` / `RR_wheel_collision` | None detected |
| Physical fall | No | No |
| Safety pass | No | Yes |
| Mission success | No | No |
| Command-aligned useful progress | 0.95817 m | 1.02251 m |
| Mean body-forward speed over executed interval | 0.53084 m/s | 0.06391 m/s |
| Mission failure | Safety: self-collision | Insufficient progress; tracking tolerance exceeded |

The different executed durations make the two mean speeds unsuitable as a speed
improvement comparison. The early-stopped reference's `progress_fraction=1.0`
is computed against its executed interval; it does not mean the 16-second
mission succeeded.

## What is reproduced

[The PR #12 review](https://github.com/platipusperry13/xterra-central/pull/12#issuecomment-6683006361)
reports a self-collision at 1.8 s on the first 12 cm stair in the nominal,
seed-42 terrain holdout. This pair reproduces that timing and identifies the
contacting geoms. It uses the actual PR #12 deployment artifact from commit
`e9953e50d63cc2ddca76901eb81b15f4939dc480`, not v2's preserved model-1400 ancestor.
The full original evaluation environment has not been independently recovered.

The scene is copied **byte-for-byte** from the preserved `backtester_v2.zip`
member recorded in [provenance.json](provenance.json), with a unique filename to
avoid overwriting a generated scene. Its SHA256 is
`1427f45b0011ef99c54d2c7b5a3bd4735203883dc36862c20772084b7f0dae03`.
Only the scene comes from that archive. Both runs use this branch's robot XML,
verified byte-identical to PR #12 and central main, SHA256
`bf8c277906ab0d9710fb5b4d85e9466d24ad0eb38d5b3861e52f892baa1e5d40`.
The archive's older robot, which has different wheel inertias, is not used.
No policy, weights, robot, actuator limits or evaluator code changed for this
comparison.

The current generator produces the same stair geometry with different terrain
contact properties. An earlier paired run on that regenerated scene did **not**
reproduce the collision: both policies remained safe and failed progress and
tracking. Its hash and measurements are retained in `provenance.json`.

The distinction is physical, not just a filename difference. After this
harness's terrain-priority adjustment, floor and stair geoms have:

| Effective property | Archived scene | Regenerated scene |
| --- | --- | --- |
| Priority / contact dimension | 2 / 6 | 2 / 6 |
| Friction: sliding, torsional, rolling | `1, 0.005, 0.0001` | `0.8, 0.02, 0.01` |
| `solref` | `0.02, 1` | `0.02, 1` |
| `solimp` | `0.9, 0.95, 0.001, 0.5, 2` | `0.95, 0.99, 0.001, 0.5, 2` |

Thus effective friction and impedance differ. These runs do not isolate which
coefficient causes the behavioral change. Regenerating the archived fixture
would invalidate this reproduction.

## Reproduce from the repository root

Use the backtester environment; these records used Python 3.13.2, MuJoCo 3.10.0,
PyTorch 2.13.0 and NumPy 2.4.6 on macOS arm64. Full runtime and source hashes are
in `provenance.json`. GitHub CLI access to the private central repository is
required to retrieve the comparison policy. The frozen v2 policy is already in
`submission/`.

```bash
python - <<'PY'
import base64
import hashlib
import json
import subprocess
from pathlib import Path

root = Path('iterations/stride_control/benchmarks/v2/stairs12_matched')
provenance = json.loads((root / 'provenance.json').read_text())
reference = Path('analysis/stride_control/stairs12_reference')
reference.mkdir(parents=True, exist_ok=True)
repo = provenance['baseline']['repository']
for name in ('final.pt', 'deploy.yaml'):
    expected = provenance['baseline']['files'][name]
    blob = expected['git_blob_sha1']
    response = subprocess.run(
        ['gh', 'api', f'repos/{repo}/git/blobs/{blob}'],
        check=True, capture_output=True, text=True,
    )
    record = json.loads(response.stdout)
    assert record['sha'] == blob and record['encoding'] == 'base64'
    data = base64.b64decode(record['content'])
    assert hashlib.sha256(data).hexdigest() == expected['sha256'], name
    (reference / name).write_bytes(data)
checks = {
    reference / name: provenance['baseline']['files'][name]['sha256']
    for name in ('final.pt', 'deploy.yaml')
}
checks[Path(provenance['scene']['path'])] = provenance['scene']['sha256']
checks[Path(provenance['robot']['file'])] = provenance['robot']['pr12_sha256']
checks[Path('submission/final.pt')] = provenance['candidate']['policy_sha256']
for path, expected in checks.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, str(path)
print('Reference, candidate, scene and robot hashes verified.')
PY

python -m backtester \
  --policy analysis/stride_control/stairs12_reference/final.pt \
  --suite iterations/stride_control/benchmarks/v2/stairs12_matched/scenario.json \
  --mode nominal --seed 42 --actuator-model auto \
  --sim-timestep 0.005 --impratio 10 \
  --motor-noise-std 0.01 --motor-noise-correlation-s 0.02 --analyze-decim 1 \
  --out analysis/stride_control/stairs12_matched_it21

python -m backtester --policy submission/final.pt \
  --suite iterations/stride_control/benchmarks/v2/stairs12_matched/scenario.json \
  --mode nominal --seed 42 --actuator-model auto \
  --sim-timestep 0.005 --impratio 10 \
  --motor-noise-std 0.01 --motor-noise-correlation-s 0.02 --analyze-decim 1 \
  --out analysis/stride_control/stairs12_matched_v2
```

Use new output directories for repeated executions. Keep scenario ID
`holdout_stairs_12cm`: the runner hashes base seed, scenario ID and trial into
the actual seed **3774609991**. Both cases request 0.5 m/s for 16 seconds, start
at x=0 with no payload, and terminate on a safety failure. Policy calls occur
at 50 Hz; physics uses 5 ms steps, impedance ratio 10 and the same seeded 1%
correlated motor disturbance. Nominal mode does not sample the randomization
ranges retained in the scenario definition.

## Records and limits

`it21/mission_metrics.json` and `v2/mission_metrics.json` are unmodified analyzer
outputs from the paired replay on this submission branch. The reference event
stream is also verbatim. The analyzer does not create a mission-event file when
there are no events; `v2/mission_events.jsonl` is an explicitly empty stream.
The event's `mission.csv` reference names the CSV generated by the commands
above under each case's `analysis/` directory. Full streams and manifests are
regenerated there. The compact records here retain full-precision measurements,
including host timing fields; those timing fields are not safety evidence or
onboard performance measurements.

The physical metrics match a separate earlier local replay exactly. This
supplement is one paired case, separate from the original 201-run v2 validation
collection. No additional speed result, multi-seed safety guarantee, broad
self-collision fix, ice/sand improvement or hardware claim follows from it.
