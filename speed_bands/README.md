# speed_bands: how `submission/final.pt` is built

`final.pt` holds two complete policies and picks one by the commanded forward speed (see `submission/MODEL_CARD.md`). Nothing in this folder trains anything. It combines policies that were already exported to TorchScript.

```
inputs/stride_v3 ──> stride_retry ──┐
                                    ├─> lowspeed_router ─> input_clip ─> strip_debug ─> cmd_shape ──┐   "outer"
inputs/spikepush600 ──┐             │                                                               │
                      ├─> slow_pair ┘                                                               ├─> speed_bands ─> strip_debug ─> final.pt
inputs/spikepush600_newxml ┘                                                                         │
inputs/gallop ───────────────────────────────────────────────────────────────────────────────────────┘   "gallop", 1.5-5.5 m/s
```

## Rebuild
From the repo root, in the project venv:

```bash
bash speed_bands/build/build.sh /tmp/sb
```

This rebuilds `final.pt` with the shipped file's actions exactly: max difference 0.0 over 4,000 steps whose command crosses every band edge (0 → 3 → 7 → 0 → 1.6 → 5.6 → 1.0 → 8.5 → 2.0 m/s). `deploy.yaml` comes out byte-identical; the `.pt` archive bytes change with the build time.

| step | script | what it does |
|---|---|---|
| 1 | `build/slow_pair.py` | Two slow nets in one module. PR #17's spikepush600 drives when calm. The same net retrained on the current `dhav1w.xml` drives while the gyro reports a shove: `max(|wz − wz_cmd|, 0.7 |wx|)` passes the middle of 1.4-2.2 rad/s, and the switch holds until the signal has stayed below 1.4 for 1 s. Its weight rises in 0.1 s and falls in 0.4 s. |
| 2-4 | `build/stride_retry.py`, `build/lowspeed_router.py`, `build/input_clip.py` | PR #17's router build (byte-identical to `outer_router/router_v2/build/`, same arguments), with the slow pair in place of the single slow net. |
| 5 | `build/cmd_shape.py` | Brake ramp. A brake that starts above 2.5 m/s lowers the forward command the router sees at no more than 3 m/s², and never more than 2.4 m/s above the real command. Brakes that start lower, and all command rises, pass unchanged. |
| 6 | `build/speed_bands.py` | The speed bands. Outer below 1.5 m/s and above 5.5 m/s, gallop in between, with hysteresis (1.2 and 5.0 m/s on the way down) and a 0.2 s crossfade. Its band speed follows a falling command at no more than 3 m/s². Reverse and pose commands always go to the outer policy. Its `--stall_dq` option is off (0); see the stairs note in the model card. |
| 7 | `iterations/it10_heading/strip_debug.py` | Drops TorchScript debug members, which record local paths. Actions are unchanged. |

## Inputs and where they were trained

| input | from |
|---|---|
| `inputs/stride_v3/policy.pt` | PR #14's Stride v3, byte-identical to `outer_router/router_v2/inputs/stride_v3/`. Training code: `outer_router/stride_v3_training/`. Stage checkpoints: PR #14. |
| `inputs/spikepush600/policy.pt` | Byte-identical to `outer_router/router_v2/inputs/spikepush600/`. Lineage legs-only v5lim → v6w5 → it21b → spike600 → spikepush600, with each checkpoint, params and exact code in `outer_router/legs_only/models/` and `outer_router/router_v2/training/`. |
| `inputs/spikepush600_newxml/policy.pt` | The same lineage and code as the row above, re-run with this repo's current `dhav1w.xml` for the two legs-only stages (see `outer_router/README.md`), with the same picks: v5lim `model_3999`, v6w5 `model_2999`, it21b `model_1600`, spike600 `model_600`, spikepush600 `model_600`. The last checkpoint and its run's params are in `training/spikepush600_newxml/`. Run folder `2026-11-14_12-11-20_spike_push_spike_push`. |
| `inputs/gallop/policy.pt` | `submission/final_weights.pt` (gallop stage 14), lineage and code in `gallop_chain/`. |

Full checksums:
```
939c7ec4f6dec998ae45d926476f1150945b37c47e66354a8a0a60e831c4e8f3  inputs/stride_v3/policy.pt
e93deb5112964734efa4dc618c6c30cfbfceae92599b715cd5b2115ea107c27c  inputs/spikepush600/policy.pt
85343bc3b6f9874808b9dd4134a13cf4c471c4ae7a9fe51e3cbfb1d5c4264ff2  inputs/spikepush600_newxml/policy.pt
c4f593231c8fea4bc3d67fcca99df514ee700f83d372bba7c6a40cbdb190946b  inputs/gallop/policy.pt
97a3cbb05a8a9e1cbb2232a6f0cf2136c8d35e7adfdd3b719881ab9d40671c39  training/spikepush600_newxml/model_600.pt
```

## Exports (rebuild difference 0.0 on 1,024 random inputs)
```bash
# gallop, from gallop stage 14
python iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/stages/14_push16to20/params gallop --sym 0 --vx 8.5
# new-XML slow net, PR #17's export command
python iterations/it10_heading/make_submission.py speed_bands/training/spikepush600_newxml/model_600.pt speed_bands/training/spikepush600_newxml/params spikepush600_newxml --add_gI 12 --vx 7.0
```
Each writes `submissions/final/<name>/policy.pt`; `strip_debug.py` then gives the file in `inputs/`.
