# speedbands_77_trot_19_handover_dagger_b_round3_gallop_h4h_ckpt100

`speedbands_74` (the PR build: slow nets below 2.8 m/s, trot_19 with its command map 2.8-6, H4h ckpt 100 6-6.5, Stride sprint above, direct hand-up off) with **one change: the trot net's weights**. Everything else is bit-identical (only the trot slot's 4 nominal layers differ from `speedbands_74`).

Why: trot_19 roll-locks at the slow-net -> trot hand-over (the body arrives rolling at ~2.7 m/s and trot_19 keeps rolling at ~2.4 m/s, legs never step). The new trot net = trot_19 fine-tuned in 3 short rounds (100 iterations each, trot_19's own recipe + wheel cap 33): each round drives the whole tree through 48 hand-over start-ups (stick ramps to 3-6 m/s, jumps to 3.5/4, hold 2.5 then 4; both floors; 0/6/12 kg), records every state the trot net meets at the hand-over, and starts 60 % of the next round's training episodes from those recorded states.

Our runs (organisers' physics, bench legs with mirrored braking, seed 42, IMU noise off), roll locks / falls:

| | real floor (12) | organisers' floor (12) | 48 hand-over start-ups |
|---|---|---|---|
| `speedbands_74` | 2 / 0 | 2 / 0 | 12 / 1 |
| this build | **0 / 0** | 1 / **2** | **3** / 1 |

The 2 organisers'-floor falls are new (0 -> 7 m/s jump at 0 kg, stick 0 -> 7 in 7 s at 12 kg). Steady speed (load suite, commands 3 / 4 / 5 / 6 / 7 m/s): 0 kg 2.75 / 3.64 / 4.76 / 6.46 / 6.29 (`speedbands_74` 2.89 / 4.08 / 5.17 / 6.21 / 6.46), 12 kg 3.02 / 3.67 / 4.50 / 4.69 / 4.49 (3.19 / 3.89 / 4.56 / 4.68 / 4.73): about 0.4 m/s slower at 4-5 m/s commands.

Please look at: start-ups from standstill to 3-5 m/s (does it step instead of rolling at ~2.4), full-stick starts on the organisers' floor, and everything at 3-6 m/s (the trot net changed).

sha256 final.pt 2269922838f8a677a58e2c168df0bbf02a93900e4818b74392c1c34038097594, deploy.yaml f0b74406 (unchanged). 7,370,002 parameters.
