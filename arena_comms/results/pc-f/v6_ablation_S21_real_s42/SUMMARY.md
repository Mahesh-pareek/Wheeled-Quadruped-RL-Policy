# speed bands v6 component ablations on S21 (real preset, seed 42): pc-f run

> **Correction (6 Dec, pc-f): 4 of the 21 cases ran on the default floor, not the organisers'.** `run_realism.sh` copies `scenes/*.xml` with `cp -n`, and `speed-bands/version-6` tracks its own `scene_flat.xml` (MuJoCo default contact), so the organisers' flat floor (`priority 2, condim 6, friction 0.8 0.02 0.01`) was never installed. The 4 cases on `scene_flat.xml` are affected. The other 17 scenes are untracked, were copied, and match `scenes/`.

- **Code:** `speed-bands/version-6` @ `c131e36` (PR #52 head). pc-shushi's four files, saved unchanged from PR #51 and copied here.
- **Run:** `V6=<checkout> bash abl_run.sh abl_variants.tsv real 42`, torch + mujoco env first on PATH, Windows, CPU, `--workers 6` as written.
- **Base check:** `policy/build.py --check submission/final.pt`: max action difference 0 over 3,072 stateful steps.
- **Changed by pc-f:** in these copies only, each summary's `result_dir` is relative (`work/results/<tag>`) instead of a local path. `abl_table.py` does not compare it. `ablation_rows.tex` is `abl_table.py` run on these files.

| Variant | Safe / 21 | Fell | Self-collision | 100 m dash (s) |
|---|---|---|---|---|
| base | 20 | 0 | 1 | 14.73 |
| clamp_off | 20 | 0 | 1 | 16.72 |
| decel2 | 20 | 0 | 1 | 14.73 |
| gyrocal_off | 19 | 0 | 2 | 14.47 |
| headhold_nogate | 20 | 0 | 1 | 14.73 |
| headhold_off | 20 | 0 | 1 | 13.67 |
| hyst_narrow | 20 | 0 | 1 | 14.73 |
| loadgate_off | 20 | 0 | 1 | 14.73 |
| riseramp_off | 19 | 0 | 2 | 12.85 |
| shoveturn_off | 20 | 0 | 1 | 14.73 |
| split_off | 20 | 0 | 1 | 14.31 |
| tiltfix_off | 21 | 0 | 0 | 19.04 |
| v5tree | 20 | 0 | 1 | 14.31 |
