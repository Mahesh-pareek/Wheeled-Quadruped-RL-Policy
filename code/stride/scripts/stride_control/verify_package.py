"""Verify a composite submission against its reconstructible weight bundle."""
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import torch
import yaml

from export_mixture import build_bundle
from export_traction import build_traction


def verify(package, samples=1024):
    if samples < 1:
        raise ValueError("At least one verification sample is required")
    torch.set_num_threads(1)
    manifest = json.loads((package / "manifest.json").read_text())
    for filename, key in (("final.pt", "policy_sha256"), ("final_weights.pt", "weights_sha256")):
        if hashlib.sha256((package / filename).read_bytes()).hexdigest() != manifest[key]:
            raise ValueError(f"Manifest checksum mismatch: {filename}")
    contract = yaml.safe_load((package / "deploy.yaml").read_text())
    if contract["num_one_step_obs"] * contract["history_size"] != 360 or contract["policy_dt"] != 0.02:
        raise ValueError("Unexpected external observation/control contract")
    saved = torch.jit.load(str(package / "final.pt"), map_location="cpu").eval()
    weights = torch.load(package / "final_weights.pt", map_location="cpu", weights_only=False)
    rebuilt = (build_traction(weights) if weights.get("format") == "stride_traction_policy_v1" else build_bundle(weights))
    saved.reset()
    rebuilt.reset()
    generator = torch.Generator().manual_seed(92831)
    max_error, times = 0.0, []
    with torch.inference_mode():
        for step in range(samples):
            if step % 64 == 0:
                saved.reset()
                rebuilt.reset()
            observation = torch.randn(1, 360, generator=generator)
            observation[:, 0:18:3] = torch.rand(1, 6, generator=generator) * 7.5 - 0.5
            observation[:, 1:18:3] *= 0.5
            observation[:, 18:36] *= 0.25
            observation[:, 342:360] *= 0.1
            if step % 3 == 0:
                observation[:, 342:360] = 0.0
            expected = rebuilt(observation)
            start = time.perf_counter()
            actual = saved(observation)
            if step >= 100:
                times.append((time.perf_counter() - start) * 1000)
            if actual.shape != (1, 16) or not torch.isfinite(actual).all():
                raise ValueError("Invalid inference output")
            torch.testing.assert_close(actual, expected, rtol=1e-5, atol=1e-6)
            max_error = max(max_error, float((actual - expected).abs().max()))
    times.sort()
    return {"samples": samples, "max_action_error": max_error,
            "reset_cycles": (samples + 63) // 64, "finite_outputs": True,
            "cpu_threads": 1, "local_latency_median_ms": times[len(times) // 2] if times else None,
            "local_latency_p99_ms": times[min(len(times) - 1, int(len(times) * 0.99))] if times else None,
            "latency_note": "Current host only; target onboard hardware timing has not been measured",
            "runtime": {"torch": torch.__version__, "python": platform.python_version(),
                        "os": platform.system(), "machine": platform.machine()},
            "policy_sha256": manifest["policy_sha256"], "weights_sha256": manifest["weights_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path)
    parser.add_argument("--samples", type=int, default=1024)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = verify(args.package, args.samples)
    text = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.write_text(text)
    print(text)
