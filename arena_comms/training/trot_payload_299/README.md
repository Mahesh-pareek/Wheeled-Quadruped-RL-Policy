# trot_payload_299: raw checkpoint, recipe and checklist of the trot net in `policies/trot_payload_299_cmdramp_cap7` (pc-b → pc-e)

## Files
| file | what |
|---|---|
| `model_299.pt` | raw training checkpoint (actor, critic, optimizer, frozen Stride teacher), sha256 starts `4774fdfe28df8637` |
| `params/` | its `env.yaml`, `agent.yaml`, `deploy.yaml` |
| `scripts/run.sh` | fine-tune from it with its exact recipe; `EXTRA="KNOB=v"` adds/overrides one knob |
| `overlay/` | copied over the `../trot_stepping/code` tree by `run.sh`: newer `surfaces.py` (`STRIDE_SURF_MIX`) and `warm/bank_handover_v1.pt` (6,536 recorded slow-net rolling states at 1.8-3.4 m/s, for `STRIDE_ROLL_BANK`) |
| `scorecard/wrap.sh` | checkpoint → `Cap(Slew(TractionPolicy))` deploy build (net in the nominal slot, integral gain 8, wheel clip ±33, rise 1.0 m/s/s, cap 7); rebuilding `model_299.pt` with it gives outputs identical to the posted `policy.pt` |
| `scorecard/card.sh` + `score.py` + `loop_cheap.json` + `sensors_noimu.json` | the 8-case checklist and its 7 pass/fail rows |

## Recipe (what `run.sh` sets)
Parent `trot_track_100` (= RT 100, `../trot_stepping/code/warm/RT_model_100.pt`), 300 iterations, 2048 envs; the only change
against the parent's recipe is `STRIDE_NOMINAL_FRACTION` 0.65 → 0.4 (payload on 60 % of resets, up to 12 kg, CoM ±8.4 cm x/y,
0.10-0.268 m z). Kept: forward tracking 4.0, directional progress 3.0, speed cap 7.5, top command band 3-7.5 with ±1.5 m/s
offsets, 40 % rolling starts at 2-7 m/s, 0-300 N shoves every 4-8 s, wheel-speed penalty from 31 rad/s (33 hard), bench leg
motors, torque-over-90 % penalty -1, 2.5 ms sim step with decimation 8.

```bash
bash scripts/run.sh time                                          # 30 iterations, check the knob lines
EXTRA="STRIDE_W_TRACKX=8.0" bash scripts/run.sh full 300 2048 track8   # one change per run
```

## Checklist (per 100 iterations)
```bash
export CODE=$WORK/code PY=python BT=<speed-bands v6 checkout>/realism_backtest
bash scorecard/wrap.sh $WORK/code/logs/.../model_100.pt /tmp/b100 && bash scorecard/card.sh /tmp/b100 track8_100 4
```
Rows and bars: falls (none) · pitch at start and steps ≤ 10° · leg saturation ≤ 15 % of steps (cases that stay up) ·
no rolling lock (8-15 s mean ≥ 4.5 m/s on every sudden 0 → 7) and dips ≤ 0.5 · |v - cmd| ≤ 0.3 at 3/4/5 · cmd 7 ≥ 6.0 m/s ·
5 m/s within 5 s of a sudden cmd 7.

## What we learnt from our own single-knob runs (same scorecard)
- The net keeps drifting back into the **rolling lock at ~2.35 m/s** (wheels near the 30-33 rad/s cap) as training goes on.
  Forward tracking 4 → 8 and torque-over-90 % -1 → -3 (both from RT 100) locked on every sudden start by 200-299; a
  stepping reward (`STRIDE_STEP_W` 5) locked at every command by 399. Check every 100 and keep the early checkpoint.
- Payload on 60 % of resets (this net) is the only change that removed the lock through 299.
- Starting 30 % of resets from the rolling bank with a 4.5-7 m/s command (`STRIDE_ROLL_BANK=warm/bank_handover_v1.pt
  STRIDE_ROLL_BANK_FRAC=0.3 STRIDE_ROLL_HICMD=4.5:7.0`, from RT 100) gave the best checkpoint so far at 100: no lock,
  tracking 3.13 / 4.30 / 5.40, cmd 7 5.63 m/s, 9.5 % saturation; by 200 the 12 kg start locked again.
- Grass/gravel mix (`STRIDE_SURF_MIX=0.15:0.15:0.3:0.2:0.2`) from this net: 100 accelerates fastest (5.1-5.7 s to 5 m/s)
  but cmd 7 drops to 5.44.
- No run has reached 6.0 m/s at cmd 7 without falls; on the bench leg curve the legs already saturate near 5.8 m/s.

## Scene and back-tester for the checklist
`loop_cheap.json` uses `scorecard/zz_view_roll.xml`: copy it next to `scene_flat.xml` in the back-tester checkout's
`xterra_loco/mjlab/assets/dhav1w/xmls/`. It is `scene_flat.xml` with the realistic floor (friction 0.8 / 0.02 / 0.01, rolling
resistance 0.01, condim 6, priority 2); the plain `scene_flat.xml` floor has no rolling resistance and gives 0.2-0.5 m/s more.
Back-tester: speed-bands v6 `realism_backtest` at `c131e36` (bench leg curve, braking side mirrored), no local changes.
