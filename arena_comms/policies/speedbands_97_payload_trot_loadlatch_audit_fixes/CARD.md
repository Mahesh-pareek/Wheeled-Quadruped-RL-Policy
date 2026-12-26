# speedbands_97_payload_trot_loadlatch_audit_fixes

Test build: the shipped speed-bands tree (speedbands_79) with a payload-trained middle net, the learned tilt estimate from 3 m/s,
a load latch that keeps a loaded robot on the trot net, and the control-flow audit fixes. Forward command range 0-8.0 m/s (deploy.yaml).

- final.pt sha256 4741c12fe04760565739ba8579071990e39d60ab91d0aaf0154ceadcb7c3fc36, 5,025,190 parameters (same as speedbands_79)
- Mean action std of the new middle net: 0.28

## What changed against speedbands_79, layer by layer
1. Forward command capped at 8.0 (deploy.yaml) and reset() returns the tree to its freshly loaded state.
2. Middle trot net (2.8-6.5 m/s, both middle slots): fine-tune of the shipped trot net with payloads up to 12 kg
   (about 300 iterations, std cap 0.28, no new reward terms).
3. Learned tilt estimate fed to every net from 3.0-3.25 m/s (was 6.0-6.25): stops the loaded trot nose-dive at ~3.8 m/s.
4. Trot net command map 5.9 -> 5.9, 6.5 -> 6.05: removes the stall at 5.5-5.7 m/s for a 6.25 command.
5. Load latch: while the trot net drives at 4-6 m/s it averages how far the calf joints sit below the unloaded line; above
   0.012 it latches "loaded" and skips the hand-up to the robust expert (trot keeps driving, command held at 6.4). During a
   brake while latched the band speed is held at 6.4 and the latch stays until it is at or below 6.0. Resets below 3 m/s
   command or at episode start.
6. Audit fixes (each one its own setting; for in-range commands actions are identical to the build without them):
   - gyro calibration keeps its learned bias across reset();
   - a command above the 8.0 range is clipped to 8.0 and goes through the speed-up ramp (before, an 8.5 command skipped the
     ramp entirely); this is the only fix that changes actions in normal tests, and only for commands above 8.0;
   - a non-finite observation entry is replaced by its last finite value (one NaN gyro sample used to zero every leg action);
   - an episode start needs six identical gyro frames as well as six identical joint frames (a repeated joint packet
     mid-run no longer resets the tree);
   - the wheel target clip (+-33 rad/s) is applied again after the torque window;
   - all-zero warm-up observations are not counted as standing gyro samples.

## Measured (simulation with attitude filter, sensor noise and 5 ms action delay; 8 seeds; mean vx after 6 s)
| load | cmd 6.5 | cmd 7.0 | same cases, step-3 build (before the latch) |
|---|---|---|---|
| 0 kg | 6.94, 0 falls | 6.94, 0 falls | identical |
| 5 kg | 6.06, 0 falls | 6.07, 0 falls | 5.25 (1/8 falls) / 5.69 |
| 8 kg | 6.09, 0 falls | 6.09, 0 falls | 5.43 / 4.49 (2/8 falls) |
| 12 kg | 6.01, 0 falls | 6.01, 0 falls | 1.92 (4/8 falls) / 2.58 (3/8 falls) |
Unloaded single runs: cmd 2.0 -> 2.12, 4.5 -> 5.71, 5.5 -> 6.11, 8.0 -> 7.32 m/s, no falls.
84-case realism set: 71/84 safe (speedbands_79: 72; the extra unsafe case is the 10 cm curb at 3 m/s, one seed).

## Known costs / open
- Overshoot at 4.5-5.5 m/s commands (+0.6 to +1.2 m/s) from the tilt-estimate change (layer 3).
- 10 cm curb at 3-5 m/s is still the main unsafe case.
- Loaded robots are held near 6.0 m/s (no gallop hand-up when latched).
- Full stress-suite results for this exact build are still running; the latch's brake handling (layer 5, second half) is
  verified bit-identical when off but its targeted brake tests are still running.
