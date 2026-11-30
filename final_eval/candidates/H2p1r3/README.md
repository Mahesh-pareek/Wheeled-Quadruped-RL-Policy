# H2p1r3: the policy behind `results/g2/h2p1r3__*`

`final.pt` is the exact file G2 tested (sha256 `f8238a564ab0a72455a46f622bab3238c2af6402d606b635c9478f578887f4a1`,
as in each run's `manifest.json`), with the `deploy.yaml` used.

- **Graph:** PR #28's stability alternative (StrideV3 tree), with PR #35's sprint actor swapped for one fine-tuned on
  0–10 kg payloads (payload10 round 3, checkpoint m5098).
- **`overrides.json`:** the deploy settings changed from that tree: sprint-confidence and recovery-confidence thresholds 0, `sprint_rise` 0.05 → 0.02.
- **PR #39** (`payload-sprint/version-1`) ships the same policy. Its `submission/final.pt` (`465020ab…`) drops a debug
  pickle and gives identical actions, but its hash differs, so G2 is pinned to this file.

G2: 84/84 safe, worst score 5.04, flat 100 m 16.61 s (real sensing, seed 42). Run it with `tools/g2.sh <preset> <seed> h2p1r3`.
