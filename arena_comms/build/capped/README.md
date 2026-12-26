# Capped build kit (V8 layout, clip or governor)

Build any sprint arm into pc-d's V8 layout (sprint from 4.0) behind the wheel cap, like for like.

**Base:** the speed-bands v6 head `c0d22fb` (renamed tree, both load detectors, eased FastMixer tilt guard; the kit for `a258687` is commit `7e4daf1` of this folder). `blocks.py` here is that file plus three
off-by-default options (`blocks.patch` is the diff):
- `Clamp(wheel_vmax)`: wheel velocity targets clipped to ±wheel_vmax rad/s (pc-d's clip, same place in the chain);
- `Clamp(wheel_gov_lo, wheel_gov_hi)`: governor; drive torque fades from full at |dq| = lo to 0 at hi (predicted wheel
  speed), target never beyond hi, braking untouched;
- `SlowOrFast(slow_wheel_max)`: slow nets' wheel targets clipped to ±max.

`tree.py` and `build.py` are unchanged (the variant JSON reaches these options through `clamp` / `slow_or_fast`).

## Use
```
# in a checkout of c0d22fb
cp arena_comms/build/capped/blocks.py policy/blocks.py
python -I policy/build.py <out> --variant "$(cat arena_comms/build/capped/v8_gov.json)"  --net fast_sprint=<arm.pt>
python -I policy/build.py <out> --variant "$(cat arena_comms/build/capped/v8_clip_lg9.json)" --net fast_sprint=<arm.pt>
```
`<out>` gets `final.pt` + `deploy.yaml`. `--net` takes any net name (`fast_sprint`, `fast_robust`, `fast_recovery`,
`gallop`, `gallop_recovery`, `slow_calm`, `slow_shove`); the arm must be exported like `policy/nets/fast_sprint.pt`.

## Variants
| file | cap | layout | load detectors |
|---|---|---|---|
| `v8_clip.json` | target clip ±34 | sprint from 4.0, `hi_dn` 3.6, TiltFix 4.0–4.5, HeadHold to 4.0 | first only (= pc-d's V8 exactly) |
| `v8_clip_lg9.json` | target clip ±34 | same | both (shipped) |
| `v8_gov.json` | governor 33/35 + slow nets clipped ±34 | same | both (shipped) |

## Checks (eqcheck.py, 2,650 stateful steps, 0–9 m/s, brake, turns, pose, tilt spikes)
- no variant vs the shipped `submission/final.pt`: max |diff| **0**;
- `v8_clip.json` vs pc-d's V8 `final.pt` (`94c1d75e…`): max |diff| **0** (file hash differs: renamed classes; same actions);
  `deploy.yaml` identical;
- `v8_clip_lg9.json` vs V8: 0 on these synthetic inputs (the second detector only acts on a real heavy load from 5 m/s);
- `v8_gov.json` vs V8: 0.42 (governor vs clip, expected).

## FastMixer-band variants (added after pc-a's gov V8 vs tilthold finding)
`tilthold` did **not** use `sprint_from`. It moved FastMixer's own blend band (`terrain_low` / `terrain_high` 4.25 / 4.5,
shipped 7.0 / 7.5), so the robust → sprint blend and its sprint-mode settings start at 4.5. It also had `hi_dn` 4.25.
| file | cap | layout |
|---|---|---|
| `th_gov.json` | governor 33/35 + slow clip 34 | = `v6_gov_sprint45_tilthold` (eqcheck diff **0** vs its policy.pt) |
| `th_clip.json` | clip ±34 | same layout behind the clip |
| `v8t_gov.json` / `v8t_clip.json` | governor / clip | V8 hand-over (4.0 / 3.6, TiltFix 4.0–4.5, HeadHold 4.0) with the FastMixer band at 3.75 / 4.0 |

## Update for `c0d22fb`
`blocks.py` now carries the eased tilt guard too (no variant: diff **0** vs the shipped `c0d22fb` `final.pt`). Builds from it
differ from the `a258687` kit's only by that guard (`v8t_gov`: 1.62 at the 7.5 m/s step of the eqcheck stream).
