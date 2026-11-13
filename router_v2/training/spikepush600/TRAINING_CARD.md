# spikepush600 training

**Parent:** spike600, `../spike600/model_600.pt`.
**Recipe:** spike600's recipe (stage `spike_a`: it21_b's recipe + `XTC_SPIKE=1`, hard knobs, anchor to the parent 1.0 -> 0.2 over
300 it, LR 1e-4) plus ONE knob: `XT_PUSH_XY=1.6`, the random push velocity range in x and y raised from ±1.1 to ±1.6 m/s
(the arena's 300 N x 0.15 s shove on the ~33 kg robot is about 1.4 m/s). The router uses this net only at <= 2.5 m/s,
where the arena showed spike600 weakest to shoves.
**Stage:** `spike_push` in `scripts/chain/chain_stage.sh`, 4096 envs. Trained 0-400, then resumed from model_400 to 800
(`params/` is from the resumed run; its env.yaml shows the push range ±1.6).
**Pick:** each of model 200 / 400 / 600 / 800 was built into the router (switch 2.0 / 2.5) and run on the whole arena
(L0a-L4mid, seeds 42 and 43). Falls (L0a-L3, s42 / s43): 200: 36 / 44, 400: 29 / 35, 600: 25 / 26, 800: 36 / 33
(spike600: 36 / 39). 600 was picked; 800 regresses.
