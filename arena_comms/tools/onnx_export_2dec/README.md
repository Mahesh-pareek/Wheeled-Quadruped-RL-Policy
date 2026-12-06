# final.pt → final.onnx

ONNX export of the pushed build (`xterra-central-sbv5g/submission/final.pt`, sha256 `df1d41ad…`). The pushed build and
PR 44 are not changed; everything here reads final.pt.

## Files

| file | what |
|---|---|
| `tree_fn.py` | final.pt as a branch-free, stateless function `step(obs, state) -> (action, state)`. Weights, settings and thresholds are read from final.pt; the logic mirrors `policy/blocks.py` and the nets' wrappers block by block |
| `export_onnx.py` | `python -I export_onnx.py final.pt out/final.onnx` (torch.export-based exporter, opset 18) |
| `onnx_policy.py` | runner, numpy + onnxruntime only: `pol = OnnxPolicy("final.onnx"); pol.reset(); a = pol.act(obs)` |
| `check_tree.py` | parity vs final.pt over 9 scenarios / 10,222 steps: `--states` (eager, every state value) or `--onnx out/final.onnx` |
| `dbg_ort.py` | per-step ORT vs eager from identical state (finds discrete flips) |
| `bench.py` | latency / memory, `pt` or `onnx` |
| `clamp_onnx.py` | step 1 (Clamp block alone) |

## The model

inputs `obs [1,360] f32`, `state [366] f32`, `reset [1] bool`; outputs `action [1,16] f32`, `state_next [366] f32`.
`reset = True` on the first step of an episode does what `final.pt.reset()` does (the gyro-bias calibration survives it,
as in final.pt). Metadata: `initial_state`, `state_layout` (each entry named by its buffer path in final.pt),
`source_sha256`. Each net's MLP sits in an `If` node and runs only on steps where final.pt uses its output.

## Parity (2 Dec)

* eager `tree_fn` vs final.pt: **0 difference** in the action and in every state value on all 10,222 steps (episode
  starts, standstill gyro calibration, stuck-wheel escape, steep slope + stair risers, turn in place, sprint guard /
  recovery / retry, NaN and out-of-range commands, the build.py and eqcheck sweeps).
* final.onnx in onnxruntime vs final.pt: max action difference **1.4e-4** (float32 matmul rounding of ORT's kernels,
  accumulated through the heading filters); from identical state no step differs by more than 1e-4 in any state value,
  i.e. no counter, latch or switch ever takes a different value.

## Things that had to match TorchScript exactly

* scalar logic runs in float64 (TorchScript floats are doubles), cast to float32 where the original stores or uses it
* TorchScript `max(a, b)` is `a > b ? a : b` and the list form keeps the first element unless a later one is strictly
  larger; both differ from `torch.maximum` on NaN (`bmax/bmin/lmax/lmin`)
* the exporters write a bare Python float as a float32 constant cast to double (0.3 → 0.30000001); `F64Scalars` turns
  every number meeting a float64 tensor into an exact float64 tensor
* onnxruntime has no double `Atan`/`Asin`: float32 seed + two Newton steps on double `sin`/`cos`

## Limits

The converter knows the block types in this build. Retrained nets and different SETTINGS numbers convert as is; a new
block type or changed block code needs the converter updated, and `check_tree.py` shows a mismatch if it isn't.
HeadHold `dist_reset` and Stride's sprint-confidence classifiers are not implemented (not used by this build; the
converter stops with an error if they are on).

## Speed and memory (laptop, 1 thread; the Pi was not measured)

* `final.pt` with the Pi runner's settings (`load_low_latency.py`): 0.52 ms / step median (p99 0.57). `final.onnx` in
  `OnnxPolicy`: 1.02 ms median (p99 1.20, max 1.36) on an idle laptop (2 Dec, 2,000 steps); an earlier 1.5 ms was measured
  with other jobs running. ONNX is about 2x slower here: the graph has ~3,300 small nodes of scalar logic, and the tuned
  TorchScript interpreter handles those faster on x86.
* process memory: 100 MB RSS (onnxruntime) vs 1.33 GB (torch). The 1.33 GB is the CUDA build of torch in this venv;
  a CPU-only torch was about 480 MB earlier. The gain on the Pi is the torch runtime, not 13x.
* every stream so far is synthetic; a replay of a real rollout's observations is still to do.
