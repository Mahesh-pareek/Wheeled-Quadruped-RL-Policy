# policy.pt: gait schedule version 1

**Build**
- Form: `Cap(7.0, Slew(1.2 m/s², stage 10 model_50))`; wheel clip ±33 rad/s.
- policy.pt sha256 `42afa95a5d8de5e512909c78f9cb582a112327d1b901665a7c244de1070f8bf0`; rebuilt from the checkpoint bit-for-bit.
- deploy.yaml sha256 `f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716`.

## Gait suite (organisers physics, bench leg curve, IMU noise off)

Speed in m/s; "ref" columns are the references.

| command | v_x | gait | ref: initial trot | ref: sprint net |
|---|---|---|---|---|
| 3 | 2.05 | trot | 2.01 | 2.01 (rolls) |
| 5 | 5.07 | trot | 5.01 | 4.68 |
| 6 | 5.76 | trot | 5.99 | 6.40 |
| 6.25 | 5.57 | trot | 5.85 | 6.02 |
| 6.5 | 5.43 | trot | 5.86 | 5.13 |
| 6.75 | 4.76 | trot | 5.91 | 5.48 |
| 7 | 4.24 | mixed (starting to bound) | 5.97 | 5.05 |
| back to 6 | 3.38 | mixed | 5.69 | 4.29 |
| back to 5 | 2.39 | rolling | 5.09 | 3.71 |
| sudden 0 -> 7 | 3.88 | mixed | 5.11 | 4.95 |

## Score (`eval/score.py`, lower is better)

| policy | score | trot gap below 6 | gait gap to sprint above 6 | tracking above 6 | falls | leg saturation | wheel > 35 rad/s on ground | hip tuck-in p95 |
|---|---|---|---|---|---|---|---|---|
| this | **3.83** | 1.37 | 0.54 | 1.93 | 0 | 6 % | 0.06 % | 0.19 rad (all gates pass) |
| initial trot | 6.61 | 0 | 0.65 | 0.96 | 0 | 21 % (fails) | 0 % | 0.18 rad |
| sprint net alone | 17.58 | 1.20 | 0 | 1.37 | 0 | 23 % (fails) | 1.8 % (fails) | 0.33 rad (fails) |

## Status (honest)

- **Below 6 m/s, rising:** matches the initial trot within 0.05-0.25 m/s.
- **Above 6 m/s:** it still trots up to 6.75. The bound/gallop has not taken over, and speed falls to 4.2 m/s at a command of 7.
- **Command drops (7 -> 6 -> 5):** it locks into rolling at ~2.4 m/s. This is most of its remaining trot gap.
- **Limits:** all pass (leg saturation 6 %, wheels, hip tuck-in), and there are no falls.

Work continues: a gallop reward with a lateral-lag target and a gated flight term, a stronger sprint teacher, command-drop training, and a hip band.
