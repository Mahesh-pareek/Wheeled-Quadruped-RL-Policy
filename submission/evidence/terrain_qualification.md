# Terrain qualification results

Finite simulation evidence: flat, sand, ice and 3 cm compliant mud over firm substrate. Payloads 0–10 kg, horizontal offsets ±7 cm, fixed payload height +10 cm. Each run lasts 60 s at commands of 5 or 7 m/s. Full suites contain 296 nominal cases and 144 perturbed-start holdouts; checkpoint screens contain 24 centered nominal cases.

Safety requires zero self-contact, non-wheel world contact, roll/pitch ≥70°, invalid states/actions or missing samples, including startup. Speed and drift remain separate. These contact proxies do not qualify real sand/mud, slopes, roughness or hardware.

| Model | Scope | Completed | Strict safety passes | Status |
|---|---|---:|---:|---|
| fast_submission | full | 440/440 | 290 | FAIL safety matrix |
| world_heading_baseline | full | 440/440 | 440 | PASS finite safety matrix |
| checkpoint50 | screen | 24/24 | 14 | FAIL safety matrix |
| checkpoint100 | screen | 24/24 | 21 | FAIL safety matrix |
| checkpoint200_screen | screen | 24/24 | 24 | PASS finite safety matrix |
| checkpoint399_screen | screen | 24/24 | 24 | PASS finite safety matrix |
| checkpoint200_full | full | 440/440 | 440 | PASS finite safety matrix |
| checkpoint399_full | full | 440/440 | 440 | PASS finite safety matrix |

## fast_submission

Policy SHA-256: `804cf54875f4902610e51b3b0c4d5c85f6201f98ab37cfb7748ede8d7cdee214`.

At command 7 m/s: 17/220 cases meet the 7–7.5 m/s mean gate; 1/220 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.318 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 46/55 | 5.189–7.197 | 221.67 |
| flat | 7 | 55/55 | 5.418–7.375 | 115.03 |
| ice | 5 | 0/55 | -0.020–5.511 | 31.48 |
| ice | 7 | 8/55 | -0.004–5.591 | 32.62 |
| mud_layer3cm | 5 | 20/55 | 4.306–5.575 | 45.11 |
| mud_layer3cm | 7 | 54/55 | 4.268–5.694 | 130.16 |
| sand | 5 | 52/55 | 4.963–5.940 | 54.51 |
| sand | 7 | 55/55 | 4.985–6.089 | 45.57 |

Evidence: `results/world_forward107_terrain440/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## world_heading_baseline

Policy SHA-256: `838284314dc39ad1c59197e488b05ee6b7ae03bb63540e0523750dc9dd0a5c88`.

At command 7 m/s: 0/220 cases meet the 7–7.5 m/s mean gate; 0/220 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.023 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 55/55 | 4.833–6.269 | 46.70 |
| flat | 7 | 55/55 | 4.994–6.925 | 132.99 |
| ice | 5 | 55/55 | 3.616–4.261 | 43.35 |
| ice | 7 | 55/55 | 3.420–4.317 | 12.61 |
| mud_layer3cm | 5 | 55/55 | 4.366–5.379 | 57.12 |
| mud_layer3cm | 7 | 55/55 | 4.429–5.735 | 75.85 |
| sand | 5 | 55/55 | 4.657–5.769 | 20.95 |
| sand | 7 | 55/55 | 5.003–6.063 | 26.91 |

Evidence: `results/world_heading_base_terrain440/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint50

Policy SHA-256: `a41e970339d3eff89b8006b1bdfd1201107a985c9796137ba32e6065cd4f8258`.

At command 7 m/s: 1/12 cases meet the 7–7.5 m/s mean gate; 1/12 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.684 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 1/3 | 5.310–7.175 | 5.64 |
| flat | 7 | 3/3 | 5.422–7.368 | 5.86 |
| ice | 5 | 0/3 | 4.663–5.510 | 9.00 |
| ice | 7 | 1/3 | 4.374–5.744 | 15.26 |
| mud_layer3cm | 5 | 1/3 | 4.650–5.647 | 6.00 |
| mud_layer3cm | 7 | 3/3 | 4.703–5.768 | 19.98 |
| sand | 5 | 2/3 | 5.182–5.973 | 17.75 |
| sand | 7 | 3/3 | 5.255–6.133 | 0.88 |

Evidence: `results/world_plane_resumed_50_screen/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint100

Policy SHA-256: `830ed745d95f90cc742fd5fa5ed09c83bb669ec9f26ef53a64bff6964e697dd5`.

At command 7 m/s: 1/12 cases meet the 7–7.5 m/s mean gate; 1/12 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.627 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 3/3 | 5.365–7.164 | 3.48 |
| flat | 7 | 3/3 | 5.414–7.394 | 3.54 |
| ice | 5 | 0/3 | 4.632–5.596 | 7.11 |
| ice | 7 | 3/3 | 4.365–5.789 | 4.14 |
| mud_layer3cm | 5 | 3/3 | 4.684–5.638 | 5.17 |
| mud_layer3cm | 7 | 3/3 | 4.712–5.815 | 144.09 |
| sand | 5 | 3/3 | 5.279–6.042 | 1.30 |
| sand | 7 | 3/3 | 5.356–6.222 | 1.55 |

Evidence: `results/world_plane_resumed_100_screen/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint200_screen

Policy SHA-256: `b11ef97888b70e2faf825e1c497c80110c0cded45781feb3b04ae92e9921aacd`.

At command 7 m/s: 1/12 cases meet the 7–7.5 m/s mean gate; 0/12 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.668 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 3/3 | 5.264–7.076 | 57.27 |
| flat | 7 | 3/3 | 5.817–7.164 | 3.18 |
| ice | 5 | 3/3 | 4.562–5.489 | 3.43 |
| ice | 7 | 3/3 | 4.462–5.553 | 8.69 |
| mud_layer3cm | 5 | 3/3 | 4.749–5.645 | 24.96 |
| mud_layer3cm | 7 | 3/3 | 4.903–5.912 | 2.64 |
| sand | 5 | 3/3 | 5.286–6.195 | 0.57 |
| sand | 7 | 3/3 | 5.458–6.255 | 2.73 |

Evidence: `results/world_plane_resumed_200_screen/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint399_screen

Policy SHA-256: `0182b31d5dd5f4b9c494a39ae396b76b031902ffc8f908ca2a2a54d968fa251d`.

At command 7 m/s: 0/12 cases meet the 7–7.5 m/s mean gate; 0/12 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.494 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 3/3 | 5.839–6.998 | 3.58 |
| flat | 7 | 3/3 | 6.000–6.662 | 6.42 |
| ice | 5 | 3/3 | 4.529–5.457 | 3.61 |
| ice | 7 | 3/3 | 4.447–4.634 | 2.28 |
| mud_layer3cm | 5 | 3/3 | 4.766–5.746 | 13.71 |
| mud_layer3cm | 7 | 3/3 | 5.254–5.934 | 1.05 |
| sand | 5 | 3/3 | 5.197–6.150 | 1.75 |
| sand | 7 | 3/3 | 5.216–5.879 | 0.34 |

Evidence: `results/world_plane_resumed_399_screen/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint200_full

Policy SHA-256: `b11ef97888b70e2faf825e1c497c80110c0cded45781feb3b04ae92e9921aacd`.

At command 7 m/s: 1/220 cases meet the 7–7.5 m/s mean gate; 0/220 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.383 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 55/55 | 5.212–7.076 | 57.27 |
| flat | 7 | 55/55 | 5.222–7.164 | 61.58 |
| ice | 5 | 55/55 | 4.490–5.489 | 46.90 |
| ice | 7 | 55/55 | 4.398–5.553 | 31.05 |
| mud_layer3cm | 5 | 55/55 | 4.686–5.645 | 108.48 |
| mud_layer3cm | 7 | 55/55 | 4.856–5.912 | 63.31 |
| sand | 5 | 55/55 | 4.894–6.195 | 30.87 |
| sand | 7 | 55/55 | 5.064–6.255 | 20.40 |

Evidence: `results/world_plane_resumed_200_terrain440/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.

## checkpoint399_full

Policy SHA-256: `0182b31d5dd5f4b9c494a39ae396b76b031902ffc8f908ca2a2a54d968fa251d`.

At command 7 m/s: 0/220 cases meet the 7–7.5 m/s mean gate; 0/220 meet every one-second window gate after 5 s.

Mean world-x progress speed over command-7 cases: 5.340 m/s. Selection ranks only full-matrix safety-passing policies by this measure. All case speeds, including failed cases, remain in the tables below.

| Surface | Command | Safety | Mean body speed range (m/s) | Maximum lateral drift (m) |
|---|---:|---:|---:|---:|
| flat | 5 | 55/55 | 5.169–6.998 | 75.61 |
| flat | 7 | 55/55 | 5.529–6.662 | 61.20 |
| ice | 5 | 55/55 | 4.523–5.457 | 53.68 |
| ice | 7 | 55/55 | 4.395–4.883 | 31.63 |
| mud_layer3cm | 5 | 55/55 | 4.568–5.746 | 45.20 |
| mud_layer3cm | 7 | 55/55 | 4.700–5.934 | 60.50 |
| sand | 5 | 55/55 | 4.926–6.150 | 22.48 |
| sand | 7 | 55/55 | 5.035–5.879 | 25.10 |

Evidence: `results/world_plane_resumed_399_terrain440/manifest.json`, `results.jsonl`, per-case `result.json` and `trace.npz`. The adjacent JSON report lists all failing cases and centered nominal measurements.
