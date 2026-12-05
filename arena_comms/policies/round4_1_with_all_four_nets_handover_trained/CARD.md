# round4_1_with_all_four_nets_handover_trained: round 4.1 with all four of its trained networks replaced by their round 5.1 (hand-over trained) versions, wheel clip 33

The same build as `submission/final.pt` of PR #56 (`speed-bands/version-9`).

| network | round 5.1 checkpoint | sha256 (16) |
|---|---|---|
| gallop (3.05-6.5 m/s) | model_600 | `30eb2ff8bad7880e` |
| gallop recovery (4.75-5.5 m/s) | model_600 (resumed at 300 after a time-limit stop at 308) | `8667f4cfffe87d0a` |
| Stride robust (from 7 m/s) | model_600 | `753b9ecac1104532` |
| Stride sprint (from 7.5 m/s) | model_800 | `260c954d9b8b168d` |

Slow networks are round 3's, the tree and `deploy.yaml` round 4.1's (speed bands v6 at 727794e, wheel targets +-33 rad/s).
`policy.pt` sha256 `13981c8a9f7ebba36e5d15f828f25236edb605e41ca4377785a9dbf7d96c068d`. Not tested yet.
