# speedbands_98_payload_trot_loadlatch_brake_ramp

Test build: the shipped speed-bands tree (speedbands_79) with a payload-trained middle net, the learned tilt estimate from
3 m/s, the load latch, and a fixed command ramp so a loaded robot no longer nose-dives when braking from top speed.
Forward command range 0-8.0 m/s (deploy.yaml).

- final.pt sha256 45c9021eca7aa18d2090c66f7f8d7964ed5ec1ee5468290cc7dd0bceef7f76af, 5,025,190 parameters (same as speedbands_79)
- Mean action std of the new middle net: 0.28
- It does NOT contain the control-flow audit fixes of speedbands_97 (those go on top next).

## What changed against speedbands_79, layer by layer
1. Forward command capped at 8.0 (deploy.yaml) and reset() returns the tree to its freshly loaded state.
2. Middle trot net (2.8-6.5 m/s): fine-tune of the shipped trot net with payloads up to 12 kg (about 300 iterations,
   std cap 0.28, no new reward terms).
3. Learned tilt estimate fed to every net from 3.0-3.25 m/s (was 6.0-6.25).
4. Trot net command map 5.9 -> 5.9, 6.5 -> 6.05.
5. Load latch (threshold 0.012 on the mean calf deviation below the unloaded line, measured while the trot drives 4-6 m/s):
   a loaded robot stays on the trot net (command held at 6.4) instead of handing up to the robust expert.
6. Command ramp fix (new in this build):
   - a command above 8.0 is held at 8.0 and still goes through the ramp. Before, an 8.5 command switched the ramp off, and
     when a brake brought the command back under 8.0 the ramp restarted from 0, so every net saw a sudden stop
     command; the latched loaded trot then nose-dived about 0.5 s later;
   - above 3 m/s the command falls at no more than 1.0 m/s^2 (longer braking distance). Below 3 m/s braking is unchanged.
   Cost: from 6 m/s, reaching 3 m/s takes about 3.0 s and 13.5 m (was about 1.2 s and 5.4 m), at every load.
   With both settings off the build is bit-identical to step 5.

## Measured: braking from top speed with 10 and 12 kg
64 cases: 10/12 kg x 8 trials x 2 seeds x (no delay, 5 ms action delay); attitude filter and sensor noise; bench leg curve.
| build | unsafe | falls | mean progress |
|---|---|---|---|
| speedbands_79-line build without the latch (step 4) | 12 | 10 | 0.628 |
| step 5 (latch) | 36 | 27 | 0.690 |
| speedbands_97 (step 5 + audit fixes) | 36 | 30 | 0.756 |
| **this build** | **9** | **7** | **0.765** |
All 9 remaining unsafe cases happen before the brake (the early 12 kg trot dive at 2.7-3.6 s, plus two 33-38 deg tilts
without a fall); the step-4 build fails the same 9 at the same times. Falls during or after the brake: 27 -> 0.

## Steady loaded driving (step 5, unchanged here)
5/8/12 kg at cmd 6.5 and 7: 6.01-6.09 m/s, 0 falls over 8 seeds. 0 kg: cmd 4.5 -> 5.71, 5.5 -> 6.11, 6.5 -> 6.95, 8.0 -> 7.32.

## Open
- Core, payload and 84-case realism suites for this exact build are still running.
- Longer braking distance above 3 m/s (see step 6) applies with no load too.
- With weak (simulator DC-law) leg motors the latch can fire with no load and hold the robot near 5.1 m/s;
  a release setting for that is built and being tested separately.
