# Submission files

- `final.pt` – the policy to flash (TorchScript, 360 obs -> 16 actions).
- `load_low_latency.py` – example runner with the fast Pi settings: oneDNN off, 1 thread, `inference_mode`, warm-up, `reset()`. Pi 4: p50 35 ms -> 8.6 ms. These settings live in the runner, not in the `.pt`.
- `final_weights.pt` – raw checkpoint of the gallop network this version adds (`trot_gallop_chain/stages/11_gallop_hip_band/checkpoints/model_100.pt`);
  the trot's checkpoint is `trot_gallop_chain/stages/09t_trot_roll_lock_step_reward/checkpoints/model_50.pt`.
- `agent.yaml` – the gallop run's training parameters; `deploy.yaml` – the whole tree's deployment contract (version 9's).
- `MODEL_CARD.md` – full description of the policy.

Latency profiling code and report: `testers/latency_tester/`.
