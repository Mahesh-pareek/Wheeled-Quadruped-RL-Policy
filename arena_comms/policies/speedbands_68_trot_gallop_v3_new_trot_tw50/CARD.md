# final_trot_gallop_v3_tw50

`final_trot_gallop_v3` with one change: a new trot net in the 2.8-6 m/s slot. It is a fine-tune of the previous trot net that moves the start of the shoulder (hip) penalty from a speed command of 2.8 up to 18, so the trot is less held back near the slow-net hand-over. Tree settings and all other nets are unchanged from v3 (slow-net hand-over stays at 2.8 m/s).

In the previous (v2) tree this net locked into rolling in 0 of 12 roll-lock cases on our realistic floor (v3: 2 of 12), with no falls. On the organisers' flat floor it locked in 2 of 12 (same as v3) and fell once (0 to 5 m/s jump with 6 kg). Our tests on this exact build (roll-lock suites, 3-7 m/s x 0/6/12 kg, 0 -> 8.5 jump) are running.

sha256 final.pt b8db42cde7fb0ce35bc90a65a601b07f74c6ed974230fce515c3b50efd9f88d0, deploy.yaml f0b74406 (unchanged).
