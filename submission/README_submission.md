# Submission files

- `final.pt` – the policy to flash (TorchScript, 360 obs -> 16 actions).
- `load_low_latency.py` – example runner with the fast Pi settings: oneDNN off, 1 thread, `inference_mode`, warm-up, `reset()`. Pi 4: p50 35 ms -> 8.6 ms. These settings live in the runner, not in the `.pt`.
- `final_weights.pt` – raw checkpoint the policy came from.
- `agent.yaml`, `deploy.yaml` – training and deployment parameters.
- `MODEL_CARD.md` – full description of the policy.

Latency profiling code and report: `latency_tester/`.
