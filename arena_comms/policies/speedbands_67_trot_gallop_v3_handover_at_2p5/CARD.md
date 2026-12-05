# final_trot_gallop_v3_25

`final_trot_gallop_v3` with one change: the slow nets hand over to the trot at 2.5 m/s instead of 2.8 (hand-back 2.3 instead of 2.6). Everything else, including the nets, is identical to v3.

Aim: the slow-net -> trot hand-over locks into rolling in 2 of 12 roll-lock cases in v3 (both rolling at about 2.4 m/s). Handing over earlier should let the trot take over before the rolling settles in. Our roll-lock tests on this build are running.

Known from v3 (unchanged here): sustained speed at a 6 m/s command is about 4.6 m/s, lower than v2.

sha256 final.pt f0f92eaa827779bbfcfd63190b3080f0c87d5ba806c5d31a83729cd8f04ee34e, deploy.yaml f0b74406 (unchanged).
