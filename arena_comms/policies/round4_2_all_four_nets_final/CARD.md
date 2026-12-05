# round4_2_all_four_nets_final: round 4.2 with all four trained networks at their final checkpoints, wheel clip 33

Round 4.1's tree (speed bands v6 at 727794e, wheel velocity targets clipped to ±33 rad/s) with all four trained networks
replaced by their **final round 4.2** checkpoints. No hand-over training. Round 5.1 started from round 4.1, not from 4.2.

| network | round 4.2 checkpoint | sha256 (16) |
|---|---|---|
| gallop (3.05-6.5 m/s) | stage E, `it17_a` (from model_800) | `6351206a09112bc9` |
| gallop recovery (4.75-5.5 m/s) | stage E, `it17_a` (from model_800) | `36f60f81a2e25773` |
| Stride robust (from 7 m/s) | stage G, model_800 | `c9f0c475f58e839b` |
| Stride sprint (from 7.5 m/s) | stage G, model_800 | `ef37b08784b15a7c` |

Checkpoint hashes match the cluster's files. The slow networks are round 3's, and the tree and `deploy.yaml` are round 4.1's
(`deploy.yaml` is the same as in `round4_1_with_all_four_nets_handover_trained`). The exported networks were checked by
output on a random observation stream: slow nets identical to round 4.1's, Stride nets identical to the interim
`r42c` build's (stage G).

`policy.pt` sha256 `aaf48bbbe707110e759d0ab051b6050d3c7e995ab41ddf92d8a1022e1d35b533`. Not tested yet.
