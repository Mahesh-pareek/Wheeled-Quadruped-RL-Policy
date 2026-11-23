# speed_bands: how `submission/final.pt` is built

`final.pt` holds two complete policies, picks one by the commanded forward speed, and clamps the result to the measured leg-actuator curve (see `submission/MODEL_CARD.md`). `build/` trains nothing: it combines policies that were already exported to TorchScript. `training/` holds the checkpoints and settings of the two slow nets trained for this folder (`spikepush600_newxml`, and `hh400`, which is trained from it).

```
inputs/stride_v3 ──> stride_retry ──┐
                                    ├─> lowspeed_router ─> input_clip ─> strip_debug ─> cmd_shape ──┐   "outer"
inputs/spikepush600 ──┐             │                                                               │
                      ├─> slow_pair ┘                                                               ├─> speed_bands ─> clamp ─> strip_debug ─> final.pt
inputs/hh400 ──────────┘                                                                             │
inputs/gallop ───────────────────────────────────────────────────────────────────────────────────────┘   "gallop", 1.5-6.5 m/s
```

## Rebuild
From the repo root, in the project venv:

```bash
bash speed_bands/build/build.sh /tmp/sb
```

This rebuilds `final.pt` with the shipped file's actions exactly: max difference 0.0 over 3,072 stateful steps whose command sweeps 0 to 9 m/s. `deploy.yaml` comes out byte-identical; the `.pt` archive bytes change with the build time.

| step | script | what it does |
|---|---|---|
| 1 | `build/slow_pair.py` | Two slow nets in one module. The outer router's spikepush600 drives when calm. hh400, its shove-trained version, drives while the gyro reports a shove: `max(|wz − wz_cmd|, 0.7 |wx|)` passes the middle of 1.4-2.2 rad/s, and the switch holds until the signal has stayed below 1.4 for 1 s. Its weight rises in 0.1 s and falls in 0.4 s. |
| 2-4 | `build/stride_retry.py`, `build/lowspeed_router.py`, `build/input_clip.py` | The outer router's build (byte-identical to `outer_router/router_v2/build/`, same arguments), with the slow pair in place of the single slow net. |
| 5 | `build/cmd_shape.py` | Brake ramp. A brake that starts above 2.5 m/s lowers the forward command the router sees at no more than 3 m/s², and never more than 2.4 m/s above the real command. Brakes that start lower, and all command rises, pass unchanged. |
| 6 | `build/speed_bands.py` | The speed bands. Outer below 1.5 m/s and above 6.5 m/s, gallop in between, with hysteresis (1.2 and 6.0 m/s on the way down) and a 0.2 s crossfade. Version 1 switched at 5.5 / 5.0 m/s. Its band speed follows a falling command at no more than 3 m/s². Reverse and pose commands always go to the outer policy. Its `--stall_dq` option is off (0); see the stairs note in the model card. |
| 7 | `build/clamp/clamp.py` | Torque clamp, cap 1.0. Each leg joint's PD target is moved so that `kp (target - q) - kd dq` at the newest joint state fits the bench-measured actuator curve (hip/thigh fit; knee = torque ×2, speed ÷2; braking side flat at the plateau; wheels keep the simulator law). The wrapped policy runs isolated: it is fed its own last 6 raw actions as `last_action`. `build/clamp/actcore.py` holds the shared observation layout and the isolation wrapper; `build/clamp/consts.json` holds the gains and scales, regenerated identically by `build/clamp/consts.py <repo root> submission/final.pt submission/deploy.yaml <out.json>`. |
| 8 | `iterations/it10_heading/strip_debug.py` | Drops TorchScript debug members, which record local paths. Actions are unchanged. |

## Inputs and where they were trained

| input | from |
|---|---|
| `inputs/stride_v3/policy.pt` | Stride v3, byte-identical to `outer_router/router_v2/inputs/stride_v3/`. Training code: `outer_router/stride_v3_training/`. Stage checkpoints: the `stride-control/version-3_2026-11-11_02-04-57` branch. |
| `inputs/spikepush600/policy.pt` | Byte-identical to `outer_router/router_v2/inputs/spikepush600/`. Lineage legs-only v5lim → v6w5 → it21b → spike600 → spikepush600, with each checkpoint, params and exact code in `outer_router/legs_only/models/` and `outer_router/router_v2/training/`. |
| `inputs/hh400/policy.pt` | The shove net. spikepush600's lineage and code re-run with this repo's current `dhav1w.xml` for the two legs-only stages (see `outer_router/README.md`), with the same picks: v5lim `model_3999`, v6w5 `model_2999`, it21b `model_1600`, spike600 `model_600`, spikepush600 `model_600` (checkpoint and params in `training/spikepush600_newxml/`, run folder `2026-11-14_12-11-20_spike_push_spike_push`). Then 400 more iterations of the same last stage with the `heading_hold` weight -4.0 instead of -2.5: `training/hh400/` (checkpoint, params, patch, command, how it was picked). |
| `inputs/gallop/policy.pt` | `submission/final_weights.pt` (gallop stage 14), lineage and code in `gallop_chain/`. |

Full checksums:
```
939c7ec4f6dec998ae45d926476f1150945b37c47e66354a8a0a60e831c4e8f3  inputs/stride_v3/policy.pt
e93deb5112964734efa4dc618c6c30cfbfceae92599b715cd5b2115ea107c27c  inputs/spikepush600/policy.pt
ec12c0023cc26b089de6c3a81d6ae676cad1190d37f4e0d91227e34d3685a767  inputs/hh400/policy.pt
c4f593231c8fea4bc3d67fcca99df514ee700f83d372bba7c6a40cbdb190946b  inputs/gallop/policy.pt
97a3cbb05a8a9e1cbb2232a6f0cf2136c8d35e7adfdd3b719881ab9d40671c39  training/spikepush600_newxml/model_600.pt
dc13263a26487b416ba4878354640d899f8ddb6c605dca41554d042bceded357  training/hh400/model_400.pt
```

## Exports (rebuild difference 0.0 on 1,024 random inputs)
```bash
# gallop, from gallop stage 14
python iterations/it10_heading/make_submission.py submission/final_weights.pt gallop_chain/stages/14_push16to20/params gallop --sym 0 --vx 8.5
# shove net hh400, the outer router's export command
python iterations/it10_heading/make_submission.py speed_bands/training/hh400/model_400.pt speed_bands/training/hh400/params hh400 --add_gI 12 --vx 7.0
```
Each writes `submissions/final/<name>/policy.pt`; `strip_debug.py` then gives the file in `inputs/`.
