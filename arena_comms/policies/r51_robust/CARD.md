# r51_robust: round 4.1 with only its robust network replaced by the round 5.1 (hand-over trained) version, wheel clip 33

**What r5.1 is:** each round 4.1 network trained on hand-overs. In 40 % of episodes a frozen round 4.1 neighbour net
drives first, then the command moves into this net's band and the action cross-fades (0.1-0.6 s, or instant) to the
learner. Everything else is round 4.1's recipe; the gallop nets start from exploration std 0.3. The hand-over layer is
training only: this net runs on its own, with no wrapper.

**This build:** `policy.pt` = the round 4.1 tree (`full_r41_clip33`, speed bands v6 at 727794e) with the robust net
(Stride's robust expert, blended in from 7 m/s and at the start of a dash) swapped for r5.1's; every other net is round 4.1's. Wheel targets clipped to +-33 rad/s (`deploy.yaml` = round 4.1's).

- Training checkpoint: model_600 (600 of 601), 1024 environments, sha256 `753b9ecac1104532…` (warm start: round 4.1's robust checkpoint).
- `policy.pt` sha256 `daa9d5895f9a02276d9d28e62d6096dfd976ae3ad4741c3b16c7d61151a12898`
- `standalone_net.pt` (the exported net alone, 360 -> 16, debug info stripped; in the v7 tree it is `stride_robust_above_7_ms.pt`) sha256 `99cf0411d6d4eeb4792821087d4a2ecea91437aac71b115113b8c2e8cfbfa507`

**Not tested yet:** no back-test or protocol run on this build. The other two r5.1 nets (sprint, gallop_lo) are still
training; a combined r5.1 build follows when all four are done.
