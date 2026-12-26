# Optimize a TorchScript policy for Raspberry Pi 4B

Run the transform on the original, unfrozen CPU float32 policy. The output is a self-contained TorchScript file with the same forward(obs) and reset() entry points. The Pi uses its existing loader. The build host needs PyTorch. The script uses its TorchScript graph and archive APIs, so pin the build version for reproducible bytes.

From the repository root, build v6 and check its actions with the following commands.

```sh
python arena_comms/tools/optimize_pi.py arena_comms/policies/split_gra/policy.pt build/pi-v6/final.pt
python policy/eqcheck.py arena_comms/policies/split_gra/policy.pt build/pi-v6/final.pt
```

Use a Python environment with torch and numpy for the equivalence check. Use the corresponding deploy.yaml from the input policy. Run the same check on the target Pi. The expected result is 2,650 steps with max absolute action difference zero.

## What changes

The transform pads the backing storage of each eligible Linear weight by eight float32 elements per output row. Eligibility starts at 128 input features. All matrix shapes, logical coefficients and bias values are preserved. For example, a 512 × 372 matrix has storage strides (380, 1) after padding. Shared eligible weight matrices share their padded storage.

The transform freezes the inference graph while retaining reset and disabling numerical optimization passes. It removes full slices on the leading dimension and replaces a specific finite-check and zero-fill pattern with nan_to_num configured with three zero replacements. The packager normalizes commutative integer index additions, strips build-time source maps and writes records in stable order.

## Reference build

For the published split_gra input (MD5 `1ac3efbee9dd6a5216c6f5fd3348c235`), the CPU transform in the cluster environment with torch `2.11.0+cu128` produces SHA-256 `a2f77931fa6c6cf659c1bceb52415784272380155d588af218e246289c52ebbb`. Separate fresh processes produced identical archive bytes. Torch versions can change graph serialization and dispatcher behavior. Check the hash under the pinned build and run equivalence and latency checks for each new policy.

The transform accepts later unfrozen builds of this policy family and preserves their existing controller logic. The earlier rel2dec3 experiment also included source-level changes to its routing flags and history filters. The v6 reference above was built directly from the published split_gra archive.
