# Submission files

- `final.pt` – the policy to flash (TorchScript, 360 obs -> 16 actions).
- `load_low_latency.py` – example runner with the fast Pi settings: oneDNN off, 1 thread, `inference_mode`, warm-up, `reset()`. Pi 4B, this `final.pt`, torch 2.13: p50 11.46 ms, p99 13.19 ms, none over 20 ms (torch 2.1.2: p50 39.3 ms; use 2.13). These settings live in the runner, not in the `.pt`.
- `final_weights.pt` – raw checkpoint of the gallop network this version adds (checkpoint 100 of `trot_gallop_chain/stages/11_gallop_hip_band/`);
  the trot's checkpoint is `trot_gallop_chain/stages/09a_trot_roll_lock_step_reward/checkpoints/model_50.pt`.
- `agent.yaml` – the gallop run's training parameters; `deploy.yaml` – the whole tree's deployment contract (version 9's).
- `MODEL_CARD.md` – full description of the policy.

Latency profiling code and report: `testers/latency_tester/`.
