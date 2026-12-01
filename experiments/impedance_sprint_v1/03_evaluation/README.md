# 03 — What was tested

`independent_results.json` contains 11 paired PR44/candidate cases and two extra parent-control rollouts. `independent_done.json` records completion. The selected parameters were frozen before these tests. `evaluate.py` reproduces the 11 pairs with a fresh process per rollout, which avoids accumulated simulator/JIT context memory.

The suite covers two independent seeds for unloaded and offset-5kg dashes; stopping; turning; standing 600 N pushes with 0/10 kg; low-grip unloaded/5kg dashes; and 3 m/s rolling. All use a 10-second horizon. Speeds are body-forward means from 2 seconds onward, not instantaneous peaks or 100 m race speeds.

`runtime/` holds the pinned simulation dependencies and only the flat scene needed here. `bridge.py` preserves the original physics loop and checks the driver hash; `metrics.py` instruments every 0.5 ms step. Sensors use Mahony filtering, hardware-noise settings and 5 ms action delay. Motoring follows measured P50; braking uses an assumed plateau. `geometry.npz` is the exact inherited calf/hip lookup used in these runs, not a full-body safety certificate.

The guard ends a rollout on detected self-contact, nonfinite state or a 70-degree fall. Passing it does not mean roll stays below 17 degrees: some candidate cases exceed 17 degrees. The speed and effort tradeoffs are in the model card.

## MISC

`development_search.json` records the earlier two-case search, not independent validation. `export_verification.json` checks 1024 stateful inputs against the original export, the sanitized archive and the model reconstructed from the raw checkpoint. `reference_pr44/` is the pinned PR44 baseline with debug metadata removed. No slopes, stairs, reverse/reversal, yaw sweep, sustained thermal test or real robot were tested in this suite.
