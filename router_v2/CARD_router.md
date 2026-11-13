# F2 router v3 (arena label stride_v3__C_F2hi2025_spikepush600_sw_r5)
Composition: F2 hard switch (2.0/2.5, 0.2 s fade, slow = spikepush600) and Stride v3 wrapped by build/stride_retry.py
--step_warmup 75 --retry_s 1.5 (confidence route suppressed 75 ticks after cmd crosses 7; a confidence hold that lasts 1.5 s
with the guard quiet is cleared and retried). Retry on vs off: falls equal, unsafe +1/+4, progress +1 point. --amend forces Stride for pose / reverse commands. Outermost layer: build/input_clip.py clips every input to
the deploy.yaml limits (identical actions inside them).
Build: python -I router_v2/build/stride_retry.py router_v2/inputs/stride_v3 <tmp> --step_warmup 75 --retry_s 1.5 ; python -I router_v2/build/lowspeed_router.py router_v2/inputs/spikepush600 <tmp> <out> --amend --switch 2.0,2.5 --fade_s 0.2 ; python -I router_v2/build/input_clip.py <out> <final>
Arena L0a-L3 falls (s42/s43): v1 (switch 0.45/0.65) 47/47 -> v2 (2.0/2.5, spike600) 36/39 -> v3 (spikepush600) 25/26;
unsafe 95/87 -> 79/71 -> 80/73 (81/77 with the shipped retry); L4mid identical; flat dash 8.73.
Rejected alternatives: switch 4.0/4.5 and 5.0/5.5 (spike600 falls under 300 N shoves at 3-6 m/s), command slew 4 m/s^2
(no arena gain), 2.5 ms sprint-trained slow net (self-collisions 46 -> 115), push checkpoints 200 / 800 (more falls).
