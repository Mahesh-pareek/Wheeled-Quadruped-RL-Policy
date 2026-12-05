# r51_gallop: round 4.1 with only its gallop network replaced by the round 5.1 (hand-over trained) version, wheel clip 33

**What r5.1 is:** each round 4.1 network trained on hand-overs. In 40 % of episodes a frozen round 4.1 neighbour net
drives first, then the command moves into this net's band and the action cross-fades (0.1-0.6 s, or instant) to the
learner. Everything else is round 4.1's recipe; the gallop nets start from exploration std 0.3. The hand-over layer is
training only: this net runs on its own, with no wrapper.

**This build:** `policy.pt` = the round 4.1 tree (`full_r41_clip33`, speed bands v6 at 727794e) with the gallop net
(the gallop band, 3.05-6.5 m/s) swapped for r5.1's; every other net is round 4.1's. Wheel targets clipped to +-33 rad/s (`deploy.yaml` = round 4.1's).

- Training checkpoint: model_600 (600 of 601), 4096 environments, sha256 `30eb2ff8bad7880e…` (warm start: round 4.1's gallop checkpoint).
- `policy.pt` sha256 `3779b539aaae12d31908cbbec5aba72e21babdd6008b9400f56f80493c3e9210`
- `standalone_net.pt` (the exported net alone, 360 -> 16, debug info stripped; in the v7 tree it is `gallop_3_to_6p5_ms.pt`) sha256 `7fe13ac8aad50463e7099eaf6cb93dad7db89038346d7c7977c8ee826d99bd6a`

**Not tested yet:** no back-test or protocol run on this build. The other two r5.1 nets (sprint, gallop_lo) are still
training; a combined r5.1 build follows when all four are done.
