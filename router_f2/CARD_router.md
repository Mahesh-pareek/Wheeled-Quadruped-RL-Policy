# F2_spike600 + Stride step-warmup (arena label stride_v3__C_F2_spike600_stepwarm_r3)
Composition: F2 hard switch (0.45/0.65, 0.2 s fade, slow = spike600) and Stride v3 wrapped by build/stride_retry.py
--retry_s 0 (confidence route suppressed 75 ticks after cmd crosses 7).
Build: python -I router_f2/build/stride_retry.py router_f2/inputs/stride_v3 <tmp> --retry_s 0 ; python -I router_f2/build/lowspeed_router.py router_f2/inputs/spike600 <tmp> <out> --amend --switch 0.45,0.65 --fade_s 0.2
Arena: identical to F2_spike600 on all 960 cases (4 levels x 2 seeds); flat dash 8.73; flat stand->8.5 8.65.
