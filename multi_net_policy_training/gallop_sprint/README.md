# gallop_sprint: how the sprint net in `submission/final.pt` was trained

`final_policy/nets/stride_sprint.pt` drives from 7.5 m/s. It is Stride v3's sprint recipe started from the sideways gallop
(`gallop_chain/stages/13_pushes_1p6_exported_gallop/`) instead of Stride's own control actor.

| folder | run name | what the stage did |
|---|---|---|
| `01_sprint_from_sideways_gallop/` | AT_sprint_skp16_s1 | v3 sprint recipe, 600 iterations, from a gain-12 export of the gallop; half the worlds on the measured leg-actuator curve |
| `02_sprint_longer_calf_free_exported_stride_sprint/` | AT_sprint2_skp16_s2 | 2000 more iterations with the calf out of the torque, joint-limit and joint-speed penalties (`STRIDE_FREE_CALF=1`); exported with the ±25° hip clamp |

## Code
`code.patch` turns `multi_net_policy_training/stride_v3/` into the code both stages ran (the measured-motor mix,
`iterations/gate.py` terms, self-clearance, shove and gallop modules, the calf switch, and `gate_stage.sh`):

```bash
git apply --directory=multi_net_policy_training/stride_v3 multi_net_policy_training/gallop_sprint/code.patch
cd multi_net_policy_training/stride_v3
<knobs from the STAGE.md> SG_TAG=<tag> SG_WARM=<parent> SG_REC=sprint STRIDE_PROFILE=fast STRIDE_ANCHOR=0.02 \
  STRIDE_SPEED_CAP=9.5 bash gate_stage.sh warm <iterations> 1024 cuda:0
```
