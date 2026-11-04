# Handover: it9 (4 Nov 2026, ~23:50 IST)

## Submit this

`submissions/final/it9_a_model1000.zip` contains `policy.pt` (SHA256 `0c21b5b5…ae3b`), `deploy.yaml` (vx capped to [−0.5, 5.0]), `agent.yaml`, `env.yaml` and `training/` (scripts and `TRAINING.md`). A fuller evidence package is in `submissions/it9_a_model1000.zip`.

Results compared with the donor `legs_v5lim`:

- **Quick scorecard:** 84.77 with the gate passing, against 0 for the donor (gate fails).
- **Nominal 100 m:** 22.08 s, against 24.63 s.
- **vxmax:** 15/15 safe. All 15 finish 100 m unsteered (donor 0/15). Piloted mean 22.2 s, against 24.9 s.
- **badterrain_hs (36 cases):** 0 falls, 34/36 safe (donor 32/36), and mean drift down 67%. Videos are in `results/iter_eval/it9_a1000_badterrain_hs/cases/*/media/`.
- **Known weaknesses:**
  - 2 self-collisions remain, both a same-side front/rear wheel clash;
  - within-stride yaw wobble is about 2× the donor's;
  - CoT is about 15% higher;
  - progress is lower on a few low-grip surfaces;
  - slopes are out of scope.

## Queued on the HPC cluster (run dir from `hpc_credentials.json`, logs in `pbs_logs/`)

| Job | Run | State | What |
|---|---|---|---|
| 151210 | `it9_a` chunk 3 | Q | Finishes `it9_a` to 1,500 iterations. At model_1100 now. Checkpoints are in `repo/logs/him_rsl_rl/mjlab/it9/phase1/*_it9_a/` |
| 151291 → 151292 → 151293 | `it9_c` | Q, H, H | Self-collision fix: `XT_W_CLEARANCE=-2.0 XT_W_SELFCOLL=-5.0 XT_PUSH_XY=1.1`, warm start from `it9_a` model_1000, 1,500 iterations |
| 151052 | `xt-cem` | H | An old job, not from this session |

`it9_b` (slopes, 151250) was stopped after it collapsed. See the README.

## Next steps

1. When `it9_c` finishes, fetch its last checkpoint and evaluate it on the Mac, one job at a time:
   - `SUITES="vxmax badterrain_hs" iterations/eval/run_eval.sh it9_c <ckpt>`
   - then `scripts/scorecard_dhav1w.py --policy <ckpt> --quick --workers 2`
2. Replace model_1000 only if the new checkpoint has:
   - 0 self-collisions and 0 falls;
   - drift no worse;
   - a 100 m time within a few percent of 22.1 s.
3. Evaluate `it9_a` model_1500 the same way.
4. Run the full scorecard battery (without `--quick`) on the final pick.

Details are in `iterations/it9_straight/README.md`.
