# Submission files

- `final.pt` – the policy (TorchScript, 360 obs -> 16 actions). Unchanged.
- `final_low_latency.pt` – the same policy rebuilt by `policy/build.py` (same actions as `final.pt`, max difference 0 on 3,072 steps). Use this one on the robot.
- `load_low_latency.py` – loads it with the settings that make it fast on the Pi: oneDNN off, 1 thread, `inference_mode`, warm-up, `reset()`. Pi 4 measurement: p50 35 ms -> 8.6 ms.
- `final_weights.pt` – raw checkpoint the policy came from.
- `agent.yaml`, `deploy.yaml` – training and deployment parameters.
- `MODEL_CARD.md` – full description of the policy.

Latency profiling code and report: `latency/`.
