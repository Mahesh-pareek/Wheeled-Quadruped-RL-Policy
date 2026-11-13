# spike600 training

**Parent:** it21_b model 1600 (run 3 of the 7-stage hard chain), `../warm/it21b_r3_model_1600.pt` (md5 43abfae9f03eee4d15ebf7412d1323c7).
**Recipe:** it21_b's run-3 recipe unchanged (it20_cheetah task, 7.0 ceiling, hard knobs XTH_MOTOR_MIN 0.85 / LOWGRIP 0.25 / SIDECOLL -5 / SIDECLEAR -1 / HEAVY 0.2, XTC_W -1.0, anchor to parent 1.0 -> 0.2 over 300 it, LR 1e-4) plus ONE knob: XTC_SPIKE=1 (iterations/self_clearance.py), which adds the 8 pairs trunk_front_{left,right}_collision x {FL,FR}_thigh_collision{1,2} to the 1.5 cm self-clearance penalty (296 -> 304 pairs).
**Stage:** `spike_a` in scripts/chain/chain_stage.sh, 600 iterations (PICK 600), 4096 envs. Checkpoints 200/400/600 were compared on arena L0a + L0b + L1 at seed 43 with the fall-guard rule (arena/README.md); 600 was picked.
**Validation:** training clearance vs exact box-box distance over a hip-adduction x thigh sweep: never more than 3.4 mm above exact (penalty starts at 2 cm), 32 touching poses all penalised.
**Result:** spike-thigh self-contact cases in the arena 16 -> 4 (seed 42) and 12 -> 0 (seed 43); unsafe runs 72 -> 45 / 73 -> 47 vs it21b, falls tied.
