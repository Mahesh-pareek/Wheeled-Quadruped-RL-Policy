# sprint9: a learned sprint correction on top of the F2 router v3

`submission/final.pt` = F2 router v3 (PR #17's `final.pt`, unchanged inside) wrapped by `SprintResidual`
(`residual.py`): a small linear state-feedback correction to the 16 actions, learned with Augmented Random Search
directly in the scoring simulator (`python -m backtester`), switched on only at the top sprint command.

```
a = router_v3(obs) + g * limit * tanh(W @ [ (phi(obs) - mu) / sd , 1 ])
phi  = newest frame of gyro (3), projected gravity (3), joint pos (16), joint vel (16), last action (16) = 54 values
W    = 16 x 55, mu / sd = feature normalisation from 4 baseline dashes, limit = hip 0.4, thigh 0.8, calf 0.8, wheel 1.0
g    = clamp((cmd_x - 8.49) / 0.01, 0, 1) * Stride sprint weight * (no recovery hold) * (no guard) * router fast weight
```

With `W = 0`, or any command below 8.49 m/s, the actions are bit-identical to PR #17's `final.pt`.

## Files

| file | what |
|---|---|
| `residual.py` | the wrapper module and `build(base_pt, out_pt, W, mu, sd, limit, gate_lo, gate_span)` |
| `ars.py` | ARS V2-t (Mania et al. 2018): antithetic directions on common seeds, top-k update, every rollout a real backtester run (MuJoCo RK4 5 ms, impratio 10, 1 % motor noise), fitness = mean forward speed over t in [6, 18] s of a cmd 8.5 flat dash from rest, minus 6 for an unsafe run, minus 0.05 / deg of tilt above 40 |
| `dash_score.py` | the acceptance test: multi-seed 30 s flat dash (optionally with payload), best 2 s, last-10 s mean, 100 m time |
| `run_ars.sh` | the exact commands of the shipped run |

## How the shipped weights were made

1. `ars1s`: ARS from `W = 0`, 14 directions, top 7, noise 0.03, step 0.02, 18 s dashes, 4 centre seeds (~80 iterations).
2. `ars8L`: ARS resumed from `ars1s`'s best centre, 28 directions, top 10, same settings; the shipped `W` is its best
   centre at the time of the acceptance test (centre fitness 8.78 vs 8.61 for `W = 0`).
3. `build(...)` with PR #17's `final.pt`, then the gate was narrowed from the search's 7.5-8.0 ramp to 8.49-8.5
   (the search only ever ran at cmd 8.5; the wider ramp was slower than PR #17 at cmd 8.0-8.25). At cmd 8.5 the two
   builds give identical actions.

`submission/final_weights.pt` holds the learned tensors (`W`, `mu`, `sd`, `limit`, `gate_lo`, `gate_span`, feature
indices) and the sha256 of the base policy they wrap. Rebuild:

```python
import torch, sys; sys.path.insert(0, "sprint9"); import residual
w = torch.load("submission/final_weights.pt")["residual_state_dict"]
residual.build("<PR #17 final.pt>", "final.pt", w["W"], w["mu"], w["sd"], w["limit"],
               float(w["gate_lo"]), float(w["gate_span"]))
```

Tested on: flat dashes at cmd 7.5-8.5 and 5 / 10 kg payload (see `submission/TESTS.md`). Arena levels are unaffected
by construction (all commands there are below 8.49 m/s).
