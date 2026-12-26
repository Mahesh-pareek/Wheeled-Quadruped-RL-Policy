# round5_2_gallop_a (round 5.2, stage 1, arm a)

**What it is:** the latest r51 tree (`round4_1_with_all_four_nets_handover_trained_sprint_from_6p25_no_speed_cap`, policy.pt
sha256 `6b55a021…`) with only the **gallop** and **gallop_lo** nets replaced. Every other net, the tree layout and `deploy.yaml`
are identical to that r51 build (deploy.yaml byte-identical; wheel clip ±33).

- `policy.pt` sha256 `f444b3e8f3d58e31aee2447a58a193a3390c3e16332be4370a24de45425ab6b4`
- `deploy.yaml` sha256 `f0b744066cc00be03bf3ea3bed86fa3cf79d88e560071a74f61afb9c4df14716` (LF), same content as the r51 build's.

## Training (fine-tune, not from scratch)
- **Parents:** r51's own gallop and gallop_lo checkpoints.
- **601 iterations, 4096 envs, one A100**, r51's recipe (hand-over neighbours on) plus:
  - forward-tracking reward at commands ≥ 3.5 m/s (+2.0) and a stride-length reward 1.0 → 1.6 m (+1.0), both ramped in over 200 iterations;
  - wheel limit 33 rad/s: command clip 33, penalty 29 → 33, termination at 33 (r51: 31 → 35, 35).
- **Checkpoints used:** `model_600.pt` of each run
  (gallop sha256 `6537dfaa…`, gallop_lo sha256 `6140a611…`).
- **Export:** same recipe as r51's gallop nets (hip clamp 25°, euler gallop 1.0 / 1.5, debug stripped). Re-exported from the
  verified copy of the pod data: weights identical to the nets in this policy.pt. The same assembly rebuilds r51's own
  policy.pt with action difference 0.
- **Training metrics (mean of last 20 iterations, not evaluation):** gallop episode length 954, tracking 1.35
  (r51 962 / 1.38); gallop_lo 518 / 0.65 (r51 434 / 0.52).

## Local quick check (backtester, organisers physics, bench leg curve, seed 42)
- **Straight runs, mean / best-2 s speed (m/s):**

| cmd | r51 | this |
|---|---|---|
| 4 | 3.10 / 3.64 | 3.33 / 3.92 |
| 5 | 2.56 / 3.13 | 2.41 / 3.09 |
| 6 | 3.37 / 4.03 | 3.71 / 4.80 |
| 7 | 5.00 / 6.42 | 5.01 / 6.45 |

  No falls. The 4-6 m/s stall is only slightly reduced.
- **21-case real suite:** 1 unsafe (r51: 1 unsafe, a different case).

## Wanted
The 886-case DriveLab v7 minimised set, same harness and settings as the r41 / r42 / r51 runs, for a case-by-case comparison with r51.
